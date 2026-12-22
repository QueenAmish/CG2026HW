from patch27 import *
from shapely.geometry import shape
import shapely as shapely
east=next((SCHOOLS/'批次30').glob('000133*'))
retail=next((SCHOOLS/'批次30').glob('000275*'))
rows=read(east/'site_handoff.geojson')['features']
zones={q['properties']['id']:shape(q['geometry'])for q in rows if q['geometry']['type']=='Polygon'}
floor=zones['building_wall_core_cut']
planted=zones['rim']
land=sh.union_all(list(zones.values())).buffer(.00002,join_style='mitre').buffer(-.00002,join_style='mitre')
base=np.vstack([source(i)for i in (61,69)])
roads=np.vstack([source(i)for i in (62,67)])
def src(k):
 d=np.load(TEMP/f's351_{k}.npz')
 return d['v'][d['f']].astype(float)
def sample(geom,step):
 z=[]
 for edge in sh.get_parts(geom.boundary):
    if edge.length<.025:continue
    p=np.array(edge.coords)[:,:2]
    for a,b in zip(p,p[1:]):
        d=b-a;L=np.linalg.norm(d)
        if L<.01:continue
        v=d/L;normal=np.array([v[1],-v[0]])
        n=max(2,int(math.ceil(L/step)))
        z.extend([(*(a+d*((j+.5)/n)),*normal)for j in range(n)])
 return np.array(z)
def predict(geom,outer):
 target=sample(geom,.12);p=target[:,:2];u=target[:,2:]
 a=p+.007*u;b=p-.007*u
 s=sh.contains_xy(geom,*a.T);a[~s],b[~s]=b[~s],a[~s]
 inside=sh.contains_xy(floor,*b.T)
 index=triindex(outer)
 h1=trun(index,a);h2=trun(index,b)
 delta=np.abs(h1-h2)
 return dict(samples=len(p),missing=int(sum((~inside)&(np.minimum(h1,h2)<0))),peak=float(np.max(delta[~inside])),xy=list(p[np.argmax(delta*(~inside))]))
def delta():
 print(land.area,land.geom_type)
 other=np.vstack([base,roads]);ix=triindex(other)
 new={k:src(k)for k in zones if k!='building_wall_core_cut'}
 for name,q in new.items():
    pts=sample(zones[name],.1);v=pts[:,:2];direct=sh.contains_xy(zones[name],*(v+.003*pts[:,2:]).T)
    vectors=pts[:,2:]*np.where(direct,1.,-1.)[:,None]
    a=v+.004*vectors;b=v-.004*vectors
    ha=trun(triindex(q),a)
    hb=trun(ix,b)
    valid=~sh.contains_xy(land,*b.T)
    err=abs(ha-hb);j=np.argmax(err*valid)
    print(name,'to public',valid.sum(),v[j],ha[j],hb[j],np.percentile(err[valid],[50,95,100]),flush=True)
    for adjacent,mesh in new.items():
        if adjacent==name:continue
        ok=sh.contains_xy(zones[adjacent],*b.T)
        if not ok.any():continue
        hb=trun(triindex(mesh),b)
        err=abs(ha-hb);j=np.argmax(err*ok)
        print('to',adjacent,ok.sum(),v[j],ha[j],hb[j],np.percentile(err[ok],[50,95,100]),flush=True)
if __name__=='__main__':delta()

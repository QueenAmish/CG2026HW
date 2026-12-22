"""Grade the existing support at the Spring Hall south stair. Coordinates are local to the measured road."""
from diagnose28 import *
from scipy.interpolate import PchipInterpolator
from patch27 import triangles
from shapely.geometry import MultiPoint
from math import sin,cos
def sm(q):
 q=np.clip(q,0,1);return q*q*(3.-2.*q)
def fit(q):
 x,y=q.T;out=[]
 # Protect the existing entrance slab and its two return steps. Ease against the long open road.
 longitudinal=PchipInterpolator([-16.,-12.,-9.,-6.,-3.7,-1.9,.2,2.5,5.1,7.9],[12.21,12.371,12.423,12.406,12.374,12.369,12.447,12.66,12.923,13.159])
 pred=longitudinal(x.clip(-16.,7.9))-y*.021
 a=(sm((x+16.)/5.5)*sm((7.77-x)/2.46))
 # Keep the service edge on the garden side and the lit root footprints stationary.
 a*=sm((y+3.91)/2.28)
 z_end=np.clip(2.35+.64*np.maximum(0.,x+.03),2.35,4.87)
 start=np.where(x<-3.,1.55,1.27)
 start+=.55*sm((x+.7)/4.3)
 a*=sm((z_end-y)/(z_end-start))
 return pred,a
def move():
 t,mi,iv,idx=parts(7)
 q=t[:,:,:2].reshape(-1,2)
 v=t.copy();h=v[:,:,2].reshape(-1)
 p,w=fit(q);old=h.copy()
 h+=w*(p-old);v[:,:,2]=h.reshape(len(t),3)
 sel=(abs(h-old)>.00002)
 selected=np.unique(iv.ravel()[sel]);ids=np.searchsorted(np.sort(iv.ravel()),selected);lookup=np.argsort(iv.ravel())[ids]
 np.savez_compressed(SR/'height7.npz',iv=selected,xy=world(q[lookup]),old=old[lookup],new=h[lookup])
 print('terrain',len(selected),h.min(),(h-old).min(),(h-old).max(),flush=True)
 np.savez_compressed(SR/'controlField.npz',t=v)
 return v
def newindex():
 v=move()
 return v,triindex(v)
def sources():
 t,m,iv,idx=parts(3)
 sl=(m==17)&(idx<46000)
 terraces=sh.union_all(sh.polygons(t[sl,:,:2])).buffer(.00022).buffer(-.00022)
 t0,mi,ii,ix0=parts(10)
 road=sh.union_all(sh.polygons(t0[:,:,:2])).buffer(.0002).buffer(-.0002)
 # The inherited link has true missing triangles. Rebuild within fixed lateral extents.
 zone=box(-20.18,-4.25,7.426,9.2)
 roadway=box(-20.18,-1.7148,7.426,1.7146)
 oldtoe=Polygon([[.237,2.639],[15.401,13.289],[14.837,14.091],[-.327,3.441]])
 return zone,terraces,road,roadway,oldtoe
def trim(name,idxj,cut,only=None):
 t,mi,iv,idx=parts(idxj);poly=sh.polygons(t[:,:,:2])
 sel=sh.intersects(poly,cut)
 if only is not None:sel&=only
 drop=[];make=[];owners=[];area=0
 for j in np.flatnonzero(sel):
    if poly[j].area<.00000004:
        if idxj==12 and cut.covers(Point(t[j,:,:2].mean(0))):
            drop.append(j)
        continue
    if not poly[j].is_valid:continue
    c=poly[j].intersection(cut)
    if c.area<.00000004:continue
    x=triangles(poly[j].difference(cut),t[j])
    owners.extend([len(drop)]*len(x));make.extend(x);drop.append(j);area+=c.area
 assert len(np.unique(idx[drop]))==len(drop)
 print('retire',name,len(drop),area,len(make),flush=True)
 orig=t[drop].copy();orig[:,:,:2]=world(orig[:,:,:2])
 new=np.array(make);new[:,:,:2]=world(new[:,:,:2])
 np.savez_compressed(SR/(name+'.npz'),drop=orig,polys=idx[drop],v=new,owners=np.array(owners))
def measure(y,t):
 p=np.arange(-20.16,7.42,.19)
 q=np.c_[p,np.full(len(p),y)]
 z=trun(t,q)
 return z
def profiles(field):
 arr=[]
 for j,tree in enumerate([ix(7),field]):
    z=np.array([measure(y,tree)for y in [-1.5,-.91,0,.91,1.5]]);assert z.min()>0
    slope=abs(np.diff(z[2])/.19);side=abs(z[-1]-z[0])/3
    a=dict(cross_max=float(side.max()),side_p90=float(np.percentile(side,90)),grade_max=float(slope.max()),grade90=float(np.percentile(slope,90)),samples=len(side),z=z.tolist())
    print('grade',j,str(a)[:158],flush=True);arr.append(a)
 write(TALK/'松园路纵横断面.json',arr)
def growth(field):
 # Ground soil carriers follow repaired triangles at exactly the same XY.
 for j in [8,13]:
    t,m,iv,idx=parts(j)
    ids,where=np.unique(iv.ravel(),return_index=True)
    v=t.reshape(-1,3)[where];q=v[:,:2]
    p,w=fit(q)
    active=(q[:,0]>-17)&(q[:,0]<9)&(q[:,1]>-4.8)&(q[:,1]<4.9)
    before=Z(7,q);now=trun(field,q)
    sel=active&(abs(now-before)>.0002)&(np.minimum(now,before)>10.)&(np.abs(before-v[:,2])<.17)
    print('host',j,sel.sum(),np.max(abs(now[sel]-before[sel]),initial=0),flush=True)
    np.savez_compressed(SR/f'height{j}.npz',iv=ids[sel],xy=world(q[sel]),old=v[sel,2],new=v[sel,2]+now[sel]-before[sel])
 shift=[]
 for r in b['plants']:
    q=tolocal(np.array(r['pt'])[:,:2]);d=trun(field,q)-Z(7,q)
    for j in np.flatnonzero(abs(d)>.001):
        shift.append(dict(key=r['k'],lib=r['lib'],role=r['role'],idx=r['idx'][j],pos=r['pt'][j],dz=float(d[j])))
 write(TALK/'松园地被跟坡.json',shift)
 print('shift',len(shift),Counter(r['lib']for r in shift),flush=True)
def updatewalk(field):
 entries=[]
 for i,q in enumerate(paths):
    p=np.array(q['pts']);xy=tolocal(p[:,:2]);delta=trun(field,xy)-Z(7,xy)
    for j in np.flatnonzero(abs(delta)>.0001):
        z=trun(field,xy[j:j+1])[0]+.005
        entries.append(dict(route=i,idx=int(j),x=p[j,0],y=p[j,1],old=p[j,2],z=round(z,6)))
 write(SR/'沿途复位.json',entries)
 print('route',len(entries),flush=True)
def solve():
 t,field=newindex();profiles(field);growth(field);updatewalk(field)
 zone,terrace,road,roadway,toe=sources()
 u,mi,iv,idx=parts(3)
 trim('trim353',3,zone.union(box(7.40,0,16.475,12)),(mi==17)&(idx<46000))
 trim('trimLink',10,zone)
 trim('trimFlags',12,zone)
 print(sh.to_wkt(terrace.intersection(zone).simplify(.09),rounding_precision=2)[:390])
if __name__=='__main__':solve()

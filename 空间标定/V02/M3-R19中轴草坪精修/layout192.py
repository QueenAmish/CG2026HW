from base19 import *
import numpy as np
S=np.array([53.63302785,-1.35117353]);P=np.array([66.86174555,80.35397017]);N=(P-S)/np.linalg.norm(P-S);E=np.array([N[1],-N[0]])
def uv(v,c=S):return (np.array(v)[:,:2]-c)@np.array([E,N]).T
d=TMP/'R192';qa=QA/'R192'
pts=np.array(read(TMP/'routes.json')[3]['pts'])[:,:2]
t0=uv(pts)[:,1];x0=uv(pts)[:,0]
def off(t):return np.interp(t,t0,x0)
def xy(t,u=0):return S+t*N+E*(off(t)+u)
import shapely as sh,random,math
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import STRtree
X=np.array([E,N]);L=np.linalg.norm(P-S)
src=D.parent/'M3-R18.6中央草坪与纪念建筑/工作'
rng=random.Random(1927)
def shape(x1,y1,x2,y2,r):
 return Polygon([(x1+r,y1),(x2-r,y1),(x2,y1+r),(x2,y2-r),(x2-r,y2),(x1+r,y2),(x1,y2-r),(x1,y1+r)])
def path(xy,w):return LineString(xy).buffer(w/2,cap_style='flat',join_style='round',quad_segs=10)
C=37.85
island=shape(-5.06,C-1.88,5.06,C+1.88,.56)
extent=shape(-7.35,C-4.30,7.35,C+4.30,1.93)
trunk=box(-1.08,29,1.08,47)
plaza=extent.union(trunk).difference(island)
southcross=path([(-21.4,52.63),(-10,53),(13.7,53.47),(17.8,52.96),(22.65,51.24),(25.35,51.83)],2.42)
branches=unary_union([path([(-21.5,39.18),(-7.16,C+.02)],1.67),path([(7.19,C),(17,C),(24.5,38.59)],1.67)])
east=path([(9.45,L),(25.65,80.3)],1.98)
west=path([(-9.6,L),(-12.1,L-.25),(-16.5,79.88),(-20.5,79.55)],1.94)
mid=box(-2.01,52.15,2.01,L-9.45)
north=box(-2.01,L+9.45,2.01,112.73)
shape0=unary_union([plaza,southcross,branches,east,west,mid,north])
def make_geo():
 # Subtract the real footprint of every existing paved surface. Cut the former axial walk only inside two station planes.
 g,h=[sh.transform(sh.from_wkt(x),lambda a:(a-S)@X.T)for x in read(src/'landings.json')['footprints']]
 old=h.difference(box(-9,29,9,47))
 keep=shape0.difference(old.buffer(-.0006)).difference(island)
 tops=np.load(src/'pre50.npz')['t'].astype(float)
 t=np.empty_like(tops);t[:,:,:2]=(tops[:,:,:2]-S)@X.T;t[:,:,2]=tops[:,:,2]
 v=t[:,1,:2]-t[:,0,:2];w=t[:,2,:2]-t[:,0,:2]
 fixed=abs(v[:,0]*w[:,1]-v[:,1]*w[:,0])>1e-7
 t=t[fixed]
 polys=sh.polygons(t[:,:,:2]);tree=STRtree(polys)
 def top(idx,xy):
    a,b,c=t[idx];v0=b-a;v1=c-a;p=xy-a[:2];n=np.cross(v0,v1)
    return a[2]-(p@n[:2])/n[2]
 def pieces(zone,kind,level,depth):
    if zone.is_empty:return
    for j in tree.query(zone,predicate='intersects'):
        for p in sh.get_parts(polys[j].intersection(zone)):
            if not isinstance(p,Polygon)or p.area<.000001:continue
            a=np.array(p.exterior.coords)[:-1]
            if not p.exterior.is_ccw:a=a[::-1]
            z=top(j,a)+level
            records.append([kind,depth,np.c_[a@X+S,z].round(6).tolist()])
 records=[]
 # Use terrain facets as contact surfaces. Each paver has a joint bed and physical side faces.
 belt=shape0.boundary.buffer(.092,join_style='mitre')
 start=keep.intersection(box(-31,28,32,115))
 pad=sh.constrained_delaunay_triangles(start)
 for p in sh.get_parts(pad):pieces(p,'joint',.004,.046)
 inner=start.difference(belt)
 rim=start.intersection(belt)
 for k in range(50,202):
    y=k*.57;strip=box(-31,y,32,y+.57).intersection(start)
    if strip.is_empty:continue
    lo,_,hi,_=strip.bounds
    for j in range(math.floor(lo/.755)-1,math.ceil(hi/.755)+1):
        x=(j+(k%2)*.5)*.755
        tile=box(x+.0023,y+.0023,x+.7527,y+.5677)
        if not tile.intersects(strip):continue
        pieces(inner.intersection(tile),rng.choice(['path1','path2','path3','path1']),rng.uniform(.011,.012),.022)
        pieces(rim.intersection(tile),'edge',.012,.028)
 soil=island.buffer(-.106,join_style='mitre')
 kerb=island.difference(soil)
 for p in sh.get_parts(sh.constrained_delaunay_triangles(soil)):pieces(p,'soil',.012,.043)
 for k in range(-9,9):
    for j in range(-4,4):
        tile=box(k*.6+.002,C+j*.6+.002,k*.6+.598,C+j*.6+.598)
        pieces(kerb.intersection(tile),'edge',.074,.114)
 for i,dr in enumerate([.042,.215]):
    target=shape0.union(island).buffer(dr,quad_segs=5)
    a=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(target))).reshape(-1,4,2)[:,:3].reshape(-1,2)
    np.savez(d/f'exclusion{i}.npz',v=np.c_[a@X+S,np.full(len(a),-4.)],f=np.arange(len(a)).reshape(-1,3)[:,::-1])
 import gzip
 with gzip.open(d/'flags192.json.gz','wt',encoding='utf8')as z:json.dump(records,z,separators=(',',':'))
 mask=shape0.union(island)
 dump(qa/'花坛定位.json',dict(c=C,stations=[21.1,C,53.1,L,112.7],rect=[10.12,3.76],estimate='Local axis frame from R18.9. Three longitudinal anchors, not a surveyed homography.',photoRows=[[61,21.1],[130,C],[197,53.1],[344,L],[507,112.7]],garden=sh.to_wkt(island),paved=sh.to_wkt(keep),protected=sh.to_wkt(mask),area=keep.area,count=len(records)))
 print('new',len(records),'area',keep.area,'tile',len(t))
def lane():
 out={};mapping={}
 for name,fn in list(read(d/'files.json').items())[:3]:
    dat=np.load(d/fn);v=dat['v'];f=dat['f'];p=uv(v);x=p[:,0]-off(p[:,1]);t=p[:,1]
    n,L=connected_components(coo_matrix((np.ones(f.size),(f.ravel(),np.roll(f,1,axis=1).ravel())),shape=(len(v),)*2),directed=False)
    def mid(q):return np.bincount(L,weights=q)/np.bincount(L)
    u=mid(x);y=mid(t)
    # The south limit is the edge of the curved forecourt. No automatic extrapolation past the statue.
    ids=(y>=-116.95)&(y<.55)
    fids=L[f[:,0]];faces=dat['i'];matidx=np.full(int(faces.max())+1,-1,'i')
    kind=np.select([u<-1.8,u<-.84,u<-0.62,u>1.80],[0,1,1,0],default=2)
    tone=rng.choices([0,1,2],weights=[3,6,3],k=n)
    kinds=kind*3+np.array(tone)
    matidx[faces[ids[fids]]]=kinds[fids[ids[fids]]]
    mapping[name]=fn.replace('flags','color')
    np.savez(d/mapping[name],slots=matidx)
    out[name]=dict(count=int(ids.sum()),courses={k:round(float(np.median(u[ids&(kind==k)])),3)for k in range(3)},outer_u=[float(x.min()),float(x.max())],interval=[float(y[ids].min()),float(y[ids].max())])
 dump(qa/'东侧铺带.json',out)
 print('east',out)
 dump(d/'palette.json',mapping)
if __name__=='__main__':lane();make_geo()

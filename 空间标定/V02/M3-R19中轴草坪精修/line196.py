from context196 import *
import shapely as sh
from shapely.geometry import Polygon,box,Point
def prep():
 a=np.load(temp196/'westdeck.npz');fr=frames[80]
 tri=a['v'][a['f']];uv=fr.inv(tri)
 zone=box(-5.11,-3.91,6.963,-1.32)
 pts=sh.polygons(uv[:,:,:2]);ix=np.flatnonzero(sh.intersects(zone,pts));kill=np.unique(a['p'][ix])
 changes=[];indices=[];deep=0.
 # Retain the full original walking surface, grade the soil below its bed instead of changing the rail height.
 for j in np.flatnonzero(np.isin(a['p'],kill)):
    face=sh.make_valid(pts[j])
    if face.area<1.e-10:continue
    eq=np.linalg.solve(np.c_[uv[j,:,:2],np.ones(3)],uv[j,:,2])
    region=face.intersection(zone);out=[face.difference(zone)]
    if region.area>1.e-9:
        x0,y0,x1,y1=region.bounds
        X,Y=np.meshgrid(np.arange(np.floor(x0/.111),np.ceil(x1/.111)),np.arange(np.floor(y0/.111),np.ceil(y1/.111)))
        cells=sh.box(.111*X.ravel(),.111*Y.ravel(),.111*(X.ravel()+1),.111*(Y.ravel()+1))
        out+=list(sh.intersection(region,cells[sh.intersects(region,cells)]))
    for q in out:
        for r in sh.get_parts(q):
            if r.area<1.e-9:continue
            for t in sh.get_parts(sh.constrained_delaunay_triangles(r)):
                if t.area<1.e-9:continue
                v=np.array(sh.orient_polygons(t).exterior.coords)[:3]
                old=np.c_[v,np.ones(3)]@eq;x,y=v.T
                target=19.979+.286*np.clip((x+4.684)/9.904,0,1)
                dist=np.maximum.reduce([-4.696-x,x-6.781,-3.451-y,y+1.768])
                blend=np.clip((.179-dist)/.132,0.,1.)
                delta=np.maximum(old-target+.018,0.)*blend
                deep=max(deep,float(delta.max()))
                changes.append(np.c_[v@fr.T+fr.o,old-delta]);indices.append(int(a['p'][j]))
 np.savez_compressed(temp196/'bench.npz',remove=kill,vertices=np.array(changes),source=np.array(indices))
 journal('坡道下方修订',dict(faces=len(kill),max_excavation_m=deep,triangles=len(changes),prior=readback('坡道实面抽查')))
 print('rebench',len(kill),len(changes),deep)
if __name__=='__main__':prep()

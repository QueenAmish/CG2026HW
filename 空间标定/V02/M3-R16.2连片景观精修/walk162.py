"""Choose a continuous campus route on the saved surfaces and test camera/foot clearances."""
from project162 import *
import numpy as np,shapely as geo
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from functools import lru_cache

@lru_cache(1)
def geo_data():
    a=read(WORK/'步行与踏步.json')
    return {v[0]:np.asarray(arr[k],np.float64) for arr in [np.load(WORK/'步行与踏步.npz')] for k,v in a.items()}

class Ground:
    def __init__(self,ids):
        g=geo_data();self.keys=list(ids)
        a=[g[key] for key in self.keys]
        self.t=np.concatenate(a); self.ids=np.repeat(np.arange(len(a)),[len(t) for t in a])
        self.norm=np.cross(self.t[:,1]-self.t[:,0],self.t[:,2]-self.t[:,0])
        live=abs(self.norm[:,2])>1.e-8
        self.t,self.norm,self.ids=[v[live] for v in (self.t,self.norm,self.ids)]
        self.tree=geo.STRtree(geo.polygons(self.t[:,:,:2]))
    def eval(self,p,cap=99,floor=0):
        p=np.array(p,float).reshape(-1,2);ix,j=self.tree.query(geo.points(p),predicate="intersects")
        v=self.t[j,0,:]; n=self.norm[j]
        z=v[:,2]-np.sum((p[ix]-v[:,:2])*n[:,:2],axis=1)/n[:,2]
        valid=(z<=np.broadcast_to(cap,(len(p),))[ix])&(z>=np.broadcast_to(floor,(len(p),))[ix])
        order=np.argsort(z[valid])
        b=ix[valid][order];chosen=np.full(len(p),-1);chosen[b]=self.ids[j[valid][order]]
        h=np.full(len(p),-1.);h[b]=z[valid][order]
        return h,[self.keys[t] if t>=0 else '---' for t in chosen]
def entrance():
    f=read(R16/'建筑/完模输入验签.json')['000011']['manifest_path']
    return np.array(read(V02/f)['paths'][0]['points'],float)
def survey():
    qs=read(R16/'道路/道路原地表与冻结路网断面.json')['inventory']
    return {z['id']:np.asarray([v[1:3] for v in z['stations']]) for z in qs}
def controls():
    a=entrance()
    d=survey();w=d["way/300949482/1"];u=d["way/301319409/1"]
    p=np.vstack([a[21::-1,:2],w[51:0:-1],u[:42],[141.95,483.66],[142.33,484.1],[142.62,485.18],[142.62,486.44]])
    return p
def road():
    keep=['floor-L1','entry-east-steps','site-ground','R15/CONTEXT/GROUND','R16/SITE/NATIVE']
    keep.extend(k for k in geo_data() if k.startswith(("R16/ROAD/","R16/JOIN/","R16/WALK/","R16/BUILDING/")))
    return Ground(keep)
if __name__=='__main__':
    p=controls();h,k=road().eval(p)
    for i in range(len(p)):
        if i%8==0 or i<8 or k[i]!=k[i-1] or abs(h[i]-h[i-1])>.3:print(i,*p[i].round(2),round(h[i],3),k[i])
    print('highest slope row',np.argmax(abs(np.diff(h)/np.linalg.norm(np.diff(p,axis=0),axis=1))))

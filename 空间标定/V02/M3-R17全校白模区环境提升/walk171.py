"""Small, local numerical readback of upward, saved Blender surfaces. All distances use V01 metres."""
from phase171 import *
import numpy as np,math,shapely as sh
from shapely.geometry import Point,LineString,Polygon,box
class Walk:
    def __init__(self,key,include=None):
        self.key=key
        path=PLAN/(key+'周边地表.npz');raw=read(path.with_suffix('.json'))
        assert digest(path)==raw['sha']
        self.signature=raw['sha'];self.p=raw
        a=np.load(path);parts=[];ids=[];mats=[];self.entries=raw['objects']
        for i,(k,n,cc,materials) in enumerate(self.entries):
            if include and not include(i,k,cc):continue
            p=a['p'+str(i)];j=a['m'+str(i)];parts.append(p);mats.append(j);ids.append(np.full(len(j),i,'i'))
        self.xyz=np.concatenate(parts);self.obj=np.concatenate(ids);self.mat=np.concatenate(mats)
        self.prepare()
    def prepare(self):
        p=self.xyz
        self.n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);self.h=p[:,:,2].max(1)
        self.n/=self.n[:,2:3]
        self.geom=sh.polygons(p[:,:,:2]);self.space=sh.STRtree(self.geom)
    def sample(self,xy):
        xy=np.array(xy).reshape(-1,2)
        rows,tri=self.space.query(sh.points(xy),predicate='intersects')
        v=self.xyz[tri,0]
        z=v[:,2]-((xy[rows]-v[:,:2])*self.n[tri,:2]).sum(1)
        out=np.full(len(xy),-np.inf);np.maximum.at(out,rows,z)
        hit=abs(z-out[rows])<1.e-7
        face=np.full(len(xy),-1,'i');face[rows[hit]]=tri[hit]
        return out,face
    def describe(self,v):
        if v<0:return '-'
        e=self.entries[self.obj[v]]
        return e[-1][self.mat[v]] if len(e[-1])>self.mat[v] else e[0]
    def query(self,x,y):
        h,f=self.sample([[x,y]])
        return (round(float(h[0]),6),int(self.obj[f[0]])if f[0]>=0 else -1,self.describe(f[0]))
    def measure(self,eye,pixel_rows):
        eye,aim,lens,roll=eye
        p=np.array(eye);d=np.array(aim)-p;d/=np.linalg.norm(d)
        u=np.cross(d,[0.,0.,1.]);u/=np.linalg.norm(u);v=np.cross(u,d)
        theta=math.radians(roll)
        side=u*math.cos(theta)+v*math.sin(theta)
        up=-u*math.sin(theta)+v*math.cos(theta)
        rays=[]
        for x,y in pixel_rows:
            ray=d+((x-450)*side+(299-y)*up)*36./(900*lens)
            den=self.n@ray
            a=((self.xyz[:,0]-p)*self.n).sum(1)/np.where(abs(den)>.0001,den,-.0001)
            mask=(a>0)&(a<100.)&(den<0.)
            pp=p+ray*a[mask,None]
            intersections=sh.intersects_xy(self.geom[mask],pp[:,0],pp[:,1])
            if not intersections.any():rays.append(None);continue
            hit=np.where(mask)[0][intersections];i=hit[a[hit].argmin()]
            rays.append((list(np.round(p+ray*a[i],3)),int(self.obj[i]),self.describe(i)))
        return rays
eye=([127.02,236.82,18.66],[138.53,263.38,20.51],71.6,-.33)
near=[(211,594),(359,595),(483,595),(285,532),(353,534),(415,557),(461,554),(199,489),(228,490),(92,582),(171,584),(272,496),(336,509)]
def audit():
    m=Walk('348')
    print('eye',m.query(*eye[0][:2]))
    for pixel,probe in zip(near,m.measure(eye,near)):
        if probe:print(pixel, list(map(float,probe[0])),probe[1],probe[2][:36])
    for y in np.arange(247,272,1.):
        pts=[(x,y)for x in np.arange(121,137,.25)]
        z,idx=m.sample(pts)
        print(int(y),''.join(str(m.obj[i])if i>=0 else ' ' for i in idx),[round(float(t),2)for t in z[::12]])
if __name__=='__main__':audit()

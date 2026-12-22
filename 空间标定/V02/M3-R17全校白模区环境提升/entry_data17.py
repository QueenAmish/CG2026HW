"""Read original stepped solids, the local saved terrain and the earlier precision district. No scene writes."""
from project17 import *
from contact_grid17 import Mesh
import numpy as np,shapely as sh
from scipy.spatial import cKDTree
from functools import lru_cache
from shapely.geometry import Polygon,shape,Point
DST=PRE/'校门阶';TMP=WORK/'校门阶'
R161=V02/'M3-R16北湖西岸岭南学院连续景观'
STATIONS=[('010',45),('037',158),('037',159),('135',161),('220',40),('220',41),('220',42),('220',46),('273',3729),('290',562)]
@lru_cache(maxsize=12)
def local(b):
    f=np.load(WORK/'场地与脚点'/('000'+b+'.npz'))
    return {int(k):f[k].astype(float) for k in f.files}
def projected(t):return np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]/2
@lru_cache(maxsize=1)
def source():
    a=read(DST/'地域与母件.json')
    f=np.load(TMP/'邻接实网.npz')
    assert digest(TMP/'邻接实网.npz')==a['selected']
    return a,{k:f[k]for k in f.files}
@lru_cache(maxsize=1)
def grid():
    r,data=source()
    tris=[];m=[]
    for key,w in r['objects'].items():
        name=w['tag']
        tris.append(data[name+'tri'])
        m.extend([w['slots'][i]for i in data[name+'mat']])
    return Mesh(np.concatenate(tris)),np.array(m)
@lru_cache(maxsize=1)
def ref():
    h=R161/'工作/西缘支承.npz';q=np.load(h)
    return Mesh(np.concatenate([q[k]for k in q.files if '_'not in k and q[k].ndim==3 and len(q[k])]))
def levels(b,idx):
    tr=local(b)[idx];a=projected(tr)
    selected=(abs(a)>.003)&(np.ptp(tr[:,:,2],axis=1)<.0001)
    tr=tr[selected]
    m=Mesh(tr);z,ii=m.sample(tr[:,:,:2].mean(1))
    q=tr[abs(tr[:,0,2]-z)<.0001]
    h=q[:,0,2].round(4)
    return [(level,sh.union_all(sh.polygons(q[h==level,:,:2])))for level in np.unique(h)]
def frame(b,i):
    deck=levels(b,i);h,s=deck[0]
    points=np.array(s.minimum_rotated_rectangle.exterior.coords);edges=np.diff(points,axis=0)
    t=edges[np.argmax(np.linalg.norm(edges,axis=1))]
    t/=np.linalg.norm(t)
    n=np.array([t[1],-t[0]])
    p1=np.array(s.centroid.coords[0])
    if b=='273':
        b2=levels(b,3728)[0][1]
    else:b2=deck[1][1]
    sign=p1-np.array(b2.centroid.coords[0])
    if np.dot(n,sign)<0:n*=-1;t*=-1
    offsets=(points-p1)@n
    c=p1+offsets.max()*n
    w=np.ptp((points-c)@t)*.5;d=np.ptp(offsets)
    return c,n,t,w,d,h
def p(frame,s,u):return frame[0]+np.array(s)[...,None]*frame[1]+np.array(u)[...,None]*frame[2]
def sr(frame,xy):return (xy-frame[0])@frame[1],(xy-frame[0])@frame[2]
def compare():
    mast,tags=grid()
    for b,i in STATIONS:
        deck=levels(b,i)
        print(b,i,'deck',[(round(float(h),3),round(s.area,2))for h,s in deck[:4]])
        frame_=frame(b,i);c,n,t,w,d,h=frame_
        print('grid',c.round(2),n.round(3),'half',round(w,2),'depth',round(d,2))
        s=np.array([-.2,.1,.55,1.0,1.65,2.5,4.1,6.1])
        for u in [-.83,0,.83]:
            xy=p(frame_,s,w*u);z,j=mast.sample(xy)
            print('{:+.1f}'.format(u),np.round(z,2),' '.join(dict.fromkeys(tags[j].tolist()))[:69])
            if b=='010':print('R16.1',ref().sample(xy)[0].round(2))
if __name__=='__main__':compare()

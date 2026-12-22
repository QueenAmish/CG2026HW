import grass21
from top20 import *
from detail22 import *
from scipy.spatial import cKDTree
from shapely import STRtree
def record():
 refs=[];tris=[];material=[];ids=[]
 for i,rec in enumerate(F):
    if (HI[i]<[-171.,-502.]).any()or (LO[i]>[-99.,-478.]).any():continue
    d=np.load(BASE0/rec['file'])
    t=d['v'][d['f']]
    sel=(t[:,:,:2].max(1)>[-171.,-502.]).all(1)&(t[:,:,:2].min(1)<[-99.,-478.]).all(1)
    if sel.any():tris.append(t[sel]);material.extend([rec['slots'][j]for j in d['i'][sel]]);ids.extend([rec['key']]*int(sel.sum()))
 for name in (TMP/'saved').glob('paths_*.npz'):
    i=int(name.stem[-4:])
    if (HI[i]<[-171.,-502.]).any()or (LO[i]>[-99.,-478.]).any():continue
    d=np.load(name);t=d['t'].copy();t[:,:,2]+=float(d['offset']);tris.append(t);material.extend([name.stem]*len(t));ids.extend([name.stem]*len(t))
 for i in ('t7','t3'):
    t=np.load(TMP/'000284.npz')[i];tris.append(t);material.extend([i]*len(t));ids.extend(['284']*len(t))
 for name in (TMP/'saved').glob('caps_*.npz'):
    d=np.load(name);t=d['t'].copy();t[:,:,2]+=float(d['offset']);tris.append(t);material.extend([name.stem]*len(t));ids.extend([name.stem]*len(t))
 t=np.concatenate(tris).astype(float);s=STRtree(sh.polygons(t[:,:,:2]))
 def trace(xy):
    i,j=s.query(sh.points(xy),predicate='intersects')
    z=t[j];n=np.cross(z[:,1]-z[:,0],z[:,2]-z[:,0]);h=z[:,0,2]-np.sum(n[:,:2]*(xy[i]-z[:,0,:2]),axis=1)/n[:,2]
    pos=np.full(len(xy),-1);heights=np.full(len(xy),-100.);order=np.argsort(h)
    pos[i[order]]=j[order];heights[i[order]]=h[order]
    return pos,heights
 raw=read(VIS21/'南区路肩_原场.json');M=np.array(raw['camera']);p=M[:3,3]
 for h in [.77,.93]:
    x=np.linspace(-.49,.49,36)
    rays=(np.stack([x*36,(.5-h)*.626*np.ones_like(x)*36,-np.full_like(x,raw['lens'])],-1))@M[:3,:3].T
    height=np.full(len(x),15.25)
    for _ in range(5):
        xy=p[:2]+rays[:,:2]*((height-p[2])/rays[:,2])[:,None]
        pos,height=trace(xy)
    last=-1
    for a,b in enumerate(pos):
        if (ids[b],material[b])!=last:print(h,a,xy[a].round(3),height[a].round(3),ids[b],material[b]);last=(ids[b],material[b])
 q=np.arange(-6.,4.,.01)
 center=np.array([-121.5,-495.54]);D=np.array([-.97425,.22545]);Y=np.array([D[1],-D[0]])
 xy=center+q[:,None]*Y
 a,b=trace(xy);last=-1
 for j,i in enumerate(a):
    if last!=(ids[i],material[i]):print(q[j].round(2),xy[j].round(3),b[j].round(3),ids[i],material[i]);last=(ids[i],material[i])
if __name__=='__main__':record()

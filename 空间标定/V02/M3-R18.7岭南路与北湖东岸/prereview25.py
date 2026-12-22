from sector25 import *
import shapely as sh
from shapely.geometry import Polygon,LineString,Point,shape,box
from collections import Counter
from scipy.spatial import cKDTree
from interface22 import triindex,trun,Sheet
from plan22 import height
from basis23 import area,solid
data=read(SCR/'base.json.gz');objects=data['objects']
def triangles(i):
 return np.load(SCR/objects[i]['file'])
def surface(i):
 d=triangles(i);return solid(d['t'].astype(float))
def union(p):return sh.union_all(p)
def outline(t):
 return union(sh.polygons(t[:,:,:2]))
def floor25():
 return np.concatenate([surface(i) for i in (36,44)])
def screen(i):
 return objects[i]['k'].startswith(('CAMPUS/PAVE/','CAMPUS/R05','R18/NETWORK/KERB/','R18/NETWORK/LINK/','R182/FLAGS','R186/AXIS/paving'))
def hard25():
 return np.concatenate([surface(i) for i in (0,1,2,3,4,5,37,43,49,50,51,54,55,56)])
def outlines25():
 return [shape(cut[k]['geometry']) for k in CODES]
def protected25(k):
 return union([Polygon(contacts[k][0]['shell_outline']),*[Polygon(d['entry_outline'])for d in contacts[k]]]).buffer(.07)
def corridor(c):
 a=np.array(c['axis'][:2]);r=np.array(c['road'][:2]);D=r-a;L=np.linalg.norm(D);D/=L
 side=D[::-1]*[-1.,1.];w=c['stair_width_m']*.5
 sw=min(w,1.25)
 return Polygon([a+.055*D+sg*w*side for sg in (-1,1)]+[a+.33*L*D+side*sw,r+side*sw,r-side*sw,a+.33*L*D-side*sw])
def field():
 g=floor25();hard=hard25();sample=triindex(g);tar=triindex(hard)
 for k in CODES:
    print('building',k)
    sub=shape(cut[k]['geometry'])
    for i in [36,37,43,44,45,67]:
        t=surface(i);idx=sh.intersects(sh.polygons(t[:,:,:2]),sub)
        if idx.any():print('surface',i,idx.sum(),round(float(outline(t[idx]).intersection(sub).area),3))
    for r in contacts[k]:
        a=np.array(r['axis'][:2]);b=np.array(r['road'][:2])
        pts=np.linspace(a,b,101)
        land=trun(sample,pts);pave=trun(tar,pts);first=np.where(pave>0)[0]
        print(r['entry'],round(np.linalg.norm(b-a),3),len(first),first[0]if len(first)else None,'dZ',np.max(abs(np.diff(np.maximum(land,pave)))).round(4), 'mesh',[(x,objects[j]['n'][:18])for j,z in enumerate(objects)if 'file' in z and j!=45 and j!=67 and screen(j)and(x:=int((trun(triindex(surface(j)),pts)>-1).sum()))])
 sets=union([protected25(k) for k in CODES]+[corridor(r)for k in CODES for r in contacts[k]])
 for j,r in enumerate(data['points']):
    x=np.asarray(r['v']);i=sh.contains_xy(sets,*x[:,:2].T)
    if i.any():print('hit',j,r['k'][:44],r['lib'],i.sum(),x[i][0].round(3))
 for i in (34,35):
    t=surface(i);print('root_mesh',i,sh.intersects(sh.polygons(t[:,:,:2]),sets).sum())
if __name__=='__main__':field()

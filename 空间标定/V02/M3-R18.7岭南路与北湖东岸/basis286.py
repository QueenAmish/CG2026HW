from overlay25 import *
from scipy.spatial import cKDTree
import math,sys
sys.path.insert(0,str(HALL))
import kit
sample=triindex(ground())
def zz(x,y):return trun(sample,tow(np.array([[x,y]])))[0]
def rect(x1,y1,x2,y2):return box(x1,y1,x2,y2)
def shape392(level):
 west=union([rect(0,0,47.5,10),rect(0,10,20.15,21.38),rect(0,21.38,14.5,54.85),rect(14.5,44.56,19.65,54.85),rect(39.25,10,47.5,28.5)])
 east=union([rect(47.5,0,53.85,27.35),rect(53.85,11.85,74.64,27.35)])
 if level<=3:return west.union(east)
 if level<=5:return west
 return union([rect(12.28,44.56,19.65,54.85),rect(39.25,12.7,47.5,28.5)])
def shape394(level):
 return rect(21.15,44.62,58.82,68.83 if level==1 else 71.78)
if __name__=='__main__':
 for i,d in [(392,shape392),(394,shape394)]:
    pts=sh.get_coordinates(sh.segmentize(d(1),.35));zs=trun(sample,tow(pts));print(i,min(zs),max(zs),pts[zs.argmax()],flush=True)
 print('base',[(p,round(zz(*p),2))for p in [(0,18),(0,32),(0,40),(0,50),(12,0),(50,0),(70,10),(74,14),(74,28),(40,72),(34,44),(22,45),(57,72),(19,48),(58,46),(14,18)]])
 for d in data['points']:
    xy=tod(d['v'])
    keep=(xy[:,0]>-2)&(xy[:,0]<75)&(xy[:,1]>-2)&(xy[:,1]<75)
    if keep.any():print('plants',d['n'][:22],keep.sum(),flush=True)

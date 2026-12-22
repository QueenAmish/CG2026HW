from join24 import *
from pavers20 import broad_mask,splitpack,part,polygons_rect
import math
def source():
 d=np.load(TMP/'paths/0382.npz');v=d['v'];a=d['a']
 t,mi,*_=mesh(382);t=t.astype(float)
 _,_,curves,_=broad_mask()
 return v,a,t,curves
def see():
 v,a,t,curves=source();print(len(v),len(t),np.unique(a[:,0]))
 near=(np.linalg.norm(v[:,:,:2].mean(1)-O24,axis=1)<10)
 for g in np.unique(a[:,2]):
    s=a[:,2]==g
    n=curves[g]
    if (near&s).any():print(g,n[:4],n[4],n[5],s.sum(),int((near&s).sum()))
 print(F[382]['slots'][8:10])
for_test=0
if __name__=='__main__':see()

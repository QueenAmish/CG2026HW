from project17 import *
import numpy as np
sys.path.insert(0,str(V02/'M3-松园湖白模复核R11/道路'))
from audit_ground import Mesh
from math import pi
A=np.array([132.7583236281077,262.4872968268402])
# actual frame will be recomputed from the named entry control
from functools import lru_cache
@lru_cache(maxsize=1)
def axes():
 tr=read(WORK/'外观构件索引.json.gz')['000291']
 j=next(i for i,c in enumerate(tr) if c['id']=='west_gate_stone_risers_and_bearing_landing')
 tri=np.load(WORK/'场地与脚点/000291.npz')[str(j)]
 xyz=tri.reshape(-1,3).astype(float);p=np.unique(xyz[np.abs(xyz[:,2]-17.3171)<.002,:2],axis=0)
 d=p-A
 M=d.T@d/len(d)
 t=np.linalg.eigh(M)[1][:,-1]
 t=t*np.sign(t[1]);n=np.array([-t[1],t[0]])
 return n,t
def get_mesh(base=TIN, area=(108,225,154,315)):
 a=np.load(base);v=a['vertices'];f=a['faces']
 yes=np.all((v[:,:2]>=area[:2])&(v[:,:2]<=area[2:]),axis=1)
 active=np.flatnonzero(np.any(yes[f[:,:3]],axis=1))
 tri=v[f[active,:3]]
 return Mesh(tri),v,f,active
def p(u,w):
 n,t=axes()
 return np.asarray(u)[...,None]*n+np.asarray(w)[...,None]*t+A
def survey(base=TIN):
 m,v,f,ix=get_mesh(base)
 n,t=axes()
 print(n,t)
 ss=np.array([-.15,.55,1.41,1.65,2.,2.4,2.85,3.25,3.65,4.1,4.5,5.,5.5,6.,6.5,7.,8.])
 print('s',' '.join(str(x) for x in ss))
 for u in [-8.,-6.,-3.,-2.,-1.,0.,2.,4.,6.,7.,7.7,8.,8.75,9.,10.,11.,12.,13.]:
  line=p(ss,u)
  h,fid=m.sample(line)
  print('%5.2f'%u,' '.join('%2.0f'%((x-16)*100)for x in h),'/',' '.join(str(t)for t in np.unique(f[ix[fid],3])))
if __name__=='__main__':survey()

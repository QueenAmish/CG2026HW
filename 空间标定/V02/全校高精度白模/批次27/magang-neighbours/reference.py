"""Local building coordinates are for dimensioning only. This returns V01 coordinates."""
from pathlib import Path
import json,math,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent
R17=HERE.parents[2]/'M3-R17全校白模区环境提升'
BATCH=HERE.parent
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def save(path,v):Path(path).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def root(n):
 folder=BATCH if n in (87,100,112,82)else HERE.parents[1]/'批次25'
 return next(folder.glob(f'{n:06d}_*'))
SCHOOL={53:331,54:327,55:330,56:326,57:325,58:323,82:324,87:332,100:329,112:328}
class Site:
 def __init__(self,num,*,bend=False):
  self.n=num;self.home=root(num);self.src=read(self.home/'campus_input.json');self.school=SCHOOL[num]
  context=read(HERE/'context.json')
  assert context['source_sha256']=='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
  self.context=context
  self.old=context['massing'][str(num)]
  assert self.old['part_id']==self.src['part_id']
  footprint=np.array(self.src['frozen_plan']['coordinates'][0][:-1])
  self.o=footprint.mean(axis=0);ax=(footprint[0]-footprint[1]if num in (87,112)else footprint[1]-footprint[0]if num==100 else footprint[2]-footprint[1]);self.e=ax/np.linalg.norm(ax)
  self.t=np.array([-self.e[1],self.e[0]])
  self.mat=np.stack([self.e,self.t])
  self.geom=(footprint-self.o)@self.mat.T
  with np.load(HERE/'context.npz')as d:
   tri=d['tri'].astype(float)
   a=tri[:,:,:2].max(axis=1);b=tri[:,:,:2].min(axis=1);ix=((a>self.o-72)&(b<self.o+72)).all(1)
   self.xyz=tri[ix];self.rd=d['road'][ix];self.face=d['face'][ix];self.obj=d['obj'][ix]
  if bend:
   assert num==100
   with np.load(HERE/'329原位坡脚.npz')as ref:
    old=ref['raw'];patch=ref['new'];parent=ref['parent']
   index=[]
   for mesh in old:
    exact=np.flatnonzero((self.xyz==mesh).all((1,2)))
    assert len(exact)==1
    index.append(int(exact[0]))
   k=np.asarray(index)[parent];keep=np.ones(len(self.xyz),bool);keep[index]=False
   self.xyz=np.concatenate([self.xyz[keep],patch])
   for name in ('rd','face','obj'):
    vals=getattr(self,name);setattr(self,name,np.r_[vals[keep],vals[k]])
  self.local=self.xyz.copy();self.local[:,:,:2]=(self.xyz[:,:,:2]-self.o)@self.mat.T
  self.lo=self.local[:,:,:2].min(1)-1e-6;self.hi=self.local[:,:,:2].max(1)+1e-6
  self.u=self.local[:,1]-self.local[:,0];self.v=self.local[:,2]-self.local[:,0]
  self.inv=1./(self.u[:,0]*self.v[:,1]-self.v[:,0]*self.u[:,1])
 def w(self,x,y,z=None):
  xy=(self.o+self.e*x+self.t*y).tolist()
  return xy if z is None else xy+[float(z)]
 def loc(self,x,y):
  return ((np.asarray((x,y))-self.o)@self.mat.T).tolist()
 def sample(self,x,y):
  i=np.flatnonzero((self.lo[:,0]<=x)&(self.hi[:,0]>=x)&(self.lo[:,1]<=y)&(self.hi[:,1]>=y))
  p=self.local[i,0];dx=x-p[:,0];dy=y-p[:,1]
  a=(dx*self.v[i,1]-dy*self.v[i,0])*self.inv[i]
  b=(-dx*self.u[i,1]+dy*self.u[i,0])*self.inv[i]
  k=(a>=-2.e-7)&(b>=-2.e-7)&(a+b<=1.0000002)
  zz=(p[:,2]+a*self.u[i,2]+b*self.v[i,2])[k]
  if not len(zz):raise ValueError(f'no public face near {x} {y}')
  j=zz.argmax()
  return float(zz[j]),int(i[k][j])
 def z(self,x,y):return self.sample(x,y)[0]
 def route(self,waypoints):
  result=[]
  for a,b in zip(waypoints,waypoints[1:]):
   for xy in np.linspace(a,b,math.ceil(math.dist(a,b)/.38),endpoint=False):result.append(tuple(xy))
  result.append(waypoints[-1]);return [(float(x),float(y),self.z(x,y))for x,y in result]
 def road_at(self,x0,y0,direction,limit=64,step=.1):
  dx,dy=direction
  for i in np.arange(.0,limit,step):
   x=x0+dx*i;y=y0+dy*i
   try:z,k=self.sample(x,y)
   except ValueError:continue
   if self.rd[k]:return (round(float(x),3),round(float(y),3),round(z,4))
  return None


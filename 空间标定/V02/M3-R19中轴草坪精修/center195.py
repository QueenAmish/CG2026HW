from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
R= D/'中轴草坪R19.5'
W= TMP/'R195'
V=R/'复验'
for p in (R,W,V):p.mkdir(parents=True,exist_ok=True)
baseline=model
sig0='e2438dcccc0ee5a5fa711a9adfd616a91b513d9b100239df4dc6d21bb382ba16'
delivery=R/'南校园_中轴近景R19.5.blend'
batch=D.parent/'全校高精度白模'/'批次31'
units=[80,81,89,91,115,124]
def source(i):return next(batch.glob(f'{i:06}*'))
def data(i):return read(source(i)/'model.json')
def wr(k,obj):dump(V/(k+'.json'),obj)
class Frame:
 def __init__(self,n):
    self.n=n
    P=np.array(ids[n]['shape']['coordinates'][0][:-1])
    self.o=P[-1]if n in (124,80)else P.mean(0)
    a=(P[-2]-P[-1])if n in (124,80)else(P[1]-P[0])
    self.a=a/np.linalg.norm(a);self.b=np.array([-self.a[1],self.a[0]])
    self.T=np.array([self.a,self.b])
 def xy(self,x,y):return self.o+self.a*x+self.b*y
 def pos(self,x,y,z):return [*self.xy(x,y),z]
 def inv(self,p):
    p=np.array(p,dtype='d').copy();p[...,:2]=(p[...,:2]-self.o)@self.T.T
    return p
frames={i:Frame(i)for i in units}

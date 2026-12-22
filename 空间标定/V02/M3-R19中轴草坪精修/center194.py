from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base193 import *
here=D/'中轴草坪R19.4'
job=TMP/'R194';report=here/'核对'
for p in (job,report):p.mkdir(exist_ok=True,parents=True)
model=here/'南校园_林下与入口R19.4.blend'
original=dest
def auditlog(n,v):dump(report/(n+'.json'),v)
def axes(n):
 import numpy as np
 a=np.array([.9814,-.1922]if n==4 else [.989,-.148])
 a/=np.linalg.norm(a);b=np.array([-a[1],a[0]])
 return np.array([144.6,67.4]if n==4 else [127.4,-100.3]),a,b
def frame(n,x,y):
 o,a,b=axes(n)
 return o+a*x+b*y
def uv(n,pos):
 o,a,b=axes(n)
 return [(pos[0]-o[0])*w[0]+(pos[1]-o[1])*w[1]for w in (a,b)]

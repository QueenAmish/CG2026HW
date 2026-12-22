from base19 import *
import numpy as np
S=np.array([53.63302785,-1.35117353]);P=np.array([66.86174555,80.35397017]);N=(P-S)/np.linalg.norm(P-S);E=np.array([N[1],-N[0]])
def uv(v,c=S):return (np.array(v)[:,:2]-c)@np.array([E,N]).T
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def components(key):
 a=np.load(TMP/(key+'.npz'));v=a['v'];e=a['e'];f=a['f'];mi=a['mi']
 n,L=connected_components(coo_matrix((np.ones(len(e)),e.T),shape=(len(v),)*2),directed=False)
 return v,f,mi,L,a['slots']
from math import cos,sin
# Match the stair throat to the two circular string courses without changing the step count.
v,f,mi,L,slots=components('platform')
old=v.copy();u,w=uv(v,P).T;u=u.copy();w=w.copy()
assert np.max(L)==837 and len(v)==67864
H=5.23*cos(.207)
for sign in [-1,1]:
    hit=(w*sign>4.45)&(abs(u)<1.425)
    # Relieve the podium behind the full width of the top riser, return inside the side cheeks.
    for i in [0,829,124,125,126,127,148,149,150,151]:
        ids=(L==i)&hit
        if not ids.any():continue
        wu=np.abs(w[ids]);uu=np.abs(u[ids])
        taper=np.clip((1.37-uu)/.276,0.,1.)
        if i==0:
            new=wu-np.maximum(wu-(H-.015+.18*(wu-5.445)),0.)*taper
        elif i==829:new=wu-np.maximum(wu-(H+.003+.032*(wu-5.422)),0.)*taper
        else:new=wu-np.maximum(wu-(H-.0023+.032*(wu-5.433)),0.)*taper
        dy=sign*(new-wu)
        v[ids,:2]+=dy[:,None]*N
    # Mortar behind the upper dressed stone. The visible coping returns just below the tread.
    start=736 if sign<0 else 785
    slots0=(L==start)
    assert slots0.sum()==8
    idx=slots0 & (w*sign<H+.013)
    v[idx,:2]-=N*sign*.048
    for j in range(5 if sign<0 else 4):
        h=L==(start+3*j)
        assert h.sum()==8
        idx=h&(w*sign>(H+1.38*(j+.5)/(5 if sign<0 else 4)))
        v[idx,:2]+=N*sign*.0009
# Preserve the real north and south steps. No new cap overlays.
def quality(A,F):
 q=A[F];return np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
def save(n,o,v,F):
 changed=np.flatnonzero(np.abs(v-o).max(axis=1)>1e-7)
 q=quality(v,F);prev=quality(o,F)
 bad=int(np.sum((q<1.e-10)&(prev>=1.e-10)))
 assert not bad
 np.savez(TMP/(n+'-fix.npz'),index=changed,old=o[changed],new=v[changed])
 return dict(changed=int(len(changed)),maxDisplacement=float(np.linalg.norm(v[changed]-o[changed],axis=1).max()),newZeroArea=bad)
info={'platform':save('platform',old,v,f)}
np.save(TMP/'platform-islands.npy',L)
# Use the surveyed paving end line to remove a narrow soil slit and level the terminal course.
v,f,mi,L,slots=components('paving');old=v.copy()
u,w=uv(v).T
a=read(TMP/'eastpass.json')
measures=[]
for t,rows in a[1:-1]:
    m=np.array(rows);road=m[m[:,2]>0][0];end=m[m[:,3]>0][-1]
    measures.append([t,end[0],road[0],end[3],road[2]])
t,j,r,ht,hr=np.array(measures).T
g=(u>20.94)&(abs(w)<.65)
lift=np.clip((u[g]-20.94)/.39,0.,1.)
# Recess the bedding with the slabs, keeping the joints and the actual vertical faces.
dh=np.interp(w[g],t,hr-ht)+.0018
v[g,:2]+=(.011*lift)[:,None]*E
# Keep the course heights. A few millimetres of the stone bed already contact the turf.
info['paving']=save('paving',old,v,f)
info['paving']['edge']=measures
dump(QA/'修正计划.json',info)
print(info['platform'],info['paving']['changed'])

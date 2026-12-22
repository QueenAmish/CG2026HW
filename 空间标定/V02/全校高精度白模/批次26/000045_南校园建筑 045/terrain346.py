"""World-space survey of original R17.1 public mesh around the former telephone building."""
import sys,os,json
for var in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[var]='1'
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
R=HERE.parents[2]/'M3-R17全校白模区环境提升'
sys.path.insert(0,str(R));sys.argv.append('current')
import floor_after171 as original
original.set_mode(False)
ground=original.Ground([[94,145],[184,217]])
D=json.loads((HERE/'campus_input.json').read_text('utf8'))
P=np.array(D['frozen_plan']['coordinates'][0][:4])
O=P.mean(0)
U=P[1]-P[0];U=U/np.linalg.norm(U)
V=np.array([-U[1],U[0]])
ROT=np.vstack([U,V])
def world(p):return np.asarray(p)@ROT+O
def local(p):return (np.asarray(p)-O)@ROT.T
def sample(p):return ground.sample(world(p))
def label(i):
    return original.probe.INDEXED['objects'][int(ground.obj[i])]['slots'][int(ground.mat[i])]if i>=0 else'-'
def survey():
    print('origin',O,'east',U,'north',V,'frozen',local(P));print('current sha',original.probe.INDEXED['parent'])
    cps=[[119.25,188.59],[126.52,187.03],[126.84,188.62],[137.89,186.34],[139.17,191.85],[150.76,189.5],[147.34,172.91],[135.54,175.22],[136.25,178.3],[117.71,182.07]]
    print('CAD',local(cps).round(2))
    m={}
    xs=np.array([-29,-26,-24,-22,-20,-18,-16,-15,-13,-9,-8,-6,-4,-2,0,2,4,8,12,14,15,16,17,18])
    print(' Y  ',''.join('%4d'%x for x in xs))
    for y in [19,15,13,12,11,10,9,8,7,6,5,4,3,2,0,-2,-3,-4,-5,-6,-7,-8,-9,-10,-11,-15,-18,-20]:
        h,idx=sample(np.c_[xs,xs*0+y]);print('%3d '%y,''.join('%4d'%round((v-18)*100) if np.isfinite(v)else'   -' for v in h),''.join(m.setdefault(label(i),'ABCDEFGHIJKLMNPQRSTUVWXYZ'[len(m)])for i in idx))
    print(m)
    p=R/'全图推进/乔冠与场地过渡/现行实例树位.npz'
    with np.load(p)as f:
        aa=f['plants'];ll=local(aa[:,:2])
        for t,name,uv in zip(aa,f['id'],ll):
            if -25<uv[0]<18 and -11<uv[1]<16:print(name,uv.round(2),t[:5].round(2))
if __name__=='__main__':survey()


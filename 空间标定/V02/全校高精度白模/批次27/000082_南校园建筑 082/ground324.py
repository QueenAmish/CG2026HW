"""Read the active campus surface around 324 in native V01 metres."""
import os,sys,math,json
for var in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[var]='1'
sys.dont_write_bytecode=True
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
R=HERE.parents[2]/'M3-R17全校白模区环境提升'
sys.path.insert(0,str(R));sys.argv.append('current')
import floor_after171 as reference
reference.set_mode(False)
G=reference.Ground([[352.,163.],[430.,246.]])
C=json.loads((HERE/'campus_input.json').read_text('utf8'))
P=np.array(C['frozen_plan']['coordinates'][0][:4])
O=P.mean(0);U=P[0]-P[1];U/=np.linalg.norm(U)
ROT=np.array([U,[-U[1],U[0]]])
def world(uv):return np.array(uv)@ROT+O
def loc(xy):return (np.array(xy)-O)@ROT.T
def query(uv):return G.sample(world(uv))
def mat(i):return reference.probe.INDEXED['objects'][int(G.obj[i])]['slots'][int(G.mat[i])]if i>=0 else '-'
def examine():
    print('O,U',O,U)
    print('adjacent')
    for adj in C['nearby_buildings']:print(adj['part_id'][-6:],loc(adj['shape']['coordinates'][0][:4]).round(1))
    for r in C['nearby_roads']:print(r['osm_id'],loc(r['geometry_local']['coordinates']).round(1))
    xs=np.array([-22,-20,-18,-16,-15,-14,-13,-12,-11,-10,-9,-8,-7,-4,0,4,7,8,10,12,14,16,18,20])
    print(' Y  ',''.join('%4d'%s for s in xs));d={}
    for y in [14,12,10,9,8,7,6,5,4,3,2,1,0,-1,-2,-3,-4,-5,-6,-7,-8,-9,-10,-11,-12,-14,-16,-18,-20]:
        h,i=query(np.c_[xs,xs*0+y]);print('%3d  '%y,''.join('%4d'%round((v-16)*100) if np.isfinite(v)else'   -'for v in h),''.join(d.setdefault(mat(t),chr(ord('A')+len(d)))for t in i))
    print(d)
    with np.load(R/'全图推进/乔冠与场地过渡/现行实例树位.npz')as p:
        tt=p['plants'];uv=loc(tt[:,:2])
        for id,t,v in zip(p['id'],tt,uv):
            if -22<v[0]<18 and -12<v[1]<12:print(id,v.round(2), t[:5].round(2))
if __name__=='__main__':examine()


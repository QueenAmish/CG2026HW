"""Ground and approach readings on the live R17.1 mesh, before mesh authorship."""
from pathlib import Path
import sys, json, hashlib, os, math
for var in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[var]='1'
sys.dont_write_bytecode=True
import numpy as np, shapely as sh
HERE=Path(__file__).resolve().parent
C=json.loads((HERE/'campus_input.json').read_text(encoding='utf-8'))
V02=HERE.parents[2]
DIR=V02/'M3-R17全校白模区环境提升'
sys.path.insert(0,str(DIR));sys.argv+=['current']
import floor_after171 as site
site.set_mode(False)
G=site.Ground([[95,113],[165,171]])
G_SHA='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
POLY=np.array(C['frozen_plan']['coordinates'][0][:-1])
from position import OX,OY
CENTER=np.array([OX,OY])
U=POLY[1]-POLY[0];U/=np.linalg.norm(U)
V=np.array([-U[1],U[0]])
BASIS=np.array([U,V])
def world(xy):return np.asarray(xy)@BASIS+CENTER
def local(xy):return (np.asarray(xy)-CENTER)@BASIS.T
def query(xy):return G.sample(world(xy))
def matidx(idx):
    return site.probe.INDEXED['objects'][int(G.obj[idx])]['slots'][int(G.mat[idx])] if idx>=0 else '-'
def read_bodies():
    doc=json.loads((DIR/'全图推进/体量与公共面接合/198体量保存网格.json').read_text(encoding='utf8'))
    assert doc['source_sha256']==G_SHA
    return [b for b in doc['objects'] if b['part_id'].endswith(('-000050','-000045'))]
def summary():
    print(CENTER,U,V,local(POLY),site.probe.INDEXED['parent'])
    for b in read_bodies():print(b.keys(),str(b)[:220])
    xs=np.array([-32,-28,-23,-20,-18,-16,-15,-14,-13,-12,-11,-10,-8,-5,0,5,8,10,11,12,14,16,18])
    print(' Y  ', ''.join('%4d'%x for x in xs))
    mats={}
    for y in np.arange(19,-14,-1.):
        h,idx=query(np.c_[xs,np.repeat(y,len(xs))])
        print('%3d  '%y,''.join('%4d'%round((hh-18)*100) if np.isfinite(hh) else '   -' for hh in h),'',''.join(mats.setdefault(matidx(i),'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[len(mats)]) for i in idx))
    print(mats)
    for y in [6,4,2,0,-2,-4,-6]:
        x=np.arange(-16,-10.1,.15);h,idx=query(np.c_[x,x*0+y])
        print('%3s'%y, ''.join('%4d'%round((hh-18)*100) if np.isfinite(hh) else '   -' for hh in h))
if __name__=='__main__':summary()

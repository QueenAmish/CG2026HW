"""Continuous canopy opportunity at signed campus coordinates; no trunk inferred directly from a pixel."""
from focus172 import *
from shapely.geometry import shape
import time
sys.path.insert(0,str(DEV/'乔冠与场地过渡'))
import transition_fields171 as cf
PATCH=DEV/'乔冠与场地过渡'
def compute():
    large='all' in sys.argv
    cf.SCOPE=box(-842,-660,845,650) if large else box(*read(SCOPE2)['bounds_v01'])
    g,t,stats=cf.assemble()
    print('grid',g.shape,g.x,g.y,g.pitch,flush=True)
    out=TEMP/('林缘全图原场.npz'if large else '林缘补足候选场.npz')
    a={k:(v if k in ['kept_old','chm','distance','building_distance','hard_distance']else np.rint(np.clip(v,0,1)*255).astype('uint8'))for k,v in t.items()if k in ('chm','distance','building_distance','hard_distance','mixing','shade','woodland_fidelity','contiguous','available','kept_old','scope','water')}
    np.savez_compressed(out,**a)
    write(PATCH/('全图树冠参照.json' if large else '多源冠层约束.json'),dict(summary=stats,grid=[g.x,g.y,g.pitch],shape=g.shape,sha=digest(out),density={k:float(np.mean(v))for k,v in a.items()}))
    print('metric',out.stat().st_size,flush=True)
if __name__=='__main__':compute()

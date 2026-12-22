import sys,numpy as np,json,math
from pathlib import Path
W=Path(__file__).resolve().parent;V=W.parent
sys.path.insert(0,str(V/'M3-R18.6中央草坪与纪念建筑'))
from axis24 import *
from angles24 import VIEWS as VIEWS6
ORIGINAL=CAMPUS
OUT=W/'交付';SCR=W/'工作';REPORT=W/'复核';VIEW=W/'对照';REF=W/'参考'
SCHOOLS=V/'全校高精度白模'
PROJECT=V.parents[1]
meta=read(SCHOOLS/'全校建筑推进台账.json')['parts']
CODES=['000005','000014']
H={k:SCHOOLS/next(q['directory'] for q in meta if q['part_id'].endswith(k))for k in CODES}
B28={k:read(p/'model.json')for k,p in H.items()}
cut={k:read(p/'地下层墙芯裁地.geojson')['features'][0]for k,p in H.items()}
contacts={k:[read(f)for f in sorted(p.glob('contacts_R172*.json'))]for k,p in H.items()}
SOURCE25=[CAMPUS,*sorted((OUT24/'连片分区').glob('*.blend'))]
ENTRY=[OUT/'南校园_岭南路与北湖东岸R18.7.blend',*[OUT/'连片分区'/p.name for p in SOURCE25[1:]]]
SINGLE=OUT/'装配'
def save(p,rel=True):
 import bpy
 p.parent.mkdir(parents=True,exist_ok=True)
 assert p.resolve().is_relative_to(W)
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=rel)
def isregion(lo,hi):
 return bool((lo[:2]<[57,89]).all()and(hi[:2]>[-113,11]).all()or (lo[:2]<[315,643]).all()and (hi[:2]>[194,506]).all())

from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
B=D.parent/'全校高精度白模'
sys.path.insert(0,str(B/'共享'))
import check_model,check_link
files=[]
for n in [80,81,89,91,115,124]:
    d=next((B/'批次31').glob(f'{n:06d}*'))
    try:
        sig=sha(d/'model.blend')
        res=check_model.validate(d)
        assert sha(d/'model.blend')==sig
        res.update(primary_mesh=sig,view_count=len(list((d/'visual').glob('*.png'))))
        dump(d/'主审回读.json',res)
    except Exception as exc:print('fail',n,str(exc),flush=True)
    files.append(d)
r=check_link.test(files)
auditlog('六栋独立追加',r)
print('link',r['passed'],flush=True)

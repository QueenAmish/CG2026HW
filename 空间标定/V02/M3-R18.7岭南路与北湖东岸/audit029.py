import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
import importlib.util
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model,check_link
out=SR/'复建回读';out.mkdir(exist_ok=True)
for building in (H['000014'],B29):
 r=check_model.validate(building,False)
 code=r['part_id'][-6:]
 other=read(REPORT/('000014独立白模.json'if code=='000014'else '286独立复核.json'))
 assert r==other,(r,other)
 write(building/'主审回读.json',r)
 write(building/'主审指纹.json',dict(sha=digest(building/'model.blend'),scene_hash=digest(building/'scene.blend')))
 write(building/'主审联查.json',check_link.test([building,H['000005'] if code=='000014'else next((SCHOOLS/'批次29').glob('000103*'))]))
 print('rechecked',code,flush=True)
src=B29/'rebuild_lingnan.py'
api=importlib.util.spec_from_file_location('regenerate',src);pkg=importlib.util.module_from_spec(api);api.loader.exec_module(pkg)
for f in ['model.json','campus_input.json','evidence.json']:shutil.copyfile(B29/f,out/f)
for pbr in [False,True]:
 if not (out/('scene.blend' if pbr else 'model.blend')).exists():pkg.restore(out,pbr)
q=check_model.validate(out,True)
r=read(B29/'主审回读.json')
q['required_views_verified']=r['required_views_verified']
assert r==q
print('restored 286 identical route, controls and fixtures')

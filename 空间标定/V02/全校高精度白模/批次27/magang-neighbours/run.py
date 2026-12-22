"""Blender 5.2 -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P run.py -- <stage> [part numbers].
Generate and reopen in separate processes. Every audit starts from a saved mainfile.
"""
import sys,runpy,importlib,time,datetime
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
import bpy
assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
bpy.context.scene.render.threads_mode='FIXED'
bpy.context.scene.render.threads=2
sys.path.append(str(HERE.parents[1]/'共享'))
def record(n,stage,t):
 entry=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),stage=stage,part=n,seconds=round(time.perf_counter()-t,3))
 with (HERE/'用时.jsonl').open('a',encoding='utf8')as f:f.write(json.dumps(entry)+'\n')
 print(entry,flush=True)
def task(n,stage):
 h=root(n)
 if stage=='build':runpy.run_path(str(h/f'build{SCHOOL[n]}.py'))['build']()
 if stage in ('audit','formal'):
  from verify import audit
  import check_model
  audit(n)
  data=check_model.validate(h,skip_images=stage=='audit')
  if stage=='formal':
   data['white_sha256']=sha(h/'model.blend');save(h/'共享自检.json',data)
 if stage=='joints':
  from joints import inspect
  inspect(n)
 if stage=='white':
  from views import frame
  frame(n)
 if stage=='fine':
  from views import frame,FINE
  frame(n,FINE)
 if stage=='finecheck':
  from fine_check import audit
  audit(n)
 if stage=='prepipe':
  from zipfile import ZipFile
  from tempfile import TemporaryDirectory
  from views import frame
  picks=['rail_out','return_2','rail_turn','rail_weld','faucet_1','balcony_1']
  with ZipFile(HERE/'private/细杆专项前.zip')as archive,TemporaryDirectory(dir=HERE/'private')as tmp:
   src=Path(tmp)/'model.blend';src.write_bytes(archive.read(h.name+'/model.blend'))
   out=h/'visual/prepipe';frame(n,picks,src,out)
   current=read(h/'视图机位.json')['views'];previous=read(out/'视图机位.json')['views']
   assert all(current[p]==previous[p]for p in picks)
 if stage=='retake':
  from views import frame
  frame(n,['north','east','south','west','section_entry','furniture','interior','bedroom','upper_bath','wet_room'])
 if stage=='before':
  from zipfile import ZipFile
  from tempfile import TemporaryDirectory
  from views import frame
  picks={87:['exterior','interior','archive','threshold','annex_joint'],100:['exterior','kitchen','floor_L2','section_stack','grade_return'],112:['exterior','bath','floor_R','section_head']}[n]
  with ZipFile(HERE/'private/R172_上轮中断保存版及首检.zip')as archive,TemporaryDirectory(dir=HERE/'private')as tmp:
   src=Path(tmp)/'model.blend';src.write_bytes(archive.read(h.name+'/model.blend'))
   assert sha(src)==read(HERE/'private/首检保存版.json')[str(Path(h.name)/'model.blend')]
   out=h/'visual/before'
   frame(n,picks,src,out)
   current=read(h/'视图机位.json')['views']
   previous=read(out/'视图机位.json')['views']
   assert all(current[p]==previous[p]for p in picks)
 if stage=='color':
  from pbr import run
  for key in {87:['garden','gallery','seminar'],100:['upper','terrace','lounge'],112:['garden','entry','living']}[n]:
   run(n,key)
if __name__=='__main__':
 stages,*ids=sys.argv[sys.argv.index('--')+1:]
 parts=list(map(int,ids)) or [87,100,112]
 for stage in stages.split(','):
  if stage=='link':
   import check_link
   save(HERE/'同坐标追加.json',check_link.test([root(n)for n in parts+[53,54,55,56,57]]))
   continue
  assert stage in ['build','audit','formal','joints','white','color','retake','before','fine','finecheck','prepipe'],stage
  for n in parts:
   start=time.perf_counter()
   task(n,stage)
   record(n,stage,start)

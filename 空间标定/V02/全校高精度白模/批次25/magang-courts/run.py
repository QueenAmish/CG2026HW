"""Run in Blender 5.2, --disable-autoexec -t 2. The final audits run as independent reopens."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
import runpy
import check_room,views
from time import monotonic
import bpy
sys.path.insert(0,str(HERE.parents[1]/'共享'))
import check_model
def work(n,actions):
 start=monotonic()
 p=root(n);print(n,'work',actions,flush=True)
 if 'build'in actions:
  runpy.run_path(str(next(p.glob('build*.py'))),run_name='__main__')
 if 'audit'in actions:check_room.audit(n)
 if 'render'in actions:views.frame(n)
 if 'retake'in actions:views.frame(n,['landing','interior','bath','furniture'])
 if 'check'in actions:save(p/'共享自检.json',check_model.validate(p))
 if 'preview'in actions:check_model.validate(p,True)
 if 'pbr'in actions:
  import pbr_check
  pbr_check.run(n,'upper'if n in (54,56,57)else'garden')
 print('finished',n,round(monotonic()-start,1),flush=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 for v in args:
  if v.isnumeric():work(int(v),[u for u in args if not u.isnumeric()])


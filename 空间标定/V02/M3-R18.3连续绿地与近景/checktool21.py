import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runpy
from mathutils import Matrix
a=runpy.run_path(str(Path(__file__).resolve().parent/'交付/林下视点.py'))
s=bpy.context.scene;s['r183_edition']='R18.3'
old=s.camera
a['register']();a['register']()
q=a['inspect_at'](s,Matrix.Translation((23,0,32)),34.)
assert s.camera==q
assert a['inspect_at'](s,Matrix.Translation((7,0,13)),36.)==q
assert q.location.x==7
a['reset'](s);assert s.camera==old
a['unregister']()
print('OK')

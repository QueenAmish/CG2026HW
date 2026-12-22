from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base19 import *
import bpy
p=Path.home()/'Documents/SYSU-R19.2/recheck-r192.blend'
q=read(QA/'R192/独立回读.json')
assert sha(p)==q['saved']
s=openfile(p)
assert len(bpy.data.libraries)==0 and len(s.objects)==q['objects']and not any(o.is_missing for o in bpy.data.objects)
assert len([im for im in bpy.data.images if im.packed_file])==q['packed']
assert not [m.name for m in bpy.data.images if m.source=='FILE' and not m.packed_file]
assert {pid(o)for o in s.objects if pid(o)}==targets
assert '中央草坪巡览.py'in bpy.data.texts and s.camera
dump(QA/'R192/归档重开.json',dict(sha256=q['saved'],blender=bpy.app.version_string,objects=len(s.objects),images=q['packed'],standalone=True,external=0))
note('accepted',q['saved'],len(s.objects),q['packed'])

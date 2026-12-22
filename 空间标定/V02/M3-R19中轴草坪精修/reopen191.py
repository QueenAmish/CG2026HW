import sys,bpy,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base19 import *
p=TMP/'isolated-validation/standalone.blend'
r=read(QA/'主审回读.json')
assert sha(p)==r['sha256']
s=openfile(p)
assert len(s.objects)==r['total_objects']and not bpy.data.libraries
assert len([x for x in bpy.data.images if x.packed_file])==r['textures']
assert not [o for o in bpy.data.objects if o.is_missing]
assert len([o for o in s.objects if o.get('r191_role')=='wood'])==30
assert '中央草坪巡览.py'in bpy.data.texts
dump(QA/'归档异址.json',dict(sha256=r['sha256'],objects=len(s.objects),libraries=0,textures=r['textures'],blender=bpy.app.version_string,independent=True))
note('isolated accepted',r['sha256'],len(s.objects),len(bpy.data.libraries))

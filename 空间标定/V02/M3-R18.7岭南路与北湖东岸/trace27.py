import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector27 import *
s=op(LIB/'新增入图库/SCX000103.blend')
print('lib',[(l.filepath,l.users,l.is_missing)for l in bpy.data.libraries])
print('images',[(l.name,l.library.filepath if l.library else None)for l in bpy.data.images if l.library or l.is_missing][:12])
print('external',[(m.name,m.library.filepath)for m in bpy.data.node_groups if m.library][:12])

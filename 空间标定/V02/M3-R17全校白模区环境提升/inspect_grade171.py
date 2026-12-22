"""Inspect landscape layers from the archived model. No save."""
import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
bpy.ops.wm.open_mainfile(filepath=str(TEMP/'校园地表复核候选.blend'),load_ui=False,use_scripts=False)
rows=read(TEMP/'分栋查地/下部让位/逐面改动.json')['tiles']
for o in bpy.context.scene.objects:
    if cid(o) in [a['key']for a in rows] and not o.hide_render:
        m=o.data
        print(cid(o),o.name,o.users_collection[0].name,len(m.vertices),len(m.polygons),m.has_custom_normals,len(o.material_slots),tuple(o.location),
              [(a.name,a.domain,a.data_type) for a in m.attributes if not a.name.startswith('.')],[(a.name,a.type)for a in o.modifiers],flush=True)
print('Collection roster',[(c.name,len(c.objects))for c in bpy.context.scene.collection.children],flush=True)

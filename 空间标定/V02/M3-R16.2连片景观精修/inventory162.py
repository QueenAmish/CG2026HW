"""Read actual links, coordinates, active mesh owners and vegetation from the frozen integrated scene."""
import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from collections import Counter
import mathutils
assert digest(BASE)==BASE_HASH
bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
scene=bpy.context.scene;scene.view_layers[0].update()
groups={o.name:c.name for c in bpy.data.collections for o in c.objects}
rows=[];view={}
for o in scene.objects:
    if o.type=="CAMERA":
        view[o.name]=[list(o.matrix_world.translation),o.data.lens,o.data.type]
        continue
    if o.type not in ("MESH","EMPTY"):continue
    rec={"id":key(o),"name":o.name,"parent":key(o.parent) if o.parent else None,"active":not o.hide_render,
        "role":o.get("role",""),"part":o.get("part_id",""),"collection":groups.get(o.name),"xyz":list(o.matrix_world.translation)}
    if o.type=="MESH":
        me=o.data
        r=np.array([o.matrix_world@mathutils.Vector(c) for c in o.bound_box])
        rec.update({"min":r.min(0),"max":r.max(0),"vertices":len(me.vertices),"faces":len(me.polygons),
            "attrs":[a.name for a in me.attributes if not a.name.startswith(".")],"mats":[s.material.name if s.material else "" for s in o.material_slots]})
    if o.type=="EMPTY":rec["props"]=[k for k in o.keys()]
    rows.append(rec)
write(WORK/"全景索引.json",rows)
write(WORK/"相机索引.json",view)
write(CHECK/"基线读取.json",{"file":BASE.name,"sha256":BASE_HASH,"scene":scene.name,"edition":scene.get("edition"),
     "objects":len(scene.objects),"materials":len(bpy.data.materials),"cameras":len(view),"active_by_collection":Counter(str(r['collection']) for r in rows if r['active'])})
print("base",len(rows),"meshes/anchors",len(view),"cameras",flush=True)

import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from site_io import BASE,ROOT,write
bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
s=bpy.context.scene
rows={}
for o in s.objects:
    if o.type!="MESH" or o.hide_render:continue
    k=o.get("component_id",o.name)
    p=[o.matrix_world@Vector(pt) for pt in o.bound_box]
    lo=[min(q[i] for q in p) for i in range(3)]
    hi=[max(q[i] for q in p) for i in range(3)]
    if hi[0]<369.4 or lo[0]>442 or lo[1]>392 or hi[1]<364 or lo[2]>12.1 or hi[2]<8.3:continue
    rows[k]=[lo,hi]
write(ROOT/"工作/前场邻件.json",rows)
print("HARD OBJS",len(rows))
for k,(lo,hi) in rows.items():
    if not k.startswith("R10-T"):print(k,tuple(round(v,2) for v in lo),tuple(round(v,2) for v in hi))

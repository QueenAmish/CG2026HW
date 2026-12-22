"""Export only the spatially relevant ground triangles from the two saved scenes."""
import json
from pathlib import Path
import sys
import bpy

args=[Path(s) for s in sys.argv[sys.argv.index("--")+1:]]
all_triangles={}
for tag,file in zip(("425","408"),args):
    bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),load_ui=False,use_scripts=False)
    ground=[]
    for obj in bpy.data.collections["Campus_Model"].all_objects:
        if obj.type!="MESH" or obj.get("role")!="site":
            continue
        xyz=[obj.matrix_world@v.co for v in obj.data.vertices]
        obj.data.calc_loop_triangles()
        for face in obj.data.loop_triangles:
            pts=[tuple(xyz[j]) for j in face.vertices]
            if (max(v[0] for v in pts)>=-261 and min(v[0] for v in pts)<=-164
                and max(v[1] for v in pts)>=-528 and min(v[1] for v in pts)<=-453):
                ground.append(pts)
    all_triangles[tag]=ground
args[2].write_text(json.dumps(all_triangles,separators=(",",":")),encoding="utf8")
print([(k,len(v)) for k,v in all_triangles.items()])

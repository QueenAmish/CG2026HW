"""Locate the active Blender object responsible for a local track warning."""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
import render_axis
from render_m31 import Views
from blender_walk import BLEND
from blender_campus_environment import bounds_from_objects, overlap, read


render_axis.BLEND = render_axis.common.BLEND = BLEND
entry = next(r for r in read(ROOT / "R09保存版复核.json")["routes"] if r["id"] == "teaching_east")
render = Views(ROOT, ROOT / BLEND, read(ROOT / "R09场景装配索引.json"))
render.scope((184,237,202,253),False,False)
objects = [o for o in bpy.context.scene.objects if o.type=="MESH" and overlap(bounds_from_objects([o]),(191,245,200,251))]
def hits(p, direction, dist):
    result = []
    for obj in objects:
        b = bounds_from_objects([obj])
        if not (b[0]-.001 <= p.x <= b[2]+.001 and b[1]-.001 <= p.y <= b[3]+.001):
            continue
        inverse = obj.matrix_world.inverted()
        success, xyz, normal, _ = obj.ray_cast(inverse @ p, inverse.to_3x3() @ direction, distance=dist)
        if success:
            result.append((float((obj.matrix_world@xyz).z), obj.get("component_id", obj.get("feature_id",obj.name)), tuple(normal)))
    return sorted(result)


for issue in entry["flags"]:
    i = next(i for i,row in enumerate(entry["samples"]) if row["station_m"]==issue["station_m"])
    sample = entry["samples"][i]
    a,b = np.asarray(entry["samples"][i-1]["xy"]), np.asarray(entry["samples"][i+1]["xy"])
    d=b-a
    normal=np.asarray((-d[1],d[0]))/np.linalg.norm(d)
    for offset,z in zip((-.23,0.,.23),sample["visible_feet_z"],strict=True):
        xy=np.asarray(sample["xy"])+normal*offset
        print("TRACE",issue["station_m"],offset,xy.tolist(),z,
              "UP",hits(Vector((*xy,z+.065)),Vector((0.,0.,1.)),1.885),
              "DOWN",hits(Vector((*xy,z+1.97)),Vector((0.,0.,-1.)),2.33),flush=True)

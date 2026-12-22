"""Reopen the frozen campus massing for adjacent plan comparisons in V01."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent


def distance_segment(p,a,b):
    difference=b-a
    fraction=(p-a).dot(difference)/difference.length_squared
    v=a+min(1,max(0,fraction))*difference
    return (v-p).length


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("campus_blend",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    master=args.campus_blend.resolve()
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    b=[item for item in campus["nearby_buildings"] if item["part_id"]!=campus["part_id"]]
    bpy.ops.wm.open_mainfile(filepath=str(master),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    readings=[]
    for row in b:
        key=row["part_id"]
        objs=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.get("part_id")==key]
        if not objs:
            raise LookupError(f"{key} not in frozen assembled mesh")
        points=[]
        for ob in objs:
            for vertex in ob.data.vertices:
                co=ob.matrix_world@vertex.co
                points.append(co.to_2d())
        expected=[Vector(xy) for xy in row["shape"]["coordinates"][0]]
        result=[min((v-p).length for v in points) for p in expected[:-1]]
        readings.append({"part_id":key,"object_count":len(objs),"saved_xy_mesh_vertices":len(points),
                         "matching_reference_corner_count":len(expected)-1,"max_corner_to_saved_mesh_m":max(result),
                         "bounds_v01_xy_m":[[min(v[i] for v in points),max(v[i] for v in points)] for i in (0,1)]})
    with master.open("rb") as source:
        signature=hashlib.file_digest(source,"sha256").hexdigest()
    result={"frozen_saved_mesh":master.name,"frozen_saved_mesh_sha256":signature,
            "source_test_scope":"实际全校园冻结版网格，不据此确认邻栋现状室内。","neighbors":readings}
    (ROOT/"邻栋冻结保存网格对照.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main()

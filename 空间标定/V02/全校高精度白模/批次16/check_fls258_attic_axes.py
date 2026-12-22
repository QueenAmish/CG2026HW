"""Measure the L6 paired columns, pier axes and bearings from saved mesh vertices."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def main():
    folder, output = [Path(arg) for arg in sys.argv[sys.argv.index("--") + 1:]]
    record = json.loads((folder/"model.json").read_text(encoding="utf8"))
    model_file = folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(model_file), load_ui=False, use_scripts=False)
    collection = bpy.data.collections[record["collection"]]
    objects = {o.get("component_id"):o for o in collection.all_objects if o.type=="MESH"}
    plans = record["west_attic_axes"]
    v_axis = Vector((*record["transform_local_to_world"]["v"],0))
    trees = {}

    def vertices(key):
        ob=objects[key]
        return [ob.matrix_world @ v.co for v in ob.data.vertices]

    def center(key):
        pts=vertices(key)
        xy=[(min(v[i] for v in pts)+max(v[i] for v in pts))/2 for i in (0,1)]
        return Vector((*xy,0)), min(p.z for p in pts), max(p.z for p in pts)

    def axis_station(key):
        pts=vertices(key)
        values=[p.dot(v_axis) for p in pts]
        return (min(values)+max(values))/2

    def hit_z(key,xy,z,direction):
        if key not in trees:
            trees[key] = BVHTree.FromPolygons(vertices(key),[tuple(p.vertices) for p in objects[key].data.polygons])
        hit,_,_,_ = trees[key].ray_cast(Vector((xy.x,xy.y,z)),Vector((0,0,direction)),1.0)
        return hit.z if hit else None

    results=[]
    for group in plans:
        columns=[]
        pier=axis_station(group["wall_pier"])
        pair_center=sum(axis_station(col["shaft"]) for col in group["columns"])/2
        offset=abs(pair_center-pier)
        assert offset<.012,(group["wall_pier"],offset)
        for col in group["columns"]:
            axis,shaft_lo,shaft_hi=center(col["shaft"])
            base,base_lo,base_hi=center(col["base"])
            top,cap_lo,cap_hi=center(col["capital"])
            assert (axis-top).length<.002 and (axis-base).length<.002
            seat=hit_z(group["tier_seat"],axis,base_lo+.20,-1)
            head=hit_z(group["soffit"],axis,cap_hi-.20,1)
            assert seat is not None and head is not None,(col,seat,head)
            lower_gap=base_lo-seat
            upper_gap=head-cap_hi
            assert max(lower_gap,upper_gap,shaft_lo-base_hi,cap_lo-shaft_hi)<.010,(col,lower_gap,upper_gap)
            columns.append({"shaft_id":col["shaft"],"base_gap_m":round(max(0,lower_gap),6),
                            "head_gap_m":round(max(0,upper_gap),6)})
        results.append({"pier_id":group["wall_pier"],"pair_offset_to_pier_m":round(offset,7),
                        "flanks_central_pediment":group["central_gable_end"],"columns":columns})
    assert len(results)==6 and sum(r["flanks_central_pediment"] for r in results)==2
    with model_file.open("rb") as stream:
        sha=hashlib.file_digest(stream,"sha256").hexdigest()
    result={"passed":True,"part_id":record["part_id"],"model_sha256":sha,"groups":results,
            "max_axis_offset_m":max(r["pair_offset_to_pier_m"] for r in results)}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


main()

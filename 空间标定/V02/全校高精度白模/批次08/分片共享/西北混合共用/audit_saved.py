"""Reopen the finished mesh and test fixture feet, shop records and footprint."""

import argparse
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ZERO=(0,0,-1)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def surface_tree(meshes):
    vertices,faces=[],[]
    for o in meshes:
        count=len(vertices)
        vertices.extend(o.matrix_world@v.co for v in o.data.vertices)
        faces.extend([count+i for i in p.vertices] for p in o.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def audit(folder):
    model=read(folder/"model.json")
    design=read(folder/"design.json")
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    objs={o["component_id"]:o for o in bpy.data.collections[model["collection"]].all_objects if o.type=="MESH"}
    base=surface_tree(o for o in objs.values() if o.get("role")=="floor")
    rooms={r["id"]:r for r in model["rooms"]}
    routes={r["id"]:r for r in model["paths"]}
    support=[]
    mount_trees,mounted_records={},[]
    for o in objs.values():
        if not o.get("fixture_kind"):
            continue
        bearing=o.get("bearing_component_id")
        if bearing:
            receiver=objs[bearing]
            if receiver.get("room_id")!=o.get("room_id"):
                raise ValueError(f"{o.name} 承托不在同房间 {bearing}")
            if bearing not in mount_trees:
                mount_trees[bearing]=surface_tree([receiver])
            tree=mount_trees[bearing]
            distances=[]
        else:
            tree=base
            distances=support
        points=[o.matrix_world@p.co for p in o.data.vertices]
        z=min(p.z for p in points)
        foot=[p for p in points if p.z < z+.0025]
        for p in foot:
            hit,*_=tree.ray_cast(p+Vector((0,0,.055)),Vector(ZERO),.10)
            if hit is None or abs(p.z-hit.z)> .009:
                raise ValueError(f"{o.name} 底部测点没有保存支承 {bearing or 'floor'} {p}")
            distances.append(abs(p.z-hit.z))
        if bearing:
            mounted_records.append({"component_id":o["component_id"],"bearing_component_id":bearing,
                                    "contact_hits":len(distances),"maximum_gap_m":max(distances)})
    modeled=[]
    for record in design["ground_front"]:
        if "letting_area_m2" not in record:
            continue
        rid="L1-"+record["id"]
        room=rooms[rid]
        path_id="L1-road-to-"+record["id"]
        if room["letting_area_m2"]!=record["letting_area_m2"] or path_id not in routes or len(room["fixture_ids"])<2:
            raise ValueError(f"没有完整的功能店铺数据 {rid}")
        usage={k:record[k] for k in ("usage_status","usage_source_id","notice_issued_date") if k in record}
        if any(room.get(k)!=v for k,v in usage.items()):
            raise ValueError(f"用途时态或证据编号不符 {rid}")
        modeled.append({"room_id":rid,"use":room["use"],"recorded_letting_area_m2":room["letting_area_m2"],**usage,
                        "fixture_kinds":[objs[key].get("fixture_kind",objs[key].get("sewing_subassembly",objs[key]["role"]))
                                         for key in room["fixture_ids"]],
                        "route_samples":len(routes[path_id]["points"])})
    slab=objs["L1-slab"]
    slab_coords=[slab.matrix_world@v.co for v in slab.data.vertices]
    upper=max(p.z for p in slab_coords)
    slab_top_area=sum(poly.area for poly in slab.data.polygons if all(abs(slab_coords[i].z-upper)<1e-4 for i in poly.vertices))
    with gzip.open(folder/"site_display.json.gz","rt",encoding="utf-8") as f:
        site=json.load(f)
    if abs(site["design_outline_area_m2"]-slab_top_area)>.006:
        raise ValueError("保存楼面与设计地脚面积不符")
    result={"part_id":model["part_id"],"accepted_fixture_groups":len([o for o in objs.values() if o.get("fixture_kind")]),
            "fixture_foot_hits":len(support),"max_fixture_to_slab_m":max(support,default=0),
            "saved_ground_floor_area_m2":slab_top_area,"verified_shops":modeled,
            "levels":len(model["levels"]),"rooms_with_each_use":dict(Counter(r["use"] for r in rooms.values()))}
    if mounted_records:
        result["mounted_fixture_contact_checks"]=mounted_records
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    record=audit(args.building.resolve())
    content=json.dumps(record,ensure_ascii=False,indent=2)+"\n"
    (args.building/"陈设及商铺通行专项复核.json").write_text(content,encoding="utf-8",newline="\n")
    print(content)

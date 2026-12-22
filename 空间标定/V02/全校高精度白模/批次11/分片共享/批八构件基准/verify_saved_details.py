"""Audit the saved U-shaped model's actual beds, supports, and public wet rooms."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from yard_layout import YardPlan


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def vertices(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices]


def tree(objs):
    verts,polys=[],[]
    for obj in objs:
        start=len(verts)
        verts.extend(vertices(obj))
        polys.extend([start+i for i in p.vertices] for p in obj.data.polygons)
    return BVHTree.FromPolygons(verts,polys)


def check(folder):
    model=read(folder/"model.json")
    plan=YardPlan(read(folder/"campus_input.json")["frozen_plan"])
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    meshes={obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects if obj.type=="MESH"}
    kinds=("bed","desk","wardrobe","chair")
    suite_count=0
    tested=0
    error=0.
    checks_for_dimensions={"bed":(1.000,2.050,2.250),"desk":(.600,1.180,1.795),
                           "chair":(.450,.450,.800)}
    slots=Counter()
    sizes=Counter()
    floor_ids={code["id"] for code in model["levels"]}
    floor_mesh={level:tree([meshes[level+"-continuous-slab"]]) for level in floor_ids}
    for room in model["rooms"]:
        if room["use"]!="dormitory":
            continue
        suite_count+=1
        terrain=floor_mesh[room["level"]]
        fixtures=[meshes[key] for key in room["fixture_ids"] if meshes[key].get("fixture_kind") in kinds]
        covered={(o["fixture_kind"],o["bed_slot"]) for o in fixtures}
        if len(fixtures)!=24 or covered!={(kind,i) for kind in kinds for i in range(1,7)}:
            raise ValueError("未找到实体六套床桌柜椅 "+room["id"])
        for obj in fixtures:
            kind=obj["fixture_kind"]
            slots[kind]+=1
            coords=vertices(obj)
            z0=min(p.z for p in coords)
            for point in coords:
                if point.z>z0+.00002:
                    continue
                hit=terrain.ray_cast(point+Vector((0,0,.046)),Vector((0,0,-1)),.093)[0]
                if hit is None or abs(hit.z-point.z)>.005:
                    raise ValueError("家具未落在同层真实楼板 "+obj.name)
                tested+=1
                error=max(error,abs(hit.z-point.z))
            if obj.get("dimension_reference") and kind in checks_for_dimensions:
                local=[(*plan.uv(p.x,p.y),p.z) for p in coords]
                actual=tuple(max(p[i] for p in local)-min(p[i] for p in local) for i in range(3))
                delta=max(abs(a-b) for a,b in zip(actual,checks_for_dimensions[kind]))
                if delta>.005:
                    raise ValueError(f"采购家具几何尺度偏差 {obj.name} {actual}")
                sizes[kind]=max(sizes[kind],delta)
    baths=[r for r in model["rooms"] if r["use"] in ("public_toilet","public_shower")]
    walk_ids={path["id"] for path in model["paths"]}
    if len(baths)!=2*len(floor_ids):
        raise ValueError("每层需要两个已建公共卫浴空间")
    for room in baths:
        kind="shower_bank" if room["use"]=="public_shower" else "toilet_bank"
        have={meshes[x].get("fixture_kind") for x in room["fixture_ids"]}
        if not {kind,"wash_basin_bank","privacy_partitions"}.issubset(have):
            raise ValueError("公共设施未成套 "+room["id"])
        for i in range(1,5):
            if f"{room['id']}-stall-{i}" not in walk_ids:
                raise ValueError("公共卫浴缺到隔间路径 "+room["id"])
    test=tree([meshes["true-u-roof-slab"]])
    origin=(*plan.xy(plan.length*.5,plan.spine+2.31),model["design_display_elevations_m"]["highest_roof"]+1.)
    hit=test.ray_cast(Vector(origin),Vector((0,0,-1)),6.)[0]
    if hit is not None:
        raise ValueError("屋面覆盖了应开敞的北院")
    return {"part_id":model["part_id"],"suite_rooms":suite_count,"actual_fixture_kind_counts":dict(slots),
            "same_floor_furniture_contacts":tested,"max_contact_difference_m":error,
            "procurement_envelope_maximum_error_m":dict(sizes),"checks_in_public_wet_rooms":len(baths),
            "public_stalls_with_paths":len(baths)*4,"courtyard_roof_open":True}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    report=check(a.folder.resolve())
    result=json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+"\n"
    print(result,end="")
    if a.output:
        a.output.write_text(result,encoding="utf-8")

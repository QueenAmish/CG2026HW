"""Audit actual six-slot bed geometry and independently built wet rooms."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"批八构件基准"))
from verify_saved_details import check as audit_public, read, tree, vertices
from yard_layout import YardPlan


KINDS=("bed","desk","wardrobe","chair")


def open_model(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    return {o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}


def audit_private(folder,model):
    objects=open_model(folder)
    rooms={r["id"]:r for r in model["rooms"]}
    routes={r["id"]:r for r in model["paths"]}
    levels=model["levels"]
    floors={r["id"]:tree([objects[r["id"]+"-continuous-slab"]]) for r in levels}
    observed=Counter()
    feet=0
    wet_feet=0
    max_gap=0.
    bathrooms=set()
    paired=[]
    for room in rooms.values():
        if room["use"]!="dormitory":
            continue
        b=rooms[room["private_bathroom_id"]]
        if b["use"]!="private_bath" or b["id"] in bathrooms or b["en_suite_for"]!=room["id"]:
            raise ValueError("独卫需保持一寝一室 "+room["id"])
        bathrooms.add(b["id"])
        if b["id"]+"-entry-from-suite" not in routes:
            raise ValueError("独卫缺真实进入路径 "+b["id"])
        if {objects[key].get("fixture_kind") for key in b["fixture_ids"]} != {
            "wash-basin-and-mirror","toilet-and-cistern","shower-and-drain","bathroom-exhaust"
        }:
            raise ValueError("独卫缺卫具、水盆或淋浴 "+b["id"])
        support=floors[room["level"]]
        for key in b["fixture_ids"]:
            obj=objects[key]
            if obj.get("fixture_kind") not in {"wash-basin-and-mirror","toilet-and-cistern"}:
                continue
            pts=vertices(obj)
            bottom=min(p.z for p in pts)
            for p in (v for v in pts if v.z<=bottom+.000027):
                h=support.ray_cast(p+Vector((0,0,.046)),Vector((0,0,-1)),.093)[0]
                if h is None or abs(h.z-p.z)>.005:
                    raise ValueError("卫具缺保存版楼板支承 "+obj.name)
                wet_feet+=1
        paired.append({"suite":room["id"],"private_bath":b["id"],
                       "internal_route":b["id"]+"-entry-from-suite"})
        accepted=[objects[key] for key in room["fixture_ids"] if objects[key].get("fixture_kind") in KINDS]
        covered={(obj["fixture_kind"],obj["bed_slot"]) for obj in accepted}
        if len(accepted)!=24 or covered!={(kind,i) for kind in KINDS for i in range(1,7)}:
            raise ValueError("未找到实体六套床桌柜椅 "+room["id"])
        for obj in accepted:
            observed[obj["fixture_kind"]]+=1
            coords=vertices(obj)
            low=min(p.z for p in coords)
            for pt in (p for p in coords if p.z<=low+.00002):
                hit=support.ray_cast(pt+Vector((0,0,.046)),Vector((0,0,-1)),.093)[0]
                if hit is None or abs(hit.z-pt.z)>.005:
                    raise ValueError("家具未落在同层真实楼板 "+obj.name)
                max_gap=max(max_gap,abs(hit.z-pt.z))
                feet+=1
    if len(bathrooms)!=sum(r["use"]=="private_bath" for r in rooms.values()):
        raise ValueError("登记独卫与对应寝室不全部相符")
    plan=YardPlan(read(folder/"campus_input.json")["frozen_plan"])
    roof=tree([objects["true-u-roof-slab"]])
    upper=model["design_display_elevations_m"]["highest_roof"]
    probe=Vector((*plan.xy(plan.length*.5,plan.spine+2.31),upper+1.))
    if roof.ray_cast(probe,Vector((0,0,-1)),6.)[0] is not None:
        raise ValueError("屋面覆盖了开敞北院")
    return {"part_id":model["part_id"],"suite_rooms":len(bathrooms),"actual_fixture_kind_counts":dict(observed),
            "same_floor_furniture_contacts":feet,"max_contact_difference_m":max_gap,
            "verified_individual_bathrooms":len(bathrooms),"wet_fixture_contact_checks":wet_feet,
            "suite_bathroom_pairings":paired,"courtyard_roof_open":True}


def audit(folder):
    model=read(folder/"model.json")
    if model["dorm_capacity_basis"]["bathroom_layout"]=="private":
        return audit_private(folder,model)
    result=audit_public(folder)
    electrical=[r for r in model["rooms"] if r["use"]=="electrical"]
    if len(model["levels"])!=5 or result["suite_rooms"]!=49 or result["checks_in_public_wet_rooms"]!=10 or len(electrical)!=1:
        raise ValueError("121 实建空间数量与改造公告不一致")
    lamps=result["actual_fixture_kind_counts"]
    if lamps["bed"]!=294:
        raise ValueError("组合床位总数不满足公告")
    id_=electrical[0]["id"]
    objects={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    wanted={"closed-equipment-cabinets","maintenance-bench"}
    if {objects[k].get("fixture_kind") for k in electrical[0]["fixture_ids"]}!=wanted or not any(
        r["id"]==id_+"-maintenance-entry" for r in model["paths"]
    ):
        raise ValueError("没有实体电房柜、台或检修路径")
    base=tree([objects["L1-continuous-slab"]])
    checked=0
    for key in electrical[0]["fixture_ids"]:
        points=vertices(objects[key])
        low=min(p.z for p in points)
        for pt in (p for p in points if p.z<=low+.00003):
            hit=base.ray_cast(pt+Vector((0,0,.049)),Vector((0,0,-1)),.10)[0]
            if hit is None or abs(hit.z-pt.z)>.005:
                raise ValueError("电房装置未由真实楼板支承")
            checked+=1
    shelters=model["north_bike_shelter_designs"]
    if len(shelters)!=2 or any(
        f"{r['id']}-frame" not in objects or f"{r['id']}-sloping-cover" not in objects for r in shelters
    ):
        raise ValueError("两处单车棚候选未实际建成")
    return result|{"renovation_facts_verified":{"floors":5,"dormitories":49,"beds":294,
                                  "electrical_rooms":1,"public_wet_rooms":10},
                   "electrical_fixture_foot_contacts":checked,"north_bicycle_shelter_candidates":len(shelters)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    report=json.dumps(audit(args.building.resolve()),ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    print(report,end="")
    if args.output:
        args.output.write_text(report,encoding="utf-8",newline="\n")

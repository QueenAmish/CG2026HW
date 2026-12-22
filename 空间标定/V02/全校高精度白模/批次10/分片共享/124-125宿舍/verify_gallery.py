"""Inspect saved, physically distinct suites, shafts, and outdoor unit supports."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent/"批八构件基准")]
from plate_layout import PlatePlan
from verify_saved_details import read, tree, vertices


DOWN=Vector((0,0,-1))
KINDS=("bed","desk","wardrobe","chair")
WET={"wash-basin-and-mirror","toilet-and-cistern","shower-and-drain","bathroom-exhaust"}


def contacts(obj,slab):
    mesh=vertices(obj)
    bottom=min(p.z for p in mesh)
    pts=[p for p in mesh if p.z<bottom+.00002]
    worst=0.
    for point in pts:
        hit=slab.ray_cast(point+Vector((0,0,.047)),DOWN,.095)[0]
        if hit is None or abs(hit.z-point.z)>.005:
            raise ValueError("构件脚点未落在同层楼板 "+obj.name)
        worst=max(worst,abs(hit.z-point.z))
    return len(pts),worst


def inspect(folder):
    info=read(folder/"model.json")
    f=PlatePlan(read(folder/"campus_input.json")["frozen_plan"])
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    meshes={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    levels={row["id"]:row["floor_z_m"] for row in info["levels"]}
    rooms={r["id"]:r for r in info["rooms"]}
    paths={r["id"] for r in info["paths"]}
    tiles={i:tree([meshes[i+"-continuous-slab"]]) for i in levels}
    rail={i:tree([meshes[i+"-rail-sills-and-drainage"]]) for i in levels}
    counts,fixture_counts=Counter(),Counter()
    supports,rail_checks=Counter(),0
    worst_error=0.
    for r in rooms.values():
        if r["use"]!="dormitory":
            continue
        level=r["level"]
        counts[level]+=1
        furniture=[meshes[k] for k in r["fixture_ids"] if meshes[k].get("fixture_kind") in KINDS]
        dims={(m["fixture_kind"],m["bed_slot"]) for m in furniture}
        if r["beds"]!=4 or len(furniture)!=16 or dims!={(k,n) for k in KINDS for n in range(1,5)}:
            raise ValueError("四套寝具不完整 "+r["id"])
        if r["id"]+"-entry-from-hall" not in paths:
            raise ValueError("寝室缺走廊通路 "+r["id"])
        for kind,use,link in (("private_bathroom_id","private_bath","en_suite_for"),
                              ("balcony_id","balcony","linked_to_suite")):
            annex=rooms[r[kind]]
            if annex["use"]!=use or annex[link]!=r["id"] or annex["level"]!=level:
                raise ValueError("寝室与附属房配对不一致 "+r["id"])
            if annex["id"]+"-entry-from-suite" not in paths:
                raise ValueError("寝室缺到附属房的通路 "+annex["id"])
            objs=[meshes[k] for k in annex["fixture_ids"]]
            if use=="private_bath" and {m.get("fixture_kind") for m in objs}!=WET:
                raise ValueError("独立卫浴设施不完整 "+annex["id"])
            if use=="balcony":
                if len(objs)!=1 or objs[0].get("fixture_kind")!="outdoor_unit_and_drying_rail":
                    raise ValueError("阳台设备不完整 "+annex["id"])
                n,error=contacts(objs[0],tiles[level])
                supports["balcony_condenser"]+=n
                worst_error=max(worst_error,error)
                left,_,right,_=annex["local_bounds_m"]
                for u in (left+.213,(left+right)*.5,right-.213):
                    xy=f.xy(u,.106)
                    actual=rail[level].ray_cast(Vector((*xy,levels[level]+.102)),DOWN,.136)[0]
                    # Both variants have a solid curb from the slab up.
                    if actual is None or abs(actual.z-levels[level])>.005:
                        raise ValueError("栏板下沿脱离楼板 "+annex["id"])
                    top=rail[level].ray_cast(Vector((*xy,levels[level]+1.255)),DOWN,.32)[0]
                    if top is None or not 1.08<top.z-levels[level]<1.15:
                        raise ValueError("阳台扶手高度异常 "+annex["id"])
                    rail_checks+=1
        for m in furniture:
            kind=m["fixture_kind"]
            if m["room_id"]!=r["id"] or len(m.data.polygons)<12:
                raise ValueError("寝具网格身份或几何不成立 "+m.name)
            fixture_counts[kind]+=1
            n,error=contacts(m,tiles[level])
            supports[kind]+=n
            worst_error=max(worst_error,error)

    observed={i:counts[i] for i in levels}
    ground_case=info["dorm_capacity_basis"]["first_floor_use"]
    expected={i:(0 if ground_case=="none_listed" else 5) if i=="L1" else 10 for i in levels}
    if observed!=expected:
        raise ValueError("楼层寝室分配错误")
    gate=f.door(info["geometry_design_variant"])
    width=info["geometry_design_variant"]["entry_half_width_m"]-.128
    gate_body=tree([meshes["L1-exterior-and-columns"]])
    ground=levels["L1"]
    outside=Vector(f.xyz((*gate.station(.12),ground)))
    inward=Vector(f.xyz((*gate.station(-.25),ground)))-outside
    for lateral in (gate.lateral-width,gate.lateral+width):
        y0=Vector(f.xyz((*gate.uv(lateral,.12),ground+2.248)))
        hit=gate_body.ray_cast(y0,inward.normalized(),inward.length)[0]
        if hit is None:
            raise ValueError("雨篷斜撑缺实体承托")
    passable=gate_body.ray_cast(outside+Vector((0,0,1.45)),inward.normalized(),inward.length)[0]
    if passable is not None:
        raise ValueError("入口门洞遭承托构造遮挡")
    first=("L1-luggage-service","luggage_racks_and_desk","-storage-entry") if ground_case=="none_listed" else (
           "L1-service-pos","campus_recharge_pos","-from-gallery")
    if first[0]+first[2] not in paths or first[1] not in {meshes[k].get("fixture_kind") for k in rooms[first[0]]["fixture_ids"]}:
        raise ValueError("首层服务空间缺通行和设施")
    for level in levels:
        key=level+"-housekeeping-room"
        if key+"-from-gallery" not in paths:
            raise ValueError("家政配套缺通路")
        kinds={meshes[m].get("fixture_kind") for m in rooms[key]["fixture_ids"]}
        if kinds!={"housekeeping_lockers","service_sink_and_riser"}:
            raise ValueError("家政配套缺设备")

    lift=info["elevator_display"]
    west,south,east,north=lift["local_shaft_bounds_m"]
    center=(west+east)*.5
    ray_q=Vector(f.xyz((center,north-.45,0)))-Vector(f.xyz((center,north+.40,0)))
    dock=lift["demonstration_open_at"]
    if lift["documented_stop_levels"] is not None or lift["car_open_route_id"] not in paths:
        raise ValueError("电梯真实停层口径或轿厢通路错误")
    if {r["level"] for r in lift["landings"]}!=set(levels):
        raise ValueError("电梯井与楼层不对应")
    tested=[]
    for row in lift["landings"]:
        key=row["level"]
        z=levels[key]
        is_open=key==dock
        if row["route_id"] not in paths or row["known_actual_stop"] is not None or row["display_car_docked"]!=is_open:
            raise ValueError("候梯通路或展示停层错误 "+key)
        door=tree([meshes[row["door_component_id"]]])
        frame=tree([meshes[row["frame_component_id"]]])
        shaft=tree([meshes[row["shaft_component_id"]]])
        for shift in (-.278,.205,.347):
            origin=Vector(f.xyz((center+shift,north+.40,z+1.13)))
            hit=door.ray_cast(origin,ray_q.normalized(),ray_q.length)[0]
            if (hit is None)!=is_open:
                raise ValueError("厅门开合网格不成立 "+key)
            if frame.ray_cast(origin,ray_q.normalized(),ray_q.length)[0] is not None:
                raise ValueError("厅门框遮挡开口 "+key)
        plane=Vector(f.xyz((center,(south+north)*.5,z+.16)))
        solid=tiles[key].ray_cast(plane,DOWN,.24)[0] is not None
        if solid!=(key=="L1"):
            raise ValueError("楼板错误填实井道 "+key)
        stone=Vector(f.xyz((center+.78,north+.40,z+1.13)))
        if shaft.ray_cast(stone,ray_q.normalized(),ray_q.length)[0] is None:
            raise ValueError("电梯井壁漏口 "+key)
        tested.append({"level":key,"display_door_state":"open" if is_open else "closed",
                       "floor_deck_open_at_shaft":not solid})
    car=tree([meshes[lift["car_platform_component_id"]]])
    body=tree([meshes[lift["car_body_component_id"]]])
    where=Vector(f.xyz((center,(south+north)*.5,levels[dock]+.23)))
    hit=car.ray_cast(where,DOWN,.37)[0]
    top=body.ray_cast(where,Vector((0,0,1)),2.6)[0]
    if hit is None or abs(hit.z-levels[dock])>.005 or top is None or top.z-hit.z<2.15:
        raise ValueError("轿厢楼面或顶部实体不成立")
    total=sum(observed.values())
    return {"passed":True,"part_id":info["part_id"],"suite_counts_by_floor":observed,
            "suites":total,"fixture_counts":dict(fixture_counts),"fixture_support_probes":dict(supports),
            "maximum_furniture_or_condenser_support_error_m":worst_error,
            "bathrooms_with_verified_fixtures_and_routes":total,"balconies_with_verified_fixtures_and_routes":total,
            "balcony_rail_and_curb_contacts":rail_checks,"housekeeping_spaces":len(levels),
            "first_floor_feature":first[1],"entry_canopy_brace_anchors":2,"lift_landing_geometry":tested,
            "lift_display_car_free_height_m":round(top.z-hit.z,6),"lift_actual_stops_evidence":None}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    result=inspect(args.building.resolve())
    body=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    if args.output:
        args.output.write_text(body,encoding="utf-8",newline="\n")
    print(body,end="")

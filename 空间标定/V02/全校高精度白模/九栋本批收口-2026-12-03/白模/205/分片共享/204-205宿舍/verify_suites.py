"""Verify saved attachment geometry, actual landings, door poses and sleeping-room fixtures."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import convex_hull_2d

here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(here),str(here.parent/"批八构件基准")]
from registration import SiteFrame
from verify_saved_details import tree,vertices


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit(folder):
    data=read(folder/"model.json")
    source=read(folder/"campus_input.json")
    f=SiteFrame(source["frozen_plan"],data["geometry_design_variant"])
    lift=data["elevator_attachment"]
    registered=lift.get("verified_2025_layout")
    documented_area=registered["verified_gfa_m2"] if registered else 96.12 if source["part_id"].endswith("060") else 79.98
    if len(lift["landings"])!=6 or lift["documented_gfa_m2"]!=documented_area:
        raise ValueError("电梯核实来源/层位遗漏")
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    blocks={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    routes={p["id"]:p for p in data["paths"]}
    expected=l,a,r,d=lift["shaft_local_uv_bounds_m"]
    m=(l+r)/2.
    results=[]
    for stop in lift["landings"]:
        index=int(stop["level"][1:])-1
        z=data["levels"][index]["floor_z_m"]
        feat=blocks[stop["shaft_segment"]]
        local=[f.uv(v.x,v.y) for v in vertices(feat)]
        bounds=(min(p[0] for p in local),min(p[1] for p in local),max(p[0] for p in local),max(p[1] for p in local))
        err=max(abs(v-w) for v,w in zip(bounds,expected))
        if err>.005:
            raise ValueError(f"井道保存方案偏离来源配准 {stop['level']} {bounds}")
        door=blocks[stop["landing_door"]]
        mesh=tree([door])
        opened=stop["level"]==lift["static_open_cabin_on_level"]
        should_block=not opened
        count=0
        for u in (-.29,0.,.29):
            for h in (.70,1.48):
                src=Vector(f.xyz((m+u,a-.121,z+h)))
                dest=Vector(f.xyz((m+u,a+.373,z+h)))
                diff=dest-src
                hit=mesh.ray_cast(src,diff.normalized(),diff.length)[0]
                count+=hit is not None
        if count!=(6 if should_block else 0):
            raise ValueError(f"电梯厅门实际闭合状态异常 {stop['level']} {count}")
        support_parts=[blocks[stop["gallery_slab"]],blocks[stop["threshold"]]]
        if opened:
            support_parts.append(blocks[stop["parked_car_floor"]])
        floor=tree(support_parts)
        walkway_stop=Vector(stop["landing_xyz_m"])
        hit=floor.ray_cast(walkway_stop+Vector((0,0,.052)),Vector((0,0,-1)),.108)[0]
        if hit is None or abs(hit.z-z)>.005:
            raise ValueError("连廊与候梯区缺少同层实体支承")
        hall=routes[stop["hall_access_route_id"]]
        if Vector(hall["points"][-1])!=walkway_stop:
            raise ValueError("厅站路线端点未对同一走廊坐标")
        if opened:
            car_path=routes[stop["parked_car_route_id"]]
            if car_path["level"]!=stop["level"]:
                raise ValueError("轿厢走路层不一致")
            for p in car_path["points"]:
                hit=floor.ray_cast(Vector(p)+Vector((0,0,.052)),Vector((0,0,-1)),.110)[0]
                if hit is None or abs(hit.z-p[2])>.005:
                    raise ValueError("首层轿厢的入口地面不连续")
        if stop["call_station"] not in blocks or stop["walkway_guard"] not in blocks:
            raise ValueError("厅门应有呼梯及连廊防护几何")
        results.append({"level":stop["level"],"active_door_is_open":opened,"blocked_door_probe_count":count,
                        "actual_shaft_uv_bounds_m":bounds,"max_uv_difference_m":err,
                        "checked_hall_floor":True,"parked_car_walk_checked":opened,
                        "route_id":stop["hall_access_route_id"]})
    cars=[o for o in blocks.values() if o.get("fixture_kind")=="single_static_elevator_car"]
    if len(cars)!=1:
        raise ValueError("需要恰好一台实体展示轿厢")
    first=lift["landings"][0]
    projected={}
    for name,key in (("shaft","shaft_segment"),("gallery","gallery_slab")):
        points=[v.xy for v in vertices(blocks[first[key]])]
        ring=[list(points[i]) for i in convex_hull_2d(points)]
        projected[name]=[*ring,ring[0]]
    rooms={room["id"]:room for room in data["rooms"]}
    fixtures=[]
    for item in data["levels"]:
        level=item["id"]
        for suffix in range(1,10):
            key=f"{level}-dorm-{suffix:02d}"
            dorm=rooms[key]
            wet=rooms[dorm["bathroom_id"]]
            count=dorm["design_beds"]
            expected_crews=2 if suffix in (2,3,7,8) else 1
            expected_beds=1 if expected_crews==2 else 4
            if count!=expected_beds or key not in wet["served_room_ids"] or len(wet["served_room_ids"])!=expected_crews:
                raise ValueError(f"保存房型或卫浴服务关系异常 {key}")
            meshes=[blocks[name] for name in dorm["fixture_ids"]]
            slotted=[mesh for mesh in meshes if mesh.get("bed_slot")]
            plan_sleep_slots=sum(2 if mesh["fixture_kind"].startswith("bunk") else 1 for mesh in slotted)
            if plan_sleep_slots!=count:
                raise ValueError(f"保存版床位网格遗漏 {key}")
            for prefix in ("desk","chair","wardrobe"):
                if sum(mesh["fixture_kind"].startswith(prefix) for mesh in meshes)!=count:
                    raise ValueError(f"陈设不足以对应住户 {prefix} {key}")
            wet_types={blocks[name]["fixture_kind"] for name in wet["fixture_ids"]}
            if not {"basin","wc","shower","water-heater"}.issubset(wet_types):
                raise ValueError(f"卫浴实件缺项 {wet['id']}")
            if f"{key}-entry" not in routes or f"{wet['id']}-entry" not in routes:
                raise ValueError(f"套房和卫浴连续动线缺项 {key}")
            fixtures.append({"room":key,"verified_sleep_slots":plan_sleep_slots,"wet_room":wet["id"],
                             "furniture_workstations":count,"wet_room_shared_by":expected_crews})
    report={"part_id":data["part_id"],"plan_basis_sources":lift["source_record_ids"],
            "documented_gfa_m2":lift["documented_gfa_m2"],"six_landing_readback":results,
            "static_car_mesh_count":len(cars),"saved_l1_world_xy_projection_m":projected,
            "rooms_and_serving_bathrooms":fixtures,"passed":True}
    if source["part_id"].endswith("059"):
        result=[]
        for level in data["levels"][1:]:
            z=level["floor_z_m"]
            wall=tree([blocks[level["id"]+"-north-belt-masonry"]])
            for x in (5.62,13.22,21.32,32.18):
                for height,expected_hit in ((.64,True),(1.62,False)):
                    start=Vector(f.xyz((x,f.spine-.48,z+height)))
                    end=Vector(f.xyz((x,f.spine+.16,z+height)))
                    diff=end-start
                    actual=wall.ray_cast(start,diff.normalized(),diff.length)[0]
                    if expected_hit!=(actual is not None):
                        raise ValueError(f"北长廊实体护墙或上方开敞段缺失 {level['id']}, {x}")
            cheek=tree([blocks[level["id"]+"-lift-east-link-cheek"]])
            pane=tree([blocks[level["id"]+"-lift-east-link-glazing"]])
            glazing_start=data["geometry_design_variant"]["addition_plan_uv"][0][1] if registered else f.spine
            for offset in ((.71,2.13) if registered else (1.06,2.48)):
                y=glazing_start+offset
                a0=Vector(f.xyz((r+.41,y,z+1.55)))
                a1=Vector(f.xyz((r-.23,y,z+1.55)))
                way=(a1-a0).normalized()
                wall_hit=cheek.ray_cast(a0,way,.67)[0]
                pane_hit=pane.ray_cast(a0,way,.67)[0]
                if wall_hit is not None or pane_hit is None:
                    raise ValueError(f"205 连廊东侧玻璃洞口回读不符 {level['id']}, {offset}")
            result.append({"level":level["id"],"solid_parapet_section_probes":4,"open_view_section_probes":4,
                           "east_link_glazing_probes":2})
        report["open_north_gallery"]=result
        base=data["levels"][0]["floor_z_m"]
        ground=tree([blocks["display-ground"]])
        footing=tree([blocks["site-support-plinth"]])
        supports=[]
        for x in (l+.38,m,r-.38):
            u,v=f.xy(x,d-.081)
            earth=ground.ray_cast(Vector((u,v,base+1)),Vector((0,0,-1)),4)[0]
            low=footing.ray_cast(Vector((u,v,base-1)),Vector((0,0,1)),1)[0]
            high=footing.ray_cast(Vector((u,v,base+.25)),Vector((0,0,-1)),1)[0]
            if any(p is None for p in (earth,low,high)) or earth.z<low.z-.030 or earth.z>high.z+.030:
                raise ValueError("北附体的实体台基没有与显示场地接上")
            supports.append({"xy_m":[u,v],"ground_z_m":earth.z,"plinth_bottom_z_m":low.z,"plinth_top_z_m":high.z})
        report["north_shaft_footing"]=supports
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("building",type=Path)
    cli.add_argument("--output",type=Path)
    opts=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    value=json.dumps(audit(opts.building.resolve()),ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    print(value,end="")
    if opts.output:
        opts.output.write_text(value,encoding="utf-8")


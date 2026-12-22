"""Verify the 132 saved attachment geometry, landings, door poses and cabin."""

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
from courtyard_variant import CourtyardFrame
from verify_saved_details import tree,vertices


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit(folder):
    data=read(folder/"model.json")
    source=read(folder/"campus_input.json")
    f=CourtyardFrame(source["frozen_plan"])
    lift=data["elevator_attachment"]
    if len(lift["landings"])!=6 or lift["documented_gfa_m2"]!=92.94:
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
    return {"part_id":data["part_id"],"plan_basis_sources":lift["source_record_ids"],
            "documented_gfa_m2":lift["documented_gfa_m2"],"six_landing_readback":results,
            "static_car_mesh_count":len(cars),"saved_l1_world_xy_projection_m":projected,"passed":True}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("building",type=Path)
    cli.add_argument("--output",type=Path)
    opts=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    value=json.dumps(audit(opts.building.resolve()),ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    print(value,end="")
    if opts.output:
        opts.output.write_text(value,encoding="utf-8")

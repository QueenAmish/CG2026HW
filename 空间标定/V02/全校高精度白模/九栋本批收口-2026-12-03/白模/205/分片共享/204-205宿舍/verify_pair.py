"""Check saved adjoining walls, site flanks and path clearance between 204 and 205."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from registration import SiteFrame


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(folder,shared,locations=None):
    sys.path.insert(0,str(shared))
    from check_link import append
    from check_model import make_tree
    paths = locations or {n: next(folder.glob(prefix+"_*")) for n, prefix in ((204,"000060"),(205,"000059"))}
    manifests = {n: read(path/"model.json") for n,path in paths.items()}
    input204=read(paths[204]/"campus_input.json")
    frame=SiteFrame(input204["frozen_plan"],manifests[204]["geometry_design_variant"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    appended={n:append(path) for n,path in paths.items()}
    meshes={}
    for n,m in manifests.items():
        expanded=bpy.data.collections[m["part_id"]].all_objects
        meshes[n]={o["component_id"]:o for o in expanded if o.type=="MESH"}
    deps=bpy.context.evaluated_depsgraph_get()
    shaft=make_tree([meshes[204]["L1-lift-shaft-enclosure"]],deps)
    neighbor=make_tree([meshes[205]["L1-south-masonry"]],deps)
    obstacles=make_tree([o for n in (204,205) for o in meshes[n].values() if o.get("walk_role") in {"obstacle","both"}],deps)
    l,_,r,tip=manifests[204]["elevator_attachment"]["local_uv_bounds_m"]
    mx=(l+r)/2
    z=manifests[204]["levels"][0]["floor_z_m"]+.35
    origin=Vector(frame.xyz((mx,tip+2.1,z)))
    look=(Vector(frame.xyz((mx,tip+3.1,z)))-origin).normalized()
    a=shaft.ray_cast(origin,-look,5)[0]
    b=neighbor.ray_cast(origin,look,9)[0]
    if a is None or b is None:
        raise ValueError("两栋保存版之间无法命中 204 井道北墙和 205 南墙")
    clear=(b-a).length
    if abs(clear-7.52)>.025:
        raise ValueError(f"保存网格读出的北墙净距异常 {clear:.5f}")
    branch=next(p for p in manifests[204]["paths"] if p["id"]=="local-walkway-around-lift")
    for p,q in zip(branch["points"],branch["points"][1:]):
        diff=Vector(q)-Vector(p)
        for height in (.64,1.48):
            hit=obstacles.ray_cast(Vector(p)+Vector((0,0,height)),diff.normalized(),diff.length)[0]
            if hit is not None:
                raise ValueError("同坐标两栋组合后，新人行绕行线出现障碍")
    visible = [make_tree([o for o in meshes[n].values() if o.get("role")!="site"],deps) for n in (204,205)]
    contacts = visible[0].overlap(visible[1])
    if contacts:
        raise ValueError(f"204与205的建筑网格有{len(contacts)}处交叠")
    return {"passed":True,"cross_building_mesh_intersections":len(contacts),"building_links":appended,"saved_mesh_gap_m":clear,
            "intended_plan_gap_m":7.52,"checked_between":"204北向井道外缘至205主体南墙",
            "measured_between_xyz_m":[list(a),list(b)],"bypass_clearance_station_count":len(branch["points"]),
            "original_path_way":"way/301016466","west_road_way":"way/301016519"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE/"两栋相邻保存版净距.json")
    parser.add_argument("--shared",type=Path,default=HERE.parents[2]/"共享")
    parser.add_argument("--building-204",type=Path)
    parser.add_argument("--building-205",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if bool(args.building_204) != bool(args.building_205):
        parser.error("同时提供两个实际保存件目录")
    locations = {204:args.building_204,205:args.building_205} if args.building_204 else None
    value=json.dumps(verify(HERE.parents[1],args.shared,locations),ensure_ascii=False,indent=2)+"\n"
    args.output.write_text(value,encoding="utf-8")
    print(value)

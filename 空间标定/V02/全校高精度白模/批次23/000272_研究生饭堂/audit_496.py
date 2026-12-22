"""Read the saved 496 and 494 surfaces in the common coordinate system."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()


def tree(objects):
    verts,faces=[],[]
    for obj in objects:
        offset=len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset+j for j in face.vertices) for face in obj.data.polygons)
    return BVHTree.FromPolygons(verts,faces) if faces else None


def sample(surface,xy,high=45,magnitude=42.):
    point=surface.ray_cast(Vector((*xy,high)),Vector((0,0,-1)),magnitude)[0]
    return None if point is None else float(point.z)


def mesh_list(collection):
    return [obj for obj in collection.all_objects if obj.type=="MESH"]


def local_world(frame,u,v):
    return tuple(frame["origin_xy_m"][j]+u*frame["u_unit"][j]+v*frame["v_unit"][j] for j in range(2))


def neighboring(a,b,frame):
    site_roles={"site","site_finish","terrain"}
    ground_a=tree([o for o in a if o.get("role") in site_roles])
    ground_b=tree([o for o in b if o.get("role") in site_roles])
    crossings={}
    diffs=[]
    for v in (8.,18.,27.,36.,42.):
        rows=[]
        for j in range(101):
            u=23.+j*.25
            xy=local_world(frame,u,v)
            first,second=sample(ground_a,xy),sample(ground_b,xy)
            overlap=None if first is None or second is None else abs(first-second)
            if overlap is not None:
                diffs.append(overlap)
            rows.append({"u_m":u,"world_xy_m":list(xy),"496_site_z_m":first,"494_site_z_m":second,"difference_m":overlap})
        crossings[str(v)]=rows
    return {
        "scope":"保存版实体场地网格，五处横穿校道及 494 西边的剖视射线站",
        "overlapping_ray_samples":len(diffs),
        "maximum_overlap_ground_delta_m":max(diffs) if diffs else None,
        "outside_tolerance_samples":sum(d>.03 for d in diffs),
        "sections_metric_uv":crossings,
    }


def structure_profiles(objects,frame):
    prof={str(v):[] for v in (8.,18.,27.,36.,42.)}
    roles={"wall","floor","roof","footing","foundation","retaining_wall"}
    origin=Vector(frame["origin_xy_m"])
    u_axis,v_axis=Vector(frame["u_unit"]),Vector(frame["v_unit"])
    for ob in objects:
        if ob.get("role") not in roles:
            continue
        xyz=[ob.matrix_world@p.co for p in ob.data.vertices]
        uv=[(u_axis.dot(p.xy-origin),v_axis.dot(p.xy-origin),p.z) for p in xyz]
        if not uv:
            continue
        lo,hi=min(p[1] for p in uv),max(p[1] for p in uv)
        for label,lines in prof.items():
            v=float(label)
            if not lo <= v < hi:
                continue
            for face in ob.data.polygons:
                ps=[uv[j] for j in face.vertices]
                crossing=[]
                for a,b in zip(ps,ps[1:]+ps[:1]):
                    if (a[1]<=v<b[1]) or (b[1]<=v<a[1]):
                        f=(v-a[1])/(b[1]-a[1])
                        crossing.append([round(a[0]+f*(b[0]-a[0]),4),round(a[2]+f*(b[2]-a[2]),4)])
                for start,end in zip(crossing[::2],crossing[1::2]):
                    if start!=end:
                        lines.append([start,end,ob["role"]])
    return prof


def routes_report(objects,model):
    support=tree([o for o in objects if o.get("walk_role") in {"support","both"}])
    obstacle=tree([o for o in objects if o.get("walk_role") in {"obstacle","both"}])
    result={"path_high_and_low_rays":0,"body_support_stations":0,"failed_low_clearance_rays":[],
            "failed_head_and_torso_clearance_rays":[],"max_route_vertical_support_error_m":0.0}
    problem_contacts=[]
    for site in model["site_contacts"]:
        x,y,z=site["xyz"]
        hit=sample(support,(x,y),z+.080,.25)
        if hit is None or abs(hit-z)>.03:
            problem_contacts.append(site["id"])
    for path in model["paths"]:
        ps=[Vector(p) for p in path["points"]]
        for p in ps:
            z=sample(support,p[:2],p.z+.080,.25)
            result["body_support_stations"]+=1
            if z is None:
                raise ValueError(f"Lost path support {path['id']}")
            result["max_route_vertical_support_error_m"]=max(result["max_route_vertical_support_error_m"],abs(z-p.z))
        for i,(p,q) in enumerate(zip(ps,ps[1:]),1):
            along=q-p
            span=along.length
            if span<1e-6:
                continue
            across=Vector((-along.y,along.x,0)).normalized()
            for offset in (0,path["clearance_m"],-path["clearance_m"]):
                for height in (.20,.64,1.48):
                    hit=obstacle.ray_cast(p+offset*across+Vector((0,0,height)),along.normalized(),span)[0]
                    result["path_high_and_low_rays"]+=1
                    if hit is not None:
                        key="failed_low_clearance_rays" if height==.20 else "failed_head_and_torso_clearance_rays"
                        result[key].append({"route":path["id"],"segment":i,"offset_m":offset,"height_m":height,"world_xyz":list(hit)})
    result["contacts_checked"]=len(model["site_contacts"])
    result["failed_contacts"]=problem_contacts
    return result


def courtyard_report(mesh,frame,model):
    xbounds=[(4.5+i, -5.14+j*.65) for i in range(18) for j in range(8)]
    native=mesh["496.Site.LocalFrozenGradeDisplay"]
    patio=mesh["496.Site.B1OpenCourtyardFloor"]
    above=tree([native])
    under=tree([patio])
    z=next(level["floor_z_m"] for level in model["levels"] if level["id"]=="B1")
    open_columns=0
    mismatch=[]
    for u,v in xbounds:
        xy=local_world(frame,u,v)
        site_hit=sample(above,xy)
        floor_hit=sample(under,xy)
        if site_hit is None and floor_hit is not None and abs(floor_hit-z)<=.03:
            open_columns+=1
        else:
            mismatch.append({"uv":[u,v],"unexcavated_ground":site_hit,"floor":floor_hit})
    return {"samples":len(xbounds),"native_ground_removed_over_B1":open_columns,"problems":mismatch}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("other",type=Path)
    parser.add_argument("--output",type=Path,default=ROOT/"保存网格专项回读.json")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    home=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(home),load_ui=False)
    a=mesh_list(bpy.data.collections["Campus_Model"])
    model=read(ROOT/"model.json")
    frame=read(ROOT/"design_496.json")["local_frame"]
    with bpy.data.libraries.load(str(args.other/"model.blend"),link=False) as (source,target):
        if "Campus_Model" not in source.collections:
            raise ValueError(f"No linked architectural collection {args.other}")
        target.collections=["Campus_Model"]
    other=target.collections[0]
    bpy.context.scene.collection.children.link(other)
    bpy.context.view_layer.update()
    b=mesh_list(other)
    key=lambda o:o["component_id"]
    mesh={key(o):o for o in a}
    result={
        "blend_sha256":{"496":sha(home),"494":sha(args.other/"model.blend")},
        "physical_mesh_by_role":dict(Counter(o["role"] for o in a)),
        "room_mesh_check":{r["id"]:all(mesh[k].get("room_id")==r["id"] for k in r["fixture_ids"]) for r in model["rooms"]},
        "routes":routes_report(a,model),
        "open_B1_courtyard":courtyard_report(mesh,frame,model),
        "shared_roads_496_494":neighboring(a,b,frame),
        "structure_sections_from_mesh":{"496":structure_profiles(a,frame),"494":structure_profiles(b,frame)},
    }
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({
        "site_ground_match":{k:v for k,v in result["shared_roads_496_494"].items() if k!="sections_metric_uv"},
        "open_B1_courtyard":result["open_B1_courtyard"],
        "routes":{k:len(v) if isinstance(v,list) else v for k,v in result["routes"].items()},
    },ensure_ascii=False))


if __name__=="__main__":
    main()

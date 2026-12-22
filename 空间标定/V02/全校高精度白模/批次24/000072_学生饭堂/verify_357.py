"""Read the final 357, 353 and 359 meshes and test envelope, opening, and terrain joins."""
import argparse
import gzip
import hashlib
import json
import math
import site
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.append(site.getusersitepackages())
from shapely.geometry import GeometryCollection, Polygon, box, mapping
from shapely.ops import nearest_points, unary_union

ROLES={"wall","floor","roof","window","door","foundation","railing","column","trim","equipment","cornice"}
BBOX=box(432.0,273.0,545.0,356.0)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def campus_objects(collection):
    return [o for o in collection.all_objects if o.type=="MESH"]


def footprint(objects,part_bounds=BBOX):
    shapes=[]
    for o in objects:
        ob=o
        vertices=[tuple(ob.matrix_world@v.co)[:2] for v in ob.data.vertices]
        if not vertices:
            continue
        x,y=zip(*vertices)
        bounds=box(min(x),min(y),max(x),max(y))
        if not bounds.intersects(part_bounds):
            continue
        for face in ob.data.polygons:
            p=Polygon([vertices[i] for i in face.vertices])
            if p.is_valid and p.area>2e-7 and p.intersects(part_bounds):
                shapes.append(p.intersection(part_bounds))
    return unary_union(shapes) if shapes else GeometryCollection()


def bvh(objects):
    points,polygons,ids=[],[],[]
    for ob in objects:
        n=len(points)
        points.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        polygons.extend([n+i for i in f.vertices] for f in ob.data.polygons)
        ids.extend([ob.get("component_id")]*len(ob.data.polygons))
    return BVHTree.FromPolygons(points,polygons),ids


def probe(mesh,xy,z=45.0,length=70.0):
    tree,ids=mesh
    hit,_,idx,_=tree.ray_cast(Vector((*xy,z)),Vector((0,0,-1)),length)
    if hit is None:
        return None
    return {"z_m":round(float(hit.z),6),"component_id":ids[idx]}


def center_of(plan,u,v):
    a=math.radians(plan["axes"]["u_clockwise_from_east_deg"])
    c,s=math.cos(a),math.sin(a)
    x,y=plan["axes"]["origin_xy_m"]
    return (x+u*c-v*s,y-u*s-v*c)


def import_neighbor(path):
    with bpy.data.libraries.load(str(path),link=False) as (source,target):
        if "Campus_Model" not in source.collections:
            raise ValueError(f"Cannot audit adjacent Campus_Model {path}")
        target.collections=["Campus_Model"]
    group=target.collections[0]
    bpy.context.scene.collection.children.link(group)
    bpy.context.view_layer.update()
    return campus_objects(group)


def body(objects):
    return [o for o in objects if not o.get("room_id") and o.get("role") in ROLES
            and o.get("level")!="SITE" and not str(o.get("component_id","")).startswith("site_")]


def nearest_pair(a,b):
    pa,pb=nearest_points(a,b)
    return [list(p.coords[0]) for p in [pa,pb]]


def seam_pair(owned,other,poly1,poly2):
    # Move each probe an infinitesimal model distance inside its owning mesh.
    # Exact rim rays are ambiguous once the two file-local single-precision meshes append.
    rim=poly1.boundary.intersection(poly2.boundary.buffer(.018))
    inset1=poly1.buffer(-.012)
    inset2=poly2.buffer(-.012)
    tested=[]
    strands=list(rim.geoms) if hasattr(rim,"geoms") else [rim]
    for strand in strands:
        if strand.length<.28:
            continue
        samples=max(2,math.ceil(strand.length/.65))
        for i in range(samples):
            center=strand.interpolate(strand.length*(i+.5)/samples)
            a=nearest_points(center,inset1)[1]
            b=nearest_points(center,inset2)[1]
            if a.distance(center)>.086 or b.distance(center)>.086:
                continue
            xa,xb=list(a.coords[0]),list(b.coords[0])
            za=probe(owned,xa)
            zb=probe(other,xb)
            if za and zb:
                tested.append({"xy_357":xa,"xy_neighbor":xb,"357":za,"neighbor":zb,
                               "delta_m":round(za["z_m"]-zb["z_m"],6)})
    return tested, rim.length, poly1.distance(poly2)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("model353",type=Path)
    p.add_argument("model359",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    p357=args.directory/"model.blend"
    model=json.loads((args.directory/"model.json").read_text(encoding="utf8"))
    plan=json.loads((args.directory/"design_357.json").read_text(encoding="utf8"))
    with gzip.open(args.directory/"neighbor_interface_357.json.gz","rt",encoding="utf8") as lib:
        baseline=json.load(lib)
    sources={"357":p357,"353":args.model353,"359":args.model359}
    hashes={key:digest(p) for key,p in sources.items()}
    for key in ("353","359"):
        if hashes[key]!=baseline[key]["model_sha256"]:
            raise ValueError(f"Neighbor hash changed for {key}")
    bpy.ops.wm.open_mainfile(filepath=str(p357),load_ui=False)
    bpy.context.view_layer.update()
    bldgs={"357":campus_objects(bpy.data.collections["Campus_Model"])}
    bldgs.update({key:import_neighbor(sources[key]) for key in ("353","359")})
    parts={key:footprint(body(objs)) for key,objs in bldgs.items()}
    ov={}
    for key in ("353","359"):
        a,b=parts["357"],parts[key]
        ov[key]={"xy_overlap_m2":round(a.intersection(b).area,7),"min_xy_m":round(a.distance(b),5),
                 "nearest_xy":nearest_pair(a,b)}

    support=bvh([o for o in bldgs["357"] if o.get("walk_role") in {"support","both"}])
    airwell=[probe(support,center_of(plan,u,v),33.) for u,v in [(26.5,9.2),(29.2,12.1),(28.0,15.2)]]
    atrium_passed=all(row is not None and "airwell.floor.open.to.sky" in row["component_id"] for row in airwell)

    ground={}
    gregion={}
    for key in sources:
        names=baseline[key]["world_site_components"] if key in baseline else ["357.grade.edited.triangulated"]
        ground_objs=[o for o in bldgs[key] if o.get("component_id") in names]
        gregion[key]=footprint(ground_objs)
        ground[key]=bvh(ground_objs)
    joint=plan["approach_353"]["endpoint_xy_m"]
    joint353=probe(ground["353"],joint)
    joint357=probe(ground["357"],joint)
    joint_err=round(abs(joint353["z_m"]-joint357["z_m"]),6)
    join={"control_xy":joint,"357":joint357,"353":joint353,"absolute_delta_m":joint_err}

    west_samples,w_length,w_gap=seam_pair(ground["357"],ground["359"],gregion["357"],gregion["359"])
    underlap=[]
    for item in baseline["353"]["samples"][:6]:
        xy=item["xy"]
        a=probe(ground["357"],xy)
        b=probe(ground["353"],xy)
        if a and b:
            underlap.append({"xy":xy,"357":a,"353":b,"difference_m":round(a["z_m"]-b["z_m"],6)})
    actual_role_checks={}
    for n in ["roof","door","window","stair"]:
        items=[o for o in bldgs["357"] if o.get("role")==n]
        actual_role_checks[n]={"mesh_count":len(items),"vertices":sum(len(o.data.vertices) for o in items)}
    result={"source_model_sha256":hashes,"envelope_contacts":ov,"open_airwell_downward_rays":airwell,
            "open_airwell_passed":atrium_passed,"joint_353":join,"west_ground_junction_359_samples":west_samples,
            "west_ground_common_edge_m":w_length,"west_ground_min_xy_m":w_gap,
            "west_ground_max_difference_m":max([abs(r["delta_m"]) for r in west_samples],default=None),
            "site_walkway_underlap_samples":underlap,
            "site_xy_overlap_m2":{"353":gregion["357"].intersection(gregion["353"]).area,
                                  "359":gregion["357"].intersection(gregion["359"]).area},
            "role_counts":actual_role_checks,"room_fixtures":sum(len(r["fixture_ids"]) for r in model["rooms"]),
            "outlines":{key:mapping(geom.simplify(.006,preserve_topology=True)) for key,geom in parts.items()}}
    result["passed"]=(joint_err<=.03 and atrium_passed and all(d["xy_overlap_m2"]<.0001 for d in ov.values())
                      and bool(west_samples) and result["west_ground_max_difference_m"]<=.03)
    (args.directory/"357保存网格与邻栋专项回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("outlines","west_ground_junction_359_samples")},ensure_ascii=False))


if __name__=="__main__":
    main()


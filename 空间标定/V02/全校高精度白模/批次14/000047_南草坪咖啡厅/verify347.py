"""Inspect the saved 347 floor/door geometry and independently append the 348 neighbor."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def output(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def tree_from(objects,depsgraph,transform=None,clip=None):
    objects=list(objects)
    vertices,faces,owners=[],[],[]
    for obj in objects:
        if obj.type!="MESH":
            continue
        place=obj.matrix_world if transform is None else transform@obj.matrix_world
        if clip:
            bbox=[place@Vector(v) for v in obj.bound_box]
            if any(max(v[i] for v in bbox)<a or min(v[i] for v in bbox)>b for i,(a,b) in enumerate(clip)):
                continue
        evaluated=obj.evaluated_get(depsgraph)
        temp=evaluated.to_mesh()
        try:
            offset=len(vertices)
            vertices.extend(place@v.co for v in temp.vertices)
            faces.extend(tuple(offset+i for i in poly.vertices) for poly in temp.polygons)
            owners.extend([obj.get("component_id",obj.name)]*len(temp.polygons))
        finally:
            evaluated.to_mesh_clear()
    return BVHTree.FromPolygons(vertices,faces),owners


def ray(tree_results,p,d,max_distance):
    tree,owners=tree_results
    point,normal,index,distance=tree.ray_cast(p,d,max_distance)
    return None if point is None else (point,owners[index],distance)


def inspect_paths(m,support,obstacle,transform):
    stations,segments,clearance=0,0,0
    route_issues=[]
    max_support_error=0.
    for route in m["paths"]:
        coords=[Vector(p) for p in route["points"]]
        width=route["clearance_m"]
        for index,p in enumerate(coords,1):
            stations+=1
            hit=ray(support,p+Vector((0,0,.08)),Vector((0,0,-1)),.25)
            err=None if hit is None else abs(hit[0].z-p.z)
            if err is not None:
                max_support_error=max(err,max_support_error)
            if err is None or err>.03:
                route_issues.append({"id":route["id"],"station":index,"support_delta_m":err,
                                     "local_xyz":list(transform@p)})
        for idx,(a,c) in enumerate(zip(coords,coords[1:]),1):
            delta=c-a
            side=Vector((-delta.y,delta.x,0))
            if side.length:
                side.normalize()
            if delta.length<.00001:
                continue
            segments+=1
            for width_offset in (0,width,-width):
                for h in (.64,1.48):
                    clearance+=1
                    hit=ray(obstacle,a+width_offset*side+Vector((0,0,h)),delta.normalized(),delta.length)
                    if hit is not None:
                        route_issues.append({"id":route["id"],"segment":idx,"offset_m":width_offset,
                                             "height_m":h,"component":hit[1],"local_xyz":list(transform@hit[0])})
    return {"stations":stations,"segments":segments,"rays":clearance,"collisions":route_issues,
            "maximum_support_difference_m":max_support_error}


def inspect_doors(m,basis,obstacle,support):
    issues=[]
    detail=[]
    for door in m["door_openings"]:
        a,c=door["extent_m"]
        lower,upper=door["z_m"]
        depth=door["wall_depth_m"]
        inner=door["inner_depth_m"]
        sign=1. if inner>depth else -1.
        exterior,inside=depth-.12*sign,inner+.12*sign
        axis=door["axis"]
        hits,probes,max_threshold=0,0,0.
        for frac in (.23,.5,.77):
            s=a+(c-a)*frac
            for height in (.58,1.20,1.87):
                p=Vector((s,exterior,lower+height) if axis=="x" else (exterior,s,lower+height))
                q=Vector((s,inside,lower+height) if axis=="x" else (inside,s,lower+height))
                delta=basis.to_3x3()@(q-p)
                probes+=1
                hit=ray(obstacle,basis@p,delta.normalized(),delta.length)
                if hit is not None:
                    hits+=1
                    issues.append({"id":door["id"],"component":hit[1],"local_xyz":list(basis.inverted()@hit[0])})
        for d in (depth, (depth+inner)*.5,inner):
            p=Vector(((a+c)*.5,d,lower+.05) if axis=="x" else (d,(a+c)*.5,lower+.05))
            sample=ray(support,basis@p,Vector((0,0,-1)),.15)
            err=None if sample is None else abs(sample[0].z-lower)
            if err is None or err>.03:
                issues.append({"id":door["id"],"threshold_support_error_m":err})
            else:
                max_threshold=max(max_threshold,err)
        detail.append({"id":door["id"],"probe_count":probes,"clear_count":probes-hits,
                       "maximum_threshold_error_m":max_threshold,
                       "estimated_opening_m":[c-a,upper-lower]})
    return {"door_openings":len(detail),"failed_rays":issues,"details":detail}


def inspect_sites(m,support):
    result=[]
    for item in m["site_contacts"]:
        point=Vector(item["xyz"])
        hit=ray(support,point+Vector((0,0,.09)),Vector((0,0,-1)),.21)
        result.append({"id":item["id"],"component":hit[1] if hit else None,
                       "hit_xyz":list(hit[0]) if hit else None,
                       "difference_m":abs(hit[0].z-point.z) if hit else None})
    return result


def inspect_sections(objects,deps,basis):
    roof_roles={"roof","roof_tiles","roof_flashing","roof_wall_junction"}
    surface=tree_from([obj for obj in objects if obj.get("role") in roof_roles|{"floor","stair","site","foundation"}],
                      deps,basis.inverted())
    direction=Vector((0,0,-1))
    profiles={}
    for name,x in (("court_and_west_wing",-13.72),("stair_and_center",-2.86),("east_wing",5.95)):
        rows=[]
        for i in range(107):
            y=-1.5+i*.25
            p=Vector((x,y,34.))
            hits=[]
            for repetition in range(18):
                hit=ray(surface,p,direction,24.)
                if hit is None:
                    break
                q,component,dist=hit
                hits.append({"z_m":q.z,"component":component})
                p=q+Vector((0,0,-.015))
            rows.append({"x_m":x,"y_m":y,"hits":hits})
        profiles[name]=rows
    return profiles


def inspect_neighbor(scene,objects,basis,path):
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        if "Campus_Model" not in src.collections:
            raise ValueError("348 has no Campus_Model collection")
        dst.collections=["Campus_Model"]
    neighbor=dst.collections[0]
    scene.collection.children.link(neighbor)
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    target_roles={"roof","roof_flashing","roof_tiles","roof_wall_junction","wall","floor","foundation",
                  "window","glazing","door_frame","door","stair","entry_steps","handrail","canopy"}
    target=[obj for obj in objects if obj.get("role") in target_roles]
    context=[obj for obj in neighbor.all_objects if obj.type=="MESH" and obj.get("role") not in {
        "site","terrain","terrain_patch","furniture","equipment","sign","lighting"}]
    local=basis.inverted()
    clip=[(-22.0,13.0),(20.5,26.0),(17.20,32.0)]
    a=tree_from(target,deps,local,clip)
    c=tree_from(context,deps,local,clip)
    pairs={ (a[1][i],c[1][j]) for i,j in a[0].overlap(c[0])}
    samples=[]
    for x in (-18.45,-17.00,-15.0,-13.0,-11.0,-9.20):
        for z in (18.7,20.2,21.8,23.6,25.0,26.9,27.75):
            hos=ray(a,Vector((x,25.9,z)),Vector((0,-1.,0)),7.1)
            adjacent=ray(c,Vector((x,20.65,z)),Vector((0,1.,0)),10.)
            if hos and adjacent:
                gap=float(adjacent[0].y-hos[0].y)
                samples.append({"x_local_m":x,"z_m":z,"347_y_m":hos[0].y,"348_y_m":adjacent[0].y,
                                "clearance_m":gap,"347_component":hos[1],"348_component":adjacent[1]})
    return {"path":path.name,"sha256":sha(path),"independent_collection_objects":len(neighbor.all_objects),
            "surface_collision_pairs":sorted(pairs),"samples":samples,
            "minimum_positive_sample_clearance_m":min((s["clearance_m"] for s in samples if s["clearance_m"]>0),
                                                         default=None),
            "scope":"Saved meshes in the north junction band. Separation samples check horizontal gaps where both objects are hit."}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--neighbor",type=Path)
    parser.add_argument("--report-only",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    root=args.folder.resolve()
    m=read(root/"model.json")
    basis=Matrix(m["building_local_frame"])
    saved=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(saved),load_ui=False)
    scene=bpy.context.scene
    deps=bpy.context.evaluated_depsgraph_get()
    objects=list(bpy.data.collections[m["collection"]].all_objects)
    support=tree_from([obj for obj in objects if obj.get("walk_role") in {"support","both"}],deps)
    obstacle=tree_from([obj for obj in objects if obj.get("walk_role") in {"obstacle","both"}],deps)
    paths=inspect_paths(m,support,obstacle,basis.inverted())
    doors=inspect_doors(m,basis,obstacle,support)
    site=inspect_sites(m,support)
    anchors=[]
    keys={obj["component_id"]:obj for obj in objects}
    for probe in m["control_points"]:
        obj=keys[probe["component_id"]]
        point=obj.matrix_world@obj.data.vertices[probe["vertex_index"]].co
        anchors.append({"id":probe["component_id"],"expected_xyz":probe["expected_xyz"],
                        "found_xyz":list(point),"difference_m":(point-Vector(probe["expected_xyz"])).length})
    for sample in site:
        if sample["difference_m"] is None or sample["difference_m"]>.03:
            print("Site issue:",sample)
    print("Route issues:",json.dumps(paths["collisions"],ensure_ascii=False))
    print("Door issues:",json.dumps(doors["failed_rays"],ensure_ascii=False))
    fixture_counts = {}
    for room in m["rooms"]:
        fixture_counts[room["id"]]=sum(1 for key in room["fixture_ids"] if key in keys
                                       and keys[key].get("room_id")==room["id"])
    issues=paths["collisions"]+doors["failed_rays"]
    sections=inspect_sections(objects,deps,basis)
    neighbor=inspect_neighbor(scene,objects,basis,args.neighbor.resolve()) if args.neighbor else None
    if neighbor:
        print("Neighbor pairs:",json.dumps(neighbor["surface_collision_pairs"],ensure_ascii=False))
    passed=not issues and all(p["difference_m"]<=.01 for p in anchors) and all(
        p["difference_m"] is not None and p["difference_m"]<=.03 for p in site) and (
        neighbor is None or not neighbor["surface_collision_pairs"])
    report={"passed":passed,"status":"author_saved_mesh_check","part_id":m["part_id"],
            "blender":bpy.app.version_string,"saved_model_sha256":sha(saved),
            "n_mesh_objects":len(objects),"anchors":anchors,"routes":paths,"doors":doors,"ground":site,
            "editable_fixtures_per_room":fixture_counts,"neighbor_348":neighbor,"sections":sections}
    output(root/"保存网格回读.json",report)
    if not passed and not args.report_only:
        raise ValueError("One or more physical geometry checks failed. See 保存网格回读.json")


if __name__=="__main__":
    main()

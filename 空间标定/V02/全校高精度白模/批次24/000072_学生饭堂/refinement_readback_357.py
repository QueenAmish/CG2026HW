"""Verify the scoped R02 mesh changes and test the two revised entrance apertures."""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def model_objects(directory):
    bpy.ops.wm.open_mainfile(filepath=str(directory/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    return {o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}


def mesh_hash(obj):
    digest=hashlib.sha256()
    descriptor={"properties":{k:obj[k] for k in sorted(obj.keys())},
                "collection_names":sorted(c.name for c in obj.users_collection),
                "materials":[slot.material.name for slot in obj.material_slots]}
    digest.update(json.dumps(descriptor,sort_keys=True,ensure_ascii=False).encode("utf-8"))
    for v in obj.data.vertices:
        values=tuple(obj.matrix_world@v.co)
        digest.update(struct.pack("<3f",*values))
    for poly in obj.data.polygons:
        inds=tuple(poly.vertices)
        digest.update(struct.pack(f"<HH?{len(inds)}I",poly.material_index,len(inds),poly.use_smooth,*inds))
    return digest.hexdigest()


def make_bvh(inventory):
    points,polys,ids=[],[],[]
    for key,obj in inventory.items():
        if obj.get("walk_role") not in {"obstacle","both"}:
            continue
        i=len(points)
        points.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        polys.extend([i+p for p in poly.vertices] for poly in obj.data.polygons)
        ids.extend([key]*len(obj.data.polygons))
    return BVHTree.FromPolygons(points,polys),ids


def scene_point(plan,xy,z):
    a=math.radians(plan["axes"]["u_clockwise_from_east_deg"])
    c,s=math.cos(a),math.sin(a)
    x,y=plan["axes"]["origin_xy_m"]
    return Vector((x+xy[0]*c-xy[1]*s,y-xy[0]*s-xy[1]*c,z))


def port_data(plan,edge,kind):
    doors=[row for row in plan["facade_bays"]["L1"][str(edge)] if row[-1]==kind]
    assert len(doors)==1
    p,q=map(Vector,(plan["shell_uv"][edge],plan["shell_uv"][edge+1]))
    tangent=(q-p).normalized()
    normal=Vector((-tangent.y,tangent.x))
    a,b,z0,z1,_=doors[0]
    return f"357.L1.outer.door.{edge+1:02d}.{a:.2f}", p+tangent*((a+b)/2), tangent, normal, b-a, z0, z1


def clear_aperture(plan,port,tree,ids):
    key,mid,tangent,normal,width,z0,z1=port
    z=plan["elevations"]["L1"]
    findings=[]
    count=0
    for lateral in (-.40,-.20,0.,.20,.40):
        a=mid+tangent*lateral-normal*.16
        b=mid+tangent*lateral+normal*1.48
        for ht in (.095,.64,1.48,1.92):
            start,end=scene_point(plan,a,z+ht),scene_point(plan,b,z+ht)
            delta=end-start
            hit,_,i,_=tree.ray_cast(start,delta.normalized(),delta.length)
            count+=1
            if hit is not None:
                findings.append({"shoulder_offset_m":lateral,"height_m":ht,"mesh":ids[i]})
    return {"component_id":key,"rough_opening_width_m":round(width,4),"rough_opening_height_m":z1-z0,
            "minimum_probed_width_m":.8,"probe_count":count,"obstructions":findings}


def test_plant_mounts(plan,objs):
    level=plan["elevations"]["L3"]
    tests=[]
    for label in ("west","east"):
        support=objs[f"357.L3-PLANT.{label}.plinth-hangers-and-anchors"]
        shell=objs[f"357.L3-PLANT.{label}.filter-housing-and-drain"]
        duct=objs[f"357.L3-PLANT.{label}.transition-elbows-and-flanges"]
        lower_support=min((support.matrix_world@v.co).z for v in support.data.vertices)
        upper_support=max((support.matrix_world@v.co).z for v in support.data.vertices)
        max_duct=max((duct.matrix_world@v.co).z for v in duct.data.vertices)
        bottom_delta=round(float(lower_support-level),6)
        upper_delta=round(float(upper_support-(level+2.966)),6)
        records=[support,shell,duct]
        source=all(o["evidence_state"]=="inferred" and "YZY357-MEP25" in json.loads(o["source_ids_json"]) for o in records)
        tests.append({"unit":label,"foot_to_deck_m":bottom_delta,"hanger_to_ceiling_m":upper_delta,
                      "upper_spigot_z_m":round(float(max_duct),6),"editable_mesh_vertices":
                      {o["component_id"]:len(o.data.vertices) for o in records},
                      "evidence_kept_inferred_and_linked":source,"passed":abs(bottom_delta)<.002 and
                      -.028<=upper_delta<=.025 and max_duct>level+2.965 and source})
    return tests


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path)
    parser.add_argument("candidate",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    plan=read(args.candidate/"design_357.json")
    old_json=read(args.previous/"model.json")
    new_json=read(args.candidate/"model.json")
    previous=model_objects(args.previous)
    old={k:mesh_hash(o) for k,o in previous.items()}
    current=model_objects(args.candidate)
    new={k:mesh_hash(o) for k,o in current.items()}
    ports=(port_data(plan,0,"entry"),port_data(plan,12,"side_entry"))
    changed={k for k in old.keys()&new.keys() if old[k]!=new[k]}
    added=new.keys()-old.keys()
    removed=old.keys()-new.keys()
    expected_changed={p[0] for p in ports}|{"357.L3-PLANT.extract-fans-risers-and-control-cabinet"}
    expected_added={p[0]+suffix for p in ports for suffix in (".leaf.1",".leaf.2",".hardware")}
    expected_added.update(f"357.L3-PLANT.{unit}.{part}" for unit in ("west","east")
                          for part in ("filter-housing-and-drain","transition-elbows-and-flanges","plinth-hangers-and-anchors"))
    unchanged_geometry=changed==expected_changed and added==expected_added and not removed
    routes_identical=all(old_json[k]==new_json[k] for k in ("paths","levels","control_points","site_contacts"))
    tree,ids=make_bvh(current)
    clear=[clear_aperture(plan,port,tree,ids) for port in ports]
    plant=test_plant_mounts(plan,current)
    result={"previous_model_sha256":sha(args.previous/"model.blend"),
            "current_model_sha256":sha(args.candidate/"model.blend"),"compared_meshes_previous":len(old),
            "compared_meshes_current":len(new),"exact_unchanged_meshes":len(old)-len(removed)-len(changed),
            "changed_components":sorted(changed),"new_components":sorted(added),"removed_components":sorted(removed),
            "only_requested_mesh_differences":unchanged_geometry,"routes_levels_controls_contacts_identical":routes_identical,
            "entrance_clearance":clear,"mechanical_mounts":plant}
    result["passed"]=(result["previous_model_sha256"]==plan["detail_refinement"]["prior_model_sha256"]
                      and unchanged_geometry and routes_identical and all(not p["obstructions"] for p in clear)
                      and all(p["passed"] for p in plant))
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
    if not result["passed"]:
        raise ValueError("357 R02 scope/clearance readback did not pass")


if __name__=="__main__":
    main()


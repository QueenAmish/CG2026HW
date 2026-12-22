"""From the same saved 106 mesh, probe actual openings, roof joints and room equipment support."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent


def make_tree(objects):
    verts,faces,owners=[],[],[]
    for ob in objects:
        start=len(verts)
        verts.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        faces.extend(tuple(start+i for i in f.vertices) for f in ob.data.polygons)
        owners.extend([ob.get("component_id",ob.name)]*len(ob.data.polygons))
    return BVHTree.FromPolygons(verts,faces),owners


def verify(root):
    path=root/"model.blend"
    digest=sha256(path.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    models=[ob for ob in bpy.data.collections["Campus_Model"].all_objects if ob.type=="MESH"]
    index={ob["component_id"]:ob for ob in models}
    floor_tree,_=make_tree([ob for ob in models if ob.get("role")=="floor"])
    probe_rows=json.loads((root/"detail_probes.json").read_text(encoding="utf-8"))
    tests=[]
    cached_trees={}
    for row in probe_rows:
        roles=tuple(row["role"])
        if roles not in cached_trees:
            cached_trees[roles]=make_tree([ob for ob in models if ob.get("role") in roles])
        tree,owners=cached_trees[roles]
        hit,_,face,distance=tree.ray_cast(Vector(row["origin"]),Vector(row["direction"]),row["reach_m"])
        seen=hit is not None
        lo=row["min_hit_length_m"]
        hi=row["max_hit_length_m"] or row["reach_m"]
        status=(seen==row["expect_hit"] and (not seen or lo<=distance<=hi))
        tests.append({"id":row["id"],"pass":status,"component_id":owners[face] if seen else None,
                      "distance_m":distance})
    manifest=json.loads((root/"model.json").read_text(encoding="utf-8"))
    rooms=[]
    for room in manifest["rooms"]:
        if room["use"]!="computer_teaching_lab":
            continue
        expected=room["candidate_workstations"]
        parts=[index[key] for key in room["fixture_ids"]]
        groups={tag:sum(ob["component_id"].endswith("."+tag) for ob in parts)
                for tag in ["desk","chair","pc"]}
        support=[]
        for ob in parts:
            if not ob["component_id"].endswith((".desk",".chair",".pc")):
                continue
            low=min((ob.matrix_world@vertex.co for vertex in ob.data.vertices),key=lambda point:point.z)
            hit,_,_,_=floor_tree.ray_cast(low+Vector((0,0,.023)),Vector((0,0,-1)),.081)
            support.append(None if hit is None else abs(hit.z-low.z))
        pass_room=all(n==expected for n in groups.values()) and None not in support and max(support)<.011
        rooms.append({"id":room["id"],"expected_workstations":expected,"saved_parts":groups,
                      "sampled_feet":len(support),"highest_foot_gap_m":max(v for v in support if v is not None),
                      "pass":pass_room})
    plan=json.loads((root/"骨架与通行草图.json").read_text(encoding="utf-8"))
    origin=Vector((*plan["base_origin_xy_m"],0.))
    axis_u=Vector((*plan["local_unit_U"],0.))
    axis_v=Vector((*plan["local_unit_V"],0.))
    offset_v=plan["entry"]["wall_axis_uv"][1]
    grade,_=make_tree([index["SITE.TIN.patch"]])
    foot_members=[ob for ob in models if ob.get("component_id","").startswith("SITE.entry.step-")]
    foot_members.append(index["SITE.entry.landing"])
    profile_faces=[]
    for member in foot_members:
        vv=[member.matrix_world@vertex.co for vertex in member.data.vertices]
        uv=[[float((p-origin).dot(axis_u)),float((p-origin).dot(axis_v)),p.z] for p in vv]
        min_u,max_u=min(p[0] for p in uv),max(p[0] for p in uv)
        low,high=min(p[1] for p in uv),max(p[1] for p in uv)
        def bottom(at_u):
            z=[p[2] for p in uv if abs(p[0]-at_u)<.0002]
            bottom_vertices=sorted(z)[:2]
            return sum(bottom_vertices)/2
        profile_faces.append({"id":member["component_id"],"u0":min_u,"u1":max_u,
                              "bottom0_z":bottom(min_u),"bottom1_z":bottom(max_u),
                              "top_z":max(p[2] for p in uv),"v_extent":[low,high]})
    stations=[]
    for step in range(104):
        u=49.31+.06*step
        point=origin+axis_u*u+axis_v*offset_v+Vector((0,0,22.))
        hit=grade.ray_cast(point,Vector((0,0,-1)),12.)[0]
        if hit is None:
            raise ValueError("entry terrain sample missing")
        stations.append((u,hit.z))
    (root/"entry_support_profile.json").write_text(
        json.dumps({"saved_model_sha256":digest,"local_section_v_m":offset_v,
                    "skin_grade_stations":stations,"solid_stair_plate_sections":profile_faces},
                   ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return {"passed":all(row["pass"] for row in tests+rooms),"source_model_sha256":digest,
            "feature_rays":tests,"lab_fixture_floor_support":rooms,
            "scope":"visible source-relative geometry and editable planned room equipment in saved mesh"}


def context(root,frozen):
    with bpy.data.libraries.load(str(frozen),link=False) as (src,dst):
        dst.collections=["Building_Massing"]
        dst.objects=[name for name in src.objects if name in ("Terrain_Surface","Display_Terrain","Campus_Display_Terrain")]
    bpy.ops.wm.open_mainfile(filepath=str(frozen),load_ui=False)
    original={ob.get("part_id"):ob for ob in bpy.data.collections["Building_Massing"].all_objects if ob.get("part_id")}
    original_terrain=next(ob for ob in bpy.context.scene.objects if ob.get("stable_id")=="SYSU-SC/DISPLAY_TERRAIN")
    terrain_tree,_=make_tree([original_terrain])
    with bpy.data.libraries.load(str(root/"model.blend"),link=False) as (src,dst):
        dst.collections=["Campus_Model"]
    collection=dst.collections[0]
    bpy.context.scene.collection.children.link(collection)
    bpy.context.view_layer.update()
    own_tree,_=make_tree([ob for ob in collection.all_objects if ob.get("role") in {"wall","roof_slab","roof","site","canopy"}])
    patch,_=make_tree([ob for ob in collection.all_objects if ob.get("component_id")=="SITE.TIN.patch"])
    source=json.loads((root/"campus_input.json").read_text(encoding="utf-8"))
    plan=json.loads((root/"骨架与通行草图.json").read_text(encoding="utf-8"))
    neighbors=[]
    for item in source["nearby_buildings"]:
        other=original[item["part_id"]]
        mesh,_=make_tree([other])
        neighbors.append({"part_id":item["part_id"],"source_name":item["name"],
                          "intersecting_triangle_pairs":len(own_tree.overlap(mesh))})
    seam_uv=([(u,v) for u in [-1.86,1.03,5.43,12.33,18.18,23.82,32.31,40.41,45.52,51.26] for v in [-2.27,23.105]]
             +[(-2.319,v) for v in [-1.5,2.0,5.0,8.0,11.5,15.0,20.0,22.5]]
             +[(52.06,v) for v in [-1.5,2.0,12.0,14.5,19.5,22.5]]
             +[(55.52,v) for v in [6.15,7.8,9.7]])
    origin=Vector((*plan["base_origin_xy_m"],0))
    u_axis=Vector((*plan["local_unit_U"],0))
    v_axis=Vector((*plan["local_unit_V"],0))
    samples=[]
    for u,v in seam_uv:
        pt=origin+u*u_axis+v*v_axis+Vector((0,0,24))
        a=terrain_tree.ray_cast(pt,Vector((0,0,-1)),12)[0]
        c=patch.ray_cast(pt,Vector((0,0,-1)),12)[0]
        samples.append({"uv":[u,v],"xy":list(pt)[:2],"baseline_z":a.z if a else None,
                        "display_z":c.z if c else None,"diff_m":abs(a.z-c.z) if a and c else None})
    peak=max((item["diff_m"] for item in samples if item["diff_m"] is not None),default=None)
    result={"passed":peak is not None and peak<=.03 and all(item["diff_m"] is not None for item in samples)
            and not any(item["intersecting_triangle_pairs"] for item in neighbors),
            "frozen_context_file":frozen.name,"site_seam_max_abs_difference_m":peak,
            "adjacent_saved_parts":neighbors,"site_seam_samples":samples}
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",default=ROOT,type=Path)
    parser.add_argument("--frozen-context",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    result=verify(args.root)
    (args.root/"detail_check.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"passed":result["passed"],"failed":[p for p in result["feature_rays"]+result["lab_fixture_floor_support"] if not p["pass"]]},ensure_ascii=False))
    if not result["passed"]:
        raise ValueError("106 detail probes failed")
    if args.frozen_context:
        evaluated=context(args.root,args.frozen_context)
        (args.root/"context_check.json").write_text(json.dumps(evaluated,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        if not evaluated["passed"]:
            raise ValueError("106 frozen context seam or neighbor check failed")
        print(json.dumps({"context_passed":True,"maximum_site_seam_m":evaluated["site_seam_max_abs_difference_m"]}))



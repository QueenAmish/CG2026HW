"""Save and independently reopen the bounded West Gate repair on actual signed source meshes."""

from hashlib import sha256
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from west_common import CLIPS, HERE, PLAN, TARGET, WHITE, read, sha, write
from west17 import ENTRANCE, GARAGE, SLAB, STAIR, apply, array, canonical, detach, faces, find, ground_stamp, identifier, location, matrix_of, review, tree, world, z_at


MESHES=(STAIR,ENTRANCE,SLAB,GARAGE,"CAMPUS/TERRAIN/-3/-2/1","CAMPUS/TERRAIN/-4/-2/0","site-metro-external-risers")
NOTE=HERE/"西门入户保存重开验收.json"


def signature(obj):
    b=sha256()
    b.update(np.ascontiguousarray(world(obj)).tobytes())
    b.update(np.ascontiguousarray(faces(obj.data)).tobytes())
    return b.hexdigest()


def untouched(scene):
    return {key:signature(find(scene,key)) for key in MESHES if find(scene,key) is not None}


def retained_signature(scene,expected_count=None):
    t=find(scene,TARGET)
    xyz=world(t)[faces(t.data)]
    ownership=array(t.data.polygons,"material_index",len(t.data.polygons),"i4")
    if expected_count is None:
        with np.load(CLIPS) as patch:
            affected={r.tobytes() for r in patch["keys"]}
        indices=np.flatnonzero([row.tobytes() not in affected for row in canonical(xyz)])
    else:
        indices=np.arange(expected_count)
    return sha256(np.ascontiguousarray(xyz[indices]).tobytes()+np.ascontiguousarray(ownership[indices]).tobytes()).hexdigest()


def view_rays(scene,plan):
    origin_axes=matrix_of(plan)
    deps=bpy.context.evaluated_depsgraph_get()
    stair=find(scene,STAIR)
    target=tree([stair])
    rays=[]
    for eye_v,eye_z in ((-4.65,15.33),(-1.48,15.63)):
        for u in (11.75,13.81,15.27):
            eye=Vector((*location((u,eye_v),origin_axes),eye_z))
            for v in (.32,.68,1.05,1.41,1.79,2.12,2.46,2.82,3.18):
                xy=location((u,v),origin_axes)
                level=z_at(target,xy)
                if level is None:
                    continue
                aimed=Vector((*xy,level+.0015))
                delta=aimed-eye
                response=scene.ray_cast(deps,eye,delta.normalized(),distance=delta.length+.09)
                has,point,_,_,hit,_=response
                code=identifier(hit) if has else None
                rays.append({"candidate_local_uv":[u,v],"eye_local_v_m":eye_v,"original_target_z_m":level,"first_visible":code,
                             "distance_m":float((point-eye).length) if has else None})
    outside_pub=sum(r["first_visible"]==TARGET for r in rays)
    stair_hit=sum(r["first_visible"]==STAIR for r in rays)
    return {"samples":len(rays),"public_ground_obstructions":outside_pub,"actual_tread_hit":stair_hit,"rays":rays}


def cross_sections(scene,plan):
    coord=matrix_of(plan)
    terrain=tree([find(scene,TARGET)])
    portal=tree([find(scene,STAIR),find(scene,"site-metro-external-risers")])
    east=tree([find(scene,ENTRANCE)])
    sections={}
    for label,vals,floor,build in (("south",np.arange(-4.7,5.43,.055),portal,lambda t:(13.81,float(t))),
                                  ("east",np.arange(65.62,70.15,.055),east,lambda t:(float(t),13.03))):
        rows=[]
        for x in vals:
            xy=location(build(x),coord)
            rows.append({"station_m":float(x),"public_z_m":z_at(terrain,xy),"building_floor_m":z_at(floor,xy)})
        sections[label]=rows
    return sections


def stage(scene):
    plan=read(PLAN)
    old=ground_stamp(find(scene,TARGET),plan)
    stable=untouched(scene)
    baseline_preserved=retained_signature(scene)
    old_views=view_rays(scene,plan)
    old_section=cross_sections(scene,plan)
    installation=apply(scene)
    if not apply(scene)["previously_loaded"]:
        raise ValueError("西门重复安装未识别已有接合")
    # The trial also proves restoration of the exact old mesh and its visible bindings.
    if not detach(scene) or old!=ground_stamp(find(scene,TARGET),plan):
        raise ValueError("西门局部撤销无法恢复原显示地形")
    final=apply(scene)
    report=review(scene)
    if stable!=untouched(scene):
        raise ValueError("西门承托接合意外变更了建筑、地下实体或原车行道")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(WHITE),compress=True)
    results={"source_signed_baseline":plan["signed_public_input_sha256"],"local_installation":final,"save_sha256":sha(WHITE),
             "unmodified_terrain_triangles_and_material_indices_sha256":baseline_preserved,"protected_source_meshes":stable,"old_external_eye_rays":old_views,
             "original_sections":old_section,"pre_save_geometry_review":report}
    write(NOTE,results)
    print("West saved",final,report["passed"],old_views["public_ground_obstructions"],flush=True)


def verify(scene):
    proof=read(NOTE)
    plan=read(PLAN)
    after=review(scene)
    sight=view_rays(scene,plan)
    old=proof["old_external_eye_rays"]
    retained=untouched(scene)==proof["protected_source_meshes"]
    outside=retained_signature(scene,proof["local_installation"]["retained_original_faces"])
    actual=sha(WHITE)
    same_unmodified=outside==proof["unmodified_terrain_triangles_and_material_indices_sha256"]
    passed=after["passed"] and retained and same_unmodified and actual==proof["save_sha256"] and sight["public_ground_obstructions"]==0 and sight["actual_tread_hit"]>=old["actual_tread_hit"] and not bpy.data.libraries
    proof.update({"reopened_geometry":after,"reopened_trace":sight,"protected_geometry_identity_passed":retained,
                  "reopened_outside_control_sha256":outside,"unmodified_terrain_triangles_and_material_indices_match":same_unmodified,
                  "saved_section_controls":cross_sections(scene,plan),"external_blender_links":len(bpy.data.libraries),"passed":passed})
    write(NOTE,proof)
    print("West ground",{k:v for k,v in after.items() if k not in {"east_step_samples","material_bindings"}},flush=True)
    print("West visibility",{k:v for k,v in sight.items() if k!="rays"},"actual local archive",retained,"passed",passed,flush=True)
    if not passed:
        raise ValueError("西门实际保存重开未通过当前可见与承托检查")


if __name__=="__main__":
    mode=sys.argv[sys.argv.index("--")+1]
    {"build":stage,"verify":verify}[mode](bpy.context.scene)

"""Fit the approved photograph-based 586 bust to its independent existing pedestal."""
from pathlib import Path
import hashlib

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parent
ASSET="Tripo原始/伍沾德像.glb"
HASH="14616692f7c2ea0f754f5f26740c9969eadf54ff8f02f33c55b83ad70544f65d"


def install(b):
    path=ROOT/ASSET
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    if sha!=HASH:
        raise ValueError("Unexpected base model for the 伍沾德 memorial")
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    imported=[o for o in bpy.data.objects if o not in before]
    trial=[o for o in imported if o.type=="MESH"]
    if len(trial)!=1:
        raise ValueError("Expected a single edited sculpture")
    sculpt=trial[0]
    ab=bmesh.new()
    ab.from_mesh(sculpt.data)
    ab.transform(sculpt.matrix_world)
    raw_count=(len(ab.verts),len(ab.faces))
    lower,upper=([f(v.co[k] for v in ab.verts) for k in range(3)] for f in (min,max))
    centerx,centery=(upper[0]+lower[0])/2,(upper[1]+lower[1])/2
    sizes=(.830,.496,.638)
    scale=(sizes[0]/(upper[1]-lower[1]),sizes[1]/(upper[0]-lower[0]),sizes[2]/(upper[2]-lower[2]))
    # Source's +X points toward the front. New frame looks out of the actual east entrance.
    for v in ab.verts:
        x,y,z=v.co
        v.co=Vector(((y-centery)*scale[0],(centerx-x)*scale[1],(z-lower[2])*scale[2]))
    candidates=[]
    for side in (-1,1):
        zmin=min((v.co.z for v in ab.verts if side*v.co.x>.262 and abs(v.co.y)<.213),default=.055)
        candidates.append(zmin)
    cut=max(candidates)+.003
    if not .001<cut<.047:
        raise ValueError(f"Correct support requires a bigger trim than allowed: {candidates}")
    geom=list(ab.verts)+list(ab.edges)+list(ab.faces)
    bmesh.ops.bisect_plane(ab,geom=geom,dist=.000022,plane_co=(0,0,cut),
                         plane_no=(0,0,1),clear_inner=True)
    boundary=[e for e in ab.edges if e.is_boundary]
    if boundary:
        bmesh.ops.holes_fill(ab,edges=boundary,sides=0)
    surplus={f for e in ab.edges if len(e.link_faces)>2 for f in e.link_faces
             if f.calc_area()<1.e-7 and sum(len(i.link_faces)==1 for i in f.edges)>=2}
    if surplus:
        bmesh.ops.delete(ab,geom=list(surplus),context="FACES_ONLY")
        empty=[e for e in ab.edges if not e.link_faces]
        if empty:
            bmesh.ops.delete(ab,geom=empty,context="EDGES")
    if any(len(e.link_faces)!=2 for e in ab.edges):
        raise ValueError("Edited lower contour is not closed")
    bmesh.ops.recalc_face_normals(ab,faces=list(ab.faces))
    for v in ab.verts:
        v.co.z-=cut
    for f in ab.faces:
        f.smooth=len(f.verts)==3
    final=(len(ab.verts),len(ab.faces))
    edited=bpy.data.meshes.new("伍沾德照片重建闭合雕件")
    ab.to_mesh(edited)
    ab.free()
    for o in imported:
        m=o.data if o.type=="MESH" else None
        bpy.data.objects.remove(o,do_unlink=True)
        if m is not None and not m.users:
            bpy.data.meshes.remove(m)
    out=bpy.data.objects.new("伍沾德纪念半身像（照片拟合白模）",edited)
    b.groups["L1"].objects.link(out)
    v=b.model["design_representation"]["bust_mount"]
    x,y,z=v["position_in_local_frame_m"]
    out.location=b.world((x,y,z-.0018))
    out.rotation_euler=Matrix((b.U,b.V,b.Z)).transposed().to_euler()
    edited.materials.append(b.mats["sculpture"])
    b.tags(out,"wu-memorial-bust","sculpture","photo_estimated",["WZ-08","WZ-21","WZ-23"],"L1","L1","obstacle","L1-FOYER")
    out["asset_origin_sha256"]=sha
    out["selected_template_faces"]=final[1]
    out["caption_translation"]="Wu Zhan De Memorial Bust"
    b.mesh["wu-memorial-bust"]=out
    # The pedestal remains independent, in the same collection as the actual plant fixture.
    for row in b.model["rooms"]:
        if row["id"]=="L1-FOYER":
            row["fixture_ids"]=list(dict.fromkeys([*row["fixture_ids"],"wu-memorial-bust"]))
    v.update({"asset":ASSET,"sha256":sha,"orientation_transform":"Raw +X becomes -Y in the building-local frame",
              "pre_trim_counts":raw_count,"post_trim_counts":final,"aligning_trim_m":cut,
              "original_elbow_min_m":candidates,"geometry_with_pedestal_overlap_m":.0018,
              "actual_height_m":sizes[2]-cut,"plate_support_role":"real ceramic-stone display geometry",
              "visible_front_photo":"WZ-21","unseen_rear_state":"inferred_by_image_reconstruction"})
    b.model["input_sha256"][ASSET]=sha

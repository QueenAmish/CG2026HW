"""Reopen the fixed R10, audit its shore display revision, and make local previews."""

from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
R10 = HERE.parents[1]/"M3-松园湖精修R10"/"松园湖_实景样板R10.blend"
WORK = HERE/"取证暂存"
sys.path.insert(0,str(HERE))
from shore_refine import BED, LEGACY, REFERENCE, SITE_REPAIR, WATER, Shore, active_ground, apply, identify, tree, water_state, z_at


PIXELS = [(740,322),(755,320),(800,319),(825,323),(837,319),(850,322),
          (865,331),(880,339),(895,348),(910,354),(925,363),(940,371),(948,376)]
POSES = {
    "北岸回折": ((280.4,378.9,17.2),(257.9,392.5,8.97),31.0),
    "东岸水脚": ((289.5,369.9,11.45),(302.0,362.2,8.97),32.0),
    "亭西软岸": ((273.7,348.3,12.35),(284.2,338.0,8.96),31.0),
}


def file_hash(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def mesh_hash(obj):
    value=sha256()
    for source,field,width,kind in (
        (obj.data.vertices,"co",3,np.float32),(obj.data.loops,"vertex_index",1,np.int32),
        (obj.data.polygons,"loop_total",1,np.int32),
    ):
        data=np.empty(len(source)*width,kind)
        source.foreach_get(field,data)
        value.update(data.tobytes())
    value.update(np.asarray(obj.matrix_world,np.float32).tobytes())
    return value.hexdigest()


def all_meshes(scene):
    return {identify(o):o for o in scene.objects if o.type=="MESH"}


def camera_rays(scene):
    camera=bpy.data.objects["16_善思堂湖岸俯视"]
    scene.render.resolution_x,scene.render.resolution_y=1344,840
    frame=sorted(camera.data.view_frame(scene=scene),key=lambda v:v.y)
    a,b=sorted(frame[:2],key=lambda v:v.x)
    c,d=sorted(frame[2:],key=lambda v:v.x)
    deps=bpy.context.evaluated_depsgraph_get()
    result=[]
    for x,y in PIXELS:
        for off in (-2,0,2):
            vector=c.lerp(d,x/1344).lerp(a.lerp(b,x/1344),(y+off)/840)
            direction=(camera.matrix_world.to_3x3()@vector).normalized()
            hit,p,n,_,o,_=scene.ray_cast(deps,camera.matrix_world.translation,direction,distance=180)
            result.append({"pixel":[x,y+off],"hit":identify(o) if hit else None,
                           "world_xyz":list(p) if hit else None,
                           "surface_normal_z":float(n.z) if hit else None})
    return result


def terrace_pts(scene):
    obj=all_meshes(scene)["R10.GARDEN.pavilion.terrace.body"]
    data=np.asarray([list(obj.matrix_world@v.co) for v in obj.data.vertices]).reshape(8,80,3)
    rings=data[[1,3,5,7]]
    points=[]
    for j in range(3):
        outer,inner=rings[j],rings[j+1].copy()
        inner[:,2]=outer[:,2]
        for i in range(9,58):
            for t in (.07,.28,.50,.72,.93):
                a,b=(1-t)*outer[i]+t*outer[i+1],(1-t)*inner[i]+t*inner[i+1]
                points.extend((1-w)*a+w*b for w in (.05,.22,.41,.60,.79,.95))
    return points


def support(scene,repair):
    by=all_meshes(scene)
    shore=Shore()
    z=repair["water_display_z_m"]
    original_bottom=tree([by[BED]])
    active=tree([active_ground(by)])
    stone={}
    for label,ranges,height,interval in (("north",(71.1,150.4),.77,2.10),
                                         ("south",(208.42,229.9),.64,1.85)):
        body=tree([by[f"R11.SHORE.{label}.retaining-body"]])
        cap=tree([by[f"R11.SHORE.{label}.stone-coping"]])
        head=[]
        foot=[]
        piston=[]
        for m in shore.stations(ranges[0]+.24,ranges[1]-.28,.44):
            inner=shore.offset(m,-.152)
            hit=body.ray_cast((*inner,7.3),(0,0,1),3.4)[0]
            datum=z_at(original_bottom,inner)
            foot.append(abs(hit.z-datum) if hit is not None and datum is not None else None)
            shore_ref=shore.raw(m)
            first=z_at(body,shore_ref)
            head.append(first is not None and first>z+.15)
        for m in shore.stations(ranges[0]+.17,ranges[1]-.17,interval):
            witness=shore.offset(m,.169,rounded=False)
            # Coping joints are narrow, and the saved post seat spans the two neighboring stones.
            reads=[z_at(cap,shore.offset(m+off,.169,rounded=False)) for off in (-.044,0,.044)]
            measured=[q for q in reads if q is not None]
            piston.append(min(abs(z+.310-q) for q in measured) if measured else None)
        stone[label]={
            "water_edge_samples":len(head),"water_edge_misses":head.count(False),
            "bed_foot_samples":len(foot),"bed_foot_misses":foot.count(None),
            "maximum_bed_to_foot_deviation_m":max((v for v in foot if v is not None),default=None),
            "coping_post_seats":len(piston),"coping_post_seat_misses":piston.count(None),
            "maximum_coping_post_seat_delta_m":max((v for v in piston if v is not None),default=None),
        }
    top_new=tree([by[code] for code in repair["new_components"]])
    pavilion=terrace_pts(scene)
    buried=0
    for p in pavilion:
        upper=z_at(top_new,p[:2])
        buried+=upper is not None and upper>p[2]+.002
    walking=tree([by["R10.GARDEN.shore.north.retaining_tread"]])
    assessed=0
    obstructed=0
    for m in shore.stations(71.21,132.88,.31):
        for off in (.79,1.20,1.58):
            p=shore.offset(m,off,rounded=False)
            walkway=z_at(walking,p)
            if walkway is None:
                continue
            assessed+=1
            new_surface=z_at(top_new,p)
            obstructed+=new_surface is not None and new_surface>walkway+.016
    soft=tree([by["R11.SHORE.soft.closed-banks"]])
    existing_beaches=tree([
        active_ground(by),by[SITE_REPAIR],by["R10.GARDEN.pavilion.terrace.wet_toe"],
        by["R10.GARDEN.pavilion.terrace.body"],by["R10.GARDEN.shore.north.retaining_tread"],
        by["R11.SHORE.north.retaining-body"],by["R11.SHORE.south.retaining-body"],
    ])
    soft_test=[]
    for name,a,b in repair["soft_bank_station_spans_m"]:
        for m in shore.stations(a+.07,b-.07,.235):
            p=shore.raw(m)
            face=z_at(soft,p)
            if face is not None and face>=z-.004:
                soft_test.append((m,"new-shore-mesh",0.0))
                continue
            for offset in (0,.008,.015,.025):
                witness=shore.offset(m,offset,rounded=False)
                adjacent=z_at(existing_beaches,witness)
                if adjacent is not None and adjacent>=z-.004:
                    soft_test.append((m,"existing-land-or-adjacent-stone",offset))
                    break
            else:
                soft_test.append((m,None,None))
    return {
        "stone":stone,"original_tread_samples":len(pavilion),"tread_coverage_hits":buried,
        "northern_walk_samples":assessed,"northern_walk_coverage_hits":obstructed,
        "soft_contact_total":len(soft_test),
        "soft_direct_new_body_contacts":sum(label=="new-shore-mesh" for _,label,_ in soft_test),
        "soft_adjacent_terrain_or_stone_contacts":sum(label=="existing-land-or-adjacent-stone" for _,label,_ in soft_test),
        "soft_largest_offset_to_contact_m":max((offset for _,_,offset in soft_test if offset is not None),default=None),
        "soft_contact_gaps":[round(m,3) for m,label,_ in soft_test if label is None],
    }


def overview(scene,quick=False,names=None):
    render=scene.render
    render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=9 if quick else 14
    scene.cycles.use_denoising=True
    render.threads_mode="FIXED"
    render.threads=3
    render.resolution_x,render.resolution_y=(752,470) if quick else (896,560)
    render.resolution_percentage=100
    for obj in scene.objects:
        if obj.type=="MESH" and obj.get("part_id","").endswith(("000274","000278")):
            obj.hide_render=True
    camera=bpy.data.objects.new("R11 shore checking lens",bpy.data.cameras.new("R11 shore checking lens"))
    scene.collection.objects.link(camera)
    camera.data.clip_end=400
    views = names or (("俯瞰16","亭西软岸") if quick else ("俯瞰16",*POSES))
    for name in views:
        if name=="俯瞰16":
            scene.camera=bpy.data.objects["16_善思堂湖岸俯视"]
        else:
            eye,aim,lens=POSES[name]
            camera.location=eye
            camera.rotation_euler=(Vector(aim)-camera.location).to_track_quat("-Z","Y").to_euler()
            camera.data.lens=lens
            scene.camera=camera
        render.filepath=str(WORK/f"岸线_{name}.png")
        bpy.ops.render.render(write_still=True)


def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    source=file_hash(R10)
    if source!=REFERENCE["source_scene_sha256"]:
        raise RuntimeError("Unexpected R10 baseline")
    bpy.ops.wm.open_mainfile(filepath=str(R10))
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    old_rays=camera_rays(scene)
    old=all_meshes(scene)
    starting_hash={name:mesh_hash(obj) for name,obj in old.items() if name.startswith((
        "R10.GARDEN.pavilion.","R10.GARDEN.shore.north.retaining_tread",
        "R10.GARDEN.shore.north.west_access_treads","lake.arc.",
    ))}
    completed=apply(scene)
    init=water_state(old[WATER])
    WORK.mkdir(exist_ok=True)
    if "--reopen" in args:
        copy=WORK/"岸线独立复核.blend"
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(copy),compress=True,relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(copy))
        scene=bpy.context.scene
        bpy.context.view_layer.update()
        completed["independent_saved_sha256"]=file_hash(copy)
    objects=all_meshes(scene)
    completed["source_sha256_after"]=file_hash(R10)
    completed["protected_mesh_fingerprints_match"]=all(mesh_hash(objects[name])==value for name,value in starting_hash.items())
    completed["water_reopened_same_shape_and_rim"]=water_state(objects[WATER])==init
    result=support(scene,completed)
    completed["support_review"]=result
    new_rays=camera_rays(scene)
    former=[i for i,r in enumerate(old_rays) if r["hit"]==LEGACY and r["surface_normal_z"]<.58]
    repaired=sum((new_rays[i]["surface_normal_z"] or 0)>.60 for i in former)
    completed["black_edge_rays"]={"original_steep_face_hits":len(former),
                                  "old_steep_face_rays_reaching_normal_z_over_point_60":repaired,
                                  "original":old_rays,"reopened":new_rays}
    completed["cameras"]=POSES
    (HERE/"湖岸保存版回读.json").write_text(json.dumps(completed,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SHORE SUPPORT",result,"black",len(former),repaired,flush=True)
    if not completed["water_reopened_same_shape_and_rim"] or not completed["protected_mesh_fingerprints_match"]:
        raise RuntimeError("Water data, pavilion, house or primary path changed")
    if (result["tread_coverage_hits"] or result["northern_walk_coverage_hits"] or result["soft_contact_gaps"]
        or any(row["water_edge_misses"] or row["bed_foot_misses"] or row["coping_post_seat_misses"]
               or row["maximum_bed_to_foot_deviation_m"]>.03 for row in result["stone"].values())):
        raise RuntimeError("Shore footing, soft bank closure or walking envelope needs recheck")
    if "--preview" in args:
        overview(scene,"--quick" in args)


if __name__=="__main__":
    main()

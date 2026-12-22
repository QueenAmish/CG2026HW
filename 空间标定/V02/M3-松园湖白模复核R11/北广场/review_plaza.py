"""Verify R11 forecourt geometry, interface landings, and a narrowly framed white review."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inspect_plaza import AREA, MOTHER, R09, digest, ground, hit, read, tree, triangles, vertices, write
from plaza_repair import CONTEXT_ID, apply


def crop_report(xyz,tri,codes,name):
    a,b,c,d=AREA
    coords=xyz[tri,:2]
    keep=((coords[:,:,0].max(1)>=a)&(coords[:,:,0].min(1)<=c)&(coords[:,:,1].max(1)>=b)&(coords[:,:,1].min(1)<=d))
    indexes,mapback=np.unique(tri[keep].ravel(),return_inverse=True)
    np.savez_compressed(HERE/"取证暂存"/name,vertices=xyz[indexes],faces=mapback.reshape(-1,3),codes=codes[keep])


def foot_and_seam(scene,after,extension):
    old_gym=read(R09/"装配记录/000277.json")
    anchors=[]
    for row in old_gym["site_contacts"]:
        text=row["id"]
        if text not in {"south_approach","southwest","southeast","northwest","northeast","north_shoe","east_shoe","west_shoe"}:
            continue
        x,y,expected=row["xyz"]
        landed=hit(after if y<434 else extension,(x,y))
        anchors.append({"id":text,"xyz_m":row["xyz"],"new_ground_m":None if not landed else landed[0],
                        "error_m":None if not landed else landed[0]-expected})
    fold=[]
    for x in np.linspace(369.09,481.92,98):
        a,b=hit(after,(x,433.999)),hit(extension,(x,434.001))
        fold.append({"x_m":float(x),"delta_m":None if a is None or b is None else b[0]-a[0]})
    return anchors,fold


def terrain_regression(before,after,source_codes,result_codes):
    source=[]
    for x in np.linspace(370.71,471.96,82):
        for y in np.linspace(356.1,405.2,47):
            a,b=hit(before,(x,y)),hit(after,(x,y))
            if a is None or b is None:
                if a is not b:
                    source.append({"xy_m":[float(x),float(y)],"dropout":True})
                continue
            row={"xy_m":[float(x),float(y)],"z_delta_m":b[0]-a[0],"code_before":int(source_codes[a[1]]),
                 "code_after":int(result_codes[b[1]])}
            source.append(row)
    max_shift=max(abs(row["z_delta_m"]) for row in source if "z_delta_m" in row)
    missing=sum("dropout" in row for row in source)
    locked=[r for r in source if r.get("code_before") in {2,9,201,202,203,204}]
    wrong_road=sum(r["code_after"]!=r["code_before"] for r in locked)
    return {"samples":len(source),"ground_height_max_difference_m":max_shift,"dropouts":missing,"protected_road_sample_count":len(locked),
            "protected_road_sample_changes":wrong_road,
            "changed_class_witnesses":[r for r in source if r.get("code_before")==None or r["code_before"]!=r["code_after"]]}


def witnesses(scene, width, subfolder):
    cam_collection=bpy.data.collections.new("白模预审取景")
    scene.collection.children.link(cam_collection)
    job={"北广场_东西接续白模":((361.0,391.0,23.9),(425.,390.,15.15),22.),
         "新体育馆_南阶与草床白模":((421.1,379.7,16.7),(419.0,411.0,15.2),23.)}
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=width
    scene.render.resolution_y=round(width*.65)
    scene.render.resolution_percentage=100
    # Geometry-only courtyard review. Keep the two actual exteriors and their surface context.
    allowed={"R10/SITE/GROUND",CONTEXT_ID}
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        belong=obj.get("part_id","")[-6:]
        exterior=any(c.name.startswith(("Exterior_000277","Exterior_000278")) for c in obj.users_collection)
        surface=obj.get("component_id") in allowed
        if surface or (belong in {"000277","000278"} and (exterior or not any("Interior" in c.name for c in obj.users_collection))):
            continue
        obj.hide_render=True
        obj.hide_viewport=True
    shade=scene.display.shading
    shade.light="STUDIO"
    shade.color_type="SINGLE"
    shade.single_color=(.78,.79,.80)
    shade.show_cavity=True
    shade.show_shadows=True
    shade.cavity_type="WORLD"
    shade.background_type="WORLD"
    folder=HERE/subfolder
    folder.mkdir(exist_ok=True)
    images=[]
    for name,(point,target,lens) in job.items():
        data=bpy.data.cameras.new(name)
        data.lens=lens
        cam=bpy.data.objects.new(name,data)
        cam_collection.objects.link(cam)
        cam.location=point
        cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.camera=cam
        outfile=folder/(name+".png")
        scene.render.filepath=str(outfile)
        bpy.ops.render.render(write_still=True)
        images.append({"file":outfile.relative_to(HERE).as_posix(),"sha256":digest(outfile),"world_eye_m":point,"world_target_m":target,"mode":"single color Workbench"})
    return images


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--source",type=Path,default=MOTHER)
    args.add_argument("--white-preview",action="store_true")
    args.add_argument("--width",type=int,default=840)
    args.add_argument("--report-name",default="北广场保存版复验.json")
    args.add_argument("--preview-folder",default="预览")
    opts=args.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    stamp=digest(opts.source)
    bpy.ops.wm.open_mainfile(filepath=str(opts.source),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    _,co,tri,codes=ground(scene)
    base=tree(co,tri)
    result=apply(scene)
    assert apply(scene)==result
    _,latest,updated,new_codes=ground(scene)
    after=tree(latest,updated)
    note=next(o for o in scene.objects if o.get("component_id")==CONTEXT_ID)
    extension=tree(vertices(note),triangles(note))
    anchors,seam=foot_and_seam(scene,after,extension)
    geometry=terrain_regression(base,after,codes,new_codes)
    exact=np.array_equal(co,latest[:len(co)])
    anchor_fail=sum(r["error_m"] is None or abs(r["error_m"])>.03 for r in anchors)
    seam_fail=sum(r["delta_m"] is None or abs(r["delta_m"])>.015 for r in seam)
    max_border=max(abs(r["delta_m"]) for r in seam if r["delta_m"] is not None)
    data={"passed":bool(exact and not anchor_fail and not seam_fail and geometry["ground_height_max_difference_m"]<.004 and
                        not geometry["protected_road_sample_changes"] and not geometry["dropouts"]),
          "source_sha256":stamp,"source_read_only":stamp==digest(opts.source),"plaza_script_sha256":digest(HERE/"plaza_repair.py"),
          "assembly":result,"all_original_ground_vertices_equal":bool(exact),"gym_authored_contacts":anchors,
          "gym_contact_failures":anchor_fail,"north_tile_seam_points":seam,"north_tile_seam_max_m":max_border,"north_tile_seam_failures":seam_fail,
          "main_surface_verification":geometry}
    crop_report(latest,updated,new_codes,"R11实际广场三角面.npz")
    outfile=HERE/opts.report_name
    write(outfile,data)
    print("R11 north plaza",data["passed"],"seam",seam_fail,max_border,"ground",geometry["ground_height_max_difference_m"],
          "dropouts",geometry["dropouts"],"protected",geometry["protected_road_sample_changes"],"contacts",anchor_fail,flush=True)
    if anchor_fail or seam_fail:
        print(anchors,[r for r in seam if r["delta_m"] is None or abs(r["delta_m"])>.015],flush=True)
    if opts.white_preview:
        data["white_preview"]=witnesses(scene,opts.width,opts.preview_folder)
        write(outfile,data)
    if not data["passed"]:
        raise RuntimeError("北广场边界或脚点需复验。")


if __name__=="__main__":
    main()

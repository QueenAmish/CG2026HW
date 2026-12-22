"""Render the corrected 73 camera and the site's longitudinal documentary comparison."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from grate_verify import OUTPUT, load
from road_detail import Support
from render_detail import camera
from survey_r12 import HERE, digest


def main():
    scene=load(OUTPUT)
    place=HERE/"格栅复核近景"
    place.mkdir(exist_ok=True)
    scene["照明 · 00 时段"]=0
    scene.update_tag()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.cycles.device="CPU"
    scene.cycles.samples=9
    scene.cycles.adaptive_threshold=.032
    scene.cycles.adaptive_min_samples=6
    scene.render.use_persistent_data=True
    scene.render.resolution_x=944
    scene.render.resolution_y=590
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    scene.view_settings.exposure=.12

    subject=scene.objects["73_雨箅与石框"]
    support=Support(scene)
    a=(407.,383.2)
    b=(376.,383.2)
    a_z=support.tap(np.array(a))[0]
    b_z=support.tap(np.array(b))[0]
    p=(*a,a_z+1.55)
    q=(*b,b_z+.90)
    wide=camera(scene,p,q,32.,"北广场沿实拍动线")
    record={}
    for eye,label in ((subject,"73_雨箅直缝"),(wide,"71_沿广场活动动线")):
        scene.camera=eye
        path=place/(label+".png")
        scene.render.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        record[label]={"eye_xyz_m":list(eye.location),"rotation_xyz_rad":list(eye.rotation_euler),"lens_mm":eye.data.lens,
                       "relative_file":path.relative_to(HERE).as_posix(),"sha256":digest(path)}
        if eye==wide:
            record[label]["aim_xyz_m"]=list(q)
        print("R12 GRATE RENDER",label,record[label],flush=True)
    (place/"近景复核机位.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()

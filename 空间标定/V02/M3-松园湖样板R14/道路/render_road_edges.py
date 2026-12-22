"""Render only the wedge and the two court-side cut seams."""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector


sys.path.insert(0,str(Path(__file__).resolve().parent))
from render_r14 import setup
from read_road_edges import COPY, HERE
from read_r13 import sha, write
from verify_road_edges import OUT
from verify_r14 import load


VIEWS={
    "85":((368.64,397.65,9.75252197265625),(371.40,421.5,8.51938705444336),31.),
    "西接":((374.60,499.55,10.02),(376.30,514.60,7.42),36.),
    "东接":((484.41,499.62,10.81),(495.45,501.08,8.56),33.),
}


def view(scene,name,data):
    eye,target,lens=data
    camera=bpy.data.cameras.new("R14 接头试读 "+name)
    camera.lens=lens
    camera.sensor_width=36.
    camera.clip_end=90.
    obj=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(obj)
    obj.location=eye
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=obj


def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before",action="store_true")
    parser.add_argument("--finish-planting-for-preview",action="store_true")
    a=parser.parse_args(args)
    stage="改前" if a.before else "改后"
    model=COPY if a.before else OUT
    scene=load(model)
    plant_fix=None
    if a.finish_planting_for_preview:
        sys.path.insert(0,str(HERE.parent))
        import project_r14
        import planting_clearance
        plant_fix=planting_clearance.apply(scene)
    out=HERE/"收边短图"
    out.mkdir(exist_ok=True)
    report={}
    for key,data in VIEWS.items():
        mode="pbr" if key=="85" else "clay"
        setup(scene,mode)
        scene.render.resolution_x=832
        scene.render.resolution_y=520
        view(scene,key,data)
        filename=out/(key+"_"+stage+".png")
        scene.render.filepath=str(filename)
        bpy.ops.render.render(write_still=True)
        report[filename.name]={"eye":data[0],"target":data[1],"lens_mm":data[2],"sha256":sha(filename),
                              "short_grass_screen_in_this_preview":plant_fix is not None}
        write(out/(stage+"_机位.json"),report)
        print("R14 EDGE SHOT",filename.name,flush=True)


if __name__=="__main__":
    main()

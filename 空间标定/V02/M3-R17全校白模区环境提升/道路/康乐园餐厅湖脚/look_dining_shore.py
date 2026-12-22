"""CPU still comparison of the registered W08 camera and actual second bridge-foot position."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_candidates import CANDIDATES
from capture_dining_shore import appearance
from dining_shore_data import FROZEN,GARDEN,HERE,POSE,cid,read,sha,write,xy


def bridge_eye(scene):
    coords=next(r["geometry_local"]["coordinates"] for r in read(FROZEN)["roads"]
                if r["osm_id"]=="way/301319408")
    points=[Vector(v) for v in coords]
    path=points[0].lerp(points[-1],.58)
    obj=next(o for o in scene.objects if cid(o)=="CAMPUS/R17/BRIDGE/WESTLAKE/BODY")
    matrix=obj.matrix_world
    bvh=BVHTree.FromPolygons([matrix@v.co for v in obj.data.vertices],
                             [tuple(p.vertices) for p in obj.data.polygons])
    options=[path,points[0].lerp(points[-1],.48),points[0].lerp(points[-1],.64)]
    for p in options:
        hit,*_=bvh.ray_cast(Vector((p.x,p.y,18.)),Vector((0,0,-1)),7.)
        if hit:
            return Vector((p.x,p.y,hit.z+1.57)),Vector((*xy(12.78,13.22),12.62))
    raise ValueError("第二站位没有命中原桥面")


def light(scene):
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=9
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_percentage=100
    scene.render.resolution_x=844
    scene.render.resolution_y=528
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.world=bpy.data.worlds.new("园西湖 · 斜向漫射天光")
    scene.world.use_nodes=True
    t=scene.world.node_tree
    sky=t.nodes.new("ShaderNodeTexSky")
    sky.sky_type="HOSEK_WILKIE"
    sky.sun_direction=(-.53,.40,.745)
    t.links.new(sky.outputs["Color"],t.nodes.get("Background").inputs["Color"])
    t.nodes.get("Background").inputs["Strength"].default_value=.66
    sun=bpy.data.lights.new("桥侧散射日光","SUN")
    sun.energy=1.65
    sun.angle=radians(16)
    obj=bpy.data.objects.new("桥侧散射日光",sun)
    obj.rotation_euler=(radians(-28),radians(-31),radians(18))
    scene.collection.objects.link(obj)
    camera=bpy.data.cameras.new("W08固定站位")
    camera.sensor_width=36.
    camera.clip_end=500.
    ob=bpy.data.objects.new("W08固定站位",camera)
    scene.collection.objects.link(ob)
    scene.camera=ob
    return ob


def main(mode,shots):
    file=GARDEN if mode=="baseline" else CANDIDATES[mode]
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if mode=="baseline":
        appearance(scene,interior=True)
    cam=light(scene)
    data={}
    stem=HERE/"候选静态核图"/mode
    stem.mkdir(parents=True,exist_ok=True)
    for title in shots:
        if title=="W08":
            source=read(POSE)
            cam.matrix_world=Matrix(source["projection"])
            cam.data.lens=source["lens"]
        else:
            eye,aim=bridge_eye(scene)
            cam.location=eye
            cam.rotation_euler=(aim-eye).to_track_quat("-Z","Y").to_euler()
            cam.data.lens=42.
        scene.view_layers[0].update()
        data[title]={"matrix":[list(v) for v in cam.matrix_world],"lens":cam.data.lens}
        scene.render.filepath=str(stem/(title+".png"))
        bpy.ops.render.render(write_still=True)
    write(stem/"站位与原件.json",{"file":file.name,"SHA256":sha(file),"width":844,"height":528,"positions":data})


if __name__=="__main__":
    mode,*views=sys.argv[sys.argv.index("--")+1:]
    main(mode,views or ["W08","石桥北端看湖柱"])

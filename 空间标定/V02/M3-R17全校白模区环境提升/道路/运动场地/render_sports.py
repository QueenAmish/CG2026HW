"""Low-cost static viewpoints from selected signed environment, sports patch, and two site neighbors."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sports_common import HERE, LAND, PBR, R17, SMALL, WHITE, put, read, sha


SHOTS={
    "英东田径场":((427,-92,42),(351,-186,14.8),33.5),
    "英东网球与排球":((431,-124,27),(383,-69,15.1),37),
    "西大球场":((-167,-103,51),(-258,-189,13.3),32),
    "英东体育区顶视":((367,-143,246),(367,-143,13.9),"top-east"),
    "西大球场顶视":((-255,-188,190),(-255,-188,12.7),"top-west"),
    "网球近景":((416,-115,18.1),(390,-84,15.1),31),
    "西大球场人眼":((-297,-166,15.02),(-236,-194,13.65),36),
    "E02原站位":((302,-20,18.63),(315,-69,20),35),
    "E02地表上人眼":((302,-20,18.63),(315,-69,20),35),
    "英东田径场人眼":((404,-153,17.3),(351,-191,15.6),36),
    "网球四场顶视":((386,-80,170),(386,-80,14.5),"top-tennis"),
}

E02=R17/"预审/白模机位/east_lake_hill/回读.json"


def simple(name,base,roughness=.73):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*base,1)
    m.use_nodes=True
    n=m.node_tree.nodes.get("Principled BSDF")
    n.inputs["Base Color"].default_value=(*base,1)
    n.inputs["Roughness"].default_value=roughness
    return m


def environment(scene,gray,shots):
    east=any(not name.startswith("西") for name in shots)
    west=any(name.startswith("西") for name in shots)
    grid=([(0,-1),(1,-1),(1,-2),(1,0),(2,-1)] if east else [])
    grid.extend([(-1,-1),(-2,-1),(-1,-2),(-2,-2)] if west else [])
    wanted={
        f"CAMPUS/TERRAIN/{col}/{row}/{layer}" for col,row in grid
        for layer in ("0","1")
    }
    index=read(R17/"工作/环境构件索引.json.gz")
    names={r["name"] for r in index if r["id"] in wanted}
    with bpy.data.libraries.load(str(LAND),link=False) as (source,target):
        target.objects=[n for n in source.objects if n in names]
    context=bpy.data.collections.new("图解 · 已签名相邻地形")
    scene.collection.children.link(context)
    for obj in target.objects:
        context.objects.link(obj)
    if gray:
        gray_m=simple("周边地形中性灰",(.32,.34,.32))
        for obj in context.objects:
            for slot in obj.material_slots:
                slot.material=gray_m
    external=[]
    for identity in (["000001"] if east else [])+(["000272","000296"] if west else []):
        library=R17/"装配/实网格"/(identity+".blend")
        with bpy.data.libraries.load(str(library),link=False) as (saved,loaded):
            keys=(f"R17_Out_{identity}",f"Exterior_{identity}")
            key=next((key for key in keys if key in saved.collections),None)
            loaded.collections=[key] if key else []
        if loaded.collections:
            context.children.link(loaded.collections[0])
            external.append(identity)
    return {"terrain_tiles":len(target.objects),"actual_building_exteriors":external}


def setup(scene):
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=10
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=5
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=800
    scene.render.resolution_y=520
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.world=bpy.data.worlds.new("静态校核光")
    scene.world.use_nodes=True
    sky=scene.world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type="HOSEK_WILKIE"
    sky.sun_direction=(.31,-.37,.88)
    background=scene.world.node_tree.nodes.get("Background")
    scene.world.node_tree.links.new(sky.outputs["Color"],background.inputs["Color"])
    background.inputs["Strength"].default_value=.55
    sun=bpy.data.lights.new("午后面光","SUN")
    sun.energy=2.1
    sun.angle=radians(9)
    o=bpy.data.objects.new("午后面光",sun)
    scene.collection.objects.link(o)
    o.rotation_euler=(radians(32),radians(-25),radians(-31))
    camera=bpy.data.cameras.new("签名看片方向")
    camera.clip_end=900
    obj=bpy.data.objects.new("签名看片方向",camera)
    scene.collection.objects.link(obj)
    scene.camera=obj


def ground_height(scene,x,y):
    tree=bpy.context.evaluated_depsgraph_get()
    hit,at,_,_,_,_=scene.ray_cast(tree,Vector((x,y,77)),Vector((0,0,-1)),distance=110)
    if not hit:
        raise ValueError(f"镜头脚点无实际地表 {(x,y)}")
    return at.z


def main(stage,shots):
    source={"原图":SMALL,"白模":WHITE,"材质":PBR}[stage]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene=bpy.context.scene
    context=environment(scene,stage!="材质",shots)
    print("SPORTS_STATIC_CONTEXT",context,flush=True)
    setup(scene)
    directory=HERE/"复核图"/stage
    directory.mkdir(parents=True,exist_ok=True)
    measured={}
    for name in shots:
        loc,target,lens=SHOTS[name]
        camera=scene.camera
        camera.location=loc
        camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        is_top=isinstance(lens,str)
        camera.data.type="ORTHO" if is_top else "PERSP"
        if is_top:
            camera.rotation_euler=(0,0,0)
            camera.data.ortho_scale={"top-east":278,"top-west":201,"top-tennis":111}[lens]
            scene.render.resolution_y=695
        else:
            camera.data.lens=lens
            scene.render.resolution_y=520
        if name.startswith("E02"):
            camera.matrix_world=Matrix(read(E02)["images"]["E02"]["matrix"])
        if name in {"E02地表上人眼","E02原站位","英东田径场人眼","西大球场人眼","网球近景"}:
            scene.view_layers[0].update()
            z=ground_height(scene,loc[0],loc[1])
            measured[name]={"signed_ground_z":z,"original_eye_z":loc[2]}
            if name in {"E02地表上人眼","英东田径场人眼","西大球场人眼"}:
                camera.location.z=z+1.62
                measured[name]["rendered_eye_z"]=z+1.62
        scene.render.filepath=str(directory/(name+".png"))
        bpy.ops.render.render(write_still=True)
    put(directory/"站位与来源.json",{"scene_sha256":sha(source),"context":context,
                                "eye_aim_lens":{n:SHOTS[n] for n in shots},
                                "eye_level_check":measured,
                                "original_station":str(E02.relative_to(R17)),"renderer":"CPU Cycles · 3 threads"})


if __name__=="__main__":
    stage,*shots=sys.argv[sys.argv.index("--")+1:]
    main(stage,shots or list(SHOTS))

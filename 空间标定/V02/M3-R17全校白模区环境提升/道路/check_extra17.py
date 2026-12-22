"""Save a disposable R09-based trial and reopen it for the added road geometry."""

from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from views17 import steps

import r17_extra


SAVED = HERE / "R17道路片区白模复核.blend"
PARTS = ("000011","000043","000288","000295")
CAMERAS = ("L06","N01","E03","E04")


def write(path, obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")


def append_reference(scene):
    assets=ROOT/"预审白模库"
    group=bpy.data.collections.new("R17 道路补件独立验收 · 建筑原件")
    scene.collection.children.link(group)
    for code in PARTS:
        target=f"Exterior_{code}"
        with bpy.data.libraries.load(str(assets/(code+".blend")),link=False) as (available,requested):
            if target not in available.collections:
                raise ValueError(f"验收样本缺少外部已验集合 {code}")
            requested.collections=[target]
        group.children.link(requested.collections[0])


def camera(scene, name, it):
    cam=bpy.data.objects.new("独立复验 "+name,bpy.data.cameras.new(name))
    eye, aim=Vector(it["eye"]),Vector(it["aim"])
    cam.location=eye
    cam.rotation_euler=(aim-eye).to_track_quat("-Z","Y").to_euler()
    cam.data.lens=it["lens"]
    cam.data.sensor_width=36.
    cam.data.sensor_fit="HORIZONTAL"
    cam.data.clip_start=.032
    if it["ortho"]:
        cam.data.type="ORTHO"
        cam.data.ortho_scale=it["ortho"]
    scene.collection.objects.link(cam)
    scene.camera=cam


def inherited_display_colors():
    # These are the existing viewport colors, used in memory for proof images only.
    for material in bpy.data.materials:
        if not material.name.startswith("全校 · "):
            continue
        if material.node_tree is None:
            material.use_nodes=True
        nodes=material.node_tree.nodes
        shader=next((node for node in nodes if node.type=="BSDF_PRINCIPLED"),None)
        if shader is not None and not shader.inputs["Base Color"].is_linked:
            shader.inputs["Base Color"].default_value=material.diffuse_color
            shader.inputs["Roughness"].default_value=.83


def stills(scene, selected, use_existing_colors=False):
    folder=HERE/"分区白模静态核图"
    folder.mkdir(exist_ok=True)
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.render.film_transparent=False
    scene.render.resolution_x=792
    scene.render.resolution_y=495
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"
    world=bpy.data.worlds.new("R17 片区白模核图环境")
    if world.node_tree is None:
        world.use_nodes=True
    shader=next(node for node in world.node_tree.nodes if node.type=="BACKGROUND")
    shader.inputs["Color"].default_value=(.69,.76,.86,1.)
    shader.inputs["Strength"].default_value=.41
    scene.world=world
    day=bpy.data.lights.new("静态核图日光","SUN")
    day.energy=2.0
    day.angle=.13
    sun=bpy.data.objects.new(day.name,day)
    scene.collection.objects.link(sun)
    sun.rotation_euler=Vector((-.51,.48,-.72)).to_track_quat("-Z","Y").to_euler()
    proxies=bpy.data.collections.get("全校林荫 · 分枝树冠试配")
    if proxies is not None:
        proxies.hide_render=True
    if use_existing_colors:
        inherited_display_colors()
    views=steps()
    for key in selected:
        camera(scene,key,views[key])
        suffix="_继承显示色" if use_existing_colors else ""
        scene.render.filepath=str(folder/f"{key}_{views[key]['name']}{suffix}.png")
        bpy.ops.render.render(write_still=True)


def foreground_pixels(scene):
    import numpy as np
    from shot_read17 import trace

    it = steps()["N01"]
    camera(scene,"N01",it)
    bpy.context.view_layer.update()
    view = scene.camera.matrix_world.copy()
    eye = view.translation.copy()
    queries, starts, directions, lengths = [], [], [], []
    for col in (605,625,648,680,705,735,765,787):
        for row in (455,460,463,466,470):
            u,v=(col-396)/792.,(247.5-row)/792.
            direction=(view.to_3x3()@Vector((u*36/it["lens"], v*36/it["lens"], -1.))).normalized()
            queries.append(f"N01-{col}-{row}")
            starts.append(list(eye)); directions.append(list(direction)); lengths.append(70.)
    traced=trace(scene,PARTS,queries,(np.array(starts),np.array(directions),np.array(lengths)))
    rows={k:[item|{"triangle":item["triangle"].tolist()} for item in hits] for k,hits in traced.items()}
    write(HERE/"N01前坪右缘像素回读.json",rows)


def main():
    phase,*options=sys.argv[sys.argv.index("--")+1:]
    scene=bpy.context.scene
    if phase=="build":
        append_reference(scene)
        added=r17_extra.apply_geometry(scene)
        bpy.context.view_layer.update()
        state=r17_extra.review_geometry(scene)
        write(HERE/"R17道路片区补件装配回读.json",{"added":added,"review":state})
        if not state["passed"]:
            raise RuntimeError("新增道路或岸缘在试装阶段未通过")
        camera(scene,"N01",steps()["N01"])
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(SAVED),compress=True)
    elif phase=="verify":
        report=r17_extra.review_geometry(scene)
        with SAVED.open("rb") as stream:
            report["reviewed_blend_sha256"]=file_digest(stream,"sha256").hexdigest()
        write(HERE/"R17道路片区补件保存版回读.json",report)
        if not report["passed"]:
            raise RuntimeError("新增道路或岸缘的重开回读未通过")
        if options:
            stills(scene,options)
    elif phase=="colors":
        foreground_pixels(scene)
        stills(scene,options,use_existing_colors=True)
    else:
        raise ValueError(phase)


if __name__=="__main__":
    main()

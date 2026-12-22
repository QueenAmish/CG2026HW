"""Render small reference views of the checked structures and fixed toe joints."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit_previous_issues import FILES, digest
from building_touchups import gym_xy
from verify_touchups import CHECKED


FOOT_CAMERAS={
    "369南阶": ((437.8,376.1,11.8),(418.3,393.1,10.4),30.9, ("000277",)),
    "369南阶西外踏": ((*gym_xy(-21.6,-65.8),10.44),(*gym_xy(-15.65,-58.8),9.83),38.,("000277",)),
    "359北扇阶西端": ((379.7,374.4,12.80),(384.66,370.71,12.26),34.,("000278",)),
}


def camera(scene, label, eye, aim, lens):
    data=bpy.data.cameras.new(label)
    data.lens=lens
    data.clip_end=180.
    obj=bpy.data.objects.new(label,data)
    scene.collection.objects.link(obj)
    obj.location=eye
    obj.rotation_euler=(Vector(aim)-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj


def prepare(scene):
    scene.frame_set(1)
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x,scene.render.resolution_y=800,500
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.cycles.device="CPU"
    scene.cycles.samples=9
    scene.cycles.use_denoising=True


def mask(scene,original,parts,site,loose_objects):
    for o in scene.objects:
        if o.type=="EMPTY":
            o.hide_render=True
            continue
        if o.type!="MESH":
            if o.type=="LIGHT":
                o.hide_render=original[o.name] or (not loose_objects and o.data.type!="SUN")
            continue
        cid=o.get("component_id",o.name)
        mark=o.get("part_id","")
        if loose_objects:
            show=mark.endswith(parts)
        else:
            show=mark.endswith(parts) and o.get("role") not in {"furniture","decoration","light","prop"}
        if site:
            show |= cid.startswith(("R12/ROAD/N01","R10/LAKE/","R11.SHORE.")) or cid in {
                "R11/SITE/GROUND/359-BASEMENT-CLIP","R11/SITE/GROUND/NORTH-CONTEXT"}
        o.hide_render=original[o.name] or not show


def render(scene, cam, output):
    scene.camera=cam
    scene.render.filepath=str(output)
    print("R14 LOCAL VIEW",output.name,flush=True)
    bpy.ops.render.render(write_still=True)


def toes(source, edition):
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    prepare(scene)
    original={o.name:o.hide_render for o in scene.objects}
    for label,(eye,aim,lens,parts) in FOOT_CAMERAS.items():
        mask(scene,original,parts,True,False)
        cam=camera(scene,label,eye,aim,lens)
        render(scene,cam,HERE/"预览"/(label+"_"+edition+".png"))


def white_checks(source):
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    prepare(scene)
    original={o.name:o.hide_render for o in scene.objects}
    neutral=bpy.data.materials.new("局部白模检查"); neutral.use_nodes=True
    bsdf=neutral.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=(.68,.69,.70,1)
    bsdf.inputs["Roughness"].default_value=.67
    scene.view_layers[0].material_override=neutral
    for label,parts,site,include_interior in (
        ("04_善思堂南门",("000287",),True,False),
        ("66_弧翼与东梯",("000287",),True,False),
        ("39_北拱与雨棚仰视",("000278",),False,False),
        ("26_北上空屋顶",("000278",),False,False),
        ("58_五楼梯段",("000278",),False,True),
    ):
        mask(scene,original,parts,site,include_interior)
        cam=scene.objects.get(label)
        if cam is None:
            raise RuntimeError(f"Saved validation camera missing: {label}")
        render(scene,cam,HERE/"预览"/(label+"_白模.png"))


if __name__=="__main__":
    source,expected=FILES["R13"]
    if digest(source)!=expected:
        raise RuntimeError("R13 archived baseline differs")
    (HERE/"预览").mkdir(exist_ok=True)
    if "--white-only" not in sys.argv:
        if "--after-only" not in sys.argv:
            toes(source,"R13原状态")
        toes(CHECKED,"R14独立复件")
    if "--toes-only" not in sys.argv and "--after-only" not in sys.argv:
        white_checks(source)

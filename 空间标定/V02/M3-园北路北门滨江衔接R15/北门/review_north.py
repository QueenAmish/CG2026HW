"""Save an appendable north gate file, reopen it, and make local white-model views."""

import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from north_gate import apply,verify
from north_inventory import R09

FINAL=HERE/"北门广场与牌坊_R15白模.blend"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def camera_pose(scene,name,eye,target,lens,ortho=None):
    lens_data=bpy.data.cameras.new(name)
    lens_data.lens=lens
    lens_data.clip_start=.025
    lens_data.clip_end=240.
    if ortho:
        lens_data.type="ORTHO"
        lens_data.ortho_scale=ortho
    cam=bpy.data.objects.new(name,lens_data)
    scene.collection.objects.link(cam)
    cam.location=eye
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=cam


def setup_preview(scene):
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=10
    scene.cycles.use_denoising=True
    scene.render.resolution_x=840
    scene.render.resolution_y=532
    scene.render.resolution_percentage=100
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.image_settings.file_format="PNG"
    scene.world=bpy.data.worlds.new("北门白模天空")
    scene.world.use_nodes=True
    background=scene.world.node_tree.nodes.get("Background")
    background.inputs[0].default_value=(.63,.70,.80,1)
    background.inputs[1].default_value=.44
    lamp=bpy.data.lights.new("中性太阳",type="SUN")
    lamp.energy=2.1
    lamp.angle=.165
    sun=bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(sun)
    sun.rotation_euler=(.63,-.45,-.41)


def draw(scene,preview,name,eye,aim,lens,ortho=None):
    camera_pose(scene,name,eye,aim,lens,ortho)
    scene.render.filepath=str(preview/(name+".png"))
    print("R15 GATE VIEW",name,flush=True)
    bpy.ops.render.render(write_still=True)


def south_context(scene):
    path=R09/"精修后连续地表.npz"
    with np.load(path) as terrain:
        v,f=terrain["vertices"],terrain["faces"]
        center=v[f[:,:3],:2].mean(axis=1)
        choose=(center[:,0]>143.)&(center[:,0]<224.)&(center[:,1]>612.)&(center[:,1]<657.)
        face_subset=f[choose,:3]
        points,ids=np.unique(face_subset,return_inverse=True)
        mesh=bpy.data.meshes.new("R09 北湖东北缘及南接界局部")
        mesh.from_pydata(v[points],[],ids.reshape(-1,3))
    neutral=bpy.data.materials.new("附件白模 · 北湖旧地表辨读")
    neutral.diffuse_color=(.52,.54,.54,1)
    mesh.materials.append(neutral)
    obj=bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    return obj


def render(scene):
    preview=HERE/"白模复验"
    preview.mkdir(exist_ok=True)
    setup_preview(scene)
    target=(187.9,714.65,8.65)
    poses={
        "北_江侧五开间":((193.8,745.,7.25),target,34.,None),
        "南_校内题额":((183.2,688.0,5.85),target,29.,None),
        "东_两排列柱":((222.0,710.0,8.5),target,41.,None),
        "西_柱头连接":((153.5,720.9,8.3),target,41.,None),
        "顶_场地界线":((180.5,685.,110.),(180.5,685.001,3.2),40.,158.),
        "门脚_江侧柱础接缝":((192.5,726.2,5.36),(186.25,714.9,5.55),32.,None),
        "题额_珠江面凿字":((191.4,729.4,10.55),(188.2,716.8,10.74),54.,None),
        "题额_校内面凿字":((182.8,699.8,11.4),(187.7,712.75,10.75),62.,None),
    }
    for name,(eye,aim,lens,ortho) in poses.items():
        draw(scene,preview,name,eye,aim,lens,ortho)
    context=south_context(scene)
    pose=((180.62,638.9,4.27),(182.,650.6,2.74),29.)
    for obj in scene.objects:
        if obj.type=="MESH":
            obj.hide_render=obj!=context
    draw(scene,preview,"入口_北湖来路_R09原状",*pose)
    for obj in scene.objects:
        if obj.type=="MESH":
            obj.hide_render=False
    draw(scene,preview,"入口_北湖来路接点",*pose)


def main():
    if not {"--only-render","--only-verify"}.intersection(sys.argv):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene
        scene.name="北门广场与国立中山大学牌坊 · 交接白模"
        scene.unit_settings.system="METRIC"
        scene.unit_settings.scale_length=1.
        receipt=apply(scene)
        assert apply(scene)==receipt
        print("R15 GATE APPLY",receipt,flush=True)
        bpy.data.orphans_purge(do_recursive=True)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(FINAL),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    readback=verify(scene)
    readback.update({"sha256":digest(FINAL),"external_libraries":len(bpy.data.libraries)})
    (HERE/"北门保存网格终验.json").write_text(json.dumps(readback,ensure_ascii=False,indent=2),encoding="utf-8")
    print("R15 GATE ARCHIVE",{k:v for k,v in readback.items() if k!="post_seats"},flush=True)
    if not readback["deck_watertight"] or readback["minimum_post_embed_m"]<.03 or any(
        p["obstructions"] for p in readback["five_openings"]
    ) or max(r["max_z_error_m"] for r in readback["deck_seam_readings"].values())>.03:
        raise RuntimeError("North gate white model has an unresolved physical seam")
    path=readback["model_walk_to_north_facade"]
    if path["body_height_hits_on_stone_edges"] or path["maximum_adjacent_rise_m"]>.045:
        raise RuntimeError("The north gate display walk has a residual stair or obstruction")
    if "--render" in sys.argv or "--only-render" in sys.argv:
        render(scene)


if __name__=="__main__":
    main()

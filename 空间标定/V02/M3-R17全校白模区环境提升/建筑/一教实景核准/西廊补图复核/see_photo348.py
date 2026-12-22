"""Fixed photograph-direction construction pair and a façade material close check."""

import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
from probe_photo348 import SOURCE, ROOT, camera, sha
from rough_photo348 import configure, ground_and_neighbor, place_camera
import see348 as west_reference
from west_photo348 import CODE, apply, xyz


def trees(scene):
    out = west_reference.saved_trees(scene)
    for graph in bpy.data.node_groups:
        if graph.bl_idname=="GeometryNodeTree" and not graph.library and (node:=graph.nodes.get("R17_ACTIVE_VIEW")):
            node.inputs["Object"].default_value = scene.camera
    return out


def render(scene, name):
    path = HERE/name
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return {"file":name,"sha256":sha(path),"world_camera":[list(row) for row in scene.camera.matrix_world],
            "lens_mm":scene.camera.data.lens,"image_pixels":[scene.render.resolution_x,scene.render.resolution_y]}


def material_lights(scene):
    director = west_reference.director
    director.sky17.install(scene)
    director.import_groups(scene,director.SKY,[director.GROUP],world=True)
    director.sky17.exposure(scene)
    solar = director.sky17.look(scene,0,.19)
    scene[director.indoor17.CAMERA_SWITCH] = 1
    lights = director.indoor17.apply(scene,[CODE])
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .055
    scene.cycles.max_bounces = 6
    scene.cycles.transmission_bounces = 5
    scene.render.threads = 3
    scene.render.use_persistent_data = False
    return solar,lights


def main():
    begin = time.monotonic()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    ground,neighbor = ground_and_neighbor(scene)
    photo = place_camera(scene,"补图同向 · 外柱上、下八点校准",camera)
    configure(scene,(720,478))
    scene.view_layers[0].update()
    changed = apply(scene,CODE)
    assert changed["passed"]
    white = render(scene,"西南同向-新增构造白模.png")
    preserved_tree_ids = trees(scene)
    solar,lights = material_lights(scene)
    scene.view_layers[0].update()
    rgb = render(scene,"西南同向-饰面校正.png")
    close = {"position":xyz(-4.25,14.71,21.8),"target":xyz(1.25,16.61,21.79),"roll_rad":0.,"lens_35_mm":47.}
    place_camera(scene,"栏板、浮雕和高窗 · 独立近样",close)
    scene.render.resolution_x,scene.render.resolution_y = 680,452
    scene.view_layers[0].update()
    detail = render(scene,"西廊栏板及高窗-实体近样.png")
    assert white["world_camera"]==rgb["world_camera"]
    original = HERE/"西南同向-原构造粗拍.png"
    packet = {"passed": True,"source_sha256_for_after":sha(SOURCE),"module_sha256":sha(HERE/"west_photo348.py"),
              "neighbor_rongguang_sha256":sha(neighbor),"public_geometry_retained":len(ground),
              "same_angle_original_white":{"file":original.name,"sha256":sha(original)},
              "same_angle_amended_white":white,"same_camera_material":rgb,"orthogonal_close_detail":detail,
              "saved_local_trees_in_material_views":preserved_tree_ids,"solar":solar,"indoor_existing_light_receipt":lights,
              "elapsed_seconds":round(time.monotonic()-begin,2),
              "scope":"校正视角采用已保存的一教、荣光堂和公共地表。白模前后保持原机位。彩色样图追加既有树位与分时灯源。"}
    (HERE/"照片方向样张回执.json").write_text(json.dumps(packet,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()

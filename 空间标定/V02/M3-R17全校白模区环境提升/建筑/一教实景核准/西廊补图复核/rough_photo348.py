"""A neutral pre-change view from the control-point fit to the supplied photograph."""

from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from probe_photo348 import ROOT, SOURCE, scan_public, camera, sha


def place_camera(scene,key,controls):
    eye = Vector(controls["position"])
    forward = Vector(controls["target"])-eye
    data = bpy.data.cameras.new(key)
    obj = bpy.data.objects.new(key,data)
    scene.collection.objects.link(obj)
    obj.location = eye
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = forward.to_track_quat("-Z","Y")@Quaternion(Vector((0.,0.,1.)),controls["roll_rad"])
    data.lens = controls["lens_35_mm"]
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36.
    data.clip_start = .035
    data.clip_end = 800.
    scene.camera = obj
    return obj


def ground_and_neighbor(scene):
    public = scan_public(scene)
    neighbor = ROOT/"实景精修/装配/实网格/000051.blend"
    with bpy.data.libraries.load(str(neighbor),link=True) as (available,chose):
        assert "R17_Out_000051" in available.collections
        chose.collections = ["R17_Out_000051"]
    scene.collection.children.link(chose.collections[0])
    return public,neighbor


def configure(scene,resolution):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.display.render_aa = "8"
    scene.render.resolution_x,scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    studio = scene.display.shading
    studio.light = "STUDIO"
    studio.studio_light = "paint.sl"
    studio.color_type = "SINGLE"
    studio.single_color = (.78,.766,.735)
    studio.background_type = "WORLD"
    studio.show_cavity = True
    studio.cavity_type = "BOTH"
    studio.show_shadows = True
    studio.show_specular_highlight = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("原构造中性检视")
    scene.world.color = (.77,.78,.79)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    _,neighbor = ground_and_neighbor(scene)
    place_camera(scene,"新照片 8 点拟合 · 未改构造",camera)
    configure(scene,(720,478))
    scene.view_layers[0].update()
    scene.render.filepath = str(HERE/"西南同向-原构造粗拍.png")
    bpy.ops.render.render(write_still=True)
    print("Rough locked meshes",sha(SOURCE),sha(neighbor),flush=True)


if __name__ == "__main__":
    main()

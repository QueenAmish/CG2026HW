"""Compare the 124 hall's original light channels at one saved camera station."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_recovered import open_file, status
from original_fixture_inventory import digest, exported_cache, read, write
from recovered_lights17 import ROOT, apply, indoor17

CODE = "000284"


def main():
    original = exported_cache(CODE)
    scene = open_file(original)
    source = ROOT.parent / "全校高精度白模/批次20/000284_408栋生命科学楼1号楼/开工图坐标.json"
    control = read(source)
    ux, uy = control["u_axis"]
    vx, vy = control["v_axis"]
    x, y = control["origin_xy_m"]
    z = control["candidate_floor_z_m"]

    def world(u, v, h):
        return Vector((x + u*ux + v*vx, y + u*uy + v*vy, z + h))

    camera = bpy.data.cameras.new("124 国际会议厅原机位")
    observer = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(observer)
    observer.location = world(38.45, 29.64, 2.33)
    observer.rotation_euler = (world(35.7, 47.4, 2.81) - observer.location).to_track_quat("-Z", "Y").to_euler()
    camera.lens = 24
    camera.clip_start = .06
    scene.camera = observer
    scene[indoor17.CAMERA_SWITCH] = 0
    scene[indoor17.ROOM_FILTER] = "L1.124"
    assert apply(scene, CODE)["areas"] == 5
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x, scene.render.resolution_y = 670, 485
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_persistent_data = False
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .04
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = .35

    report = []
    for suffix, gate in (("闭馆", 0), ("会议使用", 1)):
        info = status(scene, CODE, 2, gate)
        image = HERE / ("000284-124会议厅-" + suffix + ".png")
        scene.render.filepath = str(image)
        bpy.ops.render.render(write_still=True)
        report.append({"image": image.name, "sha256": digest(image), "light": info})
    write(HERE / "000284-124会议厅-同向样张.json", {"passed": True, "pixels": [670, 485],
          "camera_world_matrix": [list(row) for row in observer.matrix_world], "focal_length_mm": camera.lens,
          "signed_source_sha256": digest(original), "frames": report})


if __name__ == "__main__":
    main()

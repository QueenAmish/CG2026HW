"""Build the editable 705 white model from the registered local evidence plan.

Blender --background --factory-startup --python build.py
"""
import json
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))

from envelope113 import envelope
from geometry113 import Build, LENGTH, LEVELS, SW, xyz
from interior113 import build_interiors
from site113 import build_site


def font():
    win=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    for name in ("simhei.ttf","msyh.ttc","simsun.ttc"):
        path=win/name
        if path.is_file():
            return path
    return None


def prepare_workspace(m):
    s=m.scene
    s.render.engine="BLENDER_WORKBENCH"
    s.render.image_settings.file_format="PNG"
    s.render.resolution_x=1440
    s.render.resolution_y=1120
    s.render.resolution_percentage=100
    s.world=bpy.data.worlds.new("White model reference light")
    s.world.color=(.14,.14,.14)
    shading=s.display.shading
    shading.light="STUDIO"
    shading.studiolight_rotate_z=.41
    shading.color_type="MATERIAL"
    shading.show_shadows=True
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=1.125
    shading.cavity_valley_factor=1.01
    shading.curvature_ridge_factor=1.05
    shading.curvature_valley_factor=1.15
    shading.show_specular_highlight=True
    shading.show_object_outline=False
    shading.background_type="WORLD"
    try:
        shading.studio_light="paint.sl"
    except TypeError:
        pass
    cam=bpy.data.cameras.new("Building overview")
    cam.type="ORTHO"
    cam.ortho_scale=118.
    o=bpy.data.objects.new("Building overview",cam)
    m.reference.objects.link(o)
    o.location=Vector(xyz(161.,-141.,102.))
    aim=Vector(xyz(42.,10.4,48.))
    o.rotation_euler=(aim-o.location).to_track_quat("-Z","Y").to_euler()
    cam.clip_end=480.
    s.camera=o
    s["geometry_state"]="2026 年 11 月在用显示方案"
    s["height_datum_note"]="项目 EGM2008 预览口径。图纸±0.000基准仍待换算。"
    s["building_number"]="705"
    for view in bpy.data.screens:
        for area in view.areas:
            if area.type=="VIEW_3D":
                r=area.spaces.active.region_3d
                r.view_location=aim
                r.view_rotation=o.rotation_euler.to_quaternion()
                r.view_distance=119.
                r.view_perspective="ORTHO"


def main():
    m=Build()
    build_interiors(m)
    envelope(m,font())
    build_site(m)
    for key,ix in (("L01-STRUCTURAL-SLAB",0),("L10-S-DEEP-WALL",22),("L16-N-OBLIQUE-WALL",15),
                   ("RF-CROWN-END-PIERS",5),("RF-CROWN-PRIMARY-RIBS",47),("L10-E-GARDEN-DECK",5)):
        m.anchor(key,ix)
    prepare_workspace(m)
    manifest=m.manifest()
    manifest.update(name="705 栋中山大学科技园 B 座",display_name="705 栋中山大学科技园 B 座",status="candidate_white_model",
        interpretation="分层轮廓与当地既有地表对照的显示方案。地上 19 层、屋顶露台与地下 2 层。",
        frozen_reference_inputs={"campus":"campus_input.json","terrain":"terrain_input.json.gz"},
        alt_display_revision="SYSU-SC-DRAFT-PART-000113-WM-R002",source_document="资料与建模依据.md")
    (ROOT/"model.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    bpy.context.preferences.filepaths.save_version=1
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print(f"Saved {len(m.objects)} mesh objects, {len(m.rooms)} rooms, {len(m.paths)} readback paths.")


if __name__=="__main__":
    main()

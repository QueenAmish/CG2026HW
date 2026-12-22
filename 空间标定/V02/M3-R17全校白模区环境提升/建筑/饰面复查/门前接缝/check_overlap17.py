"""Reopen a bounded signed-scene copy and verify continuous support at each repaired seam."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from probe_strip17 import CASES, STAGE, LAND, append, camera, read, scoped_bounds, sha, shotlist
from entrance_overlap17 import (DORM_DECK, DORM_DUPLICATE, TEACHING_DECK, TEACHING_STAIR, apply, cid,
                                objects_for, review, teaching_seam)
import director17 as director


OUTPUT = HERE / "同机位"
PROBE = HERE / "回读"


def ground_hit(obj, xy):
    inverse = obj.matrix_world.inverted()
    ray_start = inverse @ Vector((*xy, 35.))
    downward = inverse.to_3x3() @ Vector((0., 0., -1.))
    hit, point, _, _ = obj.ray_cast(ray_start, downward)
    return (obj.matrix_world @ point).z if hit else None


def support(scene, key):
    if key == "D06":
        wanted = {DORM_DECK, DORM_DUPLICATE}
        xmin, ymin, xmax, ymax = 647., 317.3, 665., 321.
        cx, cy = 657.5638, 319.5537
        xy = [(cx, cy)]
        xy += [tuple(h) for h in np.column_stack((np.linspace(xmin, xmax, 81), np.linspace(ymin, ymax, 81)))]
    else:
        wanted = {TEACHING_STAIR, TEACHING_DECK}
        origin, inward = teaching_seam()
        tangent = Vector((-inward.y, inward.x, 0.))
        signed_z = [-.28, -.15, -.075, -.026, -.009, -.003, .0, .003, .009, .026, .075, .15, .28]
        xy = [tuple((origin + tangent * station + inward * depth)[:2]) for station in np.linspace(.2, 14.6, 41)
              for depth in signed_z]
    chosen = objects_for(scene, wanted)
    return [{"xy_m": [round(v, 6) for v in xy_one],
             "owner_z": {key: ground_hit(o, xy_one) for key, o in chosen.items()}}
            for xy_one in xy]


def visible_heights(data):
    return [max((z for z in d["owner_z"].values() if z is not None), default=None) for d in data]


def setup(key, render):
    c = CASES[key]
    code = c["code"]
    source = STAGE / "建筑/材质库" / f"{code}.blend"
    signed = read(STAGE / "建筑/材质库/回读" / f"{code}.json")
    assert sha(source) == signed["library_sha256"]
    selectors = read(STAGE / "工作/外观构件索引.json.gz")[code]
    box = c["bounds"]
    parts = {r["name"] for r in selectors if not r["hidden"] and scoped_bounds(r.get("bounds"), box)}
    s = bpy.context.scene
    appended = append(s, source, parts)
    env = read(STAGE / "工作/环境构件索引.json.gz")
    public = {r["name"] for r in env if r["kind"] == "MESH" and r["visible"] and
              r["id"].startswith(("CAMPUS/TERRAIN/", "CAMPUS/PAVE/", "CAMPUS/R05/", "CAMPUS/R17/EXTRA/"))
              and scoped_bounds(r.get("bounds"), box)}
    append(s, LAND, public)
    if render:
        camera(s, key, shotlist()[key])
        director.sky17.install(s)
        director.import_groups(s, director.SKY, [director.GROUP], world=True)
        director.sky17.exposure(s)
        director.sky17.look(s, 0, .139)
        s.render.engine = "CYCLES"
        s.cycles.device = "CPU"
        s.cycles.samples = 7
        s.cycles.use_denoising = True
        s.cycles.max_bounces = 5
        s.render.resolution_x, s.render.resolution_y = 640, 400
        s.render.resolution_percentage = 100
        s.render.threads_mode, s.render.threads = "FIXED", 3
        s.render.image_settings.file_format = "PNG"
        s.render.image_settings.color_mode = "RGB"
        s.render.use_persistent_data = False
    s.view_layers[0].update()
    return s, len(appended), signed["library_sha256"]


def measure(run, left, right):
    before = visible_heights(left)
    after = visible_heights(right)
    misses = sum(h is not None and j is None for h, j in zip(before, after, strict=True))
    dz = [abs(h-j) for h, j in zip(before, after, strict=True) if h is not None and j is not None]
    high = max(dz, default=0.)
    if misses or high > .001:
        raise ValueError(f"{run} 踏面改变超过局部保留限值。{misses} {high}")
    return {"tested_rays": len(before), "original_support_hits": sum(h is not None for h in before),
            "new_gaps": misses, "largest_z_delta_m": round(high, 6)}


def render_pair(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return sha(path)


def main(key, render):
    OUTPUT.mkdir(exist_ok=True)
    code = CASES[key]["code"]
    s, obj_count, signed_sha = setup(key, render)
    before = support(s, key)
    pitch = [list(row) for row in s.camera.matrix_world] if render else None
    first = render_pair(s, OUTPUT / f"{key}-原接面.png") if render else None
    operation = apply(s, code)
    if not operation["passed"]:
        raise ValueError(f"{key} 修订未通过。{operation}")
    changed = apply(s, code)
    assert changed == review(s, code) and changed["passed"]
    s.view_layers[0].update()
    bp = OUTPUT / f"{key}-局部暂存.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(bp), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(bp), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    assert review(s, code) == changed
    readback = support(s, key)
    metric = measure(key, before, readback)
    second = None
    if render:
        assert [list(row) for row in s.camera.matrix_world] == pitch
        second = render_pair(s, OUTPUT / f"{key}-修订接面.png")
    report = {"passed": True, "code": code, "key": key, "source_sha256": signed_sha, "patch_sha256": sha(HERE / "entrance_overlap17.py"),
              "source_objects": obj_count, "apply": operation, "saved_reopened_review": changed, "support_metrics": metric,
              "before_image_sha256": first, "after_image_sha256": second,
              "support_before": before, "support_reopened": readback}
    (PROBE / f"{key}-修复保存回读.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bp.unlink()
    print(key, operation, metric, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", choices=list(CASES), required=True)
    cli.add_argument("--no-render", action="store_true")
    arguments = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    main(arguments.key, not arguments.no_render)

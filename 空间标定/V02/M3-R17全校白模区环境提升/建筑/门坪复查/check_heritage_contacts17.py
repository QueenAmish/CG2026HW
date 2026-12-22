"""追加一块原地表，局部修接并保存重开。另可先对原面序倒序。"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture_contacts17 import HERE, LAND, append, extract, terrain_names, write
from heritage_contact17 import CONTACTS, apply, controls, review


def points(contact, padding=.46):
    combos = ((-padding, -padding), (-padding, contact.inset_width + padding),
              (contact.length + padding, -padding), (contact.length + padding, contact.inset_width + padding))
    corners = np.array([contact.xy(u, v) for u, v in combos])
    return (*corners.min(axis=0), *corners.max(axis=0))


def signature(raw):
    return sha256(np.ascontiguousarray(raw).tobytes()).hexdigest()


def order(mesh):
    digest = sha256()
    for poly in mesh.polygons:
        digest.update(struct.pack(f"{len(poly.vertices)}i", *poly.vertices))
    return digest.hexdigest()


def reverse_faces(mesh):
    previous = order(mesh)
    out = bmesh.new()
    try:
        out.from_mesh(mesh)
        out.faces.index_update()
        out.faces.sort(key=lambda f: -f.index)
        out.to_mesh(mesh)
    finally:
        out.free()
    mesh.update()
    return {"before": previous, "after": order(mesh), "changed": previous != order(mesh)}


def source_tile(contact, window):
    names = terrain_names(window, [contact.terrain])
    data = append(LAND, names, "terrain", contact.code)
    matches = [o for o in data if (o.get("component_id") or o.get("feature_id")) == contact.terrain]
    if len(matches) != 1:
        raise RuntimeError(f"{contact.code} 的唯一源地表无法在独立场景定位")
    own = matches[0]
    for obj in data:
        if obj != own:
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
    return own


def terrain_state(tile, window):
    raw, slot = extract(tile, window)
    return {"vertices": len(tile.data.vertices), "faces": len(tile.data.polygons), "slot_names": [m.name if m else None for m in tile.data.materials],
            "active_triangles_around_control": len(raw), "surface_sha256": signature(raw), "slot_sha256": signature(slot)}, raw


def measure_outside(old, other):
    deltas = []
    misses = []
    for a, b in zip(old, other, strict=True):
        if a["core"]:
            continue
        x, y = a["z_m"], b["z_m"]
        if (x is None) != (y is None):
            misses.append(a["xy_m"])
        elif x is not None:
            deltas.append(abs(x - y))
    return {"max_outside_delta_m": max(deltas, default=0.), "outside_new_miss": misses}


def cli_run(contact, kind):
    root = HERE / "工作"
    root.mkdir(exist_ok=True)
    scratch = root / (contact.code + "-独立局部地表.blend")
    before_after_path = HERE / "预审" / (contact.code + "-" + kind + "-地表裁接.npz")
    report_path = HERE / "预审" / (contact.code + "-" + kind + "-裁接回读.json")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.render.threads_mode = "FIXED"
    bpy.context.scene.render.threads = 3
    window = points(contact)
    original = source_tile(contact, window)
    previous = controls(original, contact)
    pre, pre_tri = terrain_state(original, window)
    permuted = None
    if kind == "reordered":
        permuted = reverse_faces(original.data)
        bpy.context.view_layer.update()
        if not permuted["changed"]:
            raise RuntimeError("面序预置验证没有实际倒序")
    applied = apply(bpy.context.scene)
    done, post_tri = terrain_state(original, window)
    repeat = apply(bpy.context.scene)
    repeated, _ = terrain_state(original, window)
    bpy.ops.wm.save_as_mainfile(filepath=str(scratch), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(scratch), load_ui=False, use_scripts=False)
    stored = review(bpy.context.scene)
    stored_tile = next(o for o in bpy.context.scene.objects if (o.get("component_id") or o.get("feature_id")) == contact.terrain)
    reopened, reopened_tri = terrain_state(stored_tile, window)
    final_controls = controls(stored_tile, contact)
    outside = measure_outside(previous, final_controls)
    passed = (applied["passed"] and repeat["passed"] and stored["passed"] and done == repeated == reopened
              and pre["slot_names"] == reopened["slot_names"] and outside["max_outside_delta_m"] < .0001
              and not outside["outside_new_miss"])
    report = {"passed": passed, "mode": kind, "code": contact.code, "terrain": contact.terrain, "raw_input": pre,
              "face_permutation": permuted, "applied": applied, "reapplied": repeat, "reopened": stored,
              "unchanged_across_repeat_and_reopen": done == repeated == reopened,
              "material_slots_unchanged": pre["slot_names"] == reopened["slot_names"], **outside}
    np.savez_compressed(before_after_path, before=pre_tri, applied=post_tri, after=reopened_tri)
    write(report_path, report)
    scratch.unlink(missing_ok=True)
    print(json.dumps({"passed": passed, "code": contact.code, "mode": kind, "outside": outside,
                      "operations": applied["operations"]}, ensure_ascii=True), flush=True)
    if not passed:
        raise RuntimeError(f"独立保存回读未通过。{report_path}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--code", choices=[c.code for c in CONTACTS], required=True)
    cli.add_argument("--mode", choices=("original", "reordered"), default="original")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    cli_run(next(c for c in CONTACTS if c.code == args.code), args.mode)

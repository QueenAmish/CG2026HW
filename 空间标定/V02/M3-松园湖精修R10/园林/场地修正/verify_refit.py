"""Apply and independently check the local R10 contact refit on the saved mother file."""

import argparse
from hashlib import file_digest
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from diagnose_site import SOURCE, camera_probes, camera_ray, save
from site_refit import (BASELINE, EPSILON, GROUND_ID, ROOT, V02, alumni_xy, altitude,
                        ground_tree, matrix_coords, read, refit, relevant, saved_part,
                        section_limits, songtao_profile, triangles, tree_delta)


def fingerprint(file):
    with file.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def mesh_probes(name, xyz_points, support_obj, old, new, min_top_clearance, require_bottom=False, min_bottom_embed=-.018):
    coords = matrix_coords(support_obj)
    lookup = ground_tree(coords, triangles(support_obj))
    bottom_lookup = BVH_up(coords, triangles(support_obj)) if require_bottom else None
    results = []
    for xy in xyz_points:
        contact = altitude(lookup, xy)
        if contact is None:
            continue
        shift, original, fitted = tree_delta(old, new, xy)
        if original is None or fitted is None:
            continue
        bottom = bottom_lookup.lowest(xy) if require_bottom else None
        clear = contact - fitted
        embed = None if bottom is None else fitted - bottom
        results.append({"xy_m": list(xy), "top_m": contact, "bottom_m": bottom, "ground_before_m": original,
                        "ground_after_m": fitted, "delta_z_m": shift, "top_clearance_m": clear, "bottom_embed_m": embed,
                        "before_top_clearance_m": contact - original,
                        "passed": clear >= min_top_clearance and (embed is None or embed >= min_bottom_embed)})
    minimum = min((p["top_clearance_m"] for p in results), default=None)
    lowest_embed = min((p["bottom_embed_m"] for p in results if p["bottom_embed_m"] is not None), default=None)
    return {"id": name, "component": support_obj.get("component_id"), "samples": len(results),
            "minimum_clearance_m": minimum, "minimum_embed_m": lowest_embed,
            "before_buried_samples": sum(p["before_top_clearance_m"] < 0 for p in results),
            "before_worst_clearance_m": min((p["before_top_clearance_m"] for p in results), default=None),
            "after_failed_samples": sum(not p["passed"] for p in results), "probes": results}


class BVH_up:
    def __init__(self, vertices, faces):
        self.tree = ground_tree(vertices, faces)

    def lowest(self, xy):
        point, _, _, _ = self.tree.ray_cast((*xy, -5.0), (0, 0, 1), 45.0)
        return None if point is None else float(point.z)


def grid(xrange, yrange):
    return [(float(x), float(y)) for x in xrange for y in yrange]


def probe_sets(scene, old, new):
    deck = saved_part(scene, "000274", "west-deck-frame")
    boards = saved_part(scene, "000274", "west-deck-boards")
    floor = saved_part(scene, "000274", "l1-slab")
    walk = saved_part(scene, "000274", "west-walk")
    lower = saved_part(scene, "000274", "west-step-lower")
    upper = saved_part(scene, "000274", "west-step-upper")
    frame_probes = [alumni_xy(u, v) for u, v in grid((-2.94, -2.10, -1.20, -.31), np.arange(.23, 12.12, .24))]
    floor_probes = [alumni_xy(u, v) for u, v in grid(np.arange(.13, 16.38, .20), np.arange(.16, 12.23, .20))]
    walk_probes = [alumni_xy(u, v) for u, v in grid(np.arange(-11.60, -3.86, .16), (7.55, 8.19, 8.82))]
    sets = [mesh_probes("371 deck frame", frame_probes, deck, old, new, .035, True),
            mesh_probes("371 wooden deck", frame_probes, boards, old, new, .098),
            mesh_probes("371 ground floor", floor_probes, floor, old, new, .17),
            mesh_probes("371 approach", walk_probes, walk, old, new, .012, True),
            mesh_probes("371 lower stair", [alumni_xy(u, v) for u, v in grid((-3.70, -3.58, -3.48), np.arange(7.22, 9.2, .14))],
                        lower, old, new, .010, True),
            mesh_probes("371 upper stair", [alumni_xy(u, v) for u, v in grid((-3.42, -3.29, -3.18), np.arange(7.22, 9.2, .14))],
                        upper, old, new, .07, True)]

    steps = saved_part(scene, "000278", "south-steps")
    landing = saved_part(scene, "000278", "south-entrance-platform")
    x, _, _, _ = songtao_profile(scene)
    xx = x[1:-1:2]
    low_line, low_inside = section_limits(steps, xx, 13.15)
    mid_line, mid_inside = section_limits(steps, xx, 13.30)
    hi_line, hi_inside = section_limits(steps, xx, 13.45)
    landing_outer, landing_inner = section_limits(landing, xx, 13.45)
    sampled_sections = [(.18, .50, .82), (.18, .50, .82), (.17, .51, .84), (.32, .66)]
    for title, obj, begin, end, fractions in zip(("359 outer lowest stair", "359 middle stair", "359 upper stair", "359 exterior landing"),
                                               (steps, steps, steps, landing), (low_line, mid_line, hi_line, landing_outer),
                                               (low_inside, mid_inside, hi_inside, landing_inner), sampled_sections, strict=True):
        nodes = [(float(x), float(a + (b - a) * u)) for x, a, b in zip(xx, begin, end, strict=True) for u in fractions]
        # The stepped volume is independently probed from above and below. The raised landing also bears on the steps.
        sets.append(mesh_probes(title, nodes, obj, old, new, .026, obj == steps))
    return sets


def position_fields(value, source, track=""):
    point_keys = {"xyz", "xy", "xyz_m", "xy_m", "xy_z_m", "point", "expected_xyz", "world_xyz", "world_xy",
                  "points", "centerline_xy_m", "samples_xyz", "station", "anchors", "route_xy"}
    if isinstance(value, dict):
        name = value.get("id", value.get("component_id", value.get("key", "")))
        location = f"{track} [{name}]" if name else track
        for k, record in value.items():
            step = f"{location}/{k}"
            if k in point_keys and isinstance(record, list) and 2 <= len(record) <= 3 and all(isinstance(a, (int, float)) for a in record):
                yield source, step, tuple(record)
            else:
                yield from position_fields(record, source, step)
    elif isinstance(value, list):
        last = track.split("/")[-1]
        for n, item in enumerate(value):
            label = f"{track}/{n}"
            if last in point_keys and isinstance(item, list) and 2 <= len(item) <= 3 and all(isinstance(a, (int, float)) for a in item):
                yield source, label, tuple(item)
            else:
                yield from position_fields(item, source, label)


def original_control_deltas(old, new, bounds):
    r09 = V02 / "M3-核心区步行接合R09"
    root = V02 / "全校高精度白模"
    paths = [ROOT / "园林" / "构件与坐标.json", ROOT / "乔木" / "placement.json", ROOT / "乔木" / "understory_placement.json",
             root / "批次20/000274_校友之家/model.json", root / "批次17/000278_松涛园/model.json",
             ROOT / "场地/建筑与场地输入.json", r09 / "R08补片与控制点.json", r09 / "R09保存版复核.json",
             r09 / "步行路线.json", r09 / "中轴主线.json"]
    moved = []
    counts = []
    for path in paths:
        source = path.relative_to(V02).as_posix()
        count = 0
        checked = 0
        for _, label, xyz in position_fields(read(path), source):
            if not relevant(xyz, bounds):
                continue
            shift, z0, z1 = tree_delta(old, new, xyz[:2])
            checked += 1
            if abs(shift) < EPSILON:
                continue
            moved.append({"source": source, "point": label, "original_record_m": xyz,
                          "ground_before_m": z0, "ground_after_m": z1, "delta_ground_m": shift})
            count += 1
        counts.append({"source": source, "incoming_area_points": checked, "shifted_ground_points": count})
    return {"affected_original_controls": len(moved), "source_counts": counts, "entries": moved}


def tree_checks(roots, scene, new):
    rows = []
    for rec in roots:
        root = scene.objects[rec["object"]]
        point = root.matrix_world.translation
        surface = altitude(new, (point.x, point.y))
        fitted = rec["fitted_root_xyz_m"]
        gap = float(point.z) - surface
        rows.append({"id": rec["id"], "stored_root_xyz_m": list(point), "surface_z_m": surface, "root_gap_m": gap,
                     "target_distance_m": math.dist(point, fitted), "passed": abs(gap) <= .03 and math.dist(point, fitted) < .00003})
    return rows


def garden_support_checks(scene, old, new, bounds):
    source = read(ROOT / "园林/构件与坐标.json")
    objects = {obj.get("component_id"): obj for obj in scene.objects if obj.get("component_id", "").startswith("R10.GARDEN.")}
    trees = {}
    checks = []
    for rec in source["support_contacts"]:
        cid, xy = rec["component_id"], rec["xy_m"]
        if not relevant(xy, bounds) or cid not in objects:
            continue
        change, z0, z1 = tree_delta(old, new, xy)
        if abs(change) < EPSILON:
            continue
        obj = objects[cid]
        expected_z = rec["base_z_m"] + change
        if "vertex_index" in rec:
            actual_z = (obj.matrix_world @ obj.data.vertices[rec["vertex_index"]].co).z
        else:
            if cid not in trees:
                xyz, index = matrix_coords(obj), triangles(obj)
                trees[cid] = BVH_up(xyz, index)
            actual_z = trees[cid].lowest(xy)
        error = None if actual_z is None else abs(actual_z - expected_z)
        checks.append({"id": cid, "xy_m": xy, "base_z_after_m": actual_z, "base_z_expected_m": expected_z,
                       "support_z_after_m": z1, "retained_seating_error_m": error,
                       "passed": error is not None and error <= .030 and actual_z <= z1 + .030})
    return checks


def alumni_sill_contacts(old, new):
    source = V02 / "全校高精度白模/批次20/000274_校友之家/model.json"
    controls = read(source)["site_contacts"]
    wanted = {"west-wall-foot", "north-wall-foot", "east-wall-foot", "south-wall-foot", "northeast-wall-return", "southeast-pier-ground"}
    rows = []
    for p in controls:
        if p["id"] not in wanted:
            continue
        x, y, expected = p["xyz"]
        change, z0, z1 = tree_delta(old, new, (x, y))
        err = abs(expected - z1)
        rows.append({"control": p["id"], "source_xyz_m": p["xyz"], "terrain_before_m": z0,
                     "terrain_after_m": z1, "delta_z_m": change, "display_contact_error_m": err, "passed": err <= .03})
    return rows


def sections(old, new):
    west_profile = [(float(v), *alumni_xy(-2.05, float(v))) for v in np.arange(-7.0, 18.2, .10)]
    gallery_profile = [(float(u), *alumni_xy(float(u), 2.60)) for u in np.arange(-13.0, 8.18, .10)]
    song_west = [(float(y), 386.2, float(y)) for y in np.arange(290.0, 308.1, .10)]
    song_east = [(float(y), 419.7, float(y)) for y in np.arange(294.0, 312.1, .10)]
    results = []
    for key, line in (("371 west-platform-long", west_profile), ("371 gallery-cross", gallery_profile),
                      ("359 west approach", song_west), ("359 east approach", song_east)):
        height = [{"station": s, "xy_m": [x, y], "z_before_m": altitude(old, (x, y)), "z_after_m": altitude(new, (x, y))}
                  for s, x, y in line]
        slopes = [abs(a["z_after_m"] - b["z_after_m"]) / (b["station"] - a["station"]) for a, b in zip(height, height[1:])]
        results.append({"id": key, "maximum_display_ground_gradient": max(slopes), "profile": height})
    return results


def render(scene, cameras, width, samples):
    dest = HERE / "复验近景"
    dest.mkdir(exist_ok=True)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .625)
    scene.render.resolution_percentage = 100
    records = []
    for key in cameras:
        camera = scene.objects[key]
        scene.camera = camera
        path = dest / (key + ".png")
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        records.append({"view": key, "file": path.name, "sha256": fingerprint(path), "camera_xyz_m": list(camera.location)})
    return records


def witness_camera(scene):
    key = "06b_同舟轩台阶与双树"
    data = bpy.data.cameras.new(key)
    data.lens = 28.0
    obj = bpy.data.objects.new(key, data)
    obj.location = (326.0, 366.8, 11.0)
    scene.collection.objects.link(obj)
    obj.rotation_euler = (Vector((338.25, 370.93, 12.24)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return key


def nearby_ground_rays(scene, ground, camera, old, new):
    graphic = ground.data.attributes.get("source_surface_code")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    data = []
    for x, y in ((584, 457), (584, 450), (584, 461), (617, 474), (617, 468), (617, 482), (649, 491), (649, 483), (649, 494)):
        o, d = camera_ray(scene, camera, x / 800, y / 500)
        ok, point, normal, index, obj, _ = scene.ray_cast(dg, o, d, distance=80)
        if ok:
            value = graphic.data[index].value if obj == ground else None
            data.append({"pixel_800x500": [x, y], "component_id": obj.get("component_id"), "point_xyz_m": list(point),
                         "normal_world": list(normal), "terrain_material_code": value})
        else:
            center = (9.44 - o.z) / d.z
            stations = []
            for t in np.arange(center - .57, center + .69, .035):
                p = o + float(t) * d
                z0 = altitude(old, p[:2])
                z1 = altitude(new, p[:2])
                stations.append({"ray_xyz_m": list(p), "terrain_before_m": z0, "terrain_after_m": z1})
            data.append({"pixel_800x500": [x, y], "component_id": None, "along_ray": stations})
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--forest-first", action="store_true")
    parser.add_argument("--width", type=int, default=800)
    parser.add_argument("--samples", type=int, default=12)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    original_file = fingerprint(SOURCE)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    camera_before = camera_probes(scene)
    ground = next(obj for obj in scene.objects if obj.get("component_id") == GROUND_ID)
    before = matrix_coords(ground)
    face_index = triangles(ground)
    original_materials = np.empty(len(ground.data.polygons), dtype=np.int32)
    ground.data.polygons.foreach_get("material_index", original_materials)
    forest_changes = None
    if args.forest_first:
        sys.path.insert(0, str(ROOT / "乔木" / "深化"))
        from tree_refit import refine
        forest_changes = refine(scene)
    receipt = refit(ground, scene)
    after = matrix_coords(ground)
    xy_ok = bool(np.array_equal(before[:, :2], after[:, :2]))
    faces_ok = bool(np.array_equal(face_index, triangles(ground)))
    new_materials = np.empty(len(ground.data.polygons), dtype=np.int32)
    ground.data.polygons.foreach_get("material_index", new_materials)
    materials_ok = bool(np.array_equal(original_materials, new_materials))
    assert xy_ok and faces_ok and materials_ok
    assert refit(ground, scene) == json.loads(json.dumps(receipt))
    old, new = ground_tree(before, face_index), ground_tree(after, face_index)
    bounds = [data["transition_triangle_bounds_xy_m"] for data in receipt["earthwork"].values()]
    probes = probe_sets(scene, old, new)
    controls = original_control_deltas(old, new, bounds)
    roots = tree_checks(receipt["tree_anchors"], scene, new)
    garden = garden_support_checks(scene, old, new, bounds)
    facade_contacts = alumni_sill_contacts(old, new)
    after_cameras = camera_probes(scene)
    witness = witness_camera(scene)
    west_lawn_rays = nearby_ground_rays(scene, ground, witness, old, new)
    gallery = "13_校友之家展室"
    gallery_count = sum(r["id"] == GROUND_ID for r in after_cameras[gallery])
    geometry_conditions = all(p["samples"] and not p["after_failed_samples"] for p in probes)
    passed = (geometry_conditions and all(p["passed"] for p in [*roots, *facade_contacts, *garden]) and not gallery_count
              and all(p["component_id"] == GROUND_ID for p in west_lawn_rays))
    verify = {"passed": passed, "source_sha256": original_file, "input_tin_sha256": fingerprint(BASELINE),
              "source_readonly_verified": fingerprint(SOURCE) == original_file, "same_xy": xy_ok, "same_face_indexes": faces_ok,
              "same_material_indexes": materials_ok,
              "receipt": receipt, "tree_relocation_before_ground": forest_changes, "control_point_deltas": controls,
              "mesh_support_before_after": probes, "root_support_after": roots, "garden_support_after": garden, "profiles": sections(old, new),
              "alumni_facade_contacts": facade_contacts,
              "camera_hits_before": camera_before, "camera_hits_after": after_cameras,
              "west_lawn_detail_rays": west_lawn_rays}
    output = HERE / "保存母版复验.json"
    if output.is_file() and not args.render:
        previous = read(output)
        comparable = all(previous.get(k) == json.loads(json.dumps(verify.get(k)))
                         for k in ("source_sha256", "input_tin_sha256", "receipt", "tree_relocation_before_ground"))
        if comparable and "renders" in previous:
            verify["renders"] = previous["renders"]
    save(output, verify)
    for p in probes:
        row = {k: v for k, v in p.items() if k != "probes"}
        print(row, flush=True)
        failed = [v for v in p["probes"] if not v["passed"]]
        if failed:
            print("witness failures", failed[:3], flush=True)
    print("actual ground pixel hits inside gallery", gallery_count, "changed preflight control samples", controls["affected_original_controls"], flush=True)
    print("371 facade contacts", [(p["control"], round(p["display_contact_error_m"], 6), p["passed"]) for p in facade_contacts], flush=True)
    print("garden supports", sum(p["passed"] for p in garden), "/", len(garden), flush=True)
    if any(not p["passed"] for p in garden):
        print("garden support problems", [p for p in garden if not p["passed"]], flush=True)
    if args.render:
        view_names = ("06_同舟轩西廊", witness, "07_松涛园南弧", "13_校友之家展室")
        verify["renders"] = render(scene, view_names, args.width, args.samples)
        verify["source_readonly_verified"] = fingerprint(SOURCE) == original_file
        save(output, verify)
    if not passed:
        raise RuntimeError("R10 场地局部接合仍有实射待核点。")


if __name__ == "__main__":
    main()

"""Assemble and independently read back the R05 paths from the saved campus meshes."""

import argparse
from collections import defaultdict
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector
import numpy as np


ROOT = Path(__file__).resolve().parent
R04 = ROOT.parent / "M3-全校园环境精修"
BLEND = "中山大学南校园_全校园环境R05.blend"
AUDIT = "全校园R05保存版复核.json"
SOURCE_BLEND = R04 / "中山大学南校园_全校园环境R04.blend"
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
import blender_polish as prior
from blender_campus_environment import (DOWN, EAST, PAVING, PILOT, SURFACE, attach, bounds_from_objects,
                                        mesh, object_bvh, overlap, read, sha, write)


def add_walk_cameras(stage, root):
    collection = attach(stage.collection, "R05 · 中轴眼高和支路机位")
    for row in read(root / "中轴机位.json")["shots"]:
        source = row["camera"]
        if isinstance(source, str):
            continue
        name, loc, focus, scale, lens = source
        camera = bpy.data.cameras.new(name)
        camera.lens = lens
        camera.clip_start, camera.clip_end = .08, 4200.
        obj = bpy.data.objects.new(name, camera)
        collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector(focus) - obj.location).to_track_quat("-Z", "Y").to_euler()
        if scale:
            camera.type = "ORTHO"
            camera.ortho_scale = scale


def change_paving(changes):
    collection = bpy.data.collections[PAVING]
    current = {obj.get("feature_id"): obj for obj in collection.objects}
    omitted = changes["omit_environment_ids"]
    regraded = changes["paving_grade_updates"]
    missing = (set(omitted) | set(regraded)) - current.keys()
    if missing:
        raise ValueError(f"铺装数据对象与保存的 R04 不符 {sorted(missing)}")
    for feature_id in omitted:
        bpy.data.objects.remove(current[feature_id], do_unlink=True)
    for feature_id, row in regraded.items():
        old = current[feature_id]
        values = [float(c) for vertex in row["vertices"] for c in vertex]
        updated = old.data.copy()
        updated.vertices.foreach_set("co", values)
        updated.update()
        old.data = updated
        old["scene_display_revision"] = "M3-R05"
        old["display_state"] = "retained_plan_on_refit_campus_surface"
    for item in changes["new_objects"]:
        obj = mesh(collection, item["name"], item["vertices"], item["faces"], item["materials"])
        obj["feature_id"] = item["id"]
        obj["environment_role"] = item["role"]
        obj["source_ids_json"] = json.dumps(item["source_ids"], ensure_ascii=False)
        obj["display_state"] = "documented_alignment_inferred_unit_detail"
        obj["scene_display_revision"] = "M3-R05"


def clip_building_sites(changes):
    details = bpy.data.collections[prior.DETAILS]
    active = {c.get("part_id", "")[-6:]: c for c in details.children_recursive
              if c.get("integration_scope") == "exterior"}
    index = {}
    for suffix, clipped in changes["site_display_copies"].items():
        original = active[suffix]
        owners = [c for c in details.children_recursive if original.name in c.children]
        if len(owners) != 1:
            raise ValueError(f"场地显示副本缺少唯一建筑归属 {suffix}")
        owner, = owners
        revision = attach(owner, f"R05 {suffix} · 场地接点显示副本")
        for key, value in original.items():
            revision[key] = value
        replaced = set()
        for old in original.all_objects:
            component = old.get("component_id")
            if component not in clipped:
                revision.objects.link(old)
                continue
            row = clipped[component]
            adjusted = mesh(revision, f"{old.name} · R05", row["vertices"], row["faces"], row["materials"], True)
            for key, value in old.items():
                adjusted[key] = value
            adjusted["environment_role"] = "localized_site_join"
            adjusted["scene_display_revision"] = "M3-R05"
            adjusted["display_state"] = "retained_building_site_outside_shared_ground"
            replaced.add(component)
        if replaced != clipped.keys():
            raise ValueError(f"找不到待修整的楼栋场地 {suffix}")
        owner.children.unlink(original)
        index[suffix] = {"name": revision.name, "bounds": bounds_from_objects(revision.all_objects),
                         "edited_components": sorted(replaced)}
    return index


def reseat_trees(root, changes, catalog):
    ground_changes = changes["tree_ground_changes"]
    plants = bpy.data.collections[prior.R04_TREES]
    lookup = {obj.get("feature_id"): obj for obj in plants.all_objects}
    if not set(ground_changes).issubset(lookup):
        raise ValueError("全校林荫记录与保存版实例不符")
    moved, excluded = [], []
    for item in catalog["points"]:
        key = item["id"]
        if key not in ground_changes:
            continue
        z = ground_changes[key]
        plant = lookup[key]
        if z is None:
            bpy.data.objects.remove(plant, do_unlink=True)
            excluded.append(key)
            continue
        x, y, old = item["xy_z_m"]
        plant.location.z = z
        item["xy_z_m"] = [x, y, z]
        plant["scene_display_revision"] = "M3-R05"
        moved.append({"id": key, "previous_display_z_m": old, "new_display_z_m": z})
    catalog["points"] = [t for t in catalog["points"] if t["id"] not in excluded]
    catalog["visible"] = len(catalog["points"])
    catalog["R05_changed_ground"] = moved
    catalog["R05_excluded_on_improved_paving"] = excluded
    write(root / prior.R04_POINTS, catalog)


def build(root):
    changes = read(root / "中轴精修装配数据.json.gz")
    if sha(SOURCE_BLEND) != changes["source_sha256"]:
        raise ValueError("R04 输入场景指纹与场地计算不符")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_BLEND), load_ui=False, use_scripts=False)
    stage = bpy.context.scene
    stage.name = "中山大学广州校区南校园 · 全校园环境 R05"
    stage["stage"] = "M3 R05 中轴景观道与地形接合"
    stage["axis_source_scene_sha256"] = changes["source_sha256"]
    for library in bpy.data.libraries:
        name = Path(bpy.path.abspath(library.filepath)).name
        if not (root / "建筑库" / name).is_file():
            raise FileNotFoundError(name)
        library.filepath = f"//建筑库/{name}"
    cfg = read(root / "精修参数.json")
    prior.rebuild_tiles(stage, root, changes, cfg)
    change_paving(changes)
    overrides = clip_building_sites(changes)
    reseat_trees(root, changes, read(R04 / prior.R04_POINTS))
    add_walk_cameras(stage, root)
    stage.render.filepath = "//"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.view_layer.update()
    open_index = read(R04 / "R04场景装配索引.json")
    open_index["local_exterior_overrides"].update(overrides)
    index = open_index["render_spatial_index"]
    index["terrain_tiles"] = {c.name: list(c["bounds_xy"]) for c in bpy.data.collections[SURFACE].children}
    index["environment_objects"] = {o.name: bounds_from_objects([o])
                                    for c in (PAVING, EAST, PILOT) for o in bpy.data.collections[c].objects}
    write(root / "R05场景装配索引.json", open_index)
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND), compress=True, relative_remap=False)
    print("R05 SAVED", len(index["terrain_tiles"]), sorted(overrides), len(changes["omit_environment_ids"]), flush=True)


def on_deck(tree, xyz, travel=.65):
    x, y, expected = xyz
    seeds = [(x, y), (x + .00018, y), (x, y + .00018), (x - .00018, y), (x, y - .00018)]
    for a, b in seeds:
        hit, _, _, _ = tree.ray_cast(Vector((a, b, expected + .29)), DOWN, travel)
        if hit is not None:
            return float(hit.z)
    return None


def profile_stats(values):
    heights = np.array(values, dtype=float)
    # Exclude non-adjacent sections separated by a clipping or protected footprint.
    station = np.diff(heights[:, 0])
    short = station < 2.25
    along = np.abs(np.diff(heights[:, 3])[short] / station[short])
    across = np.abs(heights[:, 1] - heights[:, 5]) / 3.7
    return {"along_max": float(np.max(along)), "along_95pct": float(np.quantile(along, .95)),
            "cross_max": float(np.max(across)), "cross_95pct": float(np.quantile(across, .95))}


def verify(root):
    prior.BLEND = BLEND
    prior.AUDIT = "R05承接R04回读.json"
    prior.verify(root)
    frozen = read(root / prior.AUDIT)
    scene = bpy.context.scene
    changes = read(root / "中轴精修装配数据.json.gz")
    if scene.get("axis_source_scene_sha256") != changes["source_sha256"]:
        raise ValueError("中轴 R05 偏离已锁定输入")
    index = read(root / "R05场景装配索引.json")
    checks = read(root / "中轴接地与通行记录.json")
    surface = bpy.data.collections[SURFACE]
    paving = bpy.data.collections[PAVING]
    saved = {o.get("feature_id"): o for o in paving.objects}
    if set(changes["omit_environment_ids"]) & saved.keys():
        raise ValueError("旧景观道板块仍可见，造成重叠")
    copies = [o for row in index["local_exterior_overrides"].values()
              for o in bpy.data.collections[row["name"]].objects if o.get("environment_role") == "localized_site_join"]
    paving_and_sites = {o.name: (o, bounds_from_objects([o])) for o in [*paving.objects, *copies]}
    env = {}
    section_parts = defaultdict(list)
    for probe in changes["reference_checks"]:
        section_parts[probe["district"]].append(probe)
    for section in checks["sections"]:
        key = section["district"]
        rows = section["cuts"]
        points = np.array([*[r[1:3] for _, row in rows for r in row],
                           *[probe["xyz"][:2] for probe in section_parts[key]]])
        bx = (*list(points.min(axis=0) - 13.), *list(points.max(axis=0) + 13.))
        choice = [o for group in surface.children if overlap(group["bounds_xy"], bx) for o in group.objects]
        vicinity = [o for o, bounds in paving_and_sites.values() if overlap(bounds, bx)]
        terrain = object_bvh(choice, bx)
        surface_mesh = object_bvh(choice + vicinity, bx)
        read_path, old_embedded, old_visible = [], [], []
        deviation, surface_clearance, occlusions = [], [], []
        for s, row in rows:
            read_heights, old, visible = [], [], []
            for _v, x, y, h04, h04_visible, expected in row:
                h = on_deck(terrain, (x, y, expected))
                if h is None or abs(h - expected) > .037:
                    raise ValueError(f"中轴接地采样无连续三角面 {key} {(x, y, expected)} got {h}")
                read_heights.append(h)
                old.append(h04)
                visible.append(h04_visible)
                deviation.append(abs(h - expected))
                hit = surface_mesh.ray_cast(Vector((x, y, h + 1.35)), DOWN, 1.48)[0]
                if hit is None or hit.z - h > .04:
                    occlusions.append((x, y, None if hit is None else float(hit.z - h)))
                elif hit is not None:
                    surface_clearance.append(float(hit.z - h))
            read_path.append([s, *read_heights])
            old_embedded.append([s, *old])
            old_visible.append([s, *visible])
        if occlusions:
            raise ValueError(f"景观道或场地重复覆盖 {key}: {occlusions[:12]}")
        errors = defaultdict(list)
        crossing, halves = [], defaultdict(dict)
        for check in section_parts[key]:
            expected = check["xyz"][-1]
            kind = check["kind"]
            ground_probe = kind in {"junction_path", "north_crossing_grade", "north_crossing_width"}
            hit = on_deck(terrain if ground_probe else surface_mesh, check["xyz"])
            limit = .042 if ground_probe else .025
            if hit is None or abs(hit - expected) > limit:
                raise ValueError(f"现场构件未贴合预期 {key} {kind} {check['xyz']} got {hit}")
            errors[kind].append(abs(hit - expected))
            if kind == "north_crossing_grade":
                crossing.append([check["station"], hit])
            if kind == "north_crossing_width":
                halves[check["station"]][check["offset"]] = hit
        geometry = saved[f"CAMPUS/R05/PAVING/{key}"]
        if geometry.get("display_state") != "documented_alignment_inferred_unit_detail":
            raise ValueError("道路显示尺寸不能标为实测")
        env[key] = {
            "length_m": section["length_m"], "section_stations": len(rows),
            "support_rays": len(deviation), "max_support_error_m": max(deviation),
            "max_paving_reveal_above_ground_m": max(surface_clearance),
            "old_embedded_profile": profile_stats(old_embedded),
            "old_visible_profile": profile_stats(old_visible),
            "readback_R05_profile": profile_stats(read_path),
            "component_probes": {k: {"count": len(vals), "max_error_m": max(vals)} for k, vals in errors.items()},
            "readback_stations": read_path,
        }
        if crossing:
            points = np.array(sorted(crossing))
            grade = float(np.max(np.abs(np.diff(points[:, 1]) / np.diff(points[:, 0]))))
            if grade > .29:
                raise ValueError(f"北湖横向接道仍有不连续陡坡 {grade:.3f}")
            crossfall = max((max(v.values()) - min(v.values())) / (max(v) - min(v)) for v in halves.values())
            if crossfall > .105:
                raise ValueError(f"北湖横向接道路幅缺少连续侧面 {crossfall:.3f}")
            env[key]["north_crossing_max_grade"] = grade
            env[key]["north_crossing_max_crossfall"] = crossfall
    west = env["west_north"]
    east = env["east_teaching"]
    if west["readback_R05_profile"]["along_max"] > .18 or east["readback_R05_profile"]["along_max"] > .19:
        raise ValueError("已修整路段仍存在过陡的局部断坡")
    write(root / AUDIT, {
        "passed": True, "blend_sha256": sha(root / BLEND), "source_scene_sha256": changes["source_sha256"],
        "reopened_relative_libraries": frozen["reopened_relative_libraries"],
        "building_world_point_checks": frozen["unchanged_world_point_checks"],
        "max_unchanged_world_delta_m": frozen["max_unchanged_world_delta_m"],
        "r03_environment_objects": frozen["r03_environment_objects"],
        "existing_massing_parts": frozen["existing_massing_parts"], "trees": frozen["tree_instances"],
        "districts": env, "matched_same_level_junctions": len(checks["treated_junctions"]),
        "omitted_old_paving_batches": len(changes["omit_environment_ids"]),
        "adjusted_branch_paving_batches": len(changes["paving_grade_updates"]),
        "prior_road_lake_controls": frozen["checks"], "display_reference": "EGM2008",
    })
    print("R05 VERIFIED", {k: (v["section_stations"], v["readback_R05_profile"]) for k, v in env.items()}, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("build", "verify"))
    cli.add_argument("--root", type=Path, default=ROOT)
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    (build if args.action == "build" else verify)(args.root.resolve())

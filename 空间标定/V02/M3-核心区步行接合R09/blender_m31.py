"""Assemble and check the independent M3.1 campus scene from the accepted R06 save."""

import argparse
from collections import defaultdict
import json
from math import floor
from pathlib import Path
from shutil import copyfile
import sys

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
BLEND = "中山大学南校园_全校园环境R08.blend"
AUDIT = "全校园R08保存版复核.json"
BASE_AUDIT = "R08承接R06回读.json"
INDEX = "R08场景装配索引.json"
GROUP = "M3.1 · 地表接合复核机位"
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
import blender_entry as r06
from blender_campus_environment import (
    DOWN, EAST, PAVING, PILOT, SURFACE, attach, bounds_from_objects, mesh,
    object_bvh, overlap, read, sha, tile_key, write,
)


def active_buildings():
    details = bpy.data.collections[r06.r05.prior.DETAILS]
    groups = [group for group in details.children_recursive if group.get("integration_scope") == "exterior"]
    return details, {group["part_id"][-6:]: group for group in groups}


def update_environment(rows):
    layer = bpy.data.collections[PAVING]
    current = {obj.get("feature_id"): obj for obj in layer.objects}
    for row in rows:
        old = current[row["feature_id"]]
        if row["action"] == "replace":
            adjusted = mesh(layer, f"{old.name} · R08", row["vertices"], row["faces"], row["materials"])
            for key, value in old.items():
                adjusted[key] = value
            adjusted["scene_display_revision"] = "M3.1-R08"
        bpy.data.objects.remove(old, do_unlink=True)


def update_sites(rows):
    details, existing = active_buildings()
    actions = defaultdict(dict)
    for row in rows:
        actions[row["part"]][row["component"]] = row
    result = {}
    for part, changes in actions.items():
        original = existing[part]
        owners = [group for group in details.children_recursive if original.name in group.children]
        if len(owners) != 1:
            raise ValueError(f"建筑场地没有唯一外观集合归属 {part}")
        owner = owners[0]
        revision = attach(owner, f"R08 {part} · 场地接点显示副本")
        for key, value in original.items():
            revision[key] = value
        changed = set()
        for obj in original.all_objects:
            key = obj.get("component_id")
            if key not in changes:
                revision.objects.link(obj)
                continue
            row = changes[key]
            if row["action"] == "replace":
                updated = mesh(revision, f"{obj.name} · R08", row["vertices"], row["faces"], row["materials"],
                               obj.data.polygons[0].use_smooth)
                for label, value in obj.items():
                    updated[label] = value
                updated["scene_display_revision"] = "M3.1-R08"
                updated["environment_role"] = "localized_site_join"
                updated["display_state"] = "retained_site_outside_shared_ground"
            changed.add(key)
        if changed != changes.keys():
            raise ValueError(f"场地修改缺少目标构件 {part} {changes.keys() - changed}")
        owner.children.unlink(original)
        result[part] = {"name": revision.name, "bounds": bounds_from_objects(revision.all_objects),
                        "edited_components": sorted(changed)}
    return result


def set_tree_contacts(root, rows):
    prior = r06.r05.prior
    reference = root / "取证暂存" / "R06承接原件"
    positions = read(reference / prior.R04_POINTS)
    trees = {obj.get("feature_id"): obj for obj in bpy.data.collections[prior.R04_TREES].all_objects}
    moved = {row["id"]: row for row in rows}
    by_id = {row["id"]: row for row in positions["points"]}
    for key, row in moved.items():
        tree = trees[key]
        if (tree.location.xy - Vector(row["xy_z_m"][:2])).length > .001:
            raise ValueError(f"树脚显示对象的水平定位已变 {key}")
        tree.location.z = row["xy_z_m"][2]
        tree["scene_display_revision"] = "M3.1-R08"
        by_id[key]["xy_z_m"] = row["xy_z_m"]
    positions["R08_adjusted_existing_roots"] = rows
    write(root / prior.R04_POINTS, positions)


def add_cameras(scene, choices):
    group = attach(scene.collection, GROUP)
    for shot in choices:
        name, position, target, scale, lens = shot["camera"]
        data = bpy.data.cameras.new(name)
        data.lens = lens
        data.clip_start, data.clip_end = .08, 4300.
        if scale:
            data.type, data.ortho_scale, data.sensor_fit = "ORTHO", scale, "HORIZONTAL"
        obj = bpy.data.objects.new(name, data)
        group.objects.link(obj)
        obj.location = position
        if position[:2] != target[:2]:
            obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def build(root, source):
    reference = root / "取证暂存" / "R06承接原件"
    for name in ("入口装配数据.json.gz", "入口接地与挖填记录.json"):
        copyfile(reference / name, root / name)
    assembled = read(root / "R08场地装配.json.gz")
    pinned = read(root / "基线引用.json")
    if sha(source) != pinned["source_scene_sha256"] or assembled["source_sha256"] != pinned["source_scene_sha256"]:
        raise ValueError("M3.1 必须使用锁定的 R06 保存版")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.name = "中山大学广州校区南校园 · 全校园环境 R08"
    scene["stage"] = "M3.1 R08 全校园地形与单栋场地接合"
    scene["m31_source_scene_sha256"] = pinned["source_scene_sha256"]
    scene["m31_terrain_display_sha256"] = sha(root / "精修后连续地表.npz")
    scene["m31_vertical_display"] = "EGM2008 显示高程，不代表现场测量"
    library_records = read(root / "建筑库指纹.json")
    for library in bpy.data.libraries:
        name = Path(bpy.path.abspath(library.filepath)).name
        relative = f"建筑库/{name}"
        if sha(root / relative) != library_records[relative]:
            raise ValueError(f"冻结白模库校验失败 {relative}")
        library.filepath = "//" + relative

    r06.r05.prior.rebuild_tiles(scene, root, assembled, read(root / "精修参数.json"))
    for x, y in assembled["affected_tiles"]:
        group = bpy.data.collections[tile_key(x, y) + " · 连续地表"]
        for obj in group.objects:
            obj["source_ids_json"] = '["R06-FROZEN-TIN","M3.1-R08-PATCHES"]'
            obj["scene_display_revision"] = "M3.1-R08"
    update_environment(assembled["environment_actions"])
    updated_sites = update_sites(assembled["site_actions"])
    set_tree_contacts(root, assembled["tree_moves"])
    add_cameras(scene, read(root / "R08机位.json"))
    bpy.context.view_layer.update()

    index = read(root / "R06场景装配索引.json")
    index["local_exterior_overrides"].update(updated_sites)
    spatial = index["render_spatial_index"]
    spatial["terrain_tiles"] = {col.name: list(col["bounds_xy"]) for col in bpy.data.collections[SURFACE].children}
    spatial["environment_objects"] = {obj.name: bounds_from_objects([obj]) for layer in (PAVING, EAST, PILOT)
                                      for obj in bpy.data.collections[layer].objects}
    write(root / INDEX, index)
    # The inherited route check uses this compatibility index for the active R08 collections.
    write(root / "R05场景装配索引.json", index)
    scene.render.filepath = "//"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND), compress=True, relative_remap=False)
    print("R08 SAVED", sha(root / BLEND), "tiles", len(spatial["terrain_tiles"]), "site groups", len(updated_sites), flush=True)


def material_hit(obj, xyz):
    inverse = obj.matrix_world.inverted()
    local = inverse @ Vector((xyz[0], xyz[1], xyz[2] + .12))
    direction = inverse.to_3x3() @ DOWN
    hit, _, _, index = obj.ray_cast(local, direction, distance=.24)
    if not hit:
        return None
    return obj.data.materials[obj.data.polygons[index].material_index].name


def verify(root):
    r06.BLEND, r06.AUDIT = BLEND, BASE_AUDIT
    r06.verification(root)
    inherited = read(root / BASE_AUDIT)
    manifest = read(root / "基线引用.json")
    catalog = read(root / "R08补片与控制点.json")
    assembly = read(root / "R08场地装配.json.gz")
    scene = bpy.context.scene
    if scene.get("m31_source_scene_sha256") != manifest["source_scene_sha256"]:
        raise ValueError("重开 R08 未找到正确的基线指纹")
    if scene.get("m31_terrain_display_sha256") != sha(root / "精修后连续地表.npz"):
        raise ValueError("重开 R08 的地表与装配网格指纹不同")
    terrain_groups = bpy.data.collections[SURFACE].children
    current = active_buildings()[1]
    building_pieces = {part: {obj.get("component_id"): obj for obj in col.all_objects if obj.type == "MESH"}
                       for part, col in current.items()}
    paving = {obj.get("feature_id"): obj for obj in bpy.data.collections[PAVING].objects}
    for row in assembly["site_actions"]:
        target = building_pieces[row["part"]].get(row["component"])
        if row["action"] == "remove" and target is not None:
            raise ValueError(f"已合入连续地表的场地面仍可见 {row['component']}")
        if row["action"] == "replace" and (target is None or target.get("scene_display_revision") != "M3.1-R08"):
            raise ValueError(f"缺少新版场地网格 {row['component']}")

    cell_size = 100.
    cells = defaultdict(list)
    for control in catalog["probes"]:
        x, y, _ = control["xyz"]
        cells[(floor(x/cell_size), floor(y/cell_size))].append(control)
    result = defaultdict(list)
    material_controls = 0
    site_surface_kinds = {"stone_paver_support", "retained_closed_paving", "retained_approach_deck", "retained_local_grade"}
    for (i, j), controls in sorted(cells.items()):
        x, y = i * cell_size, j * cell_size
        window = (x-1, y-1, x+cell_size+1, y+cell_size+1)
        ground = [obj for group in terrain_groups if overlap(group["bounds_xy"], window) for obj in group.objects]
        bounds = [(obj, bounds_from_objects([obj])) for obj in ground]
        area = object_bvh(ground, window)
        for control in controls:
            x, y, z = control["xyz"]
            xy = (x, y)
            kind = control["kind"]
            tolerance = control.get("tolerance_m", .03)
            expected_ground = control.get("expected_tin_z", z)
            entry = dict(control)
            if kind != "visible":
                actual = r06.z_at(area, xy, expected_ground)
                if actual is None or abs(actual - expected_ground) > tolerance:
                    raise ValueError(f"保存版地表检查失败 {kind} {control} 回读={actual}")
                entry["ground_readback_m"] = actual
                entry["ground_error_m"] = abs(actual - expected_ground)
            if kind == "terrain_material":
                names = {material_hit(obj, (x, y, expected_ground)) for obj, box in bounds
                         if overlap(box, (x-.001, y-.001, x+.001, y+.001))} - {None}
                if names != {"全校 · " + control["material_name"]}:
                    raise ValueError(f"园东路保存版沥青覆盖错误 {control} {sorted(names)}")
                entry["material_readback"] = next(iter(names))
                material_controls += 1
            if kind == "visible" or kind in site_surface_kinds:
                part = control["part"]
                name = control.get("surface", control.get("component"))
                target = paving.get(name) or building_pieces[part].get(name)
                if target is None:
                    raise ValueError(f"保存版场地支承找不到构件 {part} {name}")
                actual = r06.component_z(target, xy, z)
                if actual is None or abs(actual - z) > tolerance:
                    raise ValueError(f"保存版可见面检查失败 {kind} {control} 回读={actual}")
                entry["visible_readback_m"] = actual
                entry["visible_error_m"] = abs(actual - z)
                if "ground_readback_m" in entry:
                    clearance = actual - entry["ground_readback_m"]
                    entry["support_clearance_m"] = clearance
                    if kind in site_surface_kinds - {"retained_local_grade"} and not (.002 < clearance < .03):
                        raise ValueError(f"保存的铺装重叠或浮空 {part} {name} {clearance:.5f}m")
            result[kind].append(entry)

    statistics = {kind: {"count": len(rows),
                         "max_ground_error_m": max((p.get("ground_error_m", 0.) for p in rows)),
                         "max_visible_error_m": max((p.get("visible_error_m", 0.) for p in rows))}
                  for kind, rows in result.items()}
    outlet = {
        "passed": True, "blend_sha256": sha(root / BLEND), "baseline_sha256": manifest["source_scene_sha256"],
        "relative_library_count": inherited["reopened_libraries"], "massing_parts": inherited["massing_parts"],
        "building_world_point_checks": inherited["building_world_point_checks"],
        "max_unchanged_world_delta_m": inherited["max_unchanged_world_delta_m"],
        "retained_route_probes": inherited["retained_R05_route_probes"],
        "terrain_tiles": len(terrain_groups), "new_probes": len(catalog["probes"]),
        "paving_material_probes": material_controls, "probe_statistics": statistics, "probes": result,
        "site_actions": [{key: row[key] for key in ("part", "component", "action", "reason")}
                         for row in assembly["site_actions"]],
        "display_reference": "EGM2008", "excluded_R07": True,
    }
    write(root / AUDIT, outlet)
    print("R08 VERIFIED", outlet["blend_sha256"], "controls", outlet["new_probes"], statistics, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify"))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    root = args.root.resolve()
    if args.action == "build":
        source = args.source or Path(read(root / "基线引用.json")["source_scene"])
        build(root, source.resolve())
    else:
        verify(root)


if __name__ == "__main__":
    main()

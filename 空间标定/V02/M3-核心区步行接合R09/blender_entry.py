"""Assemble the R06 forecourts and audit the saved approach and step meshes."""

import argparse
import gzip
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector
import numpy as np


ROOT = Path(__file__).resolve().parent
BLEND = "中山大学南校园_全校园环境R06.blend"
AUDIT = "全校园R06保存版复核.json"
R05_AUDIT = "R06承接R05回读.json"
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
import blender_axis as r05
from blender_campus_environment import (DOWN, EAST, PAVING, PILOT, SURFACE, attach, bounds_from_objects, mesh,
                                        object_bvh, overlap, read, sha, write)


def add_cameras(scene, root):
    group = attach(scene.collection, "R06 · 校道至门阶机位")
    for view in read(root / "入口机位.json"):
        label, location, focus, _, lens = view["camera"]
        cam = bpy.data.cameras.new(f"R06 · {label}")
        cam.lens, cam.clip_start, cam.clip_end = lens, .08, 4600.
        obj = bpy.data.objects.new(cam.name, cam)
        group.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (Vector(focus) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_tree_contacts(root, changes, source):
    prior = r05.prior
    reference = read(source.parent / prior.R04_POINTS)
    trees = {o.get("feature_id"): o for o in bpy.data.collections[prior.R04_TREES].all_objects}
    active = changes["tree_moves"]
    moved, omitted, kept = [], [], []
    for point in reference["points"]:
        key = point["id"]
        if key not in active:
            kept.append(point)
            continue
        obj = trees[key]
        value = active[key]
        if value is None:
            bpy.data.objects.remove(obj, do_unlink=True)
            omitted.append(key)
            continue
        if abs(point["xy_z_m"][2] - value) > .0001:
            moved.append({"id": key, "previous_z_m":point["xy_z_m"][2], "display_z_m":value})
        obj.location.z = value
        point["xy_z_m"][2] = value
        kept.append(point)
    reference.update({"points": kept, "visible": len(kept),
                      "R06_adjusted_roots": moved, "R06_cleared_paving": omitted})
    write(root / prior.R04_POINTS, reference)


def build(root, source):
    changes = read(root / "入口装配数据.json.gz")
    if sha(source) != changes["source_sha256"]:
        raise ValueError("入口装配与 R05 保存版指纹不同")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.name = "中山大学广州校区南校园 · 全校园环境 R06"
    scene["stage"] = "M3 R06 入口铺地、踏步接合与墙脚"
    scene["entry_source_scene_sha256"] = changes["source_sha256"]
    for lib in bpy.data.libraries:
        name = Path(bpy.path.abspath(lib.filepath)).name
        if not (root / "建筑库" / name).exists():
            raise FileNotFoundError(name)
        lib.filepath = "//建筑库/" + name
    r05.prior.rebuild_tiles(scene, root, changes, read(root / "精修参数.json"))
    site_revisions = r05.clip_building_sites(changes)
    for item in site_revisions.values():
        group = bpy.data.collections[item["name"]]
        group.name = group.name.replace("R05 ", "R06 ", 1)
        item["name"] = group.name
        for obj in group.objects:
            if obj.get("component_id") in item["edited_components"]:
                obj["scene_display_revision"] = "M3-R06"
    inherited = read(source.parent / "精修场地网格.json.gz")
    inherited["building_site_changes"].update({
        k: {i: True for i in data} for k,data in changes["site_display_copies"].items()})
    with gzip.open(root / "精修场地网格.json.gz","wt",encoding="utf-8") as stream:
        json.dump(inherited,stream,ensure_ascii=False,separators=(",",":"))
    paving = bpy.data.collections[PAVING]
    for row in changes["objects"]:
        obj = mesh(paving, row["name"], row["vertices"], row["faces"], row["materials"])
        obj["feature_id"] = row["id"]
        obj["environment_role"] = row["role"]
        obj["display_state"] = "documented_stair_display_interpretation"
        obj["source_ids_json"] = json.dumps(row["source_ids"], ensure_ascii=False)
        obj["scene_display_revision"] = "M3-R06"
    set_tree_contacts(root, changes, source)
    add_cameras(scene, root)
    bpy.context.view_layer.update()
    carry = read(root / "R05场景装配索引.json")
    carry["local_exterior_overrides"].update(site_revisions)
    index = carry["render_spatial_index"]
    index["terrain_tiles"] = {c.name: list(c["bounds_xy"]) for c in bpy.data.collections[SURFACE].children}
    index["environment_objects"] = {o.name: bounds_from_objects([o])
                                    for k in (PAVING, EAST, PILOT) for o in bpy.data.collections[k].objects}
    write(root / "R06场景装配索引.json", carry)
    scene.render.filepath = "//"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND), compress=True, relative_remap=False)
    print("R06 SAVED", sha(root / BLEND), "paving assemblies", len(changes["objects"]), flush=True)


def verified_clipped_bounds(objects, box_xy):
    return [o for o in objects if o.type=="MESH" and overlap(bounds_from_objects([o]), box_xy)]


def z_at(tree, xy, around):
    for dx, dy in ((0.,0.),(.00017,0.),(-.00017,0.),(0.,.00017),(0.,-.00017)):
        hit = tree.ray_cast(Vector((xy[0]+dx, xy[1]+dy, around+.30)), DOWN, .68)[0]
        if hit is not None:
            return float(hit.z)
    return None


def component_z(obj, xy, around):
    inverse = obj.matrix_world.inverted()
    a = inverse @ Vector((*xy, around+.20))
    ray = inverse.to_3x3() @ DOWN
    result, local, _, _ = obj.ray_cast(a, ray, distance=.53)
    return float((obj.matrix_world @ local).z) if result else None


def verification(root):
    r05.BLEND, r05.AUDIT = BLEND, R05_AUDIT
    r05.verify(root)
    carry = read(root / R05_AUDIT)
    changes = read(root / "入口装配数据.json.gz")
    if bpy.context.scene.get("entry_source_scene_sha256") != changes["source_sha256"]:
        raise ValueError("R06 混入了未锁定的 R05 场景")
    details = bpy.data.collections[r05.prior.DETAILS]
    assets = {c.get("part_id", "")[-6:]: c for c in details.children_recursive
              if c.get("integration_scope") == "exterior"}
    expected = read(root / "入口接地与挖填记录.json")
    paving = list(bpy.data.collections[PAVING].objects)
    terrain = bpy.data.collections[SURFACE]
    results = {}
    for key, setting in expected["sites"].items():
        footlist = changes["controls"][key]["stairs"]
        samples = expected["readback_profiles"][key]
        stakes = changes["controls"][key]["stones"]
        regions = np.array([*[point["xy"] for trace in samples for point in trace["samples"]],
                            *[r["foot"] for r in footlist], *[r["xyz"][:2] for r in stakes]])
        bounds = (*list(regions.min(axis=0)-3), *list(regions.max(axis=0)+3))
        neighborhood = [o for col in terrain.children if overlap(col["bounds_xy"], bounds) for o in col.objects]
        display = object_bvh(neighborhood + verified_clipped_bounds(paving, bounds), bounds)
        outer = [obj for obj in assets[setting["part"]].all_objects if obj.get("component_id")==setting["foot_component"]]
        if len(outer)!=1:
            raise ValueError(f"无法定位 R05 原阶梯对象 {setting['name']}")
        stair = outer[0]
        toes = []
        for probe in footlist:
            floor = z_at(display, probe["foot"], probe["foot_target_z_m"])
            tread = component_z(stair, probe["tread"], probe["first_tread_z_m"])
            if floor is None or tread is None:
                raise ValueError(f"入口首阶支承存在断点 {setting['name']} {probe}")
            rise = tread-floor
            if abs(tread-probe["first_tread_z_m"]) > .002 or abs(rise-probe["desired_first_rise_m"]) > .033:
                raise ValueError(f"入口首阶与铺地标高不符 {setting['name']} {probe['u_m']:.2f} {floor:.4f} {rise:.4f}")
            toes.append({"u_m":probe["u_m"], "finished_floor_m":floor, "tread_z_m":tread, "risers_m":rise})
        stones = []
        for check in stakes:
            x,y,z=check["xyz"]
            actual=z_at(display,(x,y),z)
            if actual is None or abs(actual-z)>.014:
                raise ValueError(f"铺石接地实例回读不同 {setting['name']} {check['xyz']} {actual}")
            stones.append(abs(actual-z))
        trace_reports = []
        for course in samples:
            observed = []
            for station in course["samples"]:
                vert = z_at(display, station["xy"], station["desired_ground_z_m"])
                if vert is None or abs(vert-station["desired_ground_z_m"]) > .041:
                    raise ValueError(f"进门路线出现悬空、埋入或断裂 {setting['name']} {station} {vert}")
                observed.append({**station, "saved_finished_z_m":vert})
            z = np.array([p["saved_finished_z_m"] for p in observed])
            longest_step = float(np.max(abs(np.diff(z))))
            if longest_step > .043:
                raise ValueError(f"入口步行通道存在突变 {setting['name']} {longest_step:.4f}")
            trace_reports.append({"u_m":course["u_m"], "max_sample_step_m":longest_step, "samples":observed})
        results[key] = {"part":setting["part"], "toe_points":toes, "path_traces":trace_reports,
                        "paving_probes":len(stones), "max_paving_error_m":max(stones,default=.0),
                        "first_rise_range_m":[min(q["risers_m"] for q in toes),max(q["risers_m"] for q in toes)]}
    # Confirm the archived paired-paving object still contributes the original
    # east slab, with the independently fitted approach now owning the west.
    old_apron = "continuous_stone_paving_at_both_stair_toes"
    selected = next(obj for obj in assets["000291"].all_objects if obj.get("component_id")==old_apron)
    selected.data.calc_loop_triangles()
    if len(selected.data.loop_triangles)!=12 or min((selected.matrix_world@v.co).x for v in selected.data.vertices) < 193.5:
        raise ValueError("一教入口显示副本与实际保留的东侧铺地不同")
    audit = {"passed":True, "blend_sha256":sha(root/BLEND), "source_sha256":changes["source_sha256"],
             "reopened_libraries":carry["reopened_relative_libraries"],
             "detailed_buildings":carry["reopened_relative_libraries"], "massing_parts":carry["existing_massing_parts"],
             "building_world_point_checks":carry["building_world_point_checks"],
             "max_unchanged_world_delta_m":carry["max_unchanged_world_delta_m"],
             "retained_R05_route_probes":sum(p["support_rays"] for p in carry["districts"].values()),
             "entrances":results, "display_reference":"EGM2008"}
    write(root/AUDIT,audit)
    print("R06 VERIFIED", audit["blend_sha256"],
          {k:(len(v["toe_points"]),v["first_rise_range_m"]) for k,v in results.items()}, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build","verify"))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action=="build":
        build(args.root.resolve(),args.source.resolve())
    else:
        verification(args.root.resolve())


if __name__ == "__main__":
    main()

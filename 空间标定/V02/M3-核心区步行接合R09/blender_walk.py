"""Assemble R09 without changing the archived campus or its building libraries."""

import argparse
import gzip
import json
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector
import numpy as np


ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
import blender_m31 as r08
from blender_campus_environment import (
    SURFACE, attach, bounds_from_objects, compact, mesh, object_bvh, overlap, read, sha, tile_key, write,
)
from 准备基线 import BASE, SOURCE_NAME


BLEND = "中山大学南校园_全校园环境R09.blend"
AUDIT = "R09保存版复核.json"
DISPLAY_FIXES = (
    {"part":"000291", "component":"continuous_stone_paving_at_both_stair_toes", "kind":"flat_apron"},
    {"part":"000284", "component":"SITE.N_ENTRY_TREADS", "kind":"outward_treads"},
)


def signed_volume(obj):
    shell = bmesh.new()
    try:
        shell.from_mesh(obj.data)
        if not all(edge.is_manifold for edge in shell.edges):
            raise ValueError(f"踏步不是闭合表面 {obj.name}")
        shell.transform(obj.matrix_world)
        shell.normal_update()
        return shell.calc_volume(signed=True)
    finally:
        shell.free()


def change_site(action):
    details, buildings = r08.active_buildings()
    group = buildings[action["part"]]
    owners = [col for col in details.children_recursive if group.name in col.children]
    if len(owners) != 1:
        raise ValueError(f"建筑外观没有唯一父项 {action['part']}")
    owner, = owners
    out = attach(owner, f"R09 {action['part']} · 入口场地接合")
    for key, item in group.items():
        out[key] = item
    landed = False
    for obj in group.all_objects:
        if obj.get("component_id") != action["component"]:
            out.objects.link(obj)
            continue
        landed = True
        kind = action.get("kind", "retained_pavers_with_tin_bearing_bed")
        if kind == "retired_display_surface":
            continue
        if kind in {"flat_apron", "outward_treads"}:
            updated = obj.copy()
            updated.data = obj.data.copy()
            out.objects.link(updated)
            if kind == "outward_treads":
                if signed_volume(obj) >= 0:
                    raise ValueError("北侧踏步的冻结绕序已发生变化")
                updated.data.flip_normals()
            else:
                for face in updated.data.polygons:
                    face.use_smooth = False
            updated.data.update()
        else:
            positions, faces = compact(np.asarray(action["vertices"]), np.asarray(action["faces"], dtype=np.int32))
            updated = mesh(out, f"{obj.name} · R09", positions.tolist(), faces, action["materials"])
            for key, item in obj.items():
                updated[key] = item
            for i, slot in enumerate(np.unique(faces[:, 3])):
                updated.data.materials[i] = obj.data.materials[int(slot)]
        updated["scene_display_revision"] = "M3-R09"
        updated["display_state"] = kind
    if not landed:
        raise ValueError(f"找不到石缝底接合目标 {action['component']}")
    owner.children.unlink(group)
    return {"name": out.name, "bounds": bounds_from_objects(out.all_objects), "edited_components": [action["component"]]}


def carry_checks(root, cuts, changes):
    replaced = {(p["part"], p["component"]) for p in cuts}
    source = read(root / "原R08_R08补片与控制点.json")
    superseded = [control for cut in cuts for control in cut["replaced_R08_probes"]]
    source["probes"] = [p for p in source["probes"] if p not in superseded]
    source["superseded_for_R09"] = superseded
    write(root / "R08补片与控制点.json", source)
    package = read(root / "原R08_R08场地装配.json.gz")
    package["site_actions"] = [p for p in package["site_actions"] if (p["part"],p["component"]) not in replaced]
    with gzip.open(root / "R08场地装配.json.gz", "wt", encoding="utf-8", compresslevel=6) as out:
        json.dump(package,out,ensure_ascii=False,separators=(",", ":"))
    inherited = read(root / "原R08_精修场地网格.json.gz")
    for part, component in replaced:
        inherited["building_site_changes"][part][component] = None
    with gzip.open(root / "精修场地网格.json.gz", "wt", encoding="utf-8", compresslevel=6) as out:
        json.dump(inherited,out,ensure_ascii=False,separators=(",", ":"))
    write(root / "R05场景装配索引.json", changes)


def update_roots(root, updates):
    prior = r08.r06.r05.prior
    baseline = read(root / "R08树冠试配点位与来源.json")
    collection = bpy.data.collections[prior.R04_TREES]
    active = {obj.get("feature_id"): obj for obj in collection.all_objects}
    changes = {p["id"]: p for p in updates}
    kept = []
    for point in baseline["points"]:
        key = point["id"]
        if key in changes:
            obj, record = active[key], changes[key]
            target = record["display_z_m"]
            if target is None:
                bpy.data.objects.remove(obj, do_unlink=True)
                continue
            obj.location.z = target
            point["xy_z_m"][2] = target
        kept.append(point)
    baseline.update({"points": kept, "visible": len(kept), "R09_root_updates": updates})
    write(root / prior.R04_POINTS, baseline)


def link_route_interiors(source_folder):
    parent = bpy.data.collections["已加载室内"]
    for part in ("000288","000291"):
        name = f"Interior_{part}"
        if name in parent.children:
            continue
        path = source_folder / "建筑库" / f"{part}.blend"
        with bpy.data.libraries.load(str(path),link=True,relative=True) as (available,selected):
            if name not in available.collections:
                raise ValueError(f"白模库缺少待检的室内层 {part}")
            selected.collections = [name]
        parent.children.link(selected.collections[0])


def build(root, source):
    reference = read(root / "R09基线引用.json")
    assembled = read(root / "R09接地措施.json.gz")
    if sha(source) != reference["r08_scene_sha256"] or assembled["baseline_sha256"] != reference["r08_scene_sha256"]:
        raise ValueError("R09 装配基础须为锁定的 R08 文件")
    if assembled["terrain_sha256"] != sha(root / "接地网格/精修后连续地表.npz"):
        raise ValueError("地表装配文件指纹不同")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.name = "中山大学广州校区南校园 · 全校园环境 R09"
    scene["stage"] = "M3 R09 核心区步行接合"
    scene["m32_source_scene_sha256"] = reference["r08_scene_sha256"]
    scene["m32_terrain_display_sha256"] = assembled["terrain_sha256"]
    link_route_interiors(source.parent)
    expected_libraries = read(root / "建筑库指纹.json")
    for lib in bpy.data.libraries:
        name = Path(bpy.path.abspath(lib.filepath)).name
        key = f"建筑库/{name}"
        if sha(root / key) != expected_libraries[key]:
            raise ValueError(f"R09 白模库已偏离冻结包 {key}")
        lib.filepath = "//" + key
    r08.r06.r05.prior.rebuild_tiles(scene, root / "接地网格", assembled, read(root / "精修参数.json"))
    for x, y in assembled["affected_tiles"]:
        tile = bpy.data.collections[tile_key(x, y) + " · 连续地表"]
        for obj in tile.objects:
            obj["scene_display_revision"] = "M3-R09"
            obj["source_ids_json"] = '["R08-TIN","R08-SAVED-ENTRANCE-MESHES","R09-GRADE"]'
    actions = [*assembled["site_actions"], *assembled["neighboring_cuts"], *DISPLAY_FIXES]
    overrides = {action["part"]: change_site(action) for action in actions}
    update_roots(root, assembled["tree_root_updates"])
    r08.GROUP = "R09 · 核心区与入口验收机位"
    r08.add_cameras(scene, read(root / "机位.json") + read(root / "路线机位.json"))
    for camera in bpy.data.collections[r08.GROUP].objects:
        camera.data.clip_start = .1
    bpy.context.view_layer.update()
    index = read(root / "R08场景装配索引.json")
    index["local_exterior_overrides"].update(overrides)
    index["render_spatial_index"]["terrain_tiles"] = {group.name: list(group["bounds_xy"])
                                                     for group in bpy.data.collections[SURFACE].children}
    write(root / "R09场景装配索引.json", index)
    carry_checks(root, assembled["neighboring_cuts"], index)
    from 中轴通行复验 import install_walk_camera
    install_walk_camera(root, scene, bpy.data.collections[r08.GROUP])
    scene.render.filepath = "//"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND), compress=True, relative_remap=False)
    print("R09 SAVED", sha(root / BLEND), "affected tiles", len(assembled["affected_tiles"]), flush=True)


def same_faces(obj, points, source_faces):
    obj.data.calc_loop_triangles()
    matrix = np.asarray(obj.matrix_world)
    raw = np.asarray([v.co[:] for v in obj.data.vertices])
    stored = raw @ matrix[:3,:3].T + matrix[:3,3]

    actual = stored[np.asarray([tri.vertices[:] for tri in obj.data.loop_triangles])]
    expected = np.asarray(points)[np.asarray(source_faces)[:, :3]]
    return actual.shape == expected.shape and np.max(np.abs(actual - expected)) <= .0001


def check_support(root):
    assembly = read(root / "R09接地措施.json.gz")
    source = read(root / "R08目标场地保存网格.json.gz")
    scene = bpy.context.scene
    if scene.get("m32_source_scene_sha256") != assembly["baseline_sha256"] or (
        scene.get("m32_terrain_display_sha256") != sha(root / "接地网格/精修后连续地表.npz")
    ):
        raise ValueError("重开 R09 场景指纹不同")
    groups = bpy.data.collections[SURFACE].children
    _, buildings = r08.active_buildings()
    sources = {(r["part"], r["component"]): r for r in source["mesh"]}
    for row in assembly["site_actions"]:
        sources[(row["part"], row["component"])] = row
    result = []
    for patch in assembly["patches"]:
        coordinates = [p["xyz"] for c in patch["components"] for p in c["support_controls"]]
        xy = np.asarray(coordinates + patch["seam_controls"])[:, :2]
        box = (*list(xy.min(axis=0)-.75), *list(xy.max(axis=0)+.75))
        terrain = object_bvh([o for col in groups if overlap(col["bounds_xy"], box) for o in col.objects], box)
        active = {o.get("component_id"): o for o in buildings[patch["part"]].all_objects if o.type == "MESH"}
        seam = []
        for x, y, z in patch["seam_controls"]:
            hit = r08.r06.z_at(terrain, (x,y), z)
            if hit is None or abs(hit-z) > .01:
                raise ValueError(f"R09 地表保存网格外缘失去连续 {patch['part']} {(x,y,z)} {hit}")
            seam.append(abs(hit-z))
        for row in patch["components"]:
            obj = active[row["component"]]
            old = sources[(row["part"], row["component"])]
            if not same_faces(obj, old["vertices"], old["faces"]):
                raise ValueError(f"原铺装顶点或三角面发生变化 {row['component']}")
            errors, clearance = [], []
            points = []
            for test in row["support_controls"]:
                x,y,z = test["xyz"]
                plane = r08.r06.z_at(terrain,(x,y),test["support_z"])
                actual = r08.r06.component_z(obj,(x,y),z)
                if plane is None or actual is None or abs(actual-z)>.004 or abs(plane-test["support_z"])>.004:
                    raise ValueError(f"保存铺装或承托高程不同 {row['component']} {test} {actual} {plane}")
                difference = actual - plane
                if not .005 <= difference <= .032:
                    raise ValueError(f"保存铺装穿入或浮离承托地表 {row['component']} {test} {difference}")
                clearance.append(difference)
                errors.append(max(abs(actual-z),abs(plane-test["support_z"])))
                points.append([x,y,actual,plane])
            result.append({"part": row["part"], "name": row["name"], "component": row["component"],
                           "source_triangle_count": len(old["faces"]), "support_checks": len(errors),
                           "maximum_z_error_m": max(errors), "clearance_m": [min(clearance),max(clearance)],
                           "seam_point_count_for_patch": len(seam), "maximum_seam_error_m": max(seam),
                           "readback_xy_top_ground": points})
    return result


def check_east_and_north(root):
    _, assets = r08.active_buildings()
    checks = {}
    for action in read(root / "R09接地措施.json.gz")["neighboring_cuts"]:
        if any(o.get("component_id")==action["component"] for o in assets[action["part"]].all_objects):
            raise ValueError("一教门前仍可见旧场地薄面")
        samples = np.asarray(action["replacement_tin_probes"])
        box = (*list(samples[:,:2].min(axis=0)-.5), *list(samples[:,:2].max(axis=0)+.5))
        surface = [o for group in bpy.data.collections[SURFACE].children if overlap(group["bounds_xy"],box) for o in group.objects]
        field = object_bvh(surface, box)
        errors = []
        for x,y,z in samples:
            hit = r08.r06.z_at(field,(x,y),z)
            if hit is None or abs(hit-z) > .01:
                raise ValueError(f"一教东门连续地表失去支承 {x} {y} {z}")
            errors.append(abs(hit-z))
        checks["retired_sheet"] = {"removed_area_m2":action["removed_projected_area_m2"],
                                   "ground_readbacks":len(errors), "max_error_m":max(errors),
                                   "previous_residual_gap_m":action["remnant_gap_m"]}
    for edit in DISPLAY_FIXES:
        obj = next(o for o in assets[edit["part"]].all_objects if o.get("component_id")==edit["component"])
        if edit["kind"] == "outward_treads":
            volume = signed_volume(obj)
            if volume <= 0:
                raise ValueError("408 北侧踏步同时需要向外的面法线")
            checks["north_stair_signed_volume_m3"] = round(volume,6)
        elif any(p.use_smooth for p in obj.data.polygons):
            raise ValueError("一教铺地大平面仍在与侧边做法线平滑")
    camera = bpy.data.objects["一教东门 · 完整邻楼"]
    original = Vector((207.,234.4,25.9))
    focus = Vector((194.7,247.5,16.6))
    direction = (focus-original).normalized()
    if (camera.data.type != "ORTHO" or abs(camera.data.ortho_scale-25.) > .0001 or
            (camera.location-original+direction*65.).length > .0002 or
            (camera.matrix_world.to_quaternion() @ Vector((0.,0.,-1.)) - direction).length > .0001):
        raise ValueError("一教东门复核机位投影已偏移")
    checks["east_camera"] = {"pullback_m":65., "ortho_scale_m":25., "clip_start_m":round(camera.data.clip_start,3)}
    return checks


def verify(root, inherited=True):
    if inherited:
        r08.BLEND, r08.AUDIT, r08.BASE_AUDIT = BLEND, "R09承接R08回读.json", "R09承接R06回读.json"
        r08.verify(root)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(root / BLEND), load_ui=False, use_scripts=False)
    support = check_support(root)
    from 检查步行路线 import inspect_routes
    routes = inspect_routes(root)
    audit = {"passed": all(row["passed"] for row in routes), "r08_regression_passed": inherited,
             "blend_sha256": sha(root / BLEND), "support": support, "routes": routes}
    audit["entrance_detail"] = check_east_and_north(root)
    from 中轴通行复验 import check_spine, camera_check
    spine = check_spine(root)
    write(root / "中轴主线保存版复核.json",spine)
    audit["central_route"] = {key:value for key,value in spine.items() if key != "sections"}
    if not spine["through_walk_passed"]:
        raise ValueError("中轴跨楼路线复验未通过")
    audit["walk_camera"] = camera_check(root,spine)
    assembly = read(root / "R09接地措施.json.gz")
    audit["superseded_R08_controls"] = [p for cut in assembly["neighboring_cuts"] for p in cut["replaced_R08_probes"]]
    if inherited:
        prior = read(root / r08.AUDIT)
        audit["baseline_relative_library_count"] = prior["relative_library_count"]
        audit["existing_massing_parts"] = prior["massing_parts"]
        audit["retained_R08_control_count"] = prior["new_probes"]
    write(root / (AUDIT if inherited else "R09快速回读.json"), audit)
    print("R09 CHECKED", audit["blend_sha256"], "supports", sum(p["support_checks"] for p in support),
          "routes", [(p["id"], p["passed"]) for p in routes], flush=True)
    if not audit["passed"]:
        raise ValueError("R09 路线有需修复的非预期中断，详见逐点数据")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify", "quick"))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source", type=Path, default=BASE / SOURCE_NAME)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.action == "build":
        build(args.root.resolve(), args.source.resolve())
    else:
        verify(args.root.resolve(), args.action == "verify")


if __name__ == "__main__":
    main()

"""Build a local R09-sourced mockup, then inspect it in an independent Blender process."""

import argparse
from collections import defaultdict
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
R16 = HERE.parents[1]
WORK = HERE / "工作"
FIXTURE = WORK / "超泉独立白模.blend"
PLAN_FIXTURE = WORK / "实际主网裁口样件.blend"
SITE_PLAN = R16 / "复核/接续/R16原TIN场地计划.npz"
TIN = V02 / "M3-核心区步行接合R09/接地网格/精修后连续地表.npz"
LOCK = "b75ac5f2eddf4fdac272c6c26a1246b0a078b1888505ad7710f02336755aa0d3"
sys.path.insert(0, str(HERE))
import fountain_16 as fountain


VIEWS = {
    "向北": ((111.7, 316.55, 17.85), (113.7, 334.6, 13.94), 27., 0.),
    "向南": ((115.5, 352.9, 18.24), (113.6, 334.5, 13.95), 28., 0.),
    "正射": ((113.63, 334.66, 68.0), (113.63, 334.66, 13.9), 42., 32.),
    "池沿近景": ((109.1, 323.85, 16.3), (113.6, 333.45, 13.85), 36., 0.),
    "喷柱": ((113.5, 314.8, 16.95), (113.6, 334.67, 18.9), 24., 0.),
}


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def native_fixture(scene):
    if digest(TIN) != LOCK:
        raise ValueError("超泉的 R09 原地表基准指纹不符")
    with np.load(TIN) as packed:
        points = packed["vertices"]
        rows = packed["faces"]
    vx, vy = points[:, 0], points[:, 1]
    bounds = (vx > 94.) & (vx < 134.) & (vy > 314.) & (vy < 356.)
    faces = np.flatnonzero(bounds[rows[:, :3]].any(axis=1))
    local = rows[faces]
    used, mapped = np.unique(local[:, :3], return_inverse=True)
    mesh = bpy.data.meshes.new("R09 超泉局部原保存地表")
    mesh.from_pydata(points[used].tolist(), [], mapped.reshape(-1, 3).tolist())
    mesh.update()
    fountain.integer_faces(mesh, fountain.SOURCE_CODE, local[:, 3])
    fountain.integer_faces(mesh, "r16_r09_source_face", faces)
    for name, lum in (("超泉局部样件 · 原场地", .54), ("超泉局部样件 · 原水面", .68)):
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (lum, lum, lum, 1.)
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", np.ascontiguousarray(local[:, 3] == 129, dtype=np.int32))
    obj = bpy.data.objects.new("R09 超泉原地表小样", mesh)
    obj["component_id"] = fountain.NATIVE
    scene.collection.objects.link(obj)
    return obj


def cameras(scene):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_valley_factor = 1.22
    scene.display.shading.curvature_ridge_factor = 1.2
    scene.display.shading.curvature_valley_factor = 1.12
    scene.display.render_aa = "8"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 1160
    scene.render.resolution_percentage = 100
    scene.world = scene.world or bpy.data.worlds.new("超泉白模环境")
    scene.world.color = (.70, .73, .76)
    for label, (pos, focus, lens, ortho) in VIEWS.items():
        camera = bpy.data.cameras.new(label)
        camera.clip_start = .04
        camera.lens = lens
        obj = bpy.data.objects.new(label, camera)
        scene.collection.objects.link(obj)
        obj.location = pos
        if ortho:
            camera.type = "ORTHO"
            camera.ortho_scale = ortho
        else:
            obj.rotation_euler = (Vector(focus) - obj.location).to_track_quat("-Z", "Y").to_euler()


def render(scene, label, suffix):
    scene.camera = scene.objects[label]
    scene.render.resolution_y = 1160 if label == "正射" else 744
    path = HERE / f"超泉_{label}_{suffix}.png"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return path.name, digest(path)


def section(trees, solids=()):
    samples = []
    for offset in np.linspace(-14.65, 14.65, 391):
        xy = (fountain.CENTER[0], fountain.CENTER[1] + offset)
        seen = {k: fountain.hit(tree, xy) for k, tree in trees.items()}
        for key in solids:
            reverse, _, _, _ = trees[key].ray_cast((*xy, 12.5), (0., 0., 1.), 3.)
            seen[f"{key}_bottom"] = float(reverse.z) if reverse else None
        samples.append({"offset_y_m": float(offset), "world_xy_m": list(xy), **seen})
    return samples


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    native = native_fixture(scene)
    cameras(scene)
    before = dict([render(scene, "向北", "原地表"), render(scene, "正射", "原地表")])
    original_section = section({"R09": fountain.rays(native)})
    answer = fountain.apply(scene)
    if fountain.apply(scene)["placed_now"]:
        raise ValueError("超泉重复执行生成了重叠部件")
    write(WORK / "装配回执.json", {"assembly": answer, "before_images": before, "source_tin_sha256": LOCK,
                               "original_section": original_section})
    write(HERE / "接地与通行留白.geojson", fountain.footprint())
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(FIXTURE), compress=True, relative_remap=False)


def reopen():
    bpy.ops.wm.open_mainfile(filepath=str(FIXTURE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    saved = fountain.review(scene)
    receipt = json.loads((WORK / "装配回执.json").read_text(encoding="utf-8"))
    parts = fountain.get_parts(scene)
    trees = {k: fountain.rays(parts[k]) for k in ("APRON", "BASIN", "COPING", "WATER", "BEDDING")}
    trees["NATIVE"] = fountain.rays(fountain.get_native(scene))
    saved_section = section(trees, ("BASIN", "COPING", "BEDDING"))
    renders = dict(receipt["before_images"])
    for label in ("正射", "向北", "向南", "池沿近景"):
        key, value = render(scene, label, "保存版")
        renders[key] = value
    fountain.display(scene, water=False, jets=False)
    key, value = render(scene, "池沿近景", "干池")
    renders[key] = value
    dry = fountain.review(scene)["water_switch"]
    fountain.display(scene, water=True, jets=True)
    key, value = render(scene, "喷柱", "演示")
    renders[key] = value
    live = fountain.review(scene)["water_switch"]
    write(HERE / "独立保存复验.json", {
        "blender_version": bpy.app.version_string, "fixture_sha256": digest(FIXTURE),
        "source_tin_sha256": LOCK, "assembly": receipt["assembly"], "view_files_sha256": renders,
        "dry_preview_switch": dry, "jet_preview_switch": live, "original_section": receipt["original_section"],
        "saved_section": saved_section, **saved,
    })
    if not saved["passed"] or any(dry.values()) or not all(live.values()):
        raise ValueError("超泉保存样件复验存在未通过项目")


def from_site_plan(plan):
    sys.path.insert(0, str(R16))
    from compose_white_r16 import triangulated, int_attribute
    with np.load(plan) as source:
        data, retained, _ = triangulated("R16 · 场地承托主网", source["triangles"])
        int_attribute(data, "source_surface_code", source["source_surface_code"][retained])
        int_attribute(data, "r16_r09_source_face", source["original_face"][retained])
    return data


def untouched_triangles(mesh):
    """Read exact saved position and origin attributes outside the rectangular crop envelope."""
    center = fountain.outline(fountain.APRON_OFFSET)
    lo, hi = center.min(axis=0), center.max(axis=0)
    vertices = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", vertices.ravel())
    mesh.calc_loop_triangles()
    results, candidates_by_source, duplicates, degenerate = {}, defaultdict(list), 0, 0
    orig = mesh.attributes["r16_r09_source_face"].data
    codes = mesh.attributes["source_surface_code"].data
    faces = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
    mesh.loop_triangles.foreach_get("vertices", faces.ravel())
    candidates = vertices[faces].astype(np.float64)
    lower, upper = candidates[:, :, :2].min(axis=1), candidates[:, :, :2].max(axis=1)
    separated = np.any((upper < lo) | (lower > hi), axis=1)
    for i, tri in enumerate(candidates):
        parent = mesh.loop_triangles[i].polygon_index
        source = (int(orig[parent].value), int(codes[parent].value))
        if not separated[i]:
            candidates_by_source[source].append(tri)
            continue
        if not np.any(np.cross(tri[1] - tri[0], tri[2] - tri[0]) != 0.):
            degenerate += 1
            continue
        key = tuple(sorted(map(tuple, tri)))
        if key in results:
            duplicates += 1
        else:
            results[key] = source
    return results, {"duplicates": duplicates, "zero_area": degenerate}, candidates_by_source


def clipped_fragment_on_source(triangle, candidates):
    triangle = np.asarray(triangle)
    for raw in candidates:
        a, b, c = raw
        u, v = b - a, c - a
        basis = np.column_stack((u[:2], v[:2]))
        if abs(np.linalg.det(basis)) < 1.e-10:
            continue
        weights = (triangle[:, :2] - a[:2]) @ np.linalg.inv(basis).T
        if weights.min() >= -.002 and weights.sum(axis=1).max() <= 1.002:
            z = a[2] + weights @ np.array((u[2], v[2]))
            if np.max(abs(z - triangle[:, 2])) <= .00020:
                return True
    return False


def build_plan(plan):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mesh = from_site_plan(plan)
    obj = bpy.data.objects.new(fountain.NATIVE, mesh)
    scene.collection.objects.link(obj)
    obj["component_id"] = fountain.NATIVE
    assembly = fountain.apply(scene)
    if fountain.apply(scene)["placed_now"]:
        raise ValueError("实际主网重复装配生成了新增组件")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(PLAN_FIXTURE), compress=True, relative_remap=False)
    write(WORK / "实际主网装配回执.json", {
        "site_plan": str(plan), "plan_sha256": digest(plan), "assembly": assembly,
    })


def reopen_plan(plan):
    bpy.ops.wm.open_mainfile(filepath=str(PLAN_FIXTURE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    receipt = json.loads((WORK / "实际主网装配回执.json").read_text(encoding="utf-8"))
    if receipt["plan_sha256"] != digest(plan):
        raise ValueError("超泉实际主网输入已经修订，请重新生成裁口样件")
    original, anomalies, by_source = untouched_triangles(from_site_plan(plan))
    current, remaining, _ = untouched_triangles(fountain.get_native(scene).data)
    extras = current.keys() - original.keys()
    off_plane = [fragment for fragment in extras
                 if not clipped_fragment_on_source(fragment, by_source.get(current[fragment], []))]
    geometry = original.keys() <= current.keys() and not off_plane
    parent_attributes = all(current.get(key) == source for key, source in original.items())
    actual = fountain.review(scene)
    passed = actual["passed"] and geometry and parent_attributes and not any(remaining.values())
    write(HERE / "R16主网裁口复验.json", {
        "blender_version": bpy.app.version_string, "fixture_sha256": digest(PLAN_FIXTURE),
        "plan_sha256": receipt["plan_sha256"], "assembly": receipt["assembly"],
        "distant_triangles_checked": len(original), "distant_mesh_positions_match": geometry,
        "distant_source_faces_and_codes_match": parent_attributes, "distant_input_anomalies": anomalies,
        "distant_saved_anomalies": remaining, "adjacent_cut_fragments_checked": len(extras),
        "adjacent_off_source_fragments": len(off_plane), **actual, "passed": passed,
    })
    if not passed:
        raise ValueError("超泉的实际主网裁口保存复验有未通过项目")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("build", "reopen", "build-site-plan", "reopen-site-plan"))
    parser.add_argument("--site-plan", type=Path, default=SITE_PLAN)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    WORK.mkdir(exist_ok=True)
    if args.stage == "build":
        build()
    elif args.stage == "reopen":
        reopen()
    elif args.stage == "build-site-plan":
        build_plan(args.site_plan.resolve())
    else:
        reopen_plan(args.site_plan.resolve())


if __name__ == "__main__":
    main()

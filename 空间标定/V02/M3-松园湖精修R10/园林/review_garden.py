"""Reopen, verify, and optionally render the saved R10 garden library."""

import argparse
import hashlib
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from build_garden import AREA, Ground, INPUTS, Line, read_json, write_json
from garden_components import material


SOURCE = HERE / "garden.blend"
R09 = HERE.parents[1] / "M3-核心区步行接合R09"
VIEWS = {
    "湖亭与善思堂": ((310.30, 345.15, 16.85), (254.00, 350.00, 13.30), 27.0),
    "亭柱瓦面与退台": ((302.62, 337.80, 14.78), (291.30, 339.70, 12.35), 37.0),
    "北岸石栏与水脚": ((285.35, 373.42, 11.42), (283.89, 382.02, 9.62), 37.0),
    "同舟轩西入口草边": ((325.76, 366.89, 10.95), (336.24, 370.78, 10.85), 38.0),
    "松涛园南弧灯具": ((386.50, 293.4, 15.31), (405.0, 302.50, 16.44), 32.0),
}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def part_geometry(obj):
    coords = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", coords)
    return coords.reshape(-1, 3)


def mesh_topology(mesh):
    loop_count = len(mesh.loops)
    edges = np.empty(loop_count, dtype=np.int32)
    vertices = np.empty(loop_count, dtype=np.int32)
    ends = np.empty(len(mesh.polygons), dtype=np.int32)
    starts = np.empty(len(mesh.polygons), dtype=np.int32)
    areas = np.empty(len(mesh.polygons), dtype=np.float32)
    mesh.loops.foreach_get("edge_index", edges)
    mesh.loops.foreach_get("vertex_index", vertices)
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.polygons.foreach_get("loop_total", ends)
    mesh.polygons.foreach_get("area", areas)
    next_vertex = np.roll(vertices, -1)
    next_vertex[starts + ends - 1] = vertices[starts]
    orientation = np.where(vertices < next_vertex, 1, -1)
    incidence = np.bincount(edges, minlength=len(mesh.edges))
    orientation_sum = np.bincount(edges, weights=orientation, minlength=len(mesh.edges))
    return {"non_manifold_edges": int(np.count_nonzero(incidence != 2)),
            "winding_edges": int(np.count_nonzero(orientation_sum)),
            "near_zero_faces": int(np.count_nonzero(areas < 1.e-11))}


def ray_tree(obj):
    xyz = part_geometry(obj)
    return BVHTree.FromPolygons(xyz.tolist(), [tuple(p.vertices) for p in obj.data.polygons])


def cast_z(tree, xy, from_z, toward):
    hit, *_ = tree.ray_cast((*xy, from_z), (0, 0, toward), 100.0)
    return None if hit is None else float(hit.z)


def path_review(ground, part_trees, records):
    # Route body envelope. The three across-width samples do not count the 4 cm edge finish.
    blocking = {cid: tree for cid, tree in part_trees.items()
                if not cid.startswith(("R10.GARDEN.plants", "R10.GARDEN.shore.herbs"))}
    specs = {item["component_id"]: item for item in records["components"]}
    checks = []
    walking_surfaces = {"north_lake_path": ("R10.GARDEN.shore.north.retaining_tread", "R10.GARDEN.shore.north.west_access_treads"),
                        "pavilion_approach": ("R10.GARDEN.pavilion.terrace.body",)}
    for route in records["footpaths"]:
        line = Line(route["centerline_xy_m"])
        samples = line.stations(0, line.length, .43)
        clear = route["clear_width_m"]
        walking_ids = walking_surfaces.get(route["id"], ())
        obstructions = []
        center_steps = []
        previous_floor = None
        valid = 0
        for t in samples:
            for side in (-.45, 0.0, .45):
                xy = line.offset(t, side * clear)
                foot = ground.z(*xy)
                for walking_id in walking_ids:
                    added = cast_z(part_trees[walking_id], xy, 60., -1)
                    if added is not None:
                        foot = max(foot, added)
                if side == 0.0:
                    if previous_floor is not None:
                        center_steps.append((abs(foot - previous_floor), t, xy))
                    previous_floor = foot
                valid += 1
                for cid, tree in blocking.items():
                    a, b = specs[cid]["bounds_m"]
                    if cid in walking_ids or not (a[0] <= xy[0] <= b[0] and a[1] <= xy[1] <= b[1]):
                        continue
                    if b[2] < foot + .12 or a[2] > foot + 1.95:
                        continue
                    hit = cast_z(tree, xy, foot + 1.951, -1)
                    if hit is not None and hit > foot + .12:
                        obstructions.append({"component_id": cid, "station_m": round(t, 3), "xy_m": xy,
                                             "intrusion_above_foot_m": round(hit - foot, 5)})
        max_change, station, xy = max(center_steps)
        checks.append({"id": route["id"], "length_m": round(line.length, 4), "sample_count": valid,
                       "max_center_support_change_between_0_43m_samples_m": max_change,
                       "max_change_station_m": station, "max_change_xy_m": xy,
                       "obstructions_under_1_95m": obstructions})
    return checks


def verify():
    scene = bpy.context.scene
    ground = Ground()
    manifest = read_json(HERE / "构件与坐标.json")
    saved_top = [c.name for c in scene.collection.children]
    collection = bpy.data.collections.get("R10_Garden")
    parts = {}
    objects = list(collection.all_objects)
    for obj in objects:
        cid = obj.get("component_id")
        if obj.type != "MESH" or cid is None or cid in parts:
            raise RuntimeError(f"Unusable R10_Garden object {obj.name}: {cid}")
        parts[cid] = obj

    ids = {rec["component_id"] for rec in manifest["components"]}
    if ids != set(parts):
        raise RuntimeError(f"Saved and documented IDs differ: {ids.symmetric_difference(parts)}")

    checks = {"filepath": SOURCE.name, "sha256": sha256(SOURCE), "collection": saved_top,
              "editable_mesh_count": len(parts), "linked_libraries": [lib.filepath for lib in bpy.data.libraries],
              "external_image_paths": [item.filepath for item in bpy.data.images if item.source == "FILE" and not item.packed_file],
                "coordinates": "EPSG:32649 V01 / metres / EGM2008 display", "mesh_checks": [], "control_vertices": [],
              "ray_probes": [], "support_contacts": []}
    checks["frozen_inputs"] = []
    for row in manifest["source_inputs"]:
        actual = sha256(HERE.parents[1] / row["path"])
        checks["frozen_inputs"].append({**row, "readback_sha256": actual, "unchanged": actual == row["sha256"]})
    trees = {}
    for cid, obj in parts.items():
        coordinates = part_geometry(obj)
        box = [coordinates.min(axis=0).tolist(), coordinates.max(axis=0).tolist()]
        spec = {"id": cid, "bounds_m": box, "vertices": len(coordinates), "polygons": len(obj.data.polygons)}
        spec.update(mesh_topology(obj.data))
        spec["inside_study_area"] = all(box[0][i] >= AREA[i] and box[1][i] <= AREA[i + 2] for i in (0, 1))
        spec["object_origin_unchanged"] = all(abs(value) < .000001 for value in obj.location)
        checks["mesh_checks"].append(spec)
        if not cid.startswith(("R10.GARDEN.plants", "R10.GARDEN.shore.herbs")):
            trees[cid] = ray_tree(obj)

    for ctl in manifest["control_vertices"]:
        obj = parts[ctl["component_id"]]
        xyz = obj.matrix_world @ obj.data.vertices[ctl["index"]].co
        checks["control_vertices"].append({**ctl, "saved_xyz_m": list(xyz),
                                            "error_m": math.dist(xyz, ctl["xyz_m"])})

    for rec in manifest["ray_probes"]:
        z = cast_z(trees[rec["component_id"]], rec["xy_m"], 65.0, -1)
        error = None if z is None else abs(z - rec["expected_z_m"])
        checks["ray_probes"].append({**rec, "saved_z_m": z, "error_m": error,
                                       "pass": z is not None and error <= .030})

    for rec in manifest["support_contacts"]:
        cid, xy = rec["component_id"], rec["xy_m"]
        if rec["role"] == "pavilion_plinth":
            surface = cast_z(trees["R10.GARDEN.pavilion.plinth"], xy, 65.0, -1)
        else:
            surface, _, triangle = ground.hit(*xy)
        if "vertex_index" in rec:
            obj = parts[cid]
            xyz = obj.matrix_world @ obj.data.vertices[rec["vertex_index"]].co
            base = float(xyz.z)
            upper = None
            crosses_support = base <= surface + .03
        else:
            base = cast_z(trees[cid], xy, rec["base_z_m"] - 1.15, 1)
            upper = cast_z(trees[cid], xy, 65., -1)
            crosses_support = upper is not None and surface is not None and upper >= surface - .03
        gap = None if surface is None or base is None else base - surface
        saved_ref_delta = None if surface is None else abs(surface - rec["expected_support_z_m"])
        checks["support_contacts"].append({**rec, "saved_base_z_m": base, "saved_ground_z_m": surface,
                                         "saved_upper_z_m": upper, "geometry_crosses_support": crosses_support,
                                         "gap_m": gap, "ground_reference_error_m": saved_ref_delta,
                                         "pass": crosses_support and gap is not None and gap <= .03 and saved_ref_delta <= .03})

    checks["walk_checks"] = path_review(ground, trees, manifest)
    checks["max_control_vertex_error_m"] = max(item["error_m"] for item in checks["control_vertices"])
    checks["max_positive_support_gap_m"] = max(0.0, *(item["gap_m"] for item in checks["support_contacts"] if item["gap_m"] is not None))
    checks["passed"] = (
        saved_top == ["R10_Garden"] and not checks["linked_libraries"] and not checks["external_image_paths"]
        and all(item["unchanged"] for item in checks["frozen_inputs"])
        and all(item["inside_study_area"] and item["object_origin_unchanged"] and not item["non_manifold_edges"]
                and not item["winding_edges"] and not item["near_zero_faces"] for item in checks["mesh_checks"])
        and checks["max_control_vertex_error_m"] <= .01
        and all(item["pass"] for item in [*checks["ray_probes"], *checks["support_contacts"]])
        and all(not route["obstructions_under_1_95m"] for route in checks["walk_checks"])
    )
    write_json(HERE / "保存版园林复核.json", checks)
    print(f"garden verify {'PASS' if checks['passed'] else 'FAIL'}: {len(parts)} meshes, {len(checks['control_vertices'])} coordinates, "
          f"{len(checks['support_contacts'])} support contacts, {sum(x['sample_count'] for x in checks['walk_checks'])} path points")
    if not checks["passed"]:
        for item in checks["mesh_checks"]:
            if item["near_zero_faces"] or item["non_manifold_edges"] or item["winding_edges"]:
                print("mesh", item["id"], item["non_manifold_edges"], item["winding_edges"], item["near_zero_faces"])
        for item in [*checks["ray_probes"], *checks["support_contacts"]]:
            if not item["pass"]:
                print("ray", item)
        for route in checks["walk_checks"]:
            if route["obstructions_under_1_95m"]:
                print("walk", route["id"], len(route["obstructions_under_1_95m"]), route["obstructions_under_1_95m"][:3])
    return checks


def dry_terrain_materials():
    green = ("4f6338", "879463")
    grasses = {0: green, 10: ("556339", "87985d"), 31: ("59664c", "99958a"), 120: ("536b3e", "819851"),
               142: ("5c6848", "818973"), 143: ("465542", "777c6b")}
    paths = {1: ("8c8776", "bcb39e"), 2: ("5b605c", "6c726f"), 9: ("646966", "777d77"),
             13: ("8e8e83", "bcb6a5"), 14: ("b0a99a", "c7c2b0"), 15: ("8f897b", "a6a093"), 47: ("a09b8c", "bbb4a2"),
             123: ("a9a395", "b9ad98")}
    return grasses, paths


def context(scene, with_forest):
    ground = Ground()
    review = bpy.data.collections.new("诊断 · R09保存地表和建筑")
    scene.collection.children.link(review)
    mesh = bpy.data.meshes.new("诊断支承 TIN")
    mesh.from_pydata(ground.vertices.tolist(), [], ground.faces[:, :3].tolist())
    mesh.update()
    terrain_obj = bpy.data.objects.new("R09 接地版局部三角面 · 诊断", mesh)
    review.objects.link(terrain_obj)
    used = np.unique(ground.faces[:, 3])
    grasses, paths = dry_terrain_materials()
    code_to_mat = {}
    for i, code in enumerate(used):
        if code == 141:
            mat = material("诊断水面", ("344639", "577b62"), .27, (2.7, 8.5, .021, (1., 1.6, 1.)), .05)
            shader = mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["IOR"].default_value = 1.333
            shader.inputs["Transmission Weight"].default_value = .09
        elif code in grasses:
            mat = material("诊断草地 " + str(code), grasses[code], .85, (1.13, 130, .008, None))
        else:
            mat = material("诊断承托面 " + str(code), paths.get(code, ("8a897b", "b8b7a7")), .78, (9, 198, .004, None))
        code_to_mat[code] = i
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", [code_to_mat[code] for code in ground.faces[:, 3]])

    # Use the assembled R09 exterior revision and fold-in ground only once.
    exterior_overrides = read_json(R09 / "R09场景装配索引.json")["local_exterior_overrides"]
    for part in ("000287", "000274", "000278"):
        assembly = read_json(R09 / "装配记录" / f"{part}.json")
        override = exterior_overrides.get(part)
        if override:
            path = R09 / "中山大学南校园_全校园环境R09.blend"
            label = override["name"]
        else:
            path = R09 / assembly["asset"]
            label = assembly["exterior"]
        absorbed_ground = {row["component"] for row in assembly["site_components"]}
        absorbed_ground.update({"site.lake_surface_near_386", "site.lakeshore_transition"})
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.collections = [label]
        for record in dst.collections:
            if record is None:
                continue
            review.children.link(record)
            for obj in record.all_objects:
                if obj is None:
                    continue
                cid = obj.get("component_id", "")
                if obj.type == "MESH" and cid in absorbed_ground:
                    obj.hide_render = True
                if obj.type in ("CAMERA", "LIGHT"):
                    obj.hide_render = True

    if with_forest:
        forest = HERE.parent / "乔木" / "trees.blend"
        if forest.is_file():
            with bpy.data.libraries.load(str(forest), link=False) as (src, dst):
                dst.collections = [name for name in src.collections if name in {"R10_Forest", "R10_Trees"}]
            for group in dst.collections:
                if group is not None:
                    review.children.link(group)

    world = bpy.data.worlds.new("诊断 · 广州有薄云午后")
    world.use_nodes = True
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.46, .53, .65, 1)
    bg.inputs["Strength"].default_value = .49
    sun_data = bpy.data.lights.new("诊断太阳", "SUN")
    sun_data.energy = 2.13
    sun_data.angle = math.radians(7.0)
    sun_data.color = (1.0, .91, .77)
    sun = bpy.data.objects.new("诊断太阳", sun_data)
    sun.rotation_euler = tuple(math.radians(x) for x in (29, -25, -27))
    review.objects.link(sun)
    camera_data = bpy.data.cameras.new("诊断取景")
    camera = bpy.data.objects.new("诊断取景", camera_data)
    review.objects.link(camera)
    return camera


def render(selected, draft, with_forest):
    scene = bpy.context.scene
    camera = context(scene, with_forest)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.samples = 14 if draft else 24
    scene.cycles.adaptive_threshold = .10 if draft else .075
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.transparent_max_bounces = 4
    scene.render.use_persistent_data = True
    scene.render.resolution_x = 940 if draft else 1320
    scene.render.resolution_y = 620 if draft else 870
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .55
    destination = INPUTS / "初次Cycles" if draft else HERE / "预览"
    destination.mkdir(exist_ok=True)
    index_path = destination / "预览索引.json"
    garden_sha = sha256(SOURCE)
    preview_records = []
    if index_path.exists():
        previous = read_json(index_path)
        if previous.get("garden_sha256") == garden_sha:
            preview_records = [row for row in previous["renders"] if Path(row["file"]).stem not in selected]
    for key in selected:
        position, target, lens = VIEWS[key]
        camera.location = position
        camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        camera.data.clip_end = 325
        target_path = destination / (key + ".png")
        scene.render.filepath = str(target_path)
        bpy.ops.render.render(write_still=True)
        preview_records.append({"file": target_path.name, "sha256": sha256(target_path),
                                "camera_xyz_m": position, "target_xyz_m": target, "lens_mm": lens})
    write_json(index_path, {"garden_sha256": garden_sha, "cycles_cpu_threads": 3, "renders": preview_records,
                            "context": "R09 support TIN plus locally appended accepted building context; render-only lighting and support materials"})


def append_check(checks):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(SOURCE), link=False) as (source, result):
        result.collections = ["R10_Garden"]
    collection = result.collections[0]
    bpy.context.scene.collection.children.link(collection)
    by_id = {obj["component_id"]: obj for obj in collection.all_objects}
    max_error = max(math.dist(by_id[row["component_id"]].matrix_world @ by_id[row["component_id"]].data.vertices[row["index"]].co,
                              row["xyz_m"]) for row in checks["control_vertices"])
    imported_ids = [*bpy.data.collections, *bpy.data.objects, *bpy.data.meshes, *bpy.data.materials]
    actually_linked = [item.name for item in imported_ids if item.library is not None]
    independent = not actually_linked and len(by_id) == checks["editable_mesh_count"] and max_error <= .01
    checks["clean_scene_append"] = {"objects": len(by_id), "marker_delta_max_m": max_error,
                                    "linked_asset_datablocks": actually_linked, "passed": independent}
    checks["passed"] &= independent
    write_json(HERE / "保存版园林复核.json", checks)
    print(f"fresh append {'PASS' if independent else 'FAIL'} with {len(by_id)} local objects and {len(actually_linked)} linked datablocks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--render", nargs="*", choices=VIEWS)
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--forest", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
    checks = verify() if args.verify else None
    if args.render is not None:
        render(args.render or list(VIEWS), args.draft, args.forest)
    if checks is not None:
        append_check(checks)
        if not checks["passed"]:
            raise RuntimeError("Garden checks failed. See 保存版园林复核.json.")


if __name__ == "__main__":
    main()

"""Install and verify the R17 campus road and water display layers in Blender."""

from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
PACKAGE = HERE / "道路白模补件.json.gz"
BRIDGE_PACKAGE = HERE / "园西湖桥白模补件.json.gz"
GEOMETRY_COLLECTION = "R17 · 道路与岸线白模补件"
BRIDGE_COLLECTION = "R17 · 园西湖石拱桥 · 推定候选"
SOURCE_CODE = "source_surface_code"
DOWN = Vector((0, 0, -1))


def load_package(path=PACKAGE):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data)), sha256(data).hexdigest()


def mesh_objects(scene):
    return [obj for obj in scene.objects if obj.type == "MESH"]


def repair_objects(scene):
    return {obj["component_id"]: obj for obj in mesh_objects(scene) if obj.get("r17_road_repair")}


def closed_edge_count(polygons):
    edges = Counter(edge for face in polygons for edge in face.edge_keys)
    return sum(uses != 2 for uses in edges.values())


def mesh_bounds(obj):
    points = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    return tuple(min(p[i] for p in points) for i in range(2)) + tuple(max(p[i] for p in points) for i in range(2))


def indexed_support(scene):
    sources = []
    for obj in mesh_objects(scene):
        if obj.get("environment_role") == "continuous_surface":
            world = obj.matrix_world.copy()
            sources.append((obj, world, world.inverted(), mesh_bounds(obj)))
    return sources


def cast_mesh(obj, world, inverse, coordinates, direction, distance):
    coordinates = (*coordinates, 1.)
    origin = Vector(tuple(sum(float(a) * b for a, b in zip(row, coordinates, strict=True)) for row in inverse[:3]))
    hit, point, normal, _ = obj.ray_cast(origin, inverse.to_3x3() @ direction, distance=distance)
    if hit:
        return world @ point, (inverse.transposed().to_3x3() @ normal).normalized()
    return None, None


def cast_surface(obj, world, inverse, xy, z):
    point, normal = cast_mesh(obj, world, inverse, (*xy, z), DOWN, 10.)
    return (float(point.z), float(normal.z)) if point is not None else (None, None)


def source_height(xy, z, support):
    x, y = xy
    hits = [cast_surface(obj, world, inverse, xy, z + 1)[0] for obj, world, inverse, limits in support
            if limits[0] - .001 <= x <= limits[2] + .001 and limits[1] - .001 <= y <= limits[3] + .001]
    return max((height for height in hits if height is not None), default=None)


def assembly_group(scene, name):
    group = bpy.data.collections.get(name)
    if group is None:
        group = bpy.data.collections.new(name)
    if group.name not in scene.collection.children:
        scene.collection.children.link(group)
    return group


def neutral_finish():
    name = "R17 · 道路白模中性表面"
    result = bpy.data.materials.get(name)
    if result is None:
        result = bpy.data.materials.new(name)
        result.diffuse_color = (.48, .48, .47, 1.)
    return result


def install_mesh(group, item):
    mesh = bpy.data.meshes.new(item["name"])
    # Local mesh positions keep small clipped triangles distinguishable in Blender float32 storage.
    origin = tuple(round(value) for value in item["vertices"][0])
    local_vertices = [tuple(value - base for value, base in zip(point, origin, strict=True)) for point in item["vertices"]]
    mesh.from_pydata(local_vertices, [], item["faces"])
    mesh.update()
    if mesh.validate(verbose=False) or closed_edge_count(mesh.polygons):
        raise ValueError(f"R17 道路补件保存几何不闭合 {item['id']}")
    code = mesh.attributes.new(SOURCE_CODE, "INT", "FACE")
    code.data.foreach_set("value", item.get("face_material_code", [-1] * len(item["faces"])))
    mesh.materials.append(neutral_finish())
    mesh.update()
    obj = bpy.data.objects.new(item["name"], mesh)
    group.objects.link(obj)
    obj.location = origin
    obj["component_id"] = item["id"]
    return obj


def install_repair(group, item, package_sha):
    obj = install_mesh(group, item)
    obj["environment_role"] = "r17_road_repair"
    obj["r17_road_repair"] = item["finish"]
    obj["r17_road_package_sha256"] = package_sha
    obj["source_osm_way"] = item["way_id"]
    obj["source_ids_json"] = json.dumps(item["basis"], ensure_ascii=False)
    obj["r17_road_source_code_counts_json"] = json.dumps(item["original_code_counts"])


def legacy_bridge(scene, package):
    old = [obj for obj in mesh_objects(scene) if obj.get("stable_id") == package["old_stable_id"]]
    if len(old) != 1:
        raise ValueError("园西湖旧桥面必须以稳定 ID 唯一保留为参考")
    return old[0]


def add_bridge(scene):
    package, package_sha = load_package(BRIDGE_PACKAGE)
    old = legacy_bridge(scene, package)
    group = assembly_group(scene, BRIDGE_COLLECTION)
    active = {obj.get("component_id"): obj for obj in group.objects if obj.type == "MESH"}
    for item in package["repairs"]:
        obj = active.get(item["id"])
        if obj is None:
            obj = install_mesh(group, item)
            obj["environment_role"] = "r17_west_lake_bridge_candidate"
            obj["candidate_kind"] = item["kind"]
            obj["r17_road_package_sha256"] = package_sha
            obj["source_osm_way"] = package["source_osm_way"]
            obj["source_ids_json"] = json.dumps(package["evidence_ids"], ensure_ascii=False)
            obj["source_state"] = "inferred"
        elif obj.get("r17_road_package_sha256") != package_sha:
            raise ValueError(f"园西湖桥白模候选指纹不符 {item['id']}")
    if not old.get("r17_hidden_bridge_reference"):
        old["r17_bridge_previous_visibility"] = json.dumps([old.hide_viewport, old.hide_render])
        old["r17_hidden_bridge_reference"] = True
    old.hide_viewport = True
    old.hide_render = True
    scene["r17_bridge_geometry_sha256"] = package_sha
    return {"package_sha256": package_sha, "objects": len(package["repairs"]),
            "retained_original": old.name, "evidence_status": "inferred_candidate"}


def apply_geometry(scene):
    package, package_sha = load_package()
    terrain = indexed_support(scene)
    if not terrain:
        raise ValueError("R17 道路白模需要连到同坐标的 R09 连续地表")
    existing = repair_objects(scene)
    group = assembly_group(scene, GEOMETRY_COLLECTION)
    for item in package["repairs"]:
        obj = existing.get(item["id"])
        if obj is None:
            install_repair(group, item, package_sha)
        elif obj.get("r17_road_package_sha256") != package_sha:
            raise ValueError(f"道路补件指纹不符 {item['id']}")
    scene["r17_road_geometry_sha256"] = package_sha
    bridge = add_bridge(scene)
    return {"package_sha256": package_sha, "added_surface_objects": len(package["repairs"]),
            "original_meshes_edited": 0, "scene_support_objects": len(terrain), "bridge_candidate": bridge,
            "area_m2": round(sum(item["area_m2"] for item in package["repairs"]), 4),
            "component_ids": [item["id"] for item in package["repairs"]]}


def review_repair(item, obj, terrain, package_sha, limits):
    if obj is None:
        return {"id": item["id"], "passed": False, "errors": ["component_missing"]}
    world = obj.matrix_world.copy()
    inverse = world.inverted()
    errors = []
    if obj.get("r17_road_package_sha256") != package_sha:
        errors.append("component_package_sha256")
    codes = obj.data.attributes.get(SOURCE_CODE)
    actual_codes = [entry.value for entry in codes.data] if codes else []
    if actual_codes != item["face_material_code"]:
        errors.append("source_surface_code")
    if len(obj.data.vertices) != len(item["vertices"]) or closed_edge_count(obj.data.polygons):
        errors.append("topology")
    rows = []
    for x, y, base, expected in item["checks"]:
        actual, normal_z = cast_surface(obj, world, inverse, (x, y), expected + 1)
        support = source_height((x, y), base, terrain)
        delta = None if actual is None or support is None else actual - support
        ok = (actual is not None and support is not None and normal_z > .7 and
              abs(actual - expected) <= limits["control_z"] and abs(support - base) <= limits["control_z"] and
              .001 <= delta <= limits["supported_surface_delta"])
        rows.append({"xy_m": [x, y], "top_z_m": actual, "support_z_m": support,
                     "planned_top_z_m": expected, "planned_support_z_m": base,
                     "display_clearance_m": delta, "passed": ok})
    if not all(row["passed"] for row in rows):
        errors.append("support_or_control")
    return {"id": item["id"], "passed": not errors, "errors": errors, "faces": len(obj.data.polygons),
            "footprint_area_m2": item["area_m2"], "controls": rows}


def review_bridge(scene, terrain):
    package, package_sha = load_package(BRIDGE_PACKAGE)
    group = bpy.data.collections.get(BRIDGE_COLLECTION)
    if group is None or scene.get("r17_bridge_geometry_sha256") != package_sha:
        return {"passed": False, "errors": ["missing or changed West Lake candidate"]}
    active = {obj.get("component_id"): obj for obj in group.objects if obj.type == "MESH"}
    errors = []
    for item in package["repairs"]:
        obj = active.get(item["id"])
        if obj is None or obj.get("r17_road_package_sha256") != package_sha:
            errors.append({"id": item["id"], "error": "bridge_candidate_component"})
        elif len(obj.data.vertices) != len(item["vertices"]) or closed_edge_count(obj.data.polygons):
            errors.append({"id": item["id"], "error": "bridge_candidate_topology"})
    old = legacy_bridge(scene, package)
    if not old.hide_viewport or not old.hide_render or not old.get("r17_hidden_bridge_reference"):
        errors.append({"id": old.name, "error": "legacy_bridge_still_visible"})
    if len(active) != len(package["repairs"]):
        errors.append({"error": "bridge_candidate_component_count"})
    if errors:
        return {"passed": False, "errors": errors}
    body = next(obj for obj in active.values() if obj.get("candidate_kind") == "bridge_body")
    world = body.matrix_world.copy()
    inverse = world.inverted()
    checks = package["controls"]
    upper = Vector((0., 0., 1.))
    maxima, failed_walk = [], []
    for x, y, expected in checks["walking_surface_xyz"]:
        measured, normal = cast_surface(body, world, inverse, (x, y), expected+1.)
        if measured is None or abs(measured-expected) > .01 or normal < .85:
            failed_walk.append({"expected_xyz": [x, y, expected], "measured_z": measured})
        if measured is not None:
            maxima.append(abs(measured-expected))
    landings = []
    for x, y, top in checks["landings"]:
        native = source_height((x,y), top, terrain)
        visible, _ = cast_surface(body, world, inverse, (x,y), top+1.)
        delta = None if native is None or visible is None else visible-native
        landings.append({"xy_m": [x,y], "TIN_z": native, "path_z": visible, "step_m": delta,
                         "passed": delta is not None and -.003 <= delta <= .03})
    abutments = []
    for x, y, predicted in checks["dry_support"]:
        native = source_height((x,y), predicted, terrain)
        foot, _ = cast_mesh(body, world, inverse, (x,y,predicted-4.), upper, 5.)
        embed = None if native is None or foot is None else native-float(foot.z)
        abutments.append({"xy_m": [x,y], "TIN_z": native, "base_z": None if foot is None else float(foot.z),
                          "embedded_m": embed, "passed": embed is not None and embed > .035 and
                          abs(native-predicted) < .01})
    apertures = []
    piers = []
    for spec in checks["apertures_cross_checks"]:
        direction = Vector(spec["direction"])
        hit, _ = cast_mesh(body, world, inverse, spec["origin"], direction, 2.9)
        apertures.append({"world_origin": spec["origin"], "ray_hits_stone": hit is not None,
                          "expected_to_hit": spec["expect_hit"], "passed": (hit is not None) == spec["expect_hit"]})
        if spec["expect_hit"]:
            x, y = (Vector(spec["origin"]) + 1.42*direction)[:2]
            design = package["foundation_level_m"]
            foot, _ = cast_mesh(body, world, inverse, (x,y,design-1.), upper, 3.)
            readback = float(foot.z) if foot is not None else None
            piers.append({"xy_m": [x,y], "model_foundation_z_m": readback, "planned_z_m": design,
                          "passed": readback is not None and abs(readback-design) < .01})
    waters = []
    for x, y, level in checks["water_side_xyz"]:
        actual = source_height((x,y), level, terrain)
        waters.append({"xy_m": [x,y], "z_m": actual, "passed": actual is not None and abs(actual-level) < .01})
    for records, key in [(landings, "landings"), (abutments, "dry_footing"), (apertures, "arcs"),
                         (piers, "inferred_submerged_foundation"), (waters, "water")]:
        if not all(row["passed"] for row in records):
            errors.append({"error": key})
    if failed_walk or checks["max_design_tread_rise_m"] > .18:
        errors.append({"error": "walk_crossing", "misses": failed_walk})
    return {"passed": not errors, "errors": errors, "legacy_bridge_hidden": True,
            "basis": "documented stone arch bridge, inferred design, original display water and shore",
            "candidate_counts": {"components": len(active), "arch_openings": len(package["spans_m"])},
            "model_wet_length_m": package["showing_water_length_m"],
            "walking_control_count": len(checks["walking_surface_xyz"]), "maximum_path_readback_residual_m": max(maxima, default=None),
            "maximum_step_m": checks["max_design_tread_rise_m"], "landings": landings,
            "abutments": abutments, "apertures": apertures, "inferred_submerged_piers": piers,
            "water_outside_bridge": waters}


def review_geometry(scene):
    package, package_sha = load_package()
    active = repair_objects(scene)
    support = indexed_support(scene)
    stats = [review_repair(item, active.get(item["id"]), support, package_sha, package["tolerances_m"])
             for item in package["repairs"]]
    bridge = review_bridge(scene, support)
    return {"passed": bool(support) and scene.get("r17_road_geometry_sha256") == package_sha and
            len(active) == len(stats) and all(item["passed"] for item in stats) and bridge["passed"],
            "package_sha256": package_sha, "scene_support_objects": len(support), "repairs": stats,
            "bridge_candidate": bridge, "library_count": len(bpy.data.libraries),
            "library_reference_paths": [lib.filepath for lib in bpy.data.libraries]}


def apply(scene):
    from road_materials17 import assign

    return assign(scene)


def review(scene):
    from road_materials17 import review as review_materials

    return review_materials(scene)

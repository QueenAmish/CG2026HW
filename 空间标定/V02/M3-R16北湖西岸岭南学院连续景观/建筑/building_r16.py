"""Use the two archived site-display choices and check the four full R16 buildings."""

from collections import Counter, defaultdict
from hashlib import file_digest
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
ARCHIVE = HERE / "R09既验场地显示替件.blend"
DISPLAY_TAG = "r16_approved_display_basis"
STAIR_TOLERANCE = .030
VERTEX_TOLERANCE = .010
PROBE_SPACING = .425
ENTRY_ID = "R16/BUILDING/000011/ENTRY/SUPPORT-"
ENTRY_PROJECTION = HERE / "011入口承托投影.geojson"
GROUND_IDS = {
    "site/world_display_surface/site", "site-ground", "site-locally-graded",
    "site.blended_approaches/terrain", "R16/SITE/NATIVE", "R15/CONTEXT/GROUND",
    "R11/SITE/WEST-CONTEXT/387-NARROW-TIN",
    "local-frozen-land-display-contact-and-entry-transition", "SITE-graded-surface",
}
GROUND_RANGE = (-49, 329, 163, 521)
DOWN = (0., 0., -1.)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def index_buildings(scene, register):
    by_id = {r["part_id"]: code for code, r in register.items()}
    parts = {code: {} for code in register}
    for obj in scene.objects:
        code = by_id.get(obj.get("part_id"))
        if code is None or obj.type not in {"MESH", "FONT", "CURVE"}:
            continue
        key = obj.get("component_id")
        if not key or key in parts[code]:
            raise ValueError(f"{code} lacks a distinct saved component identity: {obj.name} / {key}")
        parts[code][key] = obj
    for code, expected in register.items():
        observed = parts[code]
        count = expected["scope_actual_component_count"]
        original = [key for key in observed if not key.startswith(ENTRY_ID)]
        if len(original) != count:
            raise ValueError(f"{code} requires its full accepted collection ({count} components), found {len(original)}")
        wrong = {str(o.get("geometry_revision")) for o in observed.values()
                 if o.get("geometry_revision") and o.get("geometry_revision") != expected["geometry_revision"]}
        if wrong:
            raise ValueError(f"{code} includes components from different revisions: {sorted(wrong)}")
    return parts


def append_approved(scene, register):
    current = {obj.get("part_id") for obj in scene.objects}
    available = [(code, row, V02 / row["model_path"]) for code, row in register.items()
                 if row["part_id"] not in current]
    for code, row, source in available:
        if digest(source) != row["model_sha256"] or digest(V02 / row["manifest_path"]) != row["manifest_sha256"]:
            raise ValueError(f"Approved input fingerprints changed for {code}")
    for code, row, source in available:
        with bpy.data.libraries.load(str(source), link=False) as (catalog, loaded):
            if row["collection"] not in catalog.collections:
                raise ValueError(f"No complete approved Campus_Model collection for {code}")
            loaded.collections = [row["collection"]]
        collection = loaded.collections[0]
        collection.name = f"R16 · {row['name']} · {code} · Campus_Model"
        scene.collection.children.link(collection)
    if available:
        bpy.context.view_layer.update()
    return [code for code, _, _ in available]


def apply(scene):
    """Append missing approved full models, then set archived site choices before site trimming."""
    register = load(HERE / "完模输入验签.json")
    appended = append_approved(scene, register)
    parts = index_buildings(scene, register)
    proof = load(HERE / "R09既验场地显示替件回读.json")
    paving_spec = proof["parts"]["000010"]
    terrain_spec = proof["parts"]["000011"]
    paving = parts["000010"][paving_spec["source_component"]]
    terrain = parts["000011"][terrain_spec["source_component"]]
    previous_count = len(terrain.data.polygons)
    applied_now = not (terrain.get(DISPLAY_TAG) == terrain_spec["saved_display_collection"]
                       or terrain.get("r16_site_plan"))
    if applied_now:
        if digest(ARCHIVE) != proof["library_sha256"]:
            raise ValueError("Archived R05 011 display source hash changed")
        donor_key = terrain_spec["new_library_object"]
        with bpy.data.libraries.load(str(ARCHIVE), link=False) as (source, waiting):
            if donor_key not in source.objects:
                raise ValueError(f"No R05 display ground named {donor_key}")
            waiting.objects = [donor_key]
        donor = waiting.objects[0]
        try:
            if (donor.type != "MESH" or len(donor.data.polygons) != terrain_spec["polygon_count"]
                    or donor.get("component_id") != terrain_spec["source_component"]):
                raise ValueError("Wrong source geometry for the R05 011 display choice")
            basis = terrain.matrix_world.inverted() @ donor.matrix_world
            if not np.allclose(np.asarray(basis), np.eye(4), atol=1e-7, rtol=0):
                mesh = donor.data.copy()
                mesh.transform(basis)
            else:
                mesh = donor.data
            terrain.data = mesh
            terrain["r16_source_component"] = terrain_spec["source_component"]
        finally:
            bpy.data.objects.remove(donor, do_unlink=True)
    terrain[DISPLAY_TAG] = terrain_spec["saved_display_collection"]
    terrain["r16_approved_display_source_sha256"] = terrain_spec["source_scene_sha256"]
    paving.hide_render = True
    paving.hide_viewport = True
    paving[DISPLAY_TAG] = paving_spec["saved_display_collection"]
    paving["r16_approved_display_source_sha256"] = paving_spec["source_scene_sha256"]
    return {"appended_approved_models": appended,
            "part_component_counts": {code: len(objects) for code, objects in parts.items()},
            "hidden_open_paving": paving_spec["source_component"],
            "site_ground_component": terrain_spec["source_component"],
            "r05_display_faces_before": previous_count,
            "r05_display_faces_after": len(terrain.data.polygons),
            "r05_geometry_installed_this_call": applied_now,
            "archived_display_source_sha256": terrain_spec["source_scene_sha256"]}


def integer_faces(mesh, name, values):
    attrib = mesh.attributes.new(name, "INT", "FACE")
    attrib.data.foreach_set("value", np.ascontiguousarray(values, dtype=np.int32))


def entry_mesh(name, data):
    points = data["triangles"].astype(np.float32)
    norm = np.cross(points[:,1] - points[:,0], points[:,2] - points[:,0])[:,2]
    points[norm < 0.] = points[norm < 0.][:,[0,2,1]]
    kept = np.flatnonzero(abs(norm) > 1.e-8)
    verts, renumber = np.unique(points[kept].reshape(-1,3), axis=0, return_inverse=True)
    faces = renumber.reshape(-1,3)
    _, keep = np.unique(np.sort(faces, axis=1), axis=0, return_index=True)
    keep.sort()
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(), [], faces[keep].tolist())
    mesh.update()
    if mesh.validate(verbose=False):
        raise ValueError(f"The saved terrain correction contains an invalid face in {name}")
    return mesh, kept[keep]


def apply_entry_support(scene):
    """Install the two physically regraded approaches after the native TIN yields their projections."""
    registry = load(HERE / "完模输入验签.json")
    part = index_buildings(scene, registry)["000011"]
    if not any(obj.get("component_id") == "R16/SITE/NATIVE" for obj in scene.objects):
        raise ValueError("Install the native terrain cut for the entire entrance projection before restoring 011 footing")
    if part["site-ground"].get(DISPLAY_TAG) is None:
        raise ValueError("The separate archived 011 ground display choice is missing")
    patches = load(ENTRY_PROJECTION)["features"]
    output = {}
    label = "R16 · 伍沾德堂东西入口原场地恢复"
    group = bpy.data.collections.get(label)
    if group is None:
        group = bpy.data.collections.new(label)
        scene.collection.children.link(group)
    carried = {m.name.split(".")[0]:m for m in part["site-ground"].data.materials if m is not None}
    grade = carried.get("grade") or part["site-crop-closure"].data.materials[0]
    stone = carried.get("stone_soft") or part["entry-east-steps"].data.materials[0]
    for row in patches:
        meta = row["properties"]
        key = meta["component_id"]
        asset = HERE / meta["npz"]
        sha = digest(asset)
        if key in part:
            old = part[key]
            if old.get("r16_entry_source_sha256") != sha:
                raise ValueError(f"A different reconstruction is already present in {key}")
            output[key] = {"placed_now":False, "faces":len(old.data.polygons), "npz_sha256":sha}
            continue
        name = "东正门阶前和基脚" if meta["direction"] == "east" else "西服务入口阶前和基脚"
        with np.load(asset) as data:
            mesh, pick = entry_mesh(name, data)
            integer_faces(mesh, "r16_011_original_polygon", data["original_polygon_index"][pick])
            integer_faces(mesh, "r16_r09_source_face", data["native_source_face"][pick])
            integer_faces(mesh, "r16_entry_walk_surface", data["walk_surface"][pick])
            mesh.materials.append(grade)
            mesh.materials.append(stone)
            mesh.polygons.foreach_set("material_index", np.ascontiguousarray(data["walk_surface"][pick], dtype=np.int32))
        obj = bpy.data.objects.new(name, mesh)
        group.objects.link(obj)
        obj["part_id"] = registry["000011"]["part_id"]
        obj["entity_id"] = registry["000011"]["entity_id"]
        obj["component_id"] = key
        obj["geometry_revision"] = registry["000011"]["geometry_revision"]
        obj["role"] = "site"
        obj["walk_role"] = "support"
        obj["evidence_state"] = meta["evidence_state"]
        obj["r16_source_component"] = meta["source_component"]
        obj["r16_entry_source_sha256"] = sha
        obj["source_note"] = meta["description"]
        output[key] = {"placed_now": True, "faces": len(mesh.polygons), "npz_sha256": sha,
                       "area_m2":meta["projection_area_m2"]}
    return output


def visible(obj):
    return not (obj.hide_render or obj.hide_viewport)


def in_local_extent(obj):
    box = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
    x0, y0, x1, y1 = GROUND_RANGE
    return (min(p.x for p in box) <= x1 and max(p.x for p in box) >= x0
            and min(p.y for p in box) <= y1 and max(p.y for p in box) >= y0)


def ground_component(obj):
    key = obj.get("component_id", "")
    source = obj.get("r16_source_component", key)
    return (visible(obj) and obj.type == "MESH"
            and (key in GROUND_IDS or source in GROUND_IDS or key.startswith(("R16/ROAD/","R16/ENTRY038/","R16/WEST/"))
                 or "source_surface_code" in obj.data.attributes)
            and in_local_extent(obj))


class Surface:
    def __init__(self, objects, depsgraph):
        vertices, triangles, owners = [], [], []
        for obj in objects:
            if obj.type != "MESH" or not visible(obj):
                continue
            evaluated = obj.evaluated_get(depsgraph)
            mesh = evaluated.to_mesh()
            try:
                mesh.calc_loop_triangles()
                offset = len(vertices)
                vertices.extend(evaluated.matrix_world @ p.co for p in mesh.vertices)
                triangles.extend(tuple(offset + idx for idx in f.vertices) for f in mesh.loop_triangles)
                owners.extend([obj.get("component_id", obj.name)] * len(mesh.loop_triangles))
            finally:
                evaluated.to_mesh_clear()
        self.tree = BVHTree.FromPolygons(vertices, triangles, all_triangles=True) if triangles else None
        self.owners = owners

    def ray(self, start, direction, distance):
        if self.tree is None:
            return None, None
        at, _, idx, _ = self.tree.ray_cast(start, direction, distance)
        return (at, self.owners[idx]) if at is not None else (None, None)

    def support(self, point):
        return self.ray(Vector(point) + Vector((0., 0., .08)), DOWN, .25)


def contains_ring(ring, xy):
    from_nodes = np.asarray(ring[:-1])
    to_nodes = np.asarray(ring[1:])
    mask = np.zeros(len(xy), bool)
    x, y = xy.T
    for (ax, ay), (bx, by) in zip(from_nodes, to_nodes, strict=True):
        if abs(by - ay) > 1e-10:
            mask ^= ((ay > y) != (by > y)) & (x < ax + (bx - ax) * (y - ay) / (by - ay))
    return mask


def guard_stations(geometry):
    rings = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    half = PROBE_SPACING * .5
    # Offset every zone by the same world lattice so floor-group edges cannot duplicate stations.
    for outline, *holes in rings:
        lo, hi = np.min(outline, axis=0), np.max(outline, axis=0)
        start = np.ceil((lo - half) / PROBE_SPACING) * PROBE_SPACING + half
        x, y = np.meshgrid(np.arange(start[0], hi[0], PROBE_SPACING),
                           np.arange(start[1], hi[1], PROBE_SPACING))
        xy = np.column_stack((x.ravel(), y.ravel()))
        keep = contains_ring(outline, xy)
        for hole in holes:
            keep &= ~contains_ring(hole, xy)
        yield from xy[keep]


def floor_checks(ground, rows):
    result = defaultdict(list)
    for item in rows:
        p = item["properties"]
        floor = float(p["slab_m"])
        points, strikes, intrusions = 0, 0, []
        for x, y in guard_stations(item["geometry"]):
            points += 1
            hit, key = ground.ray((float(x), float(y), 61.), DOWN, 75.)
            if hit is not None:
                strikes += 1
                if hit.z > floor + STAIR_TOLERANCE:
                    intrusions.append({"xyz": list(hit), "above_slab_m": hit.z - floor, "source": key})
        result[p["part_id"][-6:]].append({"floor_component": p["source_component"], "level": p["level"],
                                         "slab_z_m": floor, "stations": points, "terrain_hits": strikes,
                                         "intrusions_over_30mm": len(intrusions),
                                         "peak": max(intrusions, key=lambda r: r["above_slab_m"], default=None),
                                         "first_intrusions": intrusions[:8]})
    return dict(result)


def controls(manifest, objects):
    result = []
    for anchor in manifest["control_points"]:
        obj = objects[anchor["component_id"]]
        index=anchor["vertex_index"]
        if obj.get("r16_site_plan"):
            target=Vector(anchor["expected_xyz"])
            index=min(range(len(obj.data.vertices)),key=lambda i:((obj.matrix_world@obj.data.vertices[i].co)-target).length)
        hit = obj.matrix_world @ obj.data.vertices[index].co
        result.append({**anchor, "revised_vertex_index": index,"saved_xyz": list(hit), "error_m": (hit - Vector(anchor["expected_xyz"])).length})
    return result


def route_review(manifest, part, ground, depsgraph):
    floors = Surface([o for o in part.values() if o.get("walk_role") in {"support", "both"}
                      and not ground_component(o)], depsgraph)
    obstacles = Surface([o for o in part.values() if o.get("walk_role") in {"obstacle", "both"}
                         and not ground_component(o)], depsgraph)

    def support(point):
        body, body_id = floors.support(point)
        top, top_id = ground.support(point)
        actual, tag = (top, top_id) if top is not None and (body is None or top.z > body.z) else (body, body_id)
        error = abs(point[2] - actual.z) if actual is not None else None
        return {"xyz_m": list(point), "support_z_m": None if actual is None else actual.z,
                "support_component": tag, "support_error_m": error,
                "passed": error is not None and error <= STAIR_TOLERANCE}

    contacts = [{"id": row["id"], **support(row["xyz"])} for row in manifest["site_contacts"]]
    route_rows = []
    for route in manifest["paths"]:
        coords = [Vector(row) for row in route["points"]]
        stations = [support(p) for p in coords]
        blocked, count = [], 0
        clearance = float(route.get("clearance_m", .20))
        for step, (start, end) in enumerate(zip(coords, coords[1:]), start=1):
            segment = end - start
            if segment.length <= 1e-5:
                continue
            side = Vector((-segment.y, segment.x, 0)).normalized()
            for shift in (0., clearance, -clearance):
                for height in (.64, 1.48):
                    origin = start + shift * side + Vector((0., 0., height))
                    hit, key = obstacles.ray(origin, segment.normalized(), segment.length)
                    count += 1
                    if hit is not None:
                        blocked.append({"segment": step, "xyz": list(hit), "owner": key,
                                        "shift_m": shift, "height_m": height})
        missing = [{"station": i, **row} for i, row in enumerate(stations, start=1) if not row["passed"]]
        route_rows.append({"id": route["id"], "level": route["level"], "stations": len(stations),
                           "first_station": stations[0], "station_failures": missing,
                           "clearance_rays": count, "obstacle_hits": blocked})
    fixtures = []
    for room in manifest["rooms"]:
        for cid in room["fixture_ids"]:
            obj = part.get(cid)
            if obj is None or obj.type != "MESH" or obj.get("room_id") != room["id"]:
                fixtures.append({"room": room["id"], "component": cid})
    return {"rooms": len(manifest["rooms"]), "fixtures": sum(len(x["fixture_ids"]) for x in manifest["rooms"]),
            "fixture_misses": fixtures, "site_contacts": contacts, "route_count": len(route_rows),
            "route_station_failures": sum(len(r["station_failures"]) for r in route_rows),
            "clearance_ray_count": sum(r["clearance_rays"] for r in route_rows),
            "clearance_hit_count": sum(len(r["obstacle_hits"]) for r in route_rows),
            "levels_with_routes": sorted(set(r["level"] for r in route_rows)),
            "route_first_stations": [{"id": r["id"], **r["first_station"]} for r in route_rows[:8]],
            "route_exceptions": [r for r in route_rows if r["station_failures"] or r["obstacle_hits"]]}


def review_final(scene):
    """Inspect active meshes in the reopened R16 scene and report route/terrain failures without modifying it."""
    register = load(HERE / "完模输入验签.json")
    parts = index_buildings(scene, register)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    receivers = [obj for obj in scene.objects if ground_component(obj)]
    height_field = Surface(receivers, depsgraph)
    indoor = floor_checks(height_field, load(HERE / "室内地表保护域.geojson")["features"])
    ground_ids = Counter(obj.get("component_id", obj.name) for obj in receivers)
    prior_ground = parts["000011"]["site-ground"]
    prior_paving = parts["000010"]["site/world_display_surface/paving"]
    actual = {}
    for code, objects in parts.items():
        cfg = load(V02 / register[code]["manifest_path"])
        fixed = controls(cfg, objects)
        max_control = max(x["error_m"] for x in fixed)
        routes = route_review(cfg, objects, height_field, depsgraph)
        actual[code] = {"part_id": register[code]["part_id"], "count": len(objects),
                        "geometry_revision": register[code]["geometry_revision"], "controls": fixed,
                        "max_control_error_m": max_control, "control_points_passed": max_control <= VERTEX_TOLERANCE,
                        "floor_probe_count": sum(r["stations"] for r in indoor[code]),
                        "indoor_over_floor_count": sum(r["intrusions_over_30mm"] for r in indoor[code]),
                        "indoor_floors": indoor[code], **routes}
    return {"visible_ground_owners": dict(ground_ids), "native_ground_present": bool(ground_ids["R16/SITE/NATIVE"]),
            "probe_spacing_m": PROBE_SPACING, "site_contact_tolerance_m": STAIR_TOLERANCE,
            "vertex_tolerance_m": VERTEX_TOLERANCE, "original_010_paving_hidden": not visible(prior_paving),
            "active_011_display_faces": len(prior_ground.data.polygons),
            "active_011_display_source": prior_ground.get(DISPLAY_TAG),
            "active_011_has_final_site_plan": bool(prior_ground.get("r16_site_plan")), "buildings": actual}

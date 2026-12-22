"""R16 recessed downlight display at the signed 586 east entrance."""

from collections import Counter, defaultdict
import json
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt


HERE = Path(__file__).resolve().parent
PART = "SYSU-SC-DRAFT-PART-000011"
SOURCE = "SYSU-SC-DRAFT-GEOM-000011-R001"
CANOPY = "east-rain-portico"
CEILING = "ceiling-L1"
FIXTURE = "entry-canopy-downlights"
DISPLAY = "R16_586_recessed_entrance_downlights"
BORE_RADIUS = .059
BORE_DEPTH = .023
LENS_HEIGHT = .013
RIM_HEIGHT = -.006
SIDES = 24
ANGLES = tuple(tau * index / SIDES for index in range(SIDES))
UP = Vector((0, 0, 1))

# The April 2026 doorway image shows two full exterior rows and four inset lamps.
# Model coordinates use the 586 signed local basis and are photo estimates.
ROWS = (
    (CANOPY, -14.90, (-4.48, -3.20, -1.92, -.64, .64, 1.92, 3.20, 4.48)),
    (CANOPY, -12.93, (-4.48, -3.20, -1.92, -.64, .64, 1.92, 3.20, 4.48)),
    (CEILING, -11.48, (-1.92, -.64, .64, 1.92)),
)
HOST_SLOT = {CANOPY: "stone_soft", CEILING: "wall"}


def get_objects(scene):
    result = {}
    for obj in scene.objects:
        key = obj.get("component_id")
        if obj.get("part_id") == PART and key in (CANOPY, CEILING, FIXTURE):
            if key in result or obj.type != "MESH" or obj.get("geometry_revision", SOURCE) != SOURCE:
                raise ValueError(f"Unexpected signed 586 component: {key}")
            result[key] = obj
    if set(result) != {CANOPY, CEILING, FIXTURE}:
        raise ValueError("The three signed 586 entrance components were not found")
    return result


def signed_axes():
    register_path = HERE.parent / "建筑" / "完模输入验签.json"
    row = json.loads(register_path.read_text(encoding="utf-8-sig"))["000011"]
    if row["part_id"] != PART or row["geometry_revision"] != SOURCE:
        raise ValueError("Unexpected 586 input registry revision")
    path = (HERE.parents[1] / row["model_path"]).with_name("证据校准.json")
    calibration = json.loads(path.read_text(encoding="utf-8-sig"))
    origin = Vector((*calibration["stable_origin_xy_m"], 0))
    tangent = Vector((*calibration["v_basis_world"], 0))
    inward = -Vector((*calibration["u_basis_world"], 0))
    return origin, tangent, inward


def world(axes, x, y, z):
    origin, tangent, inward = axes
    return origin + x * tangent + y * inward + z * UP


def effective_materials(obj):
    return [slot.material.name if slot.material is not None else None for slot in obj.material_slots]


def material_index(obj, name):
    if obj.get("component_id") == FIXTURE and obj.data.get(DISPLAY) and len(obj.material_slots) == 2:
        index, family = {"metal": (0, "metal"), "fixture_light": (1, "diffuser")}[name]
        material = obj.material_slots[index].material
        if material is not None and material.get("r16_finish_family") == family:
            return index
    found = [index for index, material in enumerate(effective_materials(obj)) if material and material.split(".")[0] == name]
    if len(found) != 1 or obj.material_slots[found[0]].link != "DATA":
        raise ValueError(f"Missing or ambiguous source slot {name} in {obj.name}")
    return found[0]


def mesh_bvh(obj, indices=None):
    facets = list(obj.data.polygons) if indices is None else [obj.data.polygons[index] for index in indices]
    vertices = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    return BVHTree.FromPolygons(vertices, [list(face.vertices) for face in facets]), facets


def underside_hit(bvh, axes, x, y):
    hit, _, face, _ = bvh.ray_cast(world(axes, x, y, 10.9), UP, .8)
    return (round(hit.z, 6), face) if hit is not None else (None, None)


def requested_lamps(objects, axes):
    hosts = {key: mesh_bvh(objects[key])[0] for key in (CANOPY, CEILING)}
    result = []
    for row, (component, y, xs) in enumerate(ROWS, 1):
        for x in xs:
            z, _ = underside_hit(hosts[component], axes, x + .15, y)
            if z is None:
                raise ValueError(f"No saved soffit at the 586 light row {row}, x={x}")
            result.append({"index": len(result) + 1, "row": row, "host": component, "x": x, "y": y, "z": z})
    return result


def ring_xy(x, y, radius):
    return [Vector((x + radius * cos(angle), y + radius * sin(angle))) for angle in ANGLES]


def make_mesh(obj, vertices, faces, materials, smooth, recess_ids):
    mesh = bpy.data.meshes.new(obj.data.name + " · R16 东口嵌灯")
    mesh.from_pydata(vertices, [], faces)
    for material in obj.data.materials:
        mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index", materials)
    mesh.polygons.foreach_set("use_smooth", smooth)
    attr = mesh.attributes.new("r16_downlight_recess", "INT", "FACE")
    attr.data.foreach_set("value", recess_ids)
    mesh[DISPLAY] = 1
    mesh["source_geometry_revision"] = SOURCE
    mesh.update()
    return mesh


def recessed_host(obj, lamps, axes, slot):
    surface = lamps[0]["z"]
    if any(abs(lamp["z"] - surface) > .00005 for lamp in lamps):
        raise ValueError(f"Expected coplanar 586 soffit in {obj.name}")
    origin, tangent, inward = axes
    inverse = obj.matrix_world.inverted()
    old_vertices = [vertex.co.copy() for vertex in obj.data.vertices]
    world_vertices = [obj.matrix_world @ vertex for vertex in old_vertices]
    cap = [face.index for face in obj.data.polygons if face.material_index == slot and face.normal.z < -.99
           and all(abs(world_vertices[index].z - surface) < .00005 for index in face.vertices)]
    if not cap:
        raise ValueError(f"Could not find the signed 586 soffit faces in {obj.name}")
    cap_tree, source_facets = mesh_bvh(obj, cap)
    cap_edges = Counter(edge for face in source_facets for edge in face.edge_keys)
    boundary = [edge for edge, count in cap_edges.items() if count == 1]
    border = sorted({index for edge in boundary for index in edge})
    position = {index: offset for offset, index in enumerate(border)}
    coords = [Vector(((world_vertices[index] - origin).dot(tangent), (world_vertices[index] - origin).dot(inward))) for index in border]
    perimeter = [tuple(position[index] for index in edge) for edge in boundary]
    apertures = []
    new_vertices = list(old_vertices)
    source_index = list(border)
    for lamp in lamps:
        circle = ring_xy(lamp["x"], lamp["y"], BORE_RADIUS)
        apertures.append(list(range(len(coords), len(coords) + SIDES)))
        coords.extend(circle)
        source_index.extend(range(len(new_vertices), len(new_vertices) + SIDES))
        new_vertices.extend(inverse @ world(axes, xy.x, xy.y, surface) for xy in circle)

    cdt_verts, _, cdt_faces, provenance, _, source_regions = delaunay_2d_cdt(coords, perimeter, apertures, 0, .000002)
    if any(len(group) != 1 for group in provenance):
        raise ValueError(f"586 light bore intersects the frozen soffit perimeter in {obj.name}")
    remap = [source_index[group[0]] for group in provenance]
    removed = set(cap)
    faces = [list(face.vertices) for face in obj.data.polygons if face.index not in removed]
    materials = [face.material_index for face in obj.data.polygons if face.index not in removed]
    smooth = [face.use_smooth for face in obj.data.polygons if face.index not in removed]
    recess_ids = [0] * len(faces)

    def add(face, recess=0):
        faces.append(face)
        materials.append(slot)
        smooth.append(False)
        recess_ids.append(recess)

    for face, origin_faces in zip(cdt_faces, source_regions, strict=True):
        if origin_faces:
            continue
        centroid = sum((cdt_verts[index] for index in face), Vector((0, 0))) / len(face)
        if underside_hit(cap_tree, axes, centroid.x, centroid.y)[0] is not None:
            add([remap[index] for index in reversed(face)])

    for lamp, aperture in zip(lamps, apertures, strict=True):
        lower = [source_index[index] for index in aperture]
        upper = list(range(len(new_vertices), len(new_vertices) + SIDES))
        new_vertices.extend(inverse @ world(axes, coords[index].x, coords[index].y, surface + BORE_DEPTH) for index in aperture)
        for i in range(SIDES):
            j = (i + 1) % SIDES
            add([lower[j], lower[i], upper[i], upper[j]], lamp["index"])
        add(list(reversed(upper)), lamp["index"])

    used = sorted({index for face in faces for index in face})
    remap = {index: offset for offset, index in enumerate(used)}
    return make_mesh(obj, [new_vertices[index] for index in used], [[remap[i] for i in face] for face in faces], materials, smooth, recess_ids)


def fixtures(obj, lamps, axes, metal, lens):
    inverse = obj.matrix_world.inverted()
    vertices, faces, materials, smooth, ids = [], [], [], [], []

    def loft(lamp, profile, slot, capped):
        start = len(vertices)
        for dz, radius in profile:
            vertices.extend(inverse @ world(axes, xy.x, xy.y, lamp["z"] + dz) for xy in ring_xy(lamp["x"], lamp["y"], radius))
        rings = len(profile)
        for row in range(rings - int(capped)):
            low = start + row * SIDES
            up = start + ((row + 1) % rings) * SIDES
            for j in range(SIDES):
                repeat = (j + 1) % SIDES
                faces.append([low+j, low+repeat, up+repeat, up+j])
                smooth.append(True)
                materials.append(slot)
                ids.append(lamp["index"])
        if capped:
            faces.extend([list(range(start + SIDES - 1, start - 1, -1)), list(range(start + (rings - 1)*SIDES, start + rings*SIDES))])
            smooth.extend([False, False])
            materials.extend([slot, slot])
            ids.extend([lamp["index"], lamp["index"]])

    for lamp in lamps:
        loft(lamp, ((RIM_HEIGHT, .066), (.003, .069), (.019, .058), (.019, .045), (.003, .049), (RIM_HEIGHT, .052)), metal, False)
        loft(lamp, ((LENS_HEIGHT, .0458), (.018, .0465)), lens, True)
    return make_mesh(obj, vertices, faces, materials, smooth, ids)


def nonmanifold_edges(obj):
    usage = Counter(edge for face in obj.data.polygons for edge in face.edge_keys)
    return sum(usage[tuple(sorted(edge.vertices))] != 2 for edge in obj.data.edges)


def fixture_count(obj, slot):
    adjacent = defaultdict(set)
    for face in obj.data.polygons:
        if face.material_index == slot:
            for a, b in face.edge_keys:
                adjacent[a].add(b)
                adjacent[b].add(a)
    pending = set(adjacent)
    total = 0
    while pending:
        chain = [pending.pop()]
        total += 1
        while chain:
            for node in adjacent[chain.pop()] & pending:
                pending.remove(node)
                chain.append(node)
    return total


def review(scene):
    objects = get_objects(scene)
    axes = signed_axes()
    row = requested_lamps(objects, axes)
    light = objects[FIXTURE]
    metal = material_index(light, "metal")
    lens = material_index(light, "fixture_light")
    fixture_tree, facets = mesh_bvh(light)
    host_trees = {key: mesh_bvh(objects[key])[0] for key in (CANOPY, CEILING)}
    results = []

    def close(actual, expected):
        return actual is not None and abs(actual - expected) < .00012

    for lamp in row:
        x, y, z = (lamp[key] for key in ("x", "y", "z"))
        cut, _ = underside_hit(host_trees[lamp["host"]], axes, x, y)
        face_z, face = underside_hit(fixture_tree, axes, x, y)
        rim_z, rim = underside_hit(fixture_tree, axes, x + .062, y)
        passed = (close(cut, z + BORE_DEPTH) and close(face_z, z + LENS_HEIGHT) and close(rim_z, z + RIM_HEIGHT)
                  and facets[face].material_index == lens and facets[rim].material_index == metal)
        results.append({**lamp, "blind_recess_top_z_m": cut, "lens_z_m": face_z, "rim_z_m": rim_z,
                        "world_lens_location_m": [round(value, 6) for value in world(axes, x, y, z + LENS_HEIGHT)], "passed": passed})
    count = fixture_count(light, metal)
    closure = {key: nonmanifold_edges(obj) for key, obj in objects.items()}
    return {
        "passed": count == len(row) and not any(closure.values()) and all(item["passed"] for item in results)
                  and all(obj.data.get(DISPLAY) for obj in objects.values()),
        "part_id": PART,
        "components": {key: {"mesh_faces": len(obj.data.polygons), "nonmanifold_edges": closure[key],
                             "material_slots": effective_materials(obj)} for key, obj in objects.items()},
        "housing_count": count,
        "passed_recesses": sum(item["passed"] for item in results),
        "measured": results,
    }


def apply(scene):
    objects = get_objects(scene)
    before = review(scene)
    if all(obj.data.get(DISPLAY) for obj in objects.values()):
        if not before["passed"]:
            raise ValueError(f"Previously installed 586 recess display did not pass: {before['passed_recesses']}")
        return {**before, "changed": False}
    if before["housing_count"] != 10 or any(obj.data.get(DISPLAY) for obj in objects.values()):
        raise ValueError("The 586 entrance components are neither the signed input nor the complete display repair")
    axes = signed_axes()
    lamps = requested_lamps(objects, axes)
    light = objects[FIXTURE]
    original = {key: obj.data for key, obj in objects.items()}
    meshes = {}
    try:
        for key in (CANOPY, CEILING):
            obj = objects[key]
            meshes[key] = recessed_host(obj, [lamp for lamp in lamps if lamp["host"] == key], axes, material_index(obj, HOST_SLOT[key]))
        meshes[FIXTURE] = fixtures(light, lamps, axes, material_index(light, "metal"), material_index(light, "fixture_light"))
        for key, mesh in meshes.items():
            objects[key].data = mesh
        installed = review(scene)
        if not installed["passed"]:
            failed = [item["index"] for item in installed["measured"] if not item["passed"]]
            topology = {key: value["nonmanifold_edges"] for key, value in installed["components"].items()}
            raise RuntimeError(f"586 downlight installation has failed receivers {failed} or open edges {topology}")
    except Exception:
        for key, mesh in meshes.items():
            objects[key].data = original[key]
            bpy.data.meshes.remove(mesh)
        raise
    return {**installed, "changed": True, "signed_housing_count": before["housing_count"]}

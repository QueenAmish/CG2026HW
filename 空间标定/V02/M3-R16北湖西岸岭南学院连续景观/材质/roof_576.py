"""R16 display repair for the signed 576 library skylight."""

from collections import Counter
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
PART_ID = "SYSU-SC-DRAFT-PART-000010"
SOURCE_REVISION = "SYSU-SC-DRAFT-GEOM-000010-R001"
GLASS = "roof/raised_ridge_skylight/glass"
FRAME = "roof/raised_ridge_skylight/frame"
DECK = "roof/parapet_roof_and_box/roof"
DISPLAY_MARKER = "r16_576_closed_skylight"
GLASS_THICKNESS_M = .018


def library_roof(scene):
    objects = {}
    for obj in scene.objects:
        if obj.type != "MESH" or obj.get("part_id") != PART_ID or obj.get("role") != "roof":
            continue
        component = obj["component_id"]
        if component in objects:
            raise ValueError(f"Repeated 576 roof component: {component}")
        objects[component] = obj
    if any(component not in objects for component in (GLASS, FRAME, DECK)):
        raise ValueError("The signed 576 skylight geometry is missing")
    return objects


def signed_axes():
    register_path = HERE.parent / "建筑" / "完模输入验签.json"
    record = json.loads(register_path.read_text(encoding="utf-8-sig"))["000010"]
    if record["part_id"] != PART_ID or record["geometry_revision"] != SOURCE_REVISION:
        raise ValueError("Unexpected source revision for the 576 skylight display")
    source = (HERE.parents[1] / record["model_path"]).with_name("campus_input.json")
    plan = json.loads(source.read_text(encoding="utf-8-sig"))["frozen_plan"]["coordinates"][0]
    origin = Vector((*plan[1], 0))
    east = (Vector((*plan[2], 0)) - origin).normalized()
    north = Vector((-east.y, east.x, 0))
    return origin, east, north


def roof_profile(objects, axes):
    origin, east, north = axes
    obj = objects[GLASS]
    world = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    points = []
    for face in obj.data.polygons:
        if len(face.vertices) != 4 or face.material_index != 0:
            continue
        selected = [world[index] for index in face.vertices]
        if (selected[1] - selected[0]).cross(selected[2] - selected[0]).z <= 0:
            continue
        local = [((point - origin).dot(east), (point - origin).dot(north), point.z) for point in selected]
        if max(row[1] for row in local) - min(row[1] for row in local) > 10 and max(row[2] for row in local) - min(row[2] for row in local) > .5:
            points.extend(local)
    if len(points) != 8:
        raise ValueError("Could not identify both saved 576 skylight slopes")
    stations = sorted(set(round(x, 4) for x, _, _ in points))
    if len(stations) != 3:
        raise ValueError("Unexpected number of skylight profile stations")
    profile = [(x, max(z for xp, _, z in points if abs(xp - x) < .00012)) for x in stations]
    ends = [fn(y for _, y, _ in points) for fn in (min, max)]
    deck = objects[DECK]
    deck_z = max((deck.matrix_world @ vertex.co).z for vertex in deck.data.vertices)
    return profile, ends, deck_z


def world_coordinate(axes, point):
    origin, east, north = axes
    x, y, z = point
    return origin + x * east + y * north + Vector((0, 0, z))


def roof_bvh(objects, glass_only=False):
    vertices = []
    faces = []
    owners = []
    for component, obj in objects.items():
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vert.co for vert in obj.data.vertices)
        for polygon in obj.data.polygons:
            if glass_only and polygon.material_index != 0:
                continue
            faces.append([offset + index for index in polygon.vertices])
            owners.append(component)
    return BVHTree.FromPolygons(vertices, faces), owners


def closure_rays(objects, axes, section):
    profile, (south, north), deck_z = section
    (left, left_z), (ridge, ridge_z), (right, right_z) = profile
    bvh, owners = roof_bvh(objects)
    rays = []

    def probe(kind, side, point, direction):
        _, _, face, _ = bvh.ray_cast(world_coordinate(axes, point), direction, .65)
        rays.append({"joint": kind, "side": side, "local_xyz_m": [round(value, 6) for value in point],
                     "hit": owners[face] if face is not None else None})

    for side, edge, outward in (("west", left, -1), ("east", right, 1)):
        for fraction in (.275, .525, .775):
            y = south + (north - south) * fraction
            for height in (.241, .242, .243, .244):
                probe("eave", side, (edge + outward * .25, y, deck_z + height), -outward * axes[1])

    for side, y, outward in (("south", south, -1), ("north", north, 1)):
        for i in (.1, .23, .41, .59, .77, .9):
            x = left + (right - left) * i
            if x < ridge:
                ratio = (x - left) / (ridge - left)
                slope_z = left_z + (ridge_z - left_z) * ratio
            else:
                ratio = (right - x) / (right - ridge)
                slope_z = right_z + (ridge_z - right_z) * ratio
            old_end_z = deck_z + .220 + .940 * ratio
            z = (slope_z + old_end_z) / 2
            probe("gable", side, (x, y + outward * .25, z), -outward * axes[2])
    return rays


def thickness_samples(obj, axes, section):
    profile, (south, north), _ = section
    left, ridge, right = profile
    bvh, _ = roof_bvh({GLASS: obj}, glass_only=True)
    downward = Vector((0, 0, -1))
    samples = []
    for a, b in ((left, ridge), (ridge, right)):
        x, expected = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        y = (south + north) / 2
        top, _, _, _ = bvh.ray_cast(world_coordinate(axes, (x, y, expected + .3)), downward, .4)
        underside = None
        if top is not None:
            underside, _, _, _ = bvh.ray_cast(top + .002 * downward, downward, .04)
        samples.append({"x_local_m": round(x, 6), "top_z_m": round(top.z, 6) if top is not None else None,
                        "vertical_thickness_m": round(top.z - underside.z, 6) if underside is not None else None})
    return samples


def review(scene):
    objects = library_roof(scene)
    obj = objects[GLASS]
    axes = signed_axes()
    section = roof_profile(objects, axes)
    rays = closure_rays(objects, axes, section)
    thickness = thickness_samples(obj, axes, section)
    edge_use = Counter(edge for face in obj.data.polygons for edge in face.edge_keys)
    open_edges = sum(count == 1 for count in edge_use.values())
    nonmanifold = sum(edge_use[tuple(sorted(edge.vertices))] != 2 for edge in obj.data.edges)
    passed = (
        bool(obj.data.get(DISPLAY_MARKER))
        and nonmanifold == 0
        and all(ray["hit"] for ray in rays)
        and all(row["vertical_thickness_m"] is not None and abs(row["vertical_thickness_m"] - GLASS_THICKNESS_M) < .00005 for row in thickness)
    )
    return {
        "passed": passed,
        "part_id": PART_ID,
        "glass_component": GLASS,
        "component_count": len(objects),
        "glass_mesh_faces": len(obj.data.polygons),
        "glass_boundary_edges": open_edges,
        "glass_nonmanifold_edges": nonmanifold,
        "profile_top_xz_m": [[round(value, 6) for value in row] for row in section[0]],
        "profile_y_extent_m": [round(value, 6) for value in section[1]],
        "materials": [slot.material.name if slot.material else None for slot in obj.material_slots],
        "thickness_samples": thickness,
        "closure_rays": rays,
        "closure_ray_misses": sum(ray["hit"] is None for ray in rays),
    }


def repair_mesh(obj, axes, section, glass_material, flashing_material):
    profile, (y_low, y_high), deck_z = section
    (x_left, z_left), _, (x_right, z_right) = profile
    vertices = []
    faces = []
    face_materials = []
    joints = []

    def solid(lower, upper, face_sets, material, joint):
        base = len(vertices)
        n = len(lower)
        vertices.extend(lower + upper)
        for cap in face_sets:
            faces.append([base + i for i in reversed(cap)])
            faces.append([base + n + i for i in cap])
        for i in range(n):
            j = (i + 1) % n
            faces.append([base + i, base + j, base + n + j, base + n + i])
        count = 2 * len(face_sets) + n
        face_materials.extend([material] * count)
        joints.extend([joint] * count)

    # One closed double-slope sheet shares its ridge edges. The original ridge frame stays in place.
    top = [(x, y_low, z) for x, z in profile] + [(x, y_high, z) for x, z in reversed(profile)]
    bottom = [(x, y, z - GLASS_THICKNESS_M) for x, y, z in top]
    solid(bottom, top, [(0, 1, 4, 5), (1, 2, 3, 4)], 0, 1)

    # The end plates extend inside the sloped glass by 10 mm and into the existing sill by 20 mm.
    gable = [(x_left, deck_z + .22), (x_right, deck_z + .22)] + [(x, z - .008) for x, z in reversed(profile)]
    for center in (y_low, y_high):
        solid([(x, center + .017, z) for x, z in gable], [(x, center - .018, z) for x, z in gable],
              [tuple(range(len(gable)))], 0, 2)

    # Eave flashings sit on the sill and lap under the original frame and the thickened cover.
    for x, inside, z in ((x_left, 1, z_left), (x_right, -1, z_right)):
        x0, x1 = sorted((x - .075 * inside, x + .055 * inside))
        y0, y1 = y_low - .018, y_high + .017
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        top = [(xp, y, z - .010 + .008 * max(0., (xp - x) * inside / .055)) for xp, y in ring]
        solid([(xp, y, deck_z + .233) for xp, y in ring], top, [(0, 1, 2, 3)], 1, 3)

    mesh = bpy.data.meshes.new(obj.data.name + " · R16 闭合采光顶")
    inverse = obj.matrix_world.inverted()
    mesh.from_pydata([inverse @ world_coordinate(axes, point) for point in vertices], [], faces)
    mesh.materials.append(glass_material)
    mesh.materials.append(flashing_material)
    mesh.polygons.foreach_set("material_index", face_materials)
    attribute = mesh.attributes.new("r16_skylight_piece", "INT", "FACE")
    attribute.data.foreach_set("value", joints)
    mesh[DISPLAY_MARKER] = 1
    mesh["r16_skylight_piece_legend"] = "1 sloped glass; 2 gable glass; 3 metal eave flashing"
    mesh["source_geometry_revision"] = SOURCE_REVISION
    mesh["glazing_vertical_thickness_m"] = GLASS_THICKNESS_M
    mesh.update()
    return mesh


def apply(scene):
    objects = library_roof(scene)
    obj = objects[GLASS]
    if obj.data.get(DISPLAY_MARKER):
        proof = review(scene)
        if not proof["passed"]:
            raise ValueError("The existing 576 skylight display repair failed its mesh review")
        return {**proof, "changed": False}

    original = obj.data
    slots = obj.material_slots
    if len(slots) != 1 or slots[0].link != "DATA" or slots[0].material is None:
        raise ValueError("The signed 576 skylight no longer has its original glass slot")
    flashing = objects[FRAME].material_slots[0].material
    if flashing is None:
        raise ValueError("The signed 576 skylight frame has no metal material")
    before = review(scene)
    if before["glass_boundary_edges"] != 8:
        raise ValueError("Unexpected original 576 skylight topology")
    axes = signed_axes()
    mesh = repair_mesh(obj, axes, roof_profile(objects, axes), slots[0].material, flashing)
    obj.data = mesh
    try:
        proof = review(scene)
        source_profile = [coordinate for point in before["profile_top_xz_m"] for coordinate in point] + before["profile_y_extent_m"]
        new_profile = [coordinate for point in proof["profile_top_xz_m"] for coordinate in point] + proof["profile_y_extent_m"]
        profile_delta = max(abs(a - b) for a, b in zip(source_profile, new_profile, strict=True))
        if not proof["passed"] or profile_delta > .00005:
            raise RuntimeError(
                f"576 skylight has {proof['glass_nonmanifold_edges']} nonmanifold edges, "
                f"{proof['closure_ray_misses']} open rays, {proof['thickness_samples']} measured thickness, "
                f"and a {profile_delta:.6f} m profile change"
            )
    except Exception:
        obj.data = original
        bpy.data.meshes.remove(mesh)
        raise
    obj["r16_white_repair"] = DISPLAY_MARKER
    return {**proof, "changed": True, "max_profile_change_m": round(profile_delta, 6), "original_glass_mesh_faces": before["glass_mesh_faces"],
            "original_closure_ray_misses": before["closure_ray_misses"]}

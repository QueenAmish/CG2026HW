"""Editable R16 display repair around the north entrance of Lingnan Hall 577."""

from collections import Counter
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


SOURCE_PART = "SYSU-SC-DRAFT-PART-000038"
SITE = "site.blended_approaches/terrain"
STAIR = "site.stair.N/limestone"
STAIR_CHEEKS = "site.hand.N/plinth"
WEST_GUARDIAN = "guardian.west.pedestal/limestone"
EAST_GUARDIAN = "guardian.east.body/sculpture"
PREFIX = "R16/ENTRY038/"
STONE = PREFIX + "CURVED-LANDING"
COURT = PREFIX + "GRADED-COURT"
COLLECTION = "R16 · 577 岭南堂北门弧阶和前院"
REVISION = "R16-ENTRY038-01"

# Local east and north are the accepted 577 frozen-plan axes in V01.
ORIGIN = np.array((129.58828666326875, 399.92722986371024))
AXES = np.array(((.9833415862119027, .18176722704123321),
                 (-.18176722704123321, .9833415862119027)))
WEST, EAST, SOUTH, NORTH = -7.24, 7.24, 17.55, 23.42
REAR, MAIN_TOE = 18.04, 20.188
AXIS_FRONT, FRONT_SAG = 20.81, 1.18
HALF_WIDTH = 5.23
LOW_TREAD, SIDE_TREAD, LOW_RISE = .250, .235, .079
PLATFORM_Z, BOTTOM_Z = 10.641, 10.140
TOE_Z = PLATFORM_Z - 4 * LOW_RISE
SEAM_TOLERANCE = .030
DOWN = (0., 0., -1.)
UP = (0., 0., 1.)


def to_local(xyz):
    coords = np.asarray(xyz, dtype=np.float64)
    return np.column_stack(((coords[:, :2] - ORIGIN) @ AXES, coords[:, 2]))


def to_world(xyz):
    coords = np.asarray(xyz, dtype=np.float64)
    return np.column_stack((coords[:, :2] @ AXES.T + ORIGIN, coords[:, 2]))


def world_xy(u, v):
    return tuple(ORIGIN + AXES @ (u, v))


def footprint():
    """Exclusive footprint of the derived approach in V01 coordinates."""
    points = [(WEST, SOUTH), (EAST, SOUTH), (EAST, NORTH), (WEST, NORTH), (WEST, SOUTH)]
    return {
        "type": "FeatureCollection",
        "name": "R16 岭南堂北门阶脚接合面",
        "features": [{
            "type": "Feature",
            "properties": {
                "component_id": COURT, "source_part_id": SOURCE_PART, "source_component_id": SITE,
                "horizontal_crs": "V01 project x/y, EPSG:32649 metres from project origin",
            },
            "geometry": {"type": "Polygon", "coordinates": [[list(world_xy(*xy)) for xy in points]]},
        }],
    }


def front(vary_x, step):
    half = HALF_WIDTH + step * SIDE_TREAD
    return AXIS_FRONT + step * LOW_TREAD - FRONT_SAG * min((vary_x / half) ** 2, 1.)


class MeshBuffer:
    def __init__(self):
        self.vertices = []
        self.index = {}
        self.faces = []
        self.parents = []

    def face(self, points, parent=-1):
        face = []
        for point in points:
            key = tuple(round(q, 7) for q in point)
            if key not in self.index:
                self.index[key] = len(self.vertices)
                self.vertices.append(key)
            index = self.index[key]
            if not face or face[-1] != index:
                face.append(index)
        if len(face) > 1 and face[-1] == face[0]:
            face.pop()
        if len(set(face)) >= 3:
            self.faces.append(face)
            self.parents.append(parent)

    def mesh(self, name, inverse=None):
        coords = to_world(self.vertices)
        if inverse is not None:
            coords = coords @ inverse[:3, :3].T + inverse[:3, 3]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(coords.tolist(), [], self.faces)
        mesh.update()
        if mesh.validate(verbose=False):
            raise ValueError(f"岭南堂北入口生成了无效面: {name}")
        return mesh


def rim(step, z, inset=0.):
    width = HALF_WIDTH + step * SIDE_TREAD
    samples = np.linspace(width, -width, 57)
    return [(width - inset, REAR, z),
            *((float(x * (width - inset) / width), front(x, step) - inset, z) for x in samples),
            (-width + inset, REAR, z)]


def notch(z):
    return [(-2.8, REAR, z), (-2.8, MAIN_TOE, z),
            (2.8, MAIN_TOE, z), (2.8, REAR, z)]


def stone_mesh():
    """One closed stone and foundation mesh with four low risers and a broad landing."""
    buffer = MeshBuffer()
    bevel = .008
    profiles = [rim(0, PLATFORM_Z, bevel)]
    buffer.face(notch(PLATFORM_Z) + profiles[0])
    for step in range(4):
        z = PLATFORM_Z - LOW_RISE * step
        profiles.append(rim(step, z - bevel))
        lower_z = z - LOW_RISE if step < 3 else BOTTOM_Z
        profiles.append(rim(step, lower_z))
        if step < 3:
            profiles.append(rim(step + 1, lower_z, bevel))
    for above, below in zip(profiles, profiles[1:]):
        for i in range(len(above) - 1):
            buffer.face((above[i], above[i + 1], below[i + 1], below[i]))
    for i in (0, -1):
        j = -i - 1
        buffer.face([notch(PLATFORM_Z)[j], *(plane[i] for plane in profiles), notch(BOTTOM_Z)[j]])
    for i in range(3):
        above, below = notch(PLATFORM_Z), notch(BOTTOM_Z)
        buffer.face((above[i], below[i], below[i + 1], above[i + 1]))
    buffer.face(list(reversed(notch(BOTTOM_Z) + profiles[-1])))
    mesh = buffer.mesh("577 北门整石弧阶与双狮平台")
    data = bmesh.new()
    try:
        data.from_mesh(mesh)
        if any(not edge.is_manifold for edge in data.edges):
            raise ValueError("岭南堂弧阶的台面、返边和基底没有形成闭合体")
        bmesh.ops.recalc_face_normals(data, faces=list(data.faces))
        data.to_mesh(mesh)
    finally:
        data.free()
    mesh.update()
    return mesh


def split_polygon(points, axis, limit, sign):
    """Split a polygon on a local-coordinate plane, retaining exact seam vertices."""
    distances = [(p[axis] - limit) * sign for p in points]
    if min(distances) >= -1.e-9:
        return points, []
    if max(distances) <= 1.e-9:
        return [], points
    inside, outside = [], []
    for a, b, da, db in zip(points, points[1:] + points[:1], distances, distances[1:] + distances[:1]):
        if da >= -1.e-9:
            inside.append(a)
        if da <= 1.e-9:
            outside.append(a)
        if da * db < 0. and min(abs(da), abs(db)) > 1.e-9:
            ratio = da / (da - db)
            point = tuple(limit if i == axis else a[i] + (b[i] - a[i]) * ratio for i in range(3))
            inside.append(point)
            outside.append(point)
    return inside, outside


def fan(points):
    for i in range(1, len(points) - 1):
        a, b, c = points[0], points[i], points[i + 1]
        double_area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(double_area) > 1.e-9:
            yield (a, b, c) if double_area > 0. else (a, c, b)


def subdivide(triangle, iterations):
    if iterations == 0:
        yield triangle
        return
    a, b, c = triangle
    ab = tuple((x + y) * .5 for x, y in zip(a, b))
    bc = tuple((x + y) * .5 for x, y in zip(b, c))
    ca = tuple((x + y) * .5 for x, y in zip(c, a))
    for smaller in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)):
        yield from subdivide(smaller, iterations - 1)


def ease(unit):
    unit = min(1., max(0., unit))
    end = .13
    if unit < end:
        return unit * unit / (2. * end * (1. - end))
    if unit > 1. - end:
        return 1. - (1. - unit) ** 2 / (2. * end * (1. - end))
    return (unit - .5 * end) / (1. - end)


def graded(point):
    x, y, z = point
    outer_width = HALF_WIDTH + 3 * SIDE_TREAD
    outer_front = front(x, 3)
    north_weight = ease((NORTH - y) / (NORTH - outer_front))
    side_weight = ease((EAST - abs(x)) / (EAST - outer_width))
    rear_weight = ease((y - SOUTH) / (REAR - SOUTH))
    cheek_clearance = ease((abs(x) - 3.09) / .44)
    under_landing = ease((y - (REAR - .035)) / .22)
    # The two existing stair cheeks remain supported behind the new stone wings.
    cheek_weight = cheek_clearance + (1. - cheek_clearance) * under_landing
    weight = north_weight * side_weight * rear_weight * cheek_weight
    return (x, y, z + weight * (TOE_Z - z))


def terrain_meshes(obj):
    """Replace only the derived site's receiving triangles and conserve its outside surface."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    coords = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", coords.ravel())
    frame = np.asarray(obj.matrix_world, dtype=np.float64)
    points = to_local(coords @ frame[:3, :3].T + frame[:3, 3])
    outside, apron = MeshBuffer(), MeshBuffer()
    cut, fill, area, peak = 0., 0., 0., 0.
    crop = ((0, WEST, 1), (0, EAST, -1), (1, SOUTH, 1), (1, NORTH, -1))
    for face in mesh.loop_triangles:
        parent = face.polygon_index
        vertices = [tuple(points[i]) for i in face.vertices]
        xs, ys, _ = zip(*vertices)
        if min(xs) >= EAST or max(xs) <= WEST or min(ys) >= NORTH or max(ys) <= SOUTH:
            outside.face(vertices, parent)
            continue
        for axis, limit, sign in crop:
            vertices, outer_piece = split_polygon(vertices, axis, limit, sign)
            for triangle in fan(outer_piece):
                outside.face(triangle, parent)
            if not vertices:
                break
        for inside in fan(vertices):
            for original in subdivide(inside, 2):
                target = tuple(graded(p) for p in original)
                apron.face(target, parent)
                a, b, c = target
                projection = ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * .5
                delta = [before[2] - after[2] for before, after in zip(original, target)]
                cut += projection * sum(max(0., d) for d in delta) / 3.
                fill += projection * sum(max(0., -d) for d in delta) / 3.
                peak = max(peak, *delta)
                area += projection
    if not apron.faces or not outside.faces:
        raise ValueError("577 北门的原场地在局部范围内无可接合的保存三角")
    retained = outside.mesh(mesh.name + " · 577 北入口外侧", np.asarray(obj.matrix_world.inverted()))
    replacement = apron.mesh("577 北门门外铺地与接坡")
    for material in mesh.materials:
        retained.materials.append(material)
    materials = [mesh.polygons[i].material_index for i in outside.parents]
    retained.polygons.foreach_set("material_index", materials)
    for attr in mesh.attributes:
        if attr.domain == "FACE" and attr.data_type == "INT" and not attr.is_internal:
            values = np.empty(len(mesh.polygons), dtype=np.int32)
            attr.data.foreach_get("value", values)
            if attr.name not in retained.attributes:
                data = retained.attributes.new(attr.name, "INT", "FACE").data
                data.foreach_set("value", np.ascontiguousarray(values[outside.parents]))
    parent_attr = mesh.attributes.get("r16_original_polygon")
    if parent_attr:
        values = np.empty(len(mesh.polygons), dtype=np.int32)
        parent_attr.data.foreach_get("value", values)
        apron_parent = np.ascontiguousarray(values[apron.parents])
    else:
        apron_parent = np.ascontiguousarray(apron.parents, dtype=np.int32)
    replacement.attributes.new("r16_038_source_polygon", "INT", "FACE").data.foreach_set("value", apron_parent)
    return retained, replacement, {
        "source_faces_before": len(mesh.polygons), "source_faces_after": len(retained.polygons),
        "new_ground_faces": len(replacement.polygons), "display_projection_m2": area,
        "display_cut_m3": cut, "display_fill_m3": fill, "max_display_cut_m": peak,
    }


def original(scene, key):
    matches = [o for o in scene.objects if o.get("part_id") == SOURCE_PART and o.get("component_id") == key]
    if len(matches) != 1:
        raise ValueError(f"岭南堂锁定输入中应有一个 {key}，找到 {len(matches)}")
    return matches[0]


def palette(name, shade):
    material = bpy.data.materials.get(name)
    if material is not None:
        return material
    material = bpy.data.materials.new(name)
    material.diffuse_color = (shade, shade, shade, 1.)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = material.diffuse_color
    shader.inputs["Roughness"].default_value = .83
    return material


def apply(scene):
    """Restore the documented low stairs after approved buildings, terrain and roads are attached."""
    carrier = original(scene, SITE)
    original(scene, STAIR)
    original(scene, WEST_GUARDIAN)
    original(scene, EAST_GUARDIAN)
    existing = [o.get("component_id") for o in scene.objects if o.get("component_id") in {STONE, COURT}]
    if carrier.get("r16_038_trimmed_by") == COURT and sorted(existing) == sorted((STONE, COURT)):
        return {"placed_now": False, "components": [STONE, COURT], "footprint": footprint()}
    if existing or carrier.get("r16_038_trimmed_by"):
        raise ValueError("岭南堂 577 已有不完整的 R16 北门场地替换")
    scene.view_layers[0].update()
    retained, court, measurements = terrain_meshes(carrier)
    stone = stone_mesh()
    group = bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(group)
    entries = (
        (STONE, stone, "577 北门弧形低阶及狮座平台", "stair", "stone_step", "photo_estimated", STAIR, .68),
        (COURT, court, "577 北门接地硬铺", "site", "unit_pavers", "inferred", SITE, .51),
    )
    for key, mesh, name, role, finish, state, source_key, shade in entries:
        mesh.materials.append(palette("R16 白模 · " + name, shade))
        obj = bpy.data.objects.new(name, mesh)
        group.objects.link(obj)
        obj["component_id"] = key
        obj["source_part_id"] = SOURCE_PART
        obj["source_component_id"] = source_key
        obj["geometry_revision"] = REVISION
        obj["role"] = role
        obj["walk_role"] = "support"
        obj["r16_surface_finish"] = finish
        obj["evidence_state"] = state
    carrier.data = retained
    carrier["r16_038_trimmed_by"] = COURT
    scene.view_layers[0].update()
    return {"placed_now": True, "components": [STONE, COURT], "footprint": footprint(), **measurements}


def visible(obj):
    return obj.type == "MESH" and not obj.hide_render and not obj.hide_viewport


def component(obj):
    return str(obj.get("component_id") or obj.name)


class Rays:
    def __init__(self, objects, depsgraph):
        verts, faces, self.owners = [], [], []
        for obj in objects:
            value = obj.evaluated_get(depsgraph)
            mesh = value.to_mesh()
            try:
                mesh.calc_loop_triangles()
                offset = len(verts)
                verts.extend(value.matrix_world @ v.co for v in mesh.vertices)
                faces.extend(tuple(offset + i for i in face.vertices) for face in mesh.loop_triangles)
                self.owners.extend([component(obj)] * len(mesh.loop_triangles))
            finally:
                value.to_mesh_clear()
        self.tree = BVHTree.FromPolygons(verts, faces, all_triangles=True) if faces else None

    def ray(self, start, direction, limit):
        if self.tree:
            hit, _, face, _ = self.tree.ray_cast(start, direction, limit)
            if hit is not None:
                return {"xyz_m": list(hit), "component_id": self.owners[face]}
        return None

    def top(self, u, v, z=15.5):
        return self.ray((*world_xy(u, v), z), DOWN, 10.)


def height(hit):
    return hit["xyz_m"][2] if hit else None


def road_or_ground(obj):
    key = component(obj)
    return (key in {SITE, COURT, "context.native/terrain", "R16/SITE/NATIVE", "R15/CONTEXT/GROUND"}
            or key.startswith("R16/ROAD/") or "source_surface_code" in obj.data.attributes)


def nearby(obj):
    bounds = to_local([tuple(obj.matrix_world @ Vector(c)) for c in obj.bound_box])
    lo, hi = bounds.min(axis=0), bounds.max(axis=0)
    return lo[0] <= 8. and hi[0] >= -8. and lo[1] <= 25. and hi[1] >= 13.


def route_stations(u, support, obstacles):
    road_v = 24.28
    distances = np.linspace(road_v, 13.72, 133)
    hits = [support.top(u, v) for v in distances]
    stations, blocked, rises, slope = [], [], [], []
    toe_front = front(u, 3)
    for v, hit in zip(distances, hits):
        stations.append({"local_v_m": round(float(v), 5), "world_xy_m": list(world_xy(u, v)), "support": hit})
    for i, (a, b) in enumerate(zip(hits, hits[1:])):
        if not a or not b:
            continue
        rise = abs(height(b) - height(a))
        rises.append(rise)
        if distances[i + 1] >= toe_front + .025:
            slope.append(rise / (distances[i] - distances[i + 1]))
        start, end = (np.asarray(h["xyz_m"]) for h in (a, b))
        segment = end - start
        length = np.linalg.norm(segment)
        for clearance in (.64, 1.48):
            hit = obstacles.ray(start + (0., 0., clearance), segment / length, float(length))
            if hit:
                blocked.append({"station": i, "height_above_tread_m": clearance, **hit})
    return {"local_u_m": u, "stations": len(hits), "missing": sum(not h for h in hits),
            "clearance_rays": len(rises) * 2,
            "support_sequence": dict(Counter(h["component_id"] for h in hits if h)),
            "road_start": stations[0], "lobby_end": stations[-1],
            "maximum_adjacent_height_change_m": max(rises, default=None),
            "maximum_approach_grade_m_per_m": float(max(slope)) if slope else None,
            "blocked": blocked, "section_points": stations if u == 0. else []}


def check_guardian(obj, u, stone, depsgraph):
    base = Rays([obj], depsgraph)
    samples = []
    for dx, dy in ((0., 0.), (-.23, -.24), (-.23, .24), (.23, -.24), (.23, .24)):
        x, y = u + dx, 18.91 + dy
        seat = stone.top(x, y)
        foot = base.ray((*world_xy(x, y), 10.4), UP, .4)
        gap = height(foot) - height(seat) if foot and seat else None
        samples.append({"foot_z_m": height(foot), "platform_z_m": height(seat), "gap_m": gap,
                        "passed": gap is not None and abs(gap) <= SEAM_TOLERANCE})
    return {"component_id": component(obj), "samples": samples}


def check_seams(apron, carrier):
    stations = []
    for y in (SOUTH, NORTH):
        inward = .010 if y == SOUTH else -.010
        for x in np.linspace(WEST + .18, EAST - .18, 23):
            stations.append(((x, y + inward), (x, y - inward)))
    for x in (WEST, EAST):
        inward = .010 if x == WEST else -.010
        for y in np.linspace(SOUTH + .14, NORTH - .14, 11):
            stations.append(((x + inward, y), (x - inward, y)))
    errors, holes = [], []
    for new_xy, old_xy in stations:
        a, b = apron.top(*new_xy), carrier.top(*old_xy)
        if a and b:
            errors.append(abs(height(a) - height(b)))
        elif a or b:
            holes.append({"apron_xy_m": list(world_xy(*new_xy)), "new_hit": a, "original_hit": b})
    return {"stations_with_two_hits": len(errors), "old_stair_cutout_stations": len(stations) - len(errors) - len(holes),
            "maximum_height_change_m": max(errors, default=None), "unmatched": holes}


def check_stone_topology(obj):
    """Recheck the closed stone body and its true vertices from the saved Blender mesh."""
    body = bmesh.new()
    try:
        body.from_mesh(obj.data)
        non_manifold = sum(not e.is_manifold for e in body.edges)
        volume = body.calc_volume(signed=True)
    finally:
        body.free()
    vertices = np.asarray([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])
    nominal = to_world([rim(0, PLATFORM_Z, .008)[29], rim(1, PLATFORM_Z - LOW_RISE, .008)[18],
                        rim(3, BOTTOM_Z)[46]])
    controls = []
    for expected in nominal:
        deviations = np.linalg.norm(vertices - expected, axis=1)
        idx = int(deviations.argmin())
        controls.append({"vertex_index": idx, "expected_xyz_m": expected.tolist(),
                         "saved_xyz_m": vertices[idx].tolist(), "error_m": float(deviations[idx])})
    return {"non_manifold_edges": non_manifold, "solid_volume_m3": volume,
            "vertex_controls": controls, "vertex_max_error_m": max(x["error_m"] for x in controls)}


def check_existing_cheeks(cheeks, soil, depsgraph):
    body = Rays([cheeks], depsgraph)
    rows = []
    for u in (-2.93, 2.93):
        for v in (17.53, 17.70, 17.85, 17.995, 18.12, 18.32, 18.72, 19.48, 19.84):
            foot = body.ray((*world_xy(u, v), 10.27), UP, .35)
            ground = soil.top(u, v)
            gap = height(foot) - height(ground) if ground and foot else None
            rows.append({"uv_m": [u, v], "maximum_air_gap_m": max(0., gap) if gap is not None else None,
                         "passed": gap is not None and gap <= SEAM_TOLERANCE})
    return rows


def review(scene):
    """Inspect actual evaluated saved geometry using the entrance, apron and road rays."""
    scene.view_layers[0].update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    new = {component(o): o for o in scene.objects if component(o) in {STONE, COURT} and visible(o)}
    if set(new) != {STONE, COURT}:
        return {"passed": False, "missing_components": sorted({STONE, COURT} - set(new))}
    source_site = original(scene, SITE)
    regional = [o for o in scene.objects if visible(o) and nearby(o)]
    owned = [o for o in regional if o.get("part_id") == SOURCE_PART]
    support = Rays([o for o in regional if (o.get("part_id") == SOURCE_PART and o.get("walk_role") in {"support", "both"})
                    or road_or_ground(o) or component(o) in {STONE, COURT}], depsgraph)
    obstacles = Rays([o for o in owned if o.get("walk_role") in {"obstacle", "both"}], depsgraph)
    stone = Rays([new[STONE]], depsgraph)
    apron = Rays([new[COURT]], depsgraph)
    routes = [route_stations(u, support, obstacles) for u in (-.35, 0., .35)]
    guardians = [check_guardian(original(scene, WEST_GUARDIAN), -3.98, stone, depsgraph),
                 check_guardian(original(scene, EAST_GUARDIAN), 3.98, stone, depsgraph)]
    seam = check_seams(apron, Rays([source_site], depsgraph))
    stone_checks = check_stone_topology(new[STONE])
    cheek_bearing = check_existing_cheeks(original(scene, STAIR_CHEEKS), support, depsgraph)
    levels = []
    for u in (-3.7, 0., 3.7):
        values = [(front(u, step) - .10, PLATFORM_Z - step * LOW_RISE, STONE) for step in range(4)]
        values.append((front(u, 3) + .040, TOE_Z, COURT))
        for v, target, owner in values:
            hit = support.top(u, v)
            error = abs(height(hit) - target) if hit else None
            levels.append({"uv_m": [u, v], "expected_z_m": target, "hit": hit, "error_m": error,
                           "passed": error is not None and error <= SEAM_TOLERANCE and hit["component_id"] == owner})
    def checked_route(r):
        return (r["missing"] == 0 and r["maximum_adjacent_height_change_m"] is not None
                and r["maximum_adjacent_height_change_m"] <= .185 and not r["blocked"]
                and r["support_sequence"].get(STAIR, 0) > 0 and r["support_sequence"].get(STONE, 0) > 0)
    return {
        "passed": (all(checked_route(r) for r in routes) and all(s["passed"] for g in guardians for s in g["samples"])
                   and all(r["passed"] for r in cheek_bearing) and stone_checks["non_manifold_edges"] == 0
                   and stone_checks["vertex_max_error_m"] <= .01 and stone_checks["solid_volume_m3"] > 0.
                   and not seam["unmatched"] and seam["stations_with_two_hits"] >= 50
                   and seam["maximum_height_change_m"] <= SEAM_TOLERANCE and all(r["passed"] for r in levels)),
        "routes": routes, "guardian_support": guardians, "ground_seam": seam, "low_riser_and_toe_probes": levels,
        "stone_body": stone_checks, "existing_main_stair_cheek_support": cheek_bearing,
        "component_faces": {key: len(o.data.polygons) for key, o in new.items()},
        "source_part_id": SOURCE_PART, "support_tolerance_m": SEAM_TOLERANCE,
        "evidence_states": {"low_riser_count": "documented", "plan_geometry": "photo_estimated",
                            "grade_and_absolute_new_levels": "inferred"},
    }

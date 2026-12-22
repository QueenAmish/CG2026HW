"""R16 octagonal Chao Fountain and receiving terrain, in frozen V01 metres."""

from collections import Counter
from math import cos, radians, sin, tau

import bmesh
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


PREFIX = "R16/FOUNTAIN/"
NATIVE = "R16/SITE/NATIVE"
FEATURE = "way/301035486"
REVISION = "R16-CHAO-FOUNTAIN-01"
COLLECTION = "R16 · 岭南堂南轴超泉"
WATER_PROP = "超泉 · 显示静水"
JETS_PROP = "超泉 · 水柱演示"
SOURCE_CODE = "source_surface_code"
CENTER = np.array((113.63319500670822, 334.66372566198703))
OCTAGON = np.array((
    (122.89460053143557, 336.47318162210286), (118.87511799111962, 342.47024034988135),
    (111.7508928233292, 343.86502200970426), (105.7471691032406, 339.8265320309438),
    (104.39285886241123, 332.7479040781036), (108.48336386587471, 326.7962741726078),
    (115.52458310266957, 325.46665984904394), (121.4781247312203, 329.4378904509358),
))
RADIUS = 9.4
BED_OFFSET = -.09
APRON_OFFSET = 3.40
WATER_Z = 13.83352
CREST_Z = 14.27
FLOOR_Z = 13.378
BED_BOTTOM_Z = 13.01
DOWN = (0., 0., -1.)
KEYS = {"BASIN", "COPING", "LINING", "BEDDING", "APRON", "SUPPLY", "NOZZLES", "WATER", "JETS"}
PALETTE = {
    "pool_structure": ("超泉池壁与基底", .53),
    "pool_coping_stone": ("超泉浅石压顶", .74),
    "pool_lining_tile": ("超泉分块内衬", .59),
    "garden_bed": ("超泉岸带接地", .49),
    "fountain_metal": ("超泉给水金属", .37),
    "fountain_water": ("超泉静水轮廓", .66),
    "fountain_jets": ("超泉喷水轮廓", .88),
}


def outline(offset):
    return CENTER + (OCTAGON - CENTER) * (1. + offset / RADIUS)


def footprint():
    """Return active geometry and reserved circulation in a V01 GeoJSON record."""
    def polygon(label, xy, state, opening=None, **props):
        def closed_outline(points):
            return [*np.asarray(points).tolist(), np.asarray(points[0]).tolist()]
        rings = [closed_outline(xy)]
        if opening is not None:
            rings.append(closed_outline(opening[::-1]))
        return {"type": "Feature", "properties": {"role": label, "evidence_state": state, **props},
                "geometry": {"type": "Polygon", "coordinates": rings}}
    x, y = CENTER
    def corridor(a, b):
        return [(x - .9, a), (x + .9, a), (x + .9, b), (x - .9, b)]
    return {"type": "FeatureCollection", "name": "超泉地表、花坛与通行留白（V01）",
            "features": [
        polygon("basin_outer_control", OCTAGON, "documented", source_feature_id=FEATURE,
                component_id=PREFIX + "BASIN", plantable=False),
        polygon("garden_bed_transition", outline(APRON_OFFSET), "inferred", opening=outline(BED_OFFSET),
                component_id=PREFIX + "APRON", planted_ring_only=True, public_walk_surface=False,
                planting_exclusions=["north_approach_keep_clear", "south_approach_keep_clear"]),
        polygon("north_approach_keep_clear", corridor(y + 10.1, y + 16.5), "inferred", plantable=False),
        polygon("south_approach_keep_clear", corridor(y - 14.95, y - 10.1), "inferred", plantable=False),
    ]}


class MeshBuffer:
    def __init__(self):
        self.vertices, self.faces, self.parents = [], [], []
        self.indices = {}

    def face(self, coords, parent=-1):
        ids = []
        for vec in coords:
            point = tuple(round(float(p), 7) for p in vec)
            index = self.indices.get(point)
            if index is None:
                index = len(self.vertices)
                self.vertices.append(point)
                self.indices[point] = index
            ids.append(index)
        ids = list(dict.fromkeys(ids))
        if len(ids) >= 3:
            self.faces.append(ids)
            self.parents.append(parent)

    def closed_loft(self, loops, cap=True):
        for old, new in zip(loops, loops[1:]):
            for i, j in zip(range(len(old)), np.roll(np.arange(len(old)), -1)):
                self.face((old[i], old[j], new[j], new[i]))
        if cap:
            self.face(list(reversed(loops[0])))
            self.face(loops[-1])

    def mesh(self, name, closed=False, inverse=None):
        points = np.asarray(self.vertices)
        if inverse is not None:
            points = points @ inverse[:3, :3].T + inverse[:3, 3]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points.tolist(), [], self.faces)
        mesh.update()
        if mesh.validate(verbose=False):
            raise ValueError(f"超泉无效网格 {name}")
        if closed:
            solid = bmesh.new()
            try:
                solid.from_mesh(mesh)
                if any(not edge.is_manifold for edge in solid.edges):
                    raise ValueError(f"超泉部件未闭合 {name}")
                bmesh.ops.recalc_face_normals(solid, faces=list(solid.faces))
                solid.to_mesh(mesh)
            finally:
                solid.free()
            mesh.update()
        return mesh


def ring(offset, z):
    return [(*xy, z) for xy in outline(offset)]


def basin_mesh():
    buffer = MeshBuffer()
    profile = ((.08, 13.16), (.08, 13.43), (-.055, 13.43), (-.055, 14.209),
               (-.358, 14.209), (-.358, 13.477), (-.415, 13.425),
               (-5.10, 13.383), (-9.05, FLOOR_Z))
    buffer.closed_loft([ring(offset, z) for offset, z in profile])
    return buffer.mesh("超泉实体八边池墙与池底", closed=True)


def bedding_mesh():
    buffer = MeshBuffer()
    buffer.closed_loft([ring(.105, BED_BOTTOM_Z), ring(.105, 13.166)])
    return buffer.mesh("超泉池底承座", closed=True)


def across(side, t, offset, z):
    corners = outline(offset)
    a, b = corners[side], corners[(side + 1) % len(corners)]
    return (*(a + t * (b - a)), z)


def block_loop(side, a, b, outer, inner, z):
    return [across(side, a, outer, z), across(side, b, outer, z),
            across(side, b, inner, z), across(side, a, inner, z)]


def coping_mesh():
    buffer = MeshBuffer()
    for side in range(8):
        divisions = 8
        length = np.linalg.norm(OCTAGON[(side + 1) % 8] - OCTAGON[side])
        gap = .005 / (2. * length)
        for i in range(divisions):
            a, b = i / divisions + gap, (i + 1) / divisions - gap
            loops = [block_loop(side, a, b, outer, inner, z) for outer, inner, z in
                     ((-.011, -.382, 14.203), (0., -.399, 14.225),
                      (0., -.399, 14.254), (-.016, -.383, CREST_Z))]
            buffer.closed_loft(loops)
    return buffer.mesh("超泉八边分块石压顶", closed=True)


def lining_mesh():
    buffer = MeshBuffer()
    for side in range(8):
        columns = 29
        for column in range(columns):
            u, v = column / columns + .0002, (column + 1) / columns - .0002
            for row in range(6):
                z0 = 13.576 + row * .104
                z1 = z0 + .1015
                buffer.closed_loft([block_loop(side, u, v, -.355, -.372, z) for z in (z0, z1)])
    return buffer.mesh("超泉逐块内池壁砖", closed=True)


def circle(x, y, radius, z, count=16):
    return [(x + radius * cos(tau * i / count), y + radius * sin(tau * i / count), z)
            for i in range(count)]


def nozzle_layout():
    rows = []
    for label, amount, radius, nozzle_z, jet_h in (
        ("outer", 40, 4.19, 14.026, 2.93), ("middle", 24, 2.73, 14.075, 4.39),
        ("inner", 12, 1.29, 14.137, 6.02),
    ):
        for i in range(amount):
            angle = tau * (i + .5) / amount + radians(11.1)
            rows.append((label, CENTER[0] + radius * cos(angle), CENTER[1] + radius * sin(angle),
                         angle, nozzle_z, jet_h * (1. + .13 * cos(2. * angle) + .06 * sin(5. * angle))))
    rows.append(("center", *CENTER, 0., 14.21, 10.35))
    return rows


def supply_mesh():
    buffer = MeshBuffer()
    x, y = CENTER
    for main_radius in (1.29, 2.73, 4.19):
        levels = []
        for i in range(96):
            angle = tau * i / 96
            levels.append([(
                x + (main_radius + .047 * cos(tau * s / 12)) * cos(angle),
                y + (main_radius + .047 * cos(tau * s / 12)) * sin(angle),
                13.565 + .047 * sin(tau * s / 12),
            ) for s in range(12)])
        buffer.closed_loft([*levels, levels[0]], cap=False)
    for name, px, py, angle, z, _ in nozzle_layout():
        r = .37 if name == "center" else .106
        loops = [circle(px, py, scale * r, level) for scale, level in
                 ((1., 13.374), (1., 13.45), (.82, 13.476))]
        buffer.closed_loft(loops)
    for angle in (radians(11.1), radians(191.1)):
        ends = []
        for r in (.25, 4.22):
            ends.append([(x + r * cos(angle) - .045 * cos(tau * s / 12) * sin(angle),
                          y + r * sin(angle) + .045 * cos(tau * s / 12) * cos(angle),
                          13.55 + .045 * sin(tau * s / 12)) for s in range(12)])
        buffer.closed_loft(ends)
    return buffer.mesh("超泉喷头支承、座脚与环形给水管", closed=True)


def nozzle_mesh():
    buffer = MeshBuffer()
    for name, x, y, _, tip, _ in nozzle_layout():
        factor = 2.1 if name == "center" else 1.
        profile = ((.048, 13.463), (.048, 13.514), (.024, 13.530), (.024, tip - .072),
                   (.036, tip - .052), (.036, tip - .023), (.029, tip), (.0135, tip),
                   (.0135, tip - .082))
        buffer.closed_loft([circle(x, y, r * factor, z) for r, z in profile])
    return buffer.mesh("超泉多圈实体喷口", closed=True)


def water_mesh():
    buffer = MeshBuffer()
    buffer.face(ring(-.363, WATER_Z))
    return buffer.mesh("超泉静水面")


def jets_mesh():
    buffer = MeshBuffer()
    for name, x, y, angle, tip, height in nozzle_layout():
        factor = 3.2 if name == "center" else 1.
        loops = []
        for fraction, thickness in ((0., .0125), (.10, .022), (.39, .038),
                                    (.69, .032), (.88, .026), (1., .004)):
            sway = .10 * fraction ** 1.7
            loops.append(circle(x + sway * cos(angle), y + sway * sin(angle),
                                factor * thickness, tip - .005 + fraction * height, 12))
        buffer.closed_loft(loops)
    return buffer.mesh("超泉可切换喷水轮廓", closed=True)


def planes(corners):
    edges = np.roll(corners, -1, axis=0) - corners
    normals = np.column_stack((-edges[:, 1], edges[:, 0])) / np.linalg.norm(edges, axis=1)[:, None]
    return list(zip((tuple(n) for n in normals), np.sum(normals * corners, axis=1)))


def split(points, normal, distance):
    nx, ny = normal
    d = [nx * p[0] + ny * p[1] - distance for p in points]
    if min(d) >= -1.e-8:
        return points, []
    if max(d) <= 1.e-8:
        return [], points
    inside, outside = [], []
    for a, b, da, db in zip(points, points[1:] + points[:1], d, d[1:] + d[:1]):
        if da >= -1.e-8:
            inside.append(a)
        if da <= 1.e-8:
            outside.append(a)
        if da * db < 0. and min(abs(da), abs(db)) > 1.e-8:
            fraction = da / (da - db)
            point = tuple(p + fraction * (q - p) for p, q in zip(a, b))
            inside.append(point)
            outside.append(point)
    return inside, outside


def cut(points, edges):
    outside = []
    for normal, distance in edges:
        points, rejected = split(points, normal, distance)
        if rejected:
            outside.append(rejected)
        if not points:
            break
    return points, outside


def area(tri):
    a, b, c = tri
    return ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * .5


def fan(points):
    for i in range(1, len(points) - 1):
        tri = (points[0], points[i], points[i + 1])
        a = area(tri)
        if abs(a) > 1.e-9:
            yield tri if a > 0. else tuple(reversed(tri))


def approach_z(x, y):
    ux, uy = ((x - CENTER[0]) / RADIUS, (y - CENTER[1]) / RADIUS)
    return 14.09 - .100 * uy - .025 * ux


def apron_surface(tree, source_faces, outer_knots):
    """Interpolate a continuous ring to the cut carrier's actual outer break points."""
    def ray(xy):
        point, _, face, _ = tree.ray_cast((*xy, 20.), DOWN, 10.)
        if point is None:
            raise ValueError(f"超泉外环在 R16 原地表缺少接地三角 {xy}")
        return float(point.z), int(source_faces[face])

    graded = MeshBuffer()
    cut_m3, fill_m3, max_cut, max_fill, projected = 0., 0., 0., 0., 0.
    for side, knots in enumerate(outer_knots):
        slices = []
        stations = sorted(knots | {round(float(t), 5) for t in np.linspace(0., 1., 43)})
        for t in stations:
            inn = across(side, t, BED_OFFSET, 0.)
            out = across(side, t, APRON_OFFSET, 0.)
            seat = approach_z(*inn[:2])
            seam, _ = ray(out[:2])
            levels = []
            for progress in np.linspace(0., 1., 22):
                offset = BED_OFFSET + progress * (APRON_OFFSET - BED_OFFSET)
                xy = across(side, t, offset, 0.)[:2]
                blend = progress * progress * (3. - 2. * progress)
                levels.append((*xy, seat + blend * (seam - seat)))
            slices.append(levels)
        for left, right in zip(slices, slices[1:]):
            for i in range(len(left) - 1):
                corners = (left[i], left[i + 1], right[i + 1], right[i])
                for tri in fan(corners):
                    cx, cy, cz = (sum(p[i] for p in tri) / 3. for i in range(3))
                    original_z, parent = ray((cx, cy))
                    delta = original_z - cz
                    m2 = area(tri)
                    cut_m3 += m2 * max(delta, 0.)
                    fill_m3 += m2 * max(-delta, 0.)
                    max_cut, max_fill = max(max_cut, delta), max(max_fill, -delta)
                    projected += m2
                    graded.face(tri, parent)
    return graded, {
        "graded_area_m2": projected, "graded_cut_m3": cut_m3, "graded_fill_m3": fill_m3,
        "max_graded_cut_m": max_cut, "max_graded_fill_m": max_fill,
    }


def integer_faces(mesh, key, values):
    attr = mesh.attributes.new(key, "INT", "FACE")
    attr.data.foreach_set("value", np.ascontiguousarray(values, dtype=np.int32))


def terrain_mesh(buffer, name, inverse=None):
    """Pack a height field at Blender precision and keep surviving source-face indices."""
    coordinates = np.asarray(buffer.vertices, dtype=np.float64)
    if inverse is not None:
        coordinates = coordinates @ inverse[:3, :3].T + inverse[:3, 3]
    points, remap = np.unique(coordinates.astype(np.float32), axis=0, return_inverse=True)
    faces = remap[np.asarray(buffer.faces, dtype=np.int32)]
    xyz = points[faces].astype(np.float64)
    normal = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    valid = np.flatnonzero(np.any(normal != 0., axis=1))
    _, first = np.unique(np.sort(faces[valid], axis=1), axis=0, return_index=True)
    keep = valid[np.sort(first)]
    used, new_index = np.unique(faces[keep].ravel(), return_inverse=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points[used].tolist(), [], new_index.reshape(-1, 3).tolist())
    mesh.update()
    if mesh.validate(verbose=False):
        raise ValueError(f"超泉经精度整理后仍有无效地表 {name}")
    return mesh, keep, {
        "geometry_duplicate_faces_removed": int(len(valid) - len(keep)),
        "geometry_zero_area_faces_removed": int(len(faces) - len(valid)),
    }


def trim_carrier(obj):
    source = obj.data
    source.calc_loop_triangles()
    pts = np.empty((len(source.vertices), 3), dtype=np.float32)
    source.vertices.foreach_get("co", pts.ravel())
    transform = np.asarray(obj.matrix_world, dtype=np.float64)
    pts = pts @ transform[:3, :3].T + transform[:3, 3]
    tris = np.empty((len(source.loop_triangles), 3), dtype=np.int32)
    source.loop_triangles.foreach_get("vertices", tris.ravel())
    parent_ids = np.empty(len(tris), dtype=np.int32)
    source.loop_triangles.foreach_get("polygon_index", parent_ids)
    values = np.zeros(len(source.polygons), dtype=np.int32)
    source.attributes[SOURCE_CODE].data.foreach_get("value", values)
    materials = np.empty(len(source.polygons), dtype=np.int32)
    source.polygons.foreach_get("material_index", materials)
    outer, inner = (planes(outline(offset)) for offset in (APRON_OFFSET, BED_OFFSET))
    corners = outline(APRON_OFFSET)
    lo, hi = corners.min(axis=0), corners.max(axis=0)
    pointsets = pts[tris]
    mask = np.all(pointsets[:, :, :2].max(axis=1) >= lo, axis=1) & np.all(
        pointsets[:, :, :2].min(axis=1) <= hi, axis=1)
    retained = MeshBuffer()
    removed_codes = Counter()
    pit_display_cut = 0.
    outer_knots = [set() for _ in outer]
    edge_vectors = np.roll(corners, -1, axis=0) - corners
    edge_len2 = np.sum(edge_vectors * edge_vectors, axis=1)
    for i, (tri, parent) in enumerate(zip(pointsets, parent_ids)):
        world = list(map(tuple, tri))
        if not mask[i]:
            retained.face(world, parent)
            continue
        core, fragments = cut(world, outer)
        for fragment in fragments:
            for item in fan(fragment):
                retained.face(item, parent)
        if not core:
            continue
        for p in core:
            x, y, _ = p
            for side, ((nx, ny), limit) in enumerate(outer):
                if abs(nx * x + ny * y - limit) < 1.e-7:
                    t = float(np.dot(np.asarray((x, y)) - corners[side], edge_vectors[side]) / edge_len2[side])
                    outer_knots[side].add(round(min(1., max(0., t)), 5))
        pit, _ = cut(core, inner)
        for piece in fan(pit):
            m2 = area(piece)
            removed_codes[int(values[parent])] += m2
            pit_display_cut += m2 * sum(max(0., p[2] - BED_BOTTOM_Z) for p in piece) / 3.
    if removed_codes[129] < 100.:
        raise ValueError("超泉应在含完整原码 129 水面的 R16 原地表上施工，请检查南侧场景范围")
    indices, mapped = np.unique(tris[mask].ravel(), return_inverse=True)
    tree = BVHTree.FromPolygons(pts[indices].tolist(), mapped.reshape(-1, 3).tolist(), all_triangles=True)
    apron, grade_measures = apron_surface(tree, parent_ids[mask], outer_knots)
    inverse = np.asarray(obj.matrix_world.inverted(), dtype=np.float64)
    native_mesh, keep_native, native_cleanup = terrain_mesh(retained, source.name + " · 超泉裁口", inverse)
    apron_mesh, keep_apron, apron_cleanup = terrain_mesh(apron, "超泉原场地环接")
    apron_mesh.polygons.foreach_set("use_smooth", np.ones(len(apron_mesh.polygons), dtype=np.bool_))
    original_parents = np.asarray(retained.parents, dtype=np.int32)[keep_native]
    apron_parents = np.asarray(apron.parents, dtype=np.int32)[keep_apron]
    for m in source.materials:
        native_mesh.materials.append(m)
    if source.materials:
        native_mesh.polygons.foreach_set("material_index", np.ascontiguousarray(materials[original_parents]))
    for attr in source.attributes:
        if attr.domain != "FACE" or attr.data_type != "INT" or attr.is_internal:
            continue
        before = np.empty(len(source.polygons), dtype=np.int32)
        attr.data.foreach_get("value", before)
        integer_faces(native_mesh, attr.name, before[original_parents])
        if attr.name != SOURCE_CODE:
            integer_faces(apron_mesh, attr.name, before[apron_parents])
    old_codes = values[apron_parents]
    integer_faces(apron_mesh, "r16_fountain_original_surface_code", old_codes)
    integer_faces(apron_mesh, SOURCE_CODE, np.where(np.isin(old_codes, (129, 130)), 0, old_codes))
    return native_mesh, apron_mesh, {
        "excavated_original_area_by_code_m2": dict(removed_codes),
        "pit_display_cut_to_bedding_bottom_m3": pit_display_cut,
        "source_faces_before": len(source.polygons), "source_faces_after": len(native_mesh.polygons),
        "retained_precision_cleanup": native_cleanup, "apron_precision_cleanup": apron_cleanup,
        **grade_measures,
    }


def palette(finish):
    label, shade = PALETTE[finish]
    name = "R16 白模 · " + label
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name)
        material.diffuse_color = (shade, shade, shade, 1.)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = material.diffuse_color
        shader.inputs["Roughness"].default_value = .79
    return material


def visibility_switch(scene, obj, prop):
    for field in ("hide_viewport", "hide_render"):
        driver = obj.driver_add(field).driver
        var = driver.variables.new()
        var.name = "visible"
        var.type = "SINGLE_PROP"
        target = var.targets[0]
        target.id_type = "SCENE"
        target.id = scene
        target.data_path = f'["{prop}"]'
        driver.expression = "1 - visible"


def display(scene, water=None, jets=None):
    """Set either independent display switch and update its saved drivers."""
    if water is not None:
        scene[WATER_PROP] = bool(water)
    if jets is not None:
        scene[JETS_PROP] = bool(jets)
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    scene.view_layers[0].update()


def install(group, mesh, key, role, finish, evidence):
    mesh.materials.append(palette(finish))
    obj = bpy.data.objects.new(mesh.name, mesh)
    group.objects.link(obj)
    obj["component_id"] = PREFIX + key
    obj["source_feature_id"] = FEATURE
    obj["geometry_revision"] = REVISION
    obj["role"] = role
    obj["r16_surface_finish"] = finish
    obj["evidence_state"] = evidence
    return obj


def get_native(scene):
    rows = [o for o in scene.objects if o.get("component_id") == NATIVE and o.type == "MESH"]
    if len(rows) != 1 or SOURCE_CODE not in rows[0].data.attributes:
        raise ValueError("超泉须装配到唯一带 R09 原面码的 R16 原场地网格")
    return rows[0]


def get_parts(scene):
    return {key.removeprefix(PREFIX): obj for obj in scene.objects
            if (key := str(obj.get("component_id", ""))).startswith(PREFIX)}


def apply(scene):
    """Cut the active display carrier, then assemble the fountain and its receiving land."""
    carrier = get_native(scene)
    existing = set(get_parts(scene))
    if existing == KEYS and carrier.get("r16_fountain_cut") == REVISION:
        return {"placed_now": False, "components": sorted(PREFIX + key for key in KEYS), "footprint": footprint()}
    if existing or carrier.get("r16_fountain_cut"):
        raise ValueError("超泉已有不完整的 R16 装配")
    scene.view_layers[0].update()
    outside, apron, measures = trim_carrier(carrier)
    meshes = (
        ("BASIN", basin_mesh(), "basin", "pool_structure", "inferred"),
        ("COPING", coping_mesh(), "coping", "pool_coping_stone", "photo_estimated"),
        ("LINING", lining_mesh(), "lining", "pool_lining_tile", "photo_estimated"),
        ("BEDDING", bedding_mesh(), "foundation", "pool_structure", "inferred"),
        ("APRON", apron, "site", "garden_bed", "inferred"),
        ("SUPPLY", supply_mesh(), "equipment", "fountain_metal", "inferred"),
        ("NOZZLES", nozzle_mesh(), "nozzle", "fountain_metal", "photo_estimated"),
        ("WATER", water_mesh(), "water", "fountain_water", "inferred"),
        ("JETS", jets_mesh(), "water_jet", "fountain_jets", "photo_estimated"),
    )
    group = bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(group)
    parts = {key: install(group, mesh, key, role, finish, state) for key, mesh, role, finish, state in meshes}
    parts["APRON"]["walk_role"] = "support"
    parts["APRON"]["public_walk_surface"] = False
    parts["APRON"]["plantable_area"] = "见接地区与南北通道留白"
    parts["NOZZLES"]["count"] = len(nozzle_layout())
    visibility_switch(scene, parts["WATER"], WATER_PROP)
    visibility_switch(scene, parts["JETS"], JETS_PROP)
    carrier.data = outside
    carrier["r16_fountain_cut"] = REVISION
    display(scene, water=True, jets=False)
    return {"placed_now": True, "components": sorted(PREFIX + key for key in parts),
            "footprint": footprint(), "static_water_z_m": WATER_Z, "rim_top_z_m": CREST_Z,
            "nozzles": len(nozzle_layout()), **measures}


def rays(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    triangles = [tuple(p.vertices) for p in mesh.loop_triangles]
    return BVHTree.FromPolygons(points, triangles, all_triangles=True)


def hit(tree, xy, z=18.):
    point, _, _, _ = tree.ray_cast((*xy, z), DOWN, 8.)
    return float(point.z) if point is not None else None


def max_gap(a, b):
    return abs(a - b) if a is not None and b is not None else None


def closed_volume(obj):
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        return {"non_manifold_edges": sum(not e.is_manifold for e in bm.edges),
                "solid_volume_m3": bm.calc_volume(signed=True)}
    finally:
        bm.free()


def mesh_controls(coping):
    coordinates = np.asarray([tuple(coping.matrix_world @ p.co) for p in coping.data.vertices])
    checks = []
    for side in (0, 3, 6):
        length = np.linalg.norm(OCTAGON[(side + 1) % 8] - OCTAGON[side])
        target = across(side, 3 / 8 + .005 / (2. * length), -.016, CREST_Z)
        errors = np.linalg.norm(coordinates - target, axis=1)
        index = int(errors.argmin())
        checks.append({"side_index": side, "vertex_index": index, "expected_xyz_m": list(target),
                       "saved_xyz_m": coordinates[index].tolist(), "error_m": float(errors[index])})
    return checks


def check_shore(trees):
    seams, wall, residual = [], [], []
    for side in range(8):
        for t in (.12, .32, .52, .72, .92):
            outside = across(side, t, APRON_OFFSET + .012, 0.)[:2]
            inside = across(side, t, APRON_OFFSET - .012, 0.)[:2]
            edge = across(side, t, .033, 0.)[:2]
            cap = across(side, t, -.158, 0.)[:2]
            a, b = hit(trees["native"], outside), hit(trees["APRON"], inside)
            seams.append({"side": side, "t": t, "base_z_m": a, "graded_z_m": b, "error_m": max_gap(a, b)})
            ground, stone = hit(trees["APRON"], edge), hit(trees["COPING"], cap)
            expected = approach_z(*edge)
            wall.append({"side": side, "t": t, "apron_z_m": ground, "cap_z_m": stone,
                         "apron_error_m": max_gap(ground, expected), "cap_error_m": max_gap(stone, CREST_Z),
                         "exposed_stone_height_m": stone - ground if ground is not None and stone is not None else None})
        for fraction in (.3, .6, .9):
            x, y = CENTER + fraction * (OCTAGON[side] - CENTER)
            residual.append({"xy_m": [x, y], "old_carrier_z_m": hit(trees["native"], (x, y)),
                             "old_apron_z_m": hit(trees["APRON"], (x, y))})
    return seams, wall, residual


def review(scene):
    """Read the active carrier and saved fountain meshes, including hidden display water."""
    parts = get_parts(scene)
    if set(parts) != KEYS:
        return {"passed": False, "missing_components": sorted(KEYS - set(parts))}
    native = get_native(scene)
    trees = {key: rays(parts[key]) for key in ("APRON", "BASIN", "BEDDING", "COPING", "NOZZLES", "WATER", "SUPPLY")}
    trees["native"] = rays(native)
    seams, wall, residual = check_shore(trees)
    controls = mesh_controls(parts["COPING"])
    structures = {key: closed_volume(parts[key]) for key in
                  ("BASIN", "BEDDING", "COPING", "LINING", "SUPPLY", "NOZZLES", "JETS")}
    foundation = []
    for site_vertex in OCTAGON:
        xy = tuple(CENTER + .77 * (site_vertex - CENTER))
        foot, _, _, _ = trees["BASIN"].ray_cast((*xy, 13.14), (0., 0., 1.), .09)
        foundation.append({"xy_m": list(xy), "seat_error_m": max_gap(float(foot.z) if foot else None,
                                                                      hit(trees["BEDDING"], xy))})
    water_read = []
    for side in range(8):
        for radius in (1.76, 5.25, 7.91):
            xy = tuple(CENTER + (OCTAGON[side] - CENTER) * radius / RADIUS)
            water, floor = hit(trees["WATER"], xy), hit(trees["BASIN"], xy)
            water_read.append({"xy_m": list(xy), "water_z_m": water, "water_error_m": max_gap(water, WATER_Z),
                               "floor_z_m": floor, "water_depth_m": water - floor if water and floor else None})
    ports = []
    for label, x, y, _, tip, _ in nozzle_layout():
        factor = 2.1 if label == "center" else 1.
        lip = hit(trees["NOZZLES"], (x + factor * .022, y))
        bore = hit(trees["NOZZLES"], (x, y))
        plinth = hit(trees["SUPPLY"], (x, y))
        floor = hit(trees["BASIN"], (x, y))
        foot, _, _, _ = trees["SUPPLY"].ray_cast((x, y, 13.29), (0., 0., 1.), .30)
        ports.append({"ring": label, "xy_m": [x, y], "tip_z_m": lip, "bore_z_m": bore, "plinth_z_m": plinth,
                      "solid_floor_z_m": floor, "tip_error_m": max_gap(lip, tip),
                      "floor_support_error_m": max_gap(float(foot.z) if foot else None, floor),
                      "bore_open_depth_m": lip - bore if lip is not None and bore is not None else None})
    ingress = []
    for side in (-1., 1.):
        for dx in (-.65, 0., .65):
            for d in (10.4, 11.6, 13.4):
                xy = (CENTER[0] + dx, CENTER[1] + d * side)
                apron, land = hit(trees["APRON"], xy), hit(trees["native"], xy)
                z = apron if apron is not None else land
                ingress.append({"xy_m": list(xy), "height_m": z, "stone_over_path": hit(trees["COPING"], xy)})
    water_visibility = not parts["WATER"].hide_render
    jets_visibility = not parts["JETS"].hide_render
    water_viewport = not parts["WATER"].hide_viewport
    jets_viewport = not parts["JETS"].hide_viewport
    def within(value, limit):
        return value is not None and value <= limit
    passed = (
        native.get("r16_fountain_cut") == REVISION
        and all(within(p["error_m"], .03) for p in seams)
        and all(within(p["apron_error_m"], .03) and within(p["cap_error_m"], .01)
                and .06 < p["exposed_stone_height_m"] < .33 for p in wall)
        and all(r["old_carrier_z_m"] is None and r["old_apron_z_m"] is None for r in residual)
        and all(within(p["seat_error_m"], .03) for p in foundation)
        and all(p["error_m"] <= .01 for p in controls)
        and all(r["non_manifold_edges"] == 0 and r["solid_volume_m3"] > 0. for r in structures.values())
        and all(within(r["water_error_m"], .01) and .36 <= r["water_depth_m"] <= .51 for r in water_read)
        and all(within(r["tip_error_m"], .01) and within(r["floor_support_error_m"], .03)
                and r["bore_open_depth_m"] is not None and .060 <= r["bore_open_depth_m"] <= .10 for r in ports)
        and all(r["height_m"] is not None and r["stone_over_path"] is None for r in ingress)
        and water_visibility == water_viewport == bool(scene.get(WATER_PROP))
        and jets_visibility == jets_viewport == bool(scene.get(JETS_PROP))
    )
    return {"passed": passed, "center_xy_m": CENTER.tolist(), "frozen_feature": FEATURE,
            "actual_face_counts": {key: len(o.data.polygons) for key, o in parts.items()},
            "water_switch": {"static_enabled": water_visibility, "jets_enabled": jets_visibility,
                             "static_viewport_enabled": water_viewport, "jets_viewport_enabled": jets_viewport},
            "rim_vertex_controls": controls, "solids": structures, "outer_ground_seams": seams,
            "curb_and_grade_support": wall, "no_residual_prior_surface": residual,
            "static_water_and_floor": water_read, "nozzle_and_plinth_support": ports, "foundation_support": foundation,
            "north_south_keep_clear": ingress}

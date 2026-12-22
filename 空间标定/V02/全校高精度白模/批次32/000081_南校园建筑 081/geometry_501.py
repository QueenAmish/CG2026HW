"""Blender construction primitives and 501 world placement."""

import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


ROOT = Path(__file__).resolve().parent
CAMPUS = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
IDENT = {key: CAMPUS[key] for key in ("part_id", "entity_id", "geometry_revision")}
PLAN = CAMPUS["frozen_plan"]["coordinates"][0]
OX, OY = PLAN[3]
DX, DY = PLAN[2][0] - OX, PLAN[2][1] - OY
L = math.hypot(DX, DY)
UX, UY = DX / L, DY / L
D = (PLAN[0][0] - OX) * -UY + (PLAN[0][1] - OY) * UX
CENTRE = L / 2
X0, X1, Y0, Y1 = .37, L - .37, .36, D - .36
THICK = .41
Z = (16.14, 19.42, 22.64)
EAVE, RIDGE = 26.34, 29.19
TOP = (*Z, 25.64)
BACK = 8.17
CORRIDOR = 9.45
SHAFT = (17.75, 21.40, 1.14, 7.80)
SOURCE_SHELL = ["E081-SHELL", "E081-HISTORY", "E081-AERIAL", "E081-WALL"]
SOURCE_INTERIOR = ["E081-INTERIOR"]
SOURCE_SITE = ["E081-SITE"]
MATRIX = Matrix(((UX, -UY, 0, OX), (UY, UX, 0, OY), (0, 0, 1, 0), (0, 0, 0, 1)))
MATERIAL_DATA = {
    "brick": ((.62, .605, .59), .83),
    "brick_mortar": ((.517, .505, .495), .90),
    "brick_trim": ((.665, .65, .63), .80),
    "stone": ((.68, .67, .64), .68),
    "roof_tile": ((.51, .515, .51), .58),
    "roof_ridge": ((.59, .59, .58), .62),
    "wood": ((.44, .43, .412), .52),
    "window_glass": ((.31, .355, .36), .16),
    "metal": ((.37, .373, .375), .43),
    "plaster": ((.79, .78, .755), .80),
    "terrazzo": ((.69, .67, .64), .77),
    "porcelain": ((.81, .81, .80), .35),
    "upholstery": ((.49, .49, .48), .87),
    "equipment": ((.35, .36, .36), .51),
    "paper": ((.83, .82, .78), .90),
    "site_soil": ((.53, .54, .51), .92),
    "site_paving": ((.61, .60, .58), .82),
    "aluminum": ((.69, .70, .70), .36),
    "iron_grille": ((.25, .25, .245), .66),
    "concrete_band": ((.585, .565, .531), .88),
    "wood_red": ((.43, .405, .39), .61),
    "pipe_light": ((.73, .737, .73), .51),
    "pipe_red": ((.49, .475, .46), .57),
    "ink": ((.105, .11, .11), .73),
    "sign_blue": ((.29, .32, .36), .43),
    "sign_white": ((.86, .86, .84), .60),
    "sign_brushed_metal": ((.66, .676, .681), .48),
    "door_dark": ((.26, .25, .238), .57),
}

scene = None
campus = None
collections = {}
materials = {}
controls = []
site_contacts = []
routes = []
rooms = []
opening_checks = []


def world(xyz):
    x, y, z = xyz
    return (OX + UX * x - UY * y, OY + UY * x + UX * y, z)


def local(xyz):
    x, y, z = xyz
    return ((x - OX) * UX + (y - OY) * UY, -(x - OX) * UY + (y - OY) * UX, z)


def initialise():
    global scene, campus
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = "501 中学第四寄宿舍 · R19.6"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    for key, value in IDENT.items():
        scene[key] = value
    scene["坐标"] = "EPSG:32649 | V01 | ENU | EGM2008 | m"
    scene["楼号"] = "西北区 501"
    scene["显示候选"] = "R19.6-501-B"
    campus = bpy.data.collections.new("Campus_Model")
    scene.collection.children.link(campus)
    for key, name in [
        ("shell", "501 · 外部砖墙及北廊"),
        ("roof", "501 · 瓦屋面及木檐"),
        ("entry", "501 · 出入口和过阶"),
        ("site", "501 · R19.3 脚点参考"),
        ("L1", "501 · L1 社会学与社会工作"),
        ("L2", "501 · L2 研究办公"),
        ("L3", "501 · L3 研究与编辑"),
        ("stairs", "501 · 楼梯和扶手"),
    ]:
        collection = bpy.data.collections.new(name)
        campus.children.link(collection)
        collections[key] = collection
    for name, (color, roughness) in MATERIAL_DATA.items():
        material = bpy.data.materials.new("501 " + name)
        material.diffuse_color = (*color, 1)
        material.use_nodes = True
        bsdf = material.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = roughness
        if name == "window_glass":
            bsdf.inputs["Transmission Weight"].default_value = .75
            bsdf.inputs["IOR"].default_value = 1.47
        material["surface_role"] = name
        materials[name] = material


class Mesh:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.faces_material = []

    def add(self, vertices, faces, material):
        offset = len(self.verts)
        self.verts.extend(tuple(point) for point in vertices)
        self.faces.extend(tuple(index + offset for index in face) for face in faces)
        self.faces_material.extend([material] * len(faces))

    def prism(self, first, other, material):
        first, other = list(first), list(other)
        count = len(first)
        assert count >= 3 and count == len(other)
        points = list(map(Vector, first))
        normal = Vector((0, 0, 0))
        for a, b in zip(points, points[1:] + points[:1]):
            normal += a.cross(b)
        if normal.dot(Vector(other[0]) - points[0]) < 0:
            first.reverse()
            other.reverse()
        faces = [tuple(reversed(range(count))), tuple(range(count, count * 2))]
        for i in range(count):
            j = (i + 1) % count
            faces.append((i, j, j + count, i + count))
        self.add(first + other, faces, material)

    def box(self, x0, x1, y0, y1, z0, z1, material):
        if min(x1 - x0, y1 - y0, z1 - z0) <= 1e-6:
            return
        quad = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        vertices = [(x, y, z) for z in (z0, z1) for x, y in quad]
        self.add(vertices, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], material)

    def cyclic_sweep(self, path, rings, material, closed=False):
        count = len(rings[0])
        vertices = [tuple(Vector(p) + Vector(q)) for p, ring in zip(path, rings) for q in ring]
        faces = [tuple(reversed(range(count)))] if not closed else []
        for section in range(len(rings) - 1 + int(closed)):
            current = section * count
            following = ((section + 1) % len(rings)) * count
            for j in range(count):
                k = (j + 1) % count
                faces.append((current + j, current + k, following + k, following + j))
        if not closed:
            faces.append(tuple(range(len(vertices) - count, len(vertices))))
        self.add(vertices, faces, material)

    def tube(self, start, end, radius, material, sides=12):
        a, b = Vector(start), Vector(end)
        direction = (b - a).normalized()
        side = direction.cross(Vector((0, 0, 1)))
        if side.length < .1:
            side = direction.cross(Vector((0, 1, 0)))
        side.normalize()
        normal = direction.cross(side)
        rings = [radius * (math.cos(i * math.tau/sides) * side + math.sin(i * math.tau/sides) * normal)
                 for i in range(sides)]
        self.cyclic_sweep((a, b), (rings, rings), material)

    def slab(self, coords, z0, z1, material):
        coords = list(coords)
        self.prism([(x, y, z0) for x, y in coords], [(x, y, z1) for x, y in coords], material)

    def add_from(self, mesh, mapping=lambda v: v):
        offset = len(self.verts)
        self.verts.extend(mapping(v) for v in mesh.verts)
        self.faces.extend(tuple(index+offset for index in face) for face in mesh.faces)
        self.faces_material.extend(mesh.faces_material)

    def object(self, key, name, role, group, source=None, state="inferred",
               walk=None, room=None, usage=None):
        assert self.faces, key
        data = bpy.data.meshes.new("081 " + key)
        data.from_pydata(self.verts, [], self.faces)
        used = list(dict.fromkeys(self.faces_material))
        for name_key in used:
            data.materials.append(materials[name_key])
        mat_index = {name_key: i for i, name_key in enumerate(used)}
        for polygon, mat in zip(data.polygons, self.faces_material):
            polygon.material_index = mat_index[mat]
        data.update()
        obj = bpy.data.objects.new(name, data)
        collections[group].objects.link(obj)
        obj.matrix_world = MATRIX
        for identity, value in IDENT.items():
            obj[identity] = value
        obj["component_id"] = key
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(source or SOURCE_SHELL, ensure_ascii=False)
        if walk:
            obj["walk_role"] = walk
        if room:
            obj["room_id"] = room
        if usage:
            obj["subtype"] = usage
        obj["build_group"] = group
        return obj


def box(key, name, role, group, bounds, material, **props):
    mesh = Mesh()
    mesh.box(*bounds, material)
    return mesh.object(key, name, role, group, **props)


def anchor(obj, point_index=0):
    point = world(obj.data.vertices[point_index].co)
    controls.append({"component_id": obj["component_id"], "vertex_index": point_index,
                     "expected_xyz": list(point)})


def route(key, floor, points, clearance=.26):
    routes.append({"id": key, "level": floor, "points": [world(p) for p in points],
                   "clearance_m": clearance})


def contact(key, point):
    site_contacts.append({"id": key, "xyz": world(point)})


class Terrain:
    def __init__(self):
        path = ROOT / "site_R193.npz"
        with np.load(path) as data:
            world_tri = data["tri"].astype(np.float64)
            self.kind = data["kind"].tolist()
        self.triangles = np.array([list(map(local, tri)) for tri in world_tri])
        flat = self.triangles.reshape(-1, 3)
        faces = [(3*i, 3*i+1, 3*i+2) for i in range(len(self.triangles))]
        self.tree = BVHTree.FromPolygons(flat.tolist(), faces, all_triangles=True)

    def z(self, x, y):
        point, _normal, _index, _distance = self.tree.ray_cast((x, y, 35), (0, 0, -1), 26)
        if point is None:
            raise ValueError(f"R19.3 ground unavailable at {x:.3f} {y:.3f}")
        return float(point.z)

    def kind_at(self, x, y):
        _point, _normal, index, _distance = self.tree.ray_cast((x, y, 35), (0, 0, -1), 26)
        return self.kind[index]

    def panel(self, name, bounds, step=.32):
        x0, x1, y0, y1 = bounds
        count_x = math.ceil((x1 - x0) / step)
        count_y = math.ceil((y1 - y0) / step)
        xs = np.linspace(x0, x1, count_x + 1)
        ys = np.linspace(y0, y1, count_y + 1)
        points = [(float(x), float(y), self.z(x, y)) for y in ys for x in xs]
        mesh = Mesh()
        mesh.verts = points
        stride = count_x + 1
        for iy in range(count_y):
            for ix in range(count_x):
                i = ix + iy * stride
                mesh.faces.extend([(i, i + 1, i + stride + 1), (i, i + stride + 1, i + stride)])
                mat = "site_paving" if self.kind_at((xs[ix] + xs[ix+1])/2, (ys[iy] + ys[iy+1])/2) == "road" else "site_soil"
                mesh.faces_material.extend([mat, mat])
        obj = mesh.object("site-" + name, "R19.3 同位脚点 · " + name, "site", "site",
                          SOURCE_SITE, "measured", walk="support")
        obj["integration_context_only"] = True


class Side:
    def __init__(self, code, line):
        self.code, self.line = code, line

    def point(self, a, depth, z):
        if self.code == "S":
            return a, self.line - depth, z
        if self.code == "N":
            return a, self.line + depth, z
        if self.code == "W":
            return self.line - depth, a, z
        return self.line + depth, a, z

    def panel(self, mesh, polygon, depth0, depth1, material):
        front = [self.point(a, depth0, z) for a, z in polygon]
        back = [self.point(a, depth1, z) for a, z in polygon]
        mesh.prism(front, back, material)

    def box(self, mesh, a0, a1, d0, d1, z0, z1, material):
        p0, p1 = self.point(a0, d0, z0), self.point(a1, d1, z1)
        x0, x1 = sorted((p0[0], p1[0]))
        y0, y1 = sorted((p0[1], p1[1]))
        mesh.box(x0, x1, y0, y1, z0, z1, material)


def solid_steps(run, across0, across1, start, finish, z0, z1, count, material):
    """Closed stair flight with a constant sloped underside and discrete treads."""
    span, rise = (finish - start) / count, (z1 - z0) / count
    profile = [(start, z0 - .20), (start, z0)]
    stations = []
    for i in range(count):
        left = start + i * span
        right = start + (i + 1) * span
        top = z0 + (i + 1) * rise
        profile.extend([(left, top), (right, top)])
        stations.append(((left + right)/2, top))
    profile.append((finish, z1 - .25))
    mesh = Mesh()
    if run == "y":
        mesh.prism([(across0, t, z) for t, z in profile],
                   [(across1, t, z) for t, z in profile], material)
    else:
        mesh.prism([(t, across0, z) for t, z in profile],
                   [(t, across1, z) for t, z in profile], material)
    return mesh, stations

"""怀士堂北门廊承梁、雀替和双塔砖券的独立可编辑补件。"""

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
PROFILE = V02 / "全校高精度白模" / "批次01" / "000129_怀士堂" / "model.json"
GROUP = "R17 000129 · 怀士堂北门补件"
PARENT = "Exterior_000129"
PART = "SYSU-SC-DRAFT-PART-000129"
ENTITY = "SYSU-SC-DRAFT-BLDG-000129"
REVISION = "SYSU-SC-DRAFT-GEOM-000129-R001"
DETAIL_REVISION = "R17-492-NORTH-01"
PORTICO_HALF_WIDTH = 4.18
BEAM_BOTTOM = 26.398
BEAM_BACK, BEAM_FRONT = -0.43, 0.54
CAP_TOP = 26.425
TOWER_OFFSET = 7.15
SOURCE_IDS = "HS-03, HS-04, HS-05, HS-06"


class BuildingAxes:
    def __init__(self):
        manifest = json.loads(PROFILE.read_text(encoding="utf-8-sig"))
        frame = manifest["design_representation"]["campus_basis_transform"]
        self.origin = Vector((*frame["origin"], 0.0))
        self.u = Vector((*frame["x_hat"], 0.0))
        self.v = Vector((*frame["y_hat"], 0.0))

    def world(self, point):
        x, y, z = point
        return self.origin + self.u * x + self.v * y + Vector((0.0, 0.0, z))

    def local(self, point):
        delta = point - self.origin
        return Vector((delta.dot(self.u), delta.dot(self.v), delta.z))


def component_map(collection):
    return {obj.get("component_id"): obj for obj in collection.all_objects if obj.type == "MESH"}


def local_tree(axes, obj):
    vertices = [axes.local(obj.matrix_world @ v.co) for v in obj.data.vertices]
    faces = [tuple(p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(vertices, faces)


def hit(tree, origin, direction, limit=1.5):
    return tree.ray_cast(Vector(origin), Vector(direction), limit)[0]


class PanelMesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.face_materials = []

    def prism(self, ring_a, ring_b, material=0):
        # Two corresponding rings form a closed solid. The rings may be concave.
        size = len(ring_a)
        start = len(self.vertices)
        this_ring = [start + i for i in range(size)]
        next_ring = [i + size for i in this_ring]
        self.vertices.extend(ring_a + ring_b)
        self.faces.extend([tuple(reversed(this_ring)), tuple(next_ring)])
        self.face_materials.extend([material, material])
        for i in range(size):
            j = (i + 1) % size
            self.faces.append((this_ring[i], this_ring[j], next_ring[j], next_ring[i]))
            self.face_materials.append(material)

    def panel(self, outline, y_back, y_front, material=0):
        self.prism([(x, y_back, z) for x, z in outline],
                   [(x, y_front, z) for x, z in outline], material)

    def ring_panel(self, inner, outer, y_back, y_front, material=0):
        # One closed annular panel with a real central opening.
        size = len(inner)
        start = len(self.vertices)
        for y in (y_back, y_front):
            self.vertices.extend((x, y, z) for x, z in inner + outer)
        for i in range(size):
            j = (i + 1) % size
            a, b, c, d = (start + i + offset * size for offset in range(4))
            aa, bb, cc, dd = (start + j + offset * size for offset in range(4))
            self.faces.extend([(a, b, bb, aa), (c, cc, dd, d), (a, aa, cc, c), (b, d, dd, bb)])
            self.face_materials.extend([material] * 4)

    def insert(self, collection, axes, component, materials, role, hosts):
        cid = f"R17-000129-N-{component}"
        if bpy.data.objects.get(cid):
            raise ValueError(f"补件 ID 已占用 {cid}")
        mesh = bpy.data.meshes.new(cid)
        mesh.from_pydata([axes.world(p) for p in self.vertices], [], self.faces)
        for material in materials:
            mesh.materials.append(material)
        for polygon, index in zip(mesh.polygons, self.face_materials, strict=True):
            polygon.material_index = index
        with_normals = bmesh.new()
        try:
            with_normals.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(with_normals, faces=list(with_normals.faces))
            with_normals.to_mesh(mesh)
        finally:
            with_normals.free()
        if mesh.validate(verbose=False):
            raise ValueError(f"补件网格需要修正 {cid}")
        obj = bpy.data.objects.new(cid, mesh)
        collection.objects.link(obj)
        obj["part_id"] = PART
        obj["entity_id"] = ENTITY
        obj["geometry_revision"] = REVISION
        obj["component_id"] = cid
        obj["role"] = role
        obj["evidence_state"] = "photo_estimated"
        obj["source_record_id"] = SOURCE_IDS
        obj["r17_supplement_revision"] = DETAIL_REVISION
        obj["r17_contact_host_ids"] = ", ".join(hosts)
        return obj


def lintel(roof):
    # The visible soffit runs level under the existing tilted eave. The hidden top follows that mesh.
    ticks = (BEAM_BACK, -0.08, BEAM_FRONT)
    heights = []
    for v in ticks:
        point = hit(roof, (0.0, v, 26.32), (0.0, 0.0, 1.0))
        if point is None:
            raise ValueError(f"未在预期位置命中原门廊屋檐 {v}")
        heights.append(point.z + 0.024)
    cross_section = [(BEAM_BACK, BEAM_BOTTOM), (BEAM_FRONT, BEAM_BOTTOM)]
    cross_section.extend(reversed(list(zip(ticks, heights, strict=True))))
    half_span = PORTICO_HALF_WIDTH + 0.043
    piece = PanelMesh()
    piece.prism([(-half_span, v, z) for v, z in cross_section],
                [(half_span, v, z) for v, z in cross_section])
    return piece


# Digitized half of the projected face, in display metres. Upper pieces have shallower cuts;
# the exposed stem of the front face has the inset steps visible against the shaft brickwork.
CAP_EDGE = (
    (0.073, 25.810), (0.073, 26.000), (0.171, 26.000), (0.171, 26.036),
    (0.310, 26.036), (0.310, 26.098), (0.430, 26.103), (0.430, 26.158),
    (0.498, 26.170), (0.552, 26.191), (0.601, 26.221), (0.650, 26.260),
    (0.694, 26.302), (0.728, 26.354), (0.759, 26.397), (0.759, CAP_TOP),
)


def bracket(center, toward=0):
    piece = PanelMesh()
    for y0, y1, width, rise, material in (
        (-0.57, -0.11, 0.97, -0.075, 1),
        (-0.19, 0.15, 0.94, -0.039, 1),
        (0.059, 0.319, 1.00, 0.000, 0),
    ):
        edge = [(x * width, z + rise * (CAP_TOP - z) / (CAP_TOP - CAP_EDGE[0][1]))
                for x, z in CAP_EDGE]
        if toward:
            # The cropped shaft side interlocks with the existing tower return.
            outline = [(-0.045, edge[0][1]), *edge, (-0.045, CAP_TOP)]
            outline = [(center + toward * x, z) for x, z in outline]
        else:
            outline = [(center + x, z) for x, z in edge]
            outline.extend((center - x, z) for x, z in reversed(edge))
        piece.panel(outline, y0, y1, material)
    return piece


def elliptical_arc(center, spring, radii, start, stop, segments=8):
    a, b = radii
    return [(center + a * math.cos(angle), spring + b * math.sin(angle))
            for angle in (start + (stop - start) * i / segments for i in range(segments + 1))]


def voussoirs(piece, center, spring, inside, outside, count, y0, y1, full_ring=False):
    angle = (math.tau if full_ring else math.pi) / count
    for i in range(count):
        start, stop = i * angle + 0.0035, (i + 1) * angle - 0.0035
        face = elliptical_arc(center, spring, outside, start, stop, 3)
        face.extend(elliptical_arc(center, spring, inside, stop, start, 3))
        piece.panel(face, y0, y1, 1 if i % 7 in (2, 6) else 0)


def field_boundary(angle, center, spring, rx, rz, bottom):
    ux, uz = math.cos(angle), math.sin(angle)
    dz = 30.55 - spring
    a = ux**2 / rx**2 + uz**2 / rz**2
    b = 2 * dz * uz / rz**2
    c = dz**2 / rz**2 - 1.0
    distance = (-b + math.sqrt(b**2 - 4 * a * c)) / (2 * a)
    if 30.55 + uz * distance < spring:
        horizontal = rx / abs(ux) if abs(ux) > 0.0001 else math.inf
        vertical = (30.55 - bottom) / abs(uz)
        distance = min(horizontal, vertical)
    return center + ux * distance, 30.55 + uz * distance


def gable_trim(center):
    piece = PanelMesh()
    spring, lowest = 30.058, 29.501
    # A recessed masonry field leaves the existing 0.367 m medallion visible.
    # The inset ring is semicircular above the spring and has two brick jambs below it.
    angles = [i * math.tau / 64 for i in range(64)]
    inner = [(center + .376 * math.cos(angle), 30.55 + .376 * math.sin(angle)) for angle in angles]
    outer = [field_boundary(angle, center, spring, 1.162, 1.145, lowest) for angle in angles]
    piece.ring_panel(inner, outer, -0.021, 0.029, 2)
    voussoirs(piece, center, spring, (1.175, 1.165), (1.400, 1.407), 27, -0.018, 0.108)
    voussoirs(piece, center, 30.55, (0.392, 0.392), (0.699, 0.699), 30, -0.012, 0.067, True)

    for side in (-1, 1):
        x0, x1 = sorted((center + side * 1.175, center + side * 1.40))
        for i in range(6):
            a = lowest + (spring - lowest) * i / 6 + 0.003
            b = lowest + (spring - lowest) * (i + 1) / 6 - 0.003
            piece.panel([(x0, a), (x1, a), (x1, b), (x0, b)], -0.021, 0.105, i % 2)
    for i in range(22):
        x0 = center - 1.391 + 2.782 * i / 22
        x1 = center - 1.391 + 2.782 * (i + 1) / 22
        piece.panel([(x0 + .003, 29.288), (x1 - .003, 29.288),
                     (x1 - .003, 29.484), (x0 + .003, 29.484)], -0.022, 0.084, int(i % 5 == 2))
    return piece


def apply(scene):
    exterior = bpy.data.collections.get(PARENT)
    if exterior is None or exterior.library is not None:
        raise ValueError("须在 000129 的本地衍生库中创建补件")
    if GROUP in exterior.children:
        return exterior.children[GROUP]
    if bpy.data.collections.get(GROUP) is not None:
        raise ValueError("补件集合名已占用")
    old = component_map(exterior)
    axes = BuildingAxes()
    roof = local_tree(axes, old["roof-portico"])
    beam = lintel(roof)
    group = bpy.data.collections.new(GROUP)
    exterior.children.link(group)
    group["part_id"] = PART
    group["r17_supplement_revision"] = DETAIL_REVISION
    stone, stone_shade = (bpy.data.materials[name] for name in ("stone", "stone_medium"))
    brick, mortar = (bpy.data.materials[name] for name in ("brick", "mortar"))
    beam.insert(group, axes, "PORTICO-BEAM", (stone,), "trim", ("roof-portico",))
    for direction, side in ((-1, "W"), (1, "E")):
        col, tower = "portico-columns", f"tower-{side.lower()}-inner"
        bracket(direction * 1.90).insert(group, axes, f"PORTICO-CAP-{side}", (stone, stone_shade),
                                         "trim", (col, "R17-000129-N-PORTICO-BEAM"))
        bracket(direction * PORTICO_HALF_WIDTH, -direction).insert(
            group, axes, f"TOWER-WALL-CAP-{side}", (stone, stone_shade), "trim",
            (tower, "R17-000129-N-PORTICO-BEAM"))
        gable_trim(direction * TOWER_OFFSET).insert(group, axes, f"GABLE-RING-{side}",
                                                    (brick, brick, mortar), "trim",
                                                    (f"north-tower-{side.lower()}",))
    return group

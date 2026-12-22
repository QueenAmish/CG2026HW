"""马丁堂南门两块固定侧扇的下半高铁栅。"""

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

from supplement129 import PanelMesh, component_map, hit, local_tree


HERE = Path(__file__).resolve().parent
PROFILE = HERE.parents[1] / "全校高精度白模" / "批次01" / "000004_马丁堂" / "evidence.json"
GROUP = "R17 000004 · 马丁堂南门侧栅"
PARENT = "Exterior_000004"
FRAME = "ext.south.f1.03.sidelights.frame"
GLASS = "ext.south.f1.03.sidelight_glass.frost"
PART = "SYSU-SC-DRAFT-PART-000004"
REVISION = "R17-334-SOUTH-01"
PREFIX = "R17-000004-S-GUARD-"


class MartinAxes:
    def __init__(self):
        data = json.loads(PROFILE.read_text(encoding="utf-8-sig"))["geometry_basis"]
        self.origin = Vector((*data["south_footprint_midpoint_world_xy"], 0.0))
        self.u = Vector((*data["u_east"], 0.0))
        self.v = Vector((*data["v_north"], 0.0))

    def local(self, world):
        diff = world - self.origin
        return Vector((diff.dot(self.u), diff.dot(self.v), world.z))

    def world(self, point):
        u, v, z = point
        return self.origin + self.u * u + self.v * v + Vector((0., 0., z))


def panel_bounds(frame, axes, sign):
    points = [axes.local(frame.matrix_world @ v.co) for v in frame.data.vertices]
    panel = [p for p in points if sign * p.x > 0.0]
    return min(p.x for p in panel), max(p.x for p in panel), min(p.y for p in panel), \
        min(p.z for p in panel), max(p.z for p in panel)


def rect(piece, left, right, bottom, top, y0, y1):
    piece.panel([(left, bottom), (right, bottom), (right, top), (left, top)], y0, y1)


def bar(piece, a, b, y, width, depth):
    # A rectangular forged bar closes its exposed ends. Each element stays editable.
    du, dz = b[0] - a[0], b[1] - a[1]
    length = math.hypot(du, dz)
    du, dz = dz / length * width * .5, -du / length * width * .5
    contour = [(a[0] + du, a[1] + dz), (b[0] + du, b[1] + dz),
               (b[0] - du, b[1] - dz), (a[0] - du, a[1] - dz)]
    piece.panel(contour, y - depth * .5, y + depth * .5)


def curl(piece, x, z, y, direction, radius):
    prev = (x, z - .057)
    for i in range(23):
        fraction = i / 22
        angle = -math.pi / 2 + 1.07 * math.tau * fraction
        r = radius * (1.0 - .75 * fraction)
        nxt = (x + direction * r * math.cos(angle), z + r * math.sin(angle))
        bar(piece, prev, nxt, y, .0078, .012)
        prev = nxt


def guard_for(bounds):
    old_left, old_right, front, base, high = bounds
    left, right = old_left + .023, old_right - .023
    y = front - .036
    clear = right - left
    low = base + .024
    high = base + (high - base) * .424
    piece = PanelMesh()
    for x in (left, right):
        rect(piece, x - .010, x + .010, low, high, y - .010, y + .010)
        for lift in (.087, .404, .735):
            contact = low + (high - low) * lift
            rect(piece, x - .014, x + .014, contact - .017, contact + .017, y - .006, front + .025)

    for height in (low, low + .066, low + .185, high - .124, high):
        rect(piece, left - .006, right + .006, height - .009, height + .009, y - .009, y + .009)

    columns = [left + clear * q / 5 for q in range(6)]
    for x in columns[1:-1]:
        rect(piece, x - .0058, x + .0058, low + .182, high - .115, y - .0066, y + .0066)
    for x0, x1 in zip(columns, columns[1:]):
        middle = (x0 + x1) * .5
        angles = [(x0 + .012, low + .126), (middle, low + .079),
                  (x1 - .012, low + .126), (middle, low + .174)]
        for a, b in zip(angles, angles[1:] + angles[:1], strict=True):
            bar(piece, a, b, y, .0087, .012)
        bar(piece, (x0, low + .182), (middle, low + .124), y, .0075, .012)
        bar(piece, (x1, low + .182), (middle, low + .124), y, .0075, .012)
        for side in (-1, 1):
            curl(piece, middle + side * .020, high - .067, y, side, .033)
    return piece


def add_guard(collection, axes, panel, label, material):
    cid = PREFIX + label
    mesh = bpy.data.meshes.new(cid)
    mesh.from_pydata([axes.world(p) for p in panel.vertices], [], panel.faces)
    mesh.materials.append(material)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    if mesh.validate(verbose=False):
        raise ValueError(f"铁栅补件存在非法网格 {cid}")
    obj = bpy.data.objects.new(cid, mesh)
    collection.objects.link(obj)
    obj["part_id"] = PART
    obj["entity_id"] = "SYSU-SC-DRAFT-BLDG-000004"
    obj["geometry_revision"] = "SYSU-SC-DRAFT-GEOM-000004-R001"
    obj["component_id"] = cid
    obj["role"] = "trim"
    obj["evidence_state"] = "photo_estimated"
    obj["source_record_id"] = "MT-S1"
    obj["r17_supplement_revision"] = REVISION
    obj["r17_contact_host_ids"] = FRAME
    return obj


def apply(scene):
    exterior = bpy.data.collections.get(PARENT)
    if exterior is None or exterior.library is not None:
        raise ValueError("只能在马丁堂本地独立衍生库中装入侧栅补件")
    if GROUP in exterior.children:
        return exterior.children[GROUP]
    if bpy.data.collections.get(GROUP):
        raise ValueError("补件集合名已占用")
    axes = MartinAxes()
    original = component_map(exterior)
    frame = original[FRAME]
    shapes = {tag: guard_for(panel_bounds(frame, axes, sign)) for tag, sign in (("W", -1), ("E", 1))}
    group = bpy.data.collections.new(GROUP)
    exterior.children.link(group)
    group["part_id"] = PART
    group["r17_supplement_revision"] = REVISION
    metal = next(slot.material for slot in frame.material_slots if slot.material)
    for label, shape in shapes.items():
        add_guard(group, axes, shape, label, metal)
    return group


def review_points(exterior, group):
    axes = MartinAxes()
    original = component_map(exterior)
    added = component_map(group)
    frame = original[FRAME]
    glaze = original[GLASS]
    frame_tree = local_tree(axes, frame)
    glass_tree = local_tree(axes, glaze)
    checks = []
    guards = []
    for label, sign in (("W", -1), ("E", 1)):
        obj = added[PREFIX + label]
        old_left, old_right, _front, base, source_high = panel_bounds(frame, axes, sign)
        low = base + .024
        high = base + (source_high - base) * .424
        guard = local_tree(axes, obj)
        for u in (old_left + .023, old_right - .023):
            for ratio in (.087, .404, .735):
                z = low + (high - low) * ratio
                frame_front = hit(frame_tree, (u, 1.42, z), (0., 1., 0.))
                mount_back = hit(guard, (u, 1.82, z), (0., -1., 0.))
                delta = round(mount_back.y - frame_front.y, 5) if mount_back and frame_front else None
                checks.append({"side": label, "mount_local_xz": [round(u, 4), round(z, 4)], "overlap_m": delta})
        at_x = (old_left + old_right) / 2
        glass_front = hit(glass_tree, (at_x, 1.41, low + .22), (0., 1., 0.))
        vertices = [axes.local(obj.matrix_world @ v.co) for v in obj.data.vertices]
        bm = bmesh.new()
        try:
            bm.from_mesh(obj.data)
            closed = all(e.is_manifold for e in bm.edges)
        finally:
            bm.free()
        guards.append({"component_id": obj["component_id"], "closed": closed,
                       "glass_minimum_clearance_m": round(glass_front.y - max(p.y for p in vertices), 5),
                       "minimum_distance_from_central_axis_m": round(min(abs(p.x) for p in vertices), 5)})
    return guards, checks

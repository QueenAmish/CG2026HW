"""广寒宫重檐外沿的薄型实体收边。以保存屋盖网格取样定型。"""

from collections import defaultdict
import json
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from supplement129 import component_map, hit, local_tree


HERE = Path(__file__).resolve().parent
PROFILE = HERE.parents[1] / "全校高精度白模" / "批次04" / "000114_广寒宫" / "model.json"
GROUP = "R17 000114 · 广寒宫下檐收边"
PARENT = "Exterior_000114"
CID = "R17-000114-LOW-EAVE-EDGE-CLOSURE"
PART = "SYSU-SC-DRAFT-PART-000114"
REVISION = "R17-210-LOWER-EAVE-01"
SIDES = (("north", (0, 1), False), ("east", (1, 0), True),
         ("south", (0, -1), False), ("west", (-1, 0), True))


class GuanghanAxes:
    def __init__(self):
        basis = json.loads(PROFILE.read_text(encoding="utf-8-sig"))["basis"]
        self.origin = Vector((*basis["origin_xy"], .0))
        self.u = Vector((*basis["local_east"], .0))
        self.v = Vector((*basis["local_north"], .0))

    def local(self, world):
        diff = world - self.origin
        return Vector((diff.dot(self.u), diff.dot(self.v), diff.z))

    def world(self, point):
        u, v, z = point
        return self.origin + self.u * u + self.v * v + Vector((0., 0., z))


def edge_tracks(exterior):
    axes = GuanghanAxes()
    originals = component_map(exterior)
    sections = {}
    for side, n, reversed_path in SIDES:
        cid = f"roof.lower_eaves.{side}.roof"
        obj = originals[cid]
        pts = [axes.local(obj.matrix_world @ vert.co) for vert in obj.data.vertices]
        extreme = max(p.x * n[0] + p.y * n[1] for p in pts)
        levels = defaultdict(list)
        for u, v, z in pts:
            normal, tangent = u * n[0] + v * n[1], u * n[1] + v * n[0]
            if abs(normal - extreme) < .0005:
                levels[round(tangent, 3)].append((u, v, z))
        path = []
        for _, points in sorted(levels.items(), reverse=reversed_path):
            if len(points) != 2:
                raise ValueError(f"{side} 外檐顶底边界无法配对")
            a, b = sorted(points, key=lambda p: p[2])
            path.append((*a[:2], a[2], b[2]))
        if len(path) < 15:
            raise ValueError(f"{side} 外檐边界采点不足")
        sections[side] = (n, path)
    return axes, sections


def rings(sections):
    vertices = []
    for idx, (side, n, _) in enumerate(SIDES):
        path = sections[side][1]
        prior_side, prior_n, _ = SIDES[idx-1]
        last = sections[prior_side][1][-1]
        if max(abs(a - b) for a, b in zip(path[0], last, strict=True)) > .001:
            raise ValueError(f"{side} 和 {prior_side} 的原檐转角不相连")
        for i, (u, v, low, high) in enumerate(path[:-1]):
            nx, ny = (n[0] + prior_n[0], n[1] + prior_n[1]) if i == 0 else n
            vertices.extend([(u + nx * .003, v + ny * .003, low - .003),
                             (u + nx * .003, v + ny * .003, high + .003),
                             (u - nx * .031, v - ny * .031, high + .003),
                             (u - nx * .031, v - ny * .031, low - .003)])
    return vertices


def apply(scene):
    exterior = bpy.data.collections.get(PARENT)
    if exterior is None or exterior.library is not None:
        raise ValueError("广寒宫檐缘补件需要本地衍生白模")
    if GROUP in exterior.children:
        return exterior.children[GROUP]
    if bpy.data.collections.get(GROUP):
        raise ValueError("补件集合名已占用")
    axes, sections = edge_tracks(exterior)
    points = rings(sections)
    faces = []
    for i in range(0, len(points), 4):
        j = (i + 4) % len(points)
        for offset in range(4):
            end = (offset + 1) % 4
            faces.append((i + offset, i + end, j + end, j + offset))
    mesh = bpy.data.meshes.new(CID)
    mesh.from_pydata([axes.world(pt) for pt in points], [], faces)
    originals = component_map(exterior)
    fascia = originals["roof.lower_cornice.north.stone_light"]
    mesh.materials.append(next(slot.material for slot in fascia.material_slots if slot.material))
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    if mesh.validate(verbose=False):
        raise ValueError("下檐收边网格需要纠正")
    obj = bpy.data.objects.new(CID, mesh)
    group = bpy.data.collections.new(GROUP)
    exterior.children.link(group)
    group.objects.link(obj)
    group["part_id"] = PART
    group["r17_supplement_revision"] = REVISION
    obj["part_id"] = PART
    obj["entity_id"] = "SYSU-SC-DRAFT-BLDG-000114"
    obj["geometry_revision"] = "SYSU-SC-DRAFT-GEOM-000114-R001"
    obj["component_id"] = CID
    obj["role"] = "trim"
    obj["evidence_state"] = "photo_estimated"
    obj["source_record_id"] = "GH-FILM-DETAIL, GH-N23"
    obj["r17_supplement_revision"] = REVISION
    return group


def evidence_tree(exterior, axes, side):
    positions, faces = [], []
    shapes = (f"roof.lower_eaves.{side}.", f"roof.lower_tile_rows.{side}.",
              f"roof.lower_cornice.{side}.", f"roof.lower_actual_drip_tiles.{side}.")
    for key, obj in component_map(exterior).items():
        if key.startswith(shapes):
            count = len(positions)
            positions.extend(axes.local(obj.matrix_world @ point.co) for point in obj.data.vertices)
            faces.extend([tuple(index + count for index in face.vertices) for face in obj.data.polygons])
    return BVHTree.FromPolygons(positions, faces)


def review_points(exterior, group):
    axes, tracks = edge_tracks(exterior)
    item = group.objects[CID]
    skin = local_tree(axes, item)
    bm = bmesh.new()
    try:
        bm.from_mesh(item.data)
        mesh = {"component_id": CID, "closed": all(e.is_manifold for e in bm.edges),
                "volume_m3": round(bm.calc_volume(signed=True), 6)}
    finally:
        bm.free()
    samples = []
    components = component_map(exterior)
    for side, (n, line) in tracks.items():
        old_skin = evidence_tree(exterior, axes, side)
        deck = local_tree(axes, components[f"roof.lower_eaves.{side}.roof"])
        nx, ny = n
        for i in range(2, len(line) - 2, 3):
            u, v, low, high = line[i]
            under = (u - nx * .016, v - ny * .016, low - .15)
            above = (under[0], under[1], high + .15)
            old_low = hit(deck, under, (0., 0., 1.))
            old_high = hit(deck, above, (0., 0., -1.))
            patch_low = hit(skin, under, (0., 0., 1.))
            patch_high = hit(skin, above, (0., 0., -1.))
            overlap = None
            if all(p is not None for p in (old_low, old_high, patch_low, patch_high)):
                overlap = round(min(old_high.z, patch_high.z) - max(old_low.z, patch_low.z), 5)
            for drop in (.012, .026):
                origin = (u + nx * .16, v + ny * .16, high - drop)
                direction = (-nx, -ny, .0)
                old_hit = hit(old_skin, origin, direction, .215)
                new_hit = hit(skin, origin, direction, .215)
                samples.append({"side": side, "original_eave_gap": old_hit is None, "sealed": new_hit is not None,
                                "deck_overlap_z_m": overlap,
                                "local_eave_xyz": [round(u, 5), round(v, 5), round(high - drop, 5)]})
    return [mesh], samples

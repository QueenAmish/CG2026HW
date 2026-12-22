"""Mesh primitives, coordinates and review metadata for Sun Yat-sen University Building 507.

The solid-extrusion, wall-section and frozen-terrain methods follow the project's
shared editable-geometry conventions. All building locations use the independently
reviewed 507 axes and dimensions.
"""

import gzip
import json
import math
from dataclasses import dataclass
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent
CAMPUS = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
PLAN = json.loads((ROOT / "预审" / "开工草图数据.json").read_text(encoding="utf-8"))
PART = PLAN["part_id"]
U = Vector((*PLAN["survey_axes"]["u_axis_xy"], 0))
V = Vector((*PLAN["survey_axes"]["v_axis_xy"], 0))
ORIGIN = (*PLAN["survey_axes"]["v01_point_sw_xy"], 0)
Z = tuple(row["floor_z_m"] for row in PLAN["levels"])
U0, U1 = PLAN["main_wall"]["u_m"]
V0, V1 = PLAN["main_wall"]["v_m"]
P0, P1 = PLAN["rear_projection"]["u_m"]
VP = PLAN["rear_projection"]["v_m"][1]
EAVE_Z = PLAN["roof"]["eaves_z_m"]
RIDGE_Z = PLAN["roof"]["ridge_z_m"]
GALLERY = PLAN["circulation"]["gallery_back_wall_v_m"]
SOIL_Z = PLAN["frozen_summary"]["display_site_z_m"]
SOUTH = PLAN["south_entry"]["u_m"]
NORTH = PLAN["north_entry"]["u_m"]
SRC_PLAN = ("507-GIS", "507-HIST-PLAN", "507-IASH-USE")
SRC_S = ("507-S26", "507-1916", "507-GIS")
SRC_N = ("507-N26", "507-N16", "507-ENCLOSURE", "507-N26-DETAIL-REVIEW")
SRC_E = ("507-1919", "507-N26", "507-ROOF")
SRC_W = ("507-ENCLOSURE", "507-ROOF", "507-N26")
SRC_ROOF = ("507-ROOF", "507-S26", "507-GIS")
SRC_SITE = ("507-TERRAIN", "507-ENCLOSURE", "507-S26", "507-N26")

RGB = {
    "brick": (.70, .687, .665), "brick_light": (.77, .753, .733),
    "brick_shadow": (.62, .605, .585), "brick_recess": (.667, .653, .639),
    "mortar": (.70, .690, .675), "trim": (.855, .846, .823),
    "stone": (.76, .751, .731), "stone_dark": (.628, .620, .604),
    "plaster": (.84, .835, .810), "interior": (.83, .825, .800),
    "floor": (.70, .695, .673), "timber": (.53, .51, .48),
    "timber_light": (.66, .64, .608), "glass": (.635, .665, .673),
    "metal": (.50, .508, .505), "dark": (.429, .433, .425),
    "roof_skin": (.545, .560, .542), "tile": (.63, .637, .615),
    "tile_alt": (.601, .614, .596), "field": (.651, .671, .621),
    "paving": (.77, .760, .731), "paving_alt": (.738, .735, .706),
    "fabric": (.632, .637, .625), "paper": (.903, .897, .861),
    "cut": (.846, .807, .735), "diagnostic": (.51, .67, .74),
}


def world(u, v, z):
    return (ORIGIN[0] + u * U.x + v * V.x, ORIGIN[1] + u * U.y + v * V.y, z)


def local(x, y, z=0.0):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * U.x + dy * U.y, dx * V.x + dy * V.y, z


def lerp(a, b, t):
    return a + (b - a) * t


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, vertices, faces, material):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(offset + index for index in face) for face in faces)
        self.materials.extend([material] * len(faces))
        return self

    def extrude(self, base, shift, material):
        base = list(base)
        count = len(base)
        if count < 3:
            return self
        top = [tuple(point[axis] + shift[axis] for axis in range(3)) for point in base]
        faces = [tuple(range(count - 1, -1, -1)), tuple(range(count, 2 * count))]
        for index in range(count):
            following = (index + 1) % count
            faces.append((index, following, following + count, index + count))
        return self.add(base + top, faces, material)

    def prism(self, polygon, z0, z1, material):
        points = list(polygon)
        if z1 - z0 < 1e-7 or len(points) < 3:
            return self
        if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(points, points[1:] + points[:1])) < 0:
            points.reverse()
        return self.extrude([(u, v, z0) for u, v in points], (0, 0, z1 - z0), material)

    def box(self, u0, u1, v0, v1, z0, z1, material):
        if min(u1 - u0, v1 - v0, z1 - z0) < 1e-7:
            return self
        return self.prism(((u0, v0), (u1, v0), (u1, v1), (u0, v1)), z0, z1, material)

    def rod(self, start, end, radius, material, sides=10):
        a, b = Vector(start), Vector(end)
        run = b - a
        if run.length < 1e-8:
            return self
        direction = run.normalized()
        side = direction.cross((0, 0, 1))
        if side.length < .01:
            side = direction.cross((1, 0, 0))
        side.normalize()
        up = direction.cross(side)
        circle = [tuple(a + radius * (side * math.cos(math.tau * k / sides)
                                      + up * math.sin(math.tau * k / sides))) for k in range(sides)]
        return self.extrude(circle, tuple(run), material)

    def beam(self, start, end, width, height, material):
        a, b = Vector(start), Vector(end)
        run = b - a
        if run.length < 1e-8:
            return self
        direction = run.normalized()
        side = direction.cross((0, 0, 1))
        if side.length < .01:
            side = direction.cross((1, 0, 0))
        side.normalize()
        up = direction.cross(side)
        base = [tuple(a + s * width / 2 * side + t * height / 2 * up)
                for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return self.extrude(base, tuple(run), material)

    def combine(self, other, transform=None):
        points = other.vertices if transform is None else [transform(point) for point in other.vertices]
        offset = len(self.vertices)
        self.vertices.extend(points)
        self.faces.extend(tuple(offset + i for i in face) for face in other.faces)
        self.materials.extend(other.materials)
        return self


@dataclass(frozen=True)
class Face:
    """Horizontal abscissa in building axes and signed outward depth."""
    axis: str
    offset: float
    sign: int

    def xyz(self, t, depth, z):
        perpendicular = self.offset + self.sign * depth
        return (t, perpendicular, z) if self.axis == "u" else (perpendicular, t, z)

    def shape(self, mesh, profile, inside, outside, material):
        if len(profile) < 3 or outside - inside <= 1e-7:
            return mesh
        base = [self.xyz(t, inside, z) for t, z in profile]
        normal = Vector(self.xyz(0, 1, 0)) - Vector(self.xyz(0, 0, 0))
        # Keep the end caps and side faces facing consistently.
        winding = sum(a[0] * b[1] - b[0] * a[1]
                      for a, b in zip(profile, profile[1:] + profile[:1]))
        orient = -self.sign if self.axis == "u" else self.sign
        if winding * orient < 0:
            base.reverse()
        return mesh.extrude(base, tuple(normal * (outside - inside)), material)

    def rect(self, mesh, a, b, lo, hi, inside, outside, material):
        if min(b - a, hi - lo) <= 1e-7:
            return mesh
        return self.shape(mesh, [(a, lo), (b, lo), (b, hi), (a, hi)], inside, outside, material)


@dataclass(frozen=True)
class Aperture:
    center: float
    width: float
    bottom: float
    head: float
    bow: float = 0.0

    @property
    def left(self):
        return self.center - self.width / 2

    @property
    def right(self):
        return self.center + self.width / 2

    def z(self, t):
        ratio = (t - self.center) * 2 / self.width
        return self.head - self.bow * min(1.0, ratio ** 2)

    def arc(self, n=16):
        count = n if self.bow else 1
        return [(self.left + self.width * j / count, self.z(self.left + self.width * j / count))
                for j in range(count + 1)]


def wall_sections(face, a, b, z0, z1, thickness, slots, material):
    """Create solid piers and infill with actual rectangular or segmental openings."""
    mesh = Mesh()
    left = a
    for slot in sorted(slots, key=lambda value: value.left):
        if slot.left < left - 1e-6 or slot.right > b + 1e-6 or slot.head > z1 + 1e-6:
            raise ValueError(f"Opening outside face {face} {a} {b} {slot}")
        face.rect(mesh, left, slot.left, z0, z1, -thickness, 0, material)
        face.rect(mesh, slot.left, slot.right, z0, slot.bottom, -thickness, 0, material)
        if z1 - slot.head > 1e-6:
            arch = slot.arc()
            face.shape(mesh, arch + [(slot.right, z1), (slot.left, z1)], -thickness, 0, material)
        left = slot.right
    face.rect(mesh, left, b, z0, z1, -thickness, 0, material)
    return mesh


class Building:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.scene.name = "SYSU South Campus 507"
        self.scene.unit_settings.system = "METRIC"
        self.scene.unit_settings.scale_length = 1.0
        self.scene.world = bpy.data.worlds.new("Soft neutral studio")
        self.scene.world.color = (.79, .805, .804)
        self.root = self.new_collection("Campus_Model", self.scene.collection)
        for name in ("part_id", "entity_id", "geometry_revision"):
            self.root[name] = PLAN[name]
        self.root["display_revision"] = "507-2026-白模R02"
        self.root["coordinate_note"] = "EPSG:32649 / V01 origin / project EGM2008 heights"
        self.root["physical_building_number"] = "507"
        self.collections = {name: self.new_collection(name, self.root)
                            for name in ("支承和铺地", "主体外围", "屋顶", "L1", "L2", "L3", "楼梯", "场地设施")}
        self.review = self.new_collection("Review", self.scene.collection)
        self.materials = {}
        for key, color in RGB.items():
            material = bpy.data.materials.new(key)
            material.diffuse_color = (*color, 1)
            material.use_nodes = True
            shader = material.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*color, 1)
            shader.inputs["Roughness"].default_value = .34 if key == "glass" else .70
            if key == "glass":
                shader.inputs["Transmission Weight"].default_value = .65
            self.materials[key] = material
        self.objects = {}
        self.paths, self.rooms, self.contacts = [], [], []
        self.fixture_ids = {}
        self.site = {}
        self.contours = []
        self.openings = []
        self.font = None
        with gzip.open(ROOT / "terrain_input.json.gz", "rt", encoding="utf-8") as stream:
            self.frozen = json.load(stream)
        self.ground_tree = BVHTree.FromPolygons(self.frozen["vertices"], self.frozen["faces"], all_triangles=True)

    @staticmethod
    def new_collection(name, parent):
        collection = bpy.data.collections.new(name)
        parent.children.link(collection)
        return collection

    def add(self, component, mesh, role, src, *, state="inferred", group="主体外围", level=None,
            spans=None, room=None, walk=None, properties=None):
        if component in self.objects:
            raise ValueError(f"Repeated component {component}")
        if not mesh.faces:
            raise ValueError(f"Empty component {component}")
        data = bpy.data.meshes.new(component)
        data.from_pydata([world(*point) for point in mesh.vertices], [], mesh.faces)
        material_keys = tuple(dict.fromkeys(mesh.materials))
        for key in material_keys:
            data.materials.append(self.materials[key])
        indices = {key: index for index, key in enumerate(material_keys)}
        for face, key in zip(data.polygons, mesh.materials):
            face.material_index = indices[key]
        data.update()
        item = bpy.data.objects.new(component, data)
        item.color = self.materials[material_keys[0]].diffuse_color
        self.collections[group].objects.link(item)
        for key in ("part_id", "entity_id", "geometry_revision"):
            item[key] = PLAN[key]
        item["component_id"] = component
        item["role"] = role
        item["evidence_state"] = state
        item["source_ids_json"] = json.dumps(list(src), ensure_ascii=False)
        if level:
            item["level"] = level
        if spans:
            item["spans_levels"] = ",".join(spans)
        if room:
            item["room_id"] = room
            self.fixture_ids.setdefault(room, []).append(component)
        if walk:
            item["walk_role"] = walk
        for key, value in (properties or {}).items():
            item[key] = value
        self.objects[component] = item
        return item

    def frozen_height(self, u, v):
        x, y, _ = world(u, v, 0)
        point, *_ = self.ground_tree.ray_cast((x, y, 50), (0, 0, -1), 90)
        if point is None:
            raise ValueError(f"Frozen surface outside bounds at {u}, {v}")
        return point.z

    def path(self, id, level, points, clearance=.18, **metadata):
        self.paths.append({"id": id, "level": level, "points": [world(*point) for point in points],
                           "clearance_m": clearance, **metadata})

    def contact(self, id, u, v, z):
        self.contacts.append({"id": id, "xyz": world(u, v, z), "building_axes_uv": [u, v]})

    def control(self, component, index):
        obj = self.objects[component]
        point = obj.data.vertices[index].co
        return {"component_id": component, "vertex_index": index, "expected_xyz": list(point)}

    def opening(self, id, face, aperture, wall, level):
        self.openings.append({
            "id": id, "wall_id": wall, "level": level, "span_m": aperture.width,
            "section_xyz": world(*face.xyz(aperture.center, -.12, aperture.bottom + .52)),
            "face_axis": face.axis, "out_sign": face.sign,
            "top_z_m": aperture.head, "curve_rise_m": aperture.bow,
        })

    def lettering(self, component, content, face, t, depth, z, size, src, *,
                  group="主体外围", level="L1", material="brick_shadow", vertical=False):
        if self.font is None:
            font_dir = Path("C:/Windows/Fonts")
            for name in ("simhei.ttf", "NotoSansCJK-Regular.ttc", "msyh.ttc"):
                path = font_dir / name
                if path.exists():
                    self.font = bpy.data.fonts.load(str(path))
                    break
            if self.font is None:
                raise RuntimeError("Chinese font for the documented gate inscription is unavailable")
        curve = bpy.data.curves.new(component, "FONT")
        curve.body = "\n".join(content) if vertical else content
        curve.font = self.font
        curve.size = size
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.space_line = .9
        curve.resolution_u = 3
        curve.extrude = .0028
        temporary = bpy.data.objects.new(component + " temporary", curve)
        self.review.objects.link(temporary)
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = temporary.evaluated_get(depsgraph)
        rendered = evaluated.to_mesh()
        orientation = -face.sign if face.axis == "u" else face.sign
        mesh = Mesh().add([face.xyz(t + orientation * p.co.x, depth + p.co.z, z + p.co.y)
                           for p in rendered.vertices],
                          [tuple(poly.vertices) for poly in rendered.polygons], material)
        evaluated.to_mesh_clear()
        bpy.data.objects.remove(temporary, do_unlink=True)
        bpy.data.curves.remove(curve)
        return self.add(component, mesh, "signage", src, state="documented", group=group, level=level)

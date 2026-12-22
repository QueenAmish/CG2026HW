"""World coordinates, editable mesh construction and scene data for Building 104."""
import gzip
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent
CAMPUS = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
INPUT_POLYGON = CAMPUS["frozen_plan"]["coordinates"][0][:-1]
ORIGIN = Vector((*INPUT_POLYGON[13], 0.0))
NORTH = Vector((*INPUT_POLYGON[14], 0.0)) - ORIGIN
NORTH.normalize()
EAST = Vector((NORTH.y, -NORTH.x, 0.0))
ANGLE = math.atan2(EAST.y, EAST.x)
Z = (16.40, 19.78, 23.14, 26.46, 29.78, 33.07, 36.37)
WALL_TOP = 39.61
ANNEX_TOP = 23.14
TERRACE_TOP = Z[6]
DISPLAY_Z_OFFSET = -1.48
ORIGINAL_TERRAIN = "V01/校园显示地形"
ORIGINAL_PLAN = "SYSU-SC-DRAFT-GEOM-000074-R001"
FACADE = ("DESIGN104", "AIR104-21", "AIR104-24", "AERIAL104", "SET104")
ENTRY = ("FRONT104", "ENTRY104", "AIR104-21", "EXAM104")
PLAN = (ORIGINAL_PLAN, "DESIGN104", "SET104")
DEG = math.pi / 180.0
PALETTE = {
    "masonry": (0.67, 0.65, 0.61), "reveal": (0.75, 0.73, 0.69),
    "trim": (0.87, 0.85, 0.81), "stone": (0.74, 0.72, 0.68),
    "wall": (0.81, 0.80, 0.76), "deck": (0.68, 0.67, 0.64),
    "roof": (0.55, 0.55, 0.53), "tile": (0.61, 0.60, 0.58),
    "glass": (0.47, 0.50, 0.51), "frame": (0.33, 0.34, 0.33),
    "field": (0.51, 0.52, 0.48), "path": (0.72, 0.70, 0.66),
    "wood": (0.67, 0.63, 0.57), "fabric": (0.57, 0.58, 0.56),
    "equip": (0.42, 0.43, 0.42), "paper": (0.91, 0.90, 0.86),
    "cut": (0.93, 0.90, 0.83),
}


def world(x, y, z):
    return (INPUT_POLYGON[13][0] + x * EAST.x + y * NORTH.x,
            INPUT_POLYGON[13][1] + x * EAST.y + y * NORTH.y, z + DISPLAY_Z_OFFSET)


def local(x, y, z=0.0):
    dx, dy = x - INPUT_POLYGON[13][0], y - INPUT_POLYGON[13][1]
    return (dx * EAST.x + dy * EAST.y, dx * NORTH.x + dy * NORTH.y, z - DISPLAY_Z_OFFSET)


OUTLINE = tuple(local(*xy)[:2] for xy in INPUT_POLYGON)
ANNEX_JOIN_Y = 3.770
ANNEX_WEST_X = OUTLINE[11][0]
SOUTH_UPPER_RETURN = (ANNEX_WEST_X, ANNEX_JOIN_Y)
SOUTH_UPPER_EDGE = (OUTLINE[5][0], ANNEX_JOIN_Y)
def folded_west_wing(sign, inner_y, outer_y):
    vertices = ((0., inner_y), (-.25, inner_y + 1.63*sign), (-.25, inner_y + 3.19*sign),
                (-.78, inner_y + 4.20*sign), (-.78, inner_y + 7.95*sign),
                (0., inner_y + 9.16*sign), (0., outer_y))
    return vertices


WEST_SOUTH_FOLDS = folded_west_wing(-1, OUTLINE[2][1], 0.)
WEST_NORTH_FOLDS = folded_west_wing(1, OUTLINE[1][1], OUTLINE[14][1])
SOUTH_UPPER_OUTLINE = (
    WEST_SOUTH_FOLDS[-1], OUTLINE[12], OUTLINE[11], SOUTH_UPPER_RETURN, SOUTH_UPPER_EDGE,
    OUTLINE[4], OUTLINE[3], *WEST_SOUTH_FOLDS[:-1]
)
NORTH_UPPER_OUTLINE = (OUTLINE[1], OUTLINE[0], OUTLINE[17], OUTLINE[16], OUTLINE[15],
                       *reversed(WEST_NORTH_FOLDS))
EAST_GALLERY_SOURCES = ("AIR104-21", "AIR104-24", "EXAM104", "SET104")


def lerp(a, b, k):
    return a + (b - a) * k


def clip_polygon(points, axis, edge, positive):
    result = []
    for a, b in zip(points, points[1:] + points[:1]):
        da, db = a[axis] - edge, b[axis] - edge
        ia = (da >= -1e-8) if positive else (da <= 1e-8)
        ib = (db >= -1e-8) if positive else (db <= 1e-8)
        if ia:
            result.append(a)
        if ia != ib:
            k = da / (da - db)
            result.append(tuple(lerp(a[i], b[i], k) for i in range(2)))
    cleaned = []
    for xy in result:
        if not cleaned or math.dist(xy, cleaned[-1]) > 1e-7:
            cleaned.append(xy)
    if len(cleaned) > 1 and math.dist(cleaned[0], cleaned[-1]) < 1e-7:
        cleaned.pop()
    return cleaned if len(cleaned) >= 3 else []


def omit_rectangle(polygons, bounds):
    x1, x2, y1, y2 = bounds
    result = []
    for full in polygons:
        left = clip_polygon(full, 0, x1, False)
        right = clip_polygon(full, 0, x2, True)
        middle = clip_polygon(clip_polygon(full, 0, x1, True), 0, x2, False)
        result.extend(poly for poly in (
            left, right, clip_polygon(middle, 1, y1, False),
            clip_polygon(middle, 1, y2, True),
        ) if poly)
    return result


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, vertices, faces, material):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(offset + i for i in face) for face in faces)
        self.materials.extend([material] * len(faces))
        return self

    def extrude(self, base, displacement, material):
        count = len(base)
        if count < 3:
            return self
        top = [tuple(p[i] + displacement[i] for i in range(3)) for p in base]
        sides = [(i, (i + 1) % count, (i + 1) % count + count, i + count)
                 for i in range(count)]
        return self.add(base + top, [tuple(range(count - 1, -1, -1)),
                                     tuple(range(count, count * 2)), *sides], material)

    def prism(self, polygon, z1, z2, material):
        if z2 - z1 < 1e-7:
            return self
        poly = list(polygon)
        area2 = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
        if abs(area2) < 1e-7:
            return self
        if area2 < 0:
            poly.reverse()
        return self.extrude([(x, y, z1) for x, y in poly], (0.0, 0.0, z2 - z1), material)

    def box(self, x1, x2, y1, y2, z1, z2, material):
        if x2 - x1 < 1e-7 or y2 - y1 < 1e-7:
            return self
        return self.prism([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], z1, z2, material)

    def rod(self, a, b, radius, material, sides=10):
        a, b = Vector(a), Vector(b)
        axis = b - a
        if axis.length <= 1e-8:
            return self
        direction = axis.normalized()
        side = direction.cross(Vector((0, 0, 1)))
        if side.length < .01:
            side = direction.cross(Vector((1, 0, 0)))
        side.normalize()
        up = direction.cross(side)
        base = [tuple(a + radius * (side * math.cos(i * math.tau / sides) +
                                    up * math.sin(i * math.tau / sides))) for i in range(sides)]
        return self.extrude(base, tuple(axis), material)

    def transform(self, transform):
        self.vertices = [tuple(transform(v)) for v in self.vertices]
        return self


class Frame:
    """T follows a wall face, depth is positive outwards, height is an absolute elevation."""
    def __init__(self, start, end, outward=None):
        dx, dy = end[0] - start[0], end[1] - start[1]
        self.length = math.hypot(dx, dy)
        self.start = start
        self.ux, self.uy = dx / self.length, dy / self.length
        self.nx, self.ny = outward if outward else (-self.uy, self.ux)

    def xyz(self, t, z, depth=0.0):
        return (self.start[0] + self.ux * t + self.nx * depth,
                self.start[1] + self.uy * t + self.ny * depth, z)

    def poly(self, mesh, points, out, inside, material):
        if out - inside <= 1e-7:
            return
        if self.ux * self.ny - self.uy * self.nx < 0:
            points = list(reversed(points))
        base = [self.xyz(t, z, inside) for t, z in points]
        mesh.extrude(base, ((out - inside) * self.nx, (out - inside) * self.ny, 0), material)

    def rect(self, mesh, a, b, z1, z2, out, inside, material):
        if b - a > 1e-7 and z2 - z1 > 1e-7:
            self.poly(mesh, [(a, z1), (a, z2), (b, z2), (b, z1)], out, inside, material)


class Aperture:
    def __init__(self, t1, t2, bottom, top, curve=None, steps=1):
        self.t1, self.t2 = t1, t2
        self.bottom, self.top = bottom, top
        self.curve = curve
        self.cuts = [lerp(t1, t2, i / steps) for i in range(steps + 1)]

    def profile(self, t):
        if self.curve is None:
            return self.bottom, self.top
        center = (self.t1 + self.t2) / 2
        fraction = (t - center) / ((self.t2 - self.t1) / 2)
        arc = math.sqrt(max(0, 1 - fraction * fraction))
        if self.curve == "round":
            return self.bottom - self.top * arc, self.bottom + self.top * arc
        return self.bottom, self.top[0] + self.top[1] * arc

    def contour(self):
        lower, upper = [], []
        for t in self.cuts:
            z1, z2 = self.profile(t)
            if not lower or math.dist(lower[-1], (t, z1)) > 1e-8:
                lower.append((t, z1))
            upper.append((t, z2))
        result = []
        for p in lower + upper[::-1]:
            if not result or math.dist(p, result[-1]) > 1e-7:
                result.append(p)
        if math.dist(result[0], result[-1]) < 1e-7:
            result.pop()
        return result


def wall_surface(frame, z1, z2, thickness, apertures=(), material="masonry", out=0.0):
    """Extrude closed masonry panels around the aperture contours, including curved reveals."""
    cuts = sorted({0.0, frame.length, *(t for slot in apertures for t in slot.cuts)})
    result = Mesh()
    for a, b in zip(cuts, cuts[1:]):
        above_a = above_b = z1
        midpoint = (a + b) * .5
        slots = sorted((slot for slot in apertures if slot.t1 < midpoint < slot.t2),
                       key=lambda slot: slot.profile(midpoint)[0])
        for slot in (*slots, None):
            down_a, up_a = slot.profile(a) if slot else (z2, z2)
            down_b, up_b = slot.profile(b) if slot else (z2, z2)
            lower_a, lower_b = max(z1, min(z2, down_a)), max(z1, min(z2, down_b))
            if lower_a < above_a - 1e-6 or lower_b < above_b - 1e-6:
                raise ValueError("Overlapping aperture profiles")
            coordinates = []
            for p in [(a, above_a), (a, lower_a), (b, lower_b), (b, above_b)]:
                if not coordinates or math.dist(p, coordinates[-1]) > 1e-7:
                    coordinates.append(p)
            if len(coordinates) > 2 and math.dist(coordinates[0], coordinates[-1]) < 1e-7:
                coordinates.pop()
            if len(coordinates) >= 3:
                frame.poly(result, coordinates, out, out - thickness, material)
            above_a, above_b = max(z1, min(z2, up_a)), max(z1, min(z2, up_b))
    return result


class Building:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.scene.name = "SYSU 104 Arts"
        self.scene.unit_settings.system = "METRIC"
        self.scene.unit_settings.scale_length = 1.0
        self.root = self.collection("Campus_Model", self.scene.collection)
        self.root["part_id"] = CAMPUS["part_id"]
        self.root["entity_id"] = CAMPUS["entity_id"]
        self.root["geometry_revision"] = CAMPUS["geometry_revision"]
        self.root["display_revision"] = "104-ART-2021-R03"
        self.root["crs"] = "EPSG:32649, V01 local XY, EGM2008 project Z"
        self.collections = {}
        for name in ("Exterior", "Roofs", "Site", "Stairs", *(f"L{i+1}" for i in range(7))):
            self.collections[name] = self.collection(name, self.root)
        self.collections["Review"] = self.collection("Review", self.scene.collection)
        self.materials = {}
        for k, rgb in PALETTE.items():
            material = bpy.data.materials.new(k)
            material.diffuse_color = (*rgb, 1.0)
            material.use_nodes = True
            shader = material.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*rgb, 1.0)
            shader.inputs["Roughness"].default_value = .23 if k == "glass" else .66
            if k == "glass":
                shader.inputs["Transmission Weight"].default_value = .76
            self.materials[k] = material
        self.controls = []
        self.contacts = []
        self.paths = []
        self.rooms = []
        self.ids = set()
        self._bounds = {}
        self.site_details = {}
        self.samples = {}
        with gzip.open(ROOT / "terrain_input.json.gz", "rt", encoding="utf-8") as stream:
            self.terrain_input = json.load(stream)
        source = self.terrain_input
        self.frozen_surface = BVHTree.FromPolygons(source["vertices"], source["faces"], all_triangles=True)

    @staticmethod
    def collection(name, parent):
        coll = bpy.data.collections.new(name)
        parent.children.link(coll)
        return coll

    def piece(self, component, geometry, role, collection="Exterior", state="inferred",
              sources=PLAN, walk=None, room=None, level=None, anchor=False, properties=None):
        if not geometry.faces:
            raise ValueError(f"No geometry for {component}")
        if component in self.ids:
            raise ValueError(f"Repeated component {component}")
        self.ids.add(component)
        low = tuple(min(v[i] for v in geometry.vertices) for i in range(3))
        high = tuple(max(v[i] for v in geometry.vertices) for i in range(3))
        center = tuple((a + b) / 2 for a, b in zip(low, high))
        self._bounds[component] = (low, high)
        mesh = bpy.data.meshes.new(component)
        mesh.from_pydata([tuple(v[i] - center[i] for i in range(3)) for v in geometry.vertices],
                         [], geometry.faces)
        used = list(dict.fromkeys(geometry.materials))
        indices = {material: i for i, material in enumerate(used)}
        for name in used:
            mesh.materials.append(self.materials[name])
        for face, material in zip(mesh.polygons, geometry.materials):
            face.material_index = indices[material]
        mesh.update()
        obj = bpy.data.objects.new(component, mesh)
        self.collections[collection].objects.link(obj)
        obj.location = world(*center)
        obj.rotation_euler.z = ANGLE
        obj["part_id"] = CAMPUS["part_id"]
        obj["entity_id"] = CAMPUS["entity_id"]
        obj["geometry_revision"] = CAMPUS["geometry_revision"]
        obj["component_id"] = component
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(sources, ensure_ascii=False)
        if walk:
            obj["walk_role"] = walk
        if room:
            obj["room_id"] = room["id"]
            room["fixture_ids"].append(component)
        if level is not None:
            obj["level"] = f"L{level + 1}"
        if properties:
            for k, v in properties.items():
                obj[k] = v
        if anchor:
            self.controls.append({"component_id": component, "vertex_index": 0,
                                  "expected_xyz": world(*geometry.vertices[0])})
        return obj

    def ground(self, x, y):
        hit = self.frozen_surface.ray_cast(world(x, y, 80.0), (0, 0, -1), 100.0)[0]
        if hit is None:
            raise ValueError(f"Coordinate outside frozen terrain: {x}, {y}")
        return hit.z - DISPLAY_Z_OFFSET

    def contact(self, component, pos):
        self.contacts.append({"id": component, "xyz": world(*pos)})

    def path(self, name, level, vertices, clearance=.24):
        result = []
        for p in vertices:
            if not result or math.dist(result[-1], p) > .001:
                result.append(p)
        self.paths.append({"id": name, "level": f"L{level + 1}",
                           "points": [world(*pos) for pos in result], "clearance_m": clearance})

    def room(self, name, short_id, use, level, bounds, sources=("SET104",), state="inferred", **extras):
        room = {"id": f"L{level + 1}-{short_id}", "level": f"L{level + 1}", "name": name,
                "use": use, "state": state, "location_state": "inferred",
                "source_ids": sources, "bounds_in_building_axes_m": bounds, "fixture_ids": [], **extras}
        self.rooms.append(room)
        return room

    def write_manifest(self):
        data = {key: CAMPUS[key] for key in ("part_id", "entity_id", "geometry_revision", "coordinates")}
        data.update({
            "display_revision": "104-ART-2021-R03", "display_name": "园东区104栋艺术学院楼",
            "scene": self.scene.name, "collection": "Campus_Model",
            "orientation": {"origin_world_m": tuple(ORIGIN), "unit_east": tuple(EAST), "unit_north": tuple(NORTH), "builder_z_offset_m": DISPLAY_Z_OFFSET},
            "levels": [{"id": f"L{i + 1}", "floor_z_m": z + DISPLAY_Z_OFFSET, "state": "inferred",
                        "count_source": "DESIGN104", "floor_plate": ("two wings and open connecting terrace" if i == 6 else "C-plan")}
                       for i, z in enumerate(Z)],
            "rooms": self.rooms, "control_points": self.controls, "paths": self.paths,
            "site_contacts": self.contacts, "site_details": self.site_details,
            "roof": {"frozen_flat_display_m": CAMPUS["display_roof_z_m"],
                     "west_terrace_surface_z_m": TERRACE_TOP+DISPLAY_Z_OFFSET,
                     "wing_flat_surface_z_m": WALL_TOP+DISPLAY_Z_OFFSET,
                     "southern_annex_surface_z_m": ANNEX_TOP+DISPLAY_Z_OFFSET,
                     "walls_plan_area_m2": CAMPUS["frozen_plan_area_m2"],
                     "evidence_state": "photo_estimated",
                     "height_state": "inferred",
                     "source_ids": ["AIR104-21", "AIR104-24"]},
            "west_entry": {"state": "photo_estimated",
                           "source_ids": ["AIR104-21", "FRONT104", "ENTRY104", "EXAM104"],
                           "model_arrival": "L2",
                           "historic_arrival_label": "二楼",
                           "level_identity_state": "inferred",
                           "geometry_note": "The historic L2 threshold and the single storey above the central eave support a split-level interpretation. West apron and east levels are inferred display surfaces and recorded against frozen ground."},
            "east_court": {"state": "photo_estimated",
                           "source_ids": ["AIR104-21", "AIR104-24", "EXAM104"],
                           "layout_state": "inferred",
                           "geometry_note": "Open U-shaped circulation, with columns, gallery parapets, interior doorways and a split fifth-floor link."},
        })
        (ROOT / "model.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def save(self):
        self.scene.world = bpy.data.worlds.new("Neutral")
        self.scene.world.color = (.37, .37, .37)
        preferences = bpy.context.preferences
        preferences.filepaths.save_version = 0
        self.write_manifest()
        self.scene.render.engine = "BLENDER_WORKBENCH"
        camera_data = bpy.data.cameras.new("104 exterior review")
        camera = bpy.data.objects.new("104 exterior review", camera_data)
        self.collections["Review"].objects.link(camera)
        camera.location = world(-60, -38, 52)
        target = Vector(world(14.5, 18, 27.5))
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = 72
        self.scene.camera = camera
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    region = area.spaces.active.region_3d
                    region.view_location = target
                    region.view_rotation = camera.rotation_euler.to_quaternion()
                    region.view_distance = 70.0
                    area.spaces.active.clip_end = 1500
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "model.blend"), compress=True)


def text_mesh(label, position, height, material, axes=None, align="CENTER", font=None):
    curve = bpy.data.curves.new("Temporary lettering outline", "FONT")
    curve.body = label
    curve.size = height
    curve.extrude = .009
    curve.bevel_depth = .0025
    curve.align_x = align
    if font and Path(font).is_file():
        curve.font = bpy.data.fonts.load(font, check_existing=True)
    temp = bpy.data.objects.new("Temporary lettering outline", curve)
    bpy.context.scene.collection.objects.link(temp)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    derived = temp.evaluated_get(depsgraph)
    mesh = derived.to_mesh()
    try:
        matrix = Matrix(axes).transposed() if axes else Matrix.Identity(3)
        matrix_translation = Vector(position)
        return Mesh().add([tuple(matrix @ v.co + matrix_translation) for v in mesh.vertices],
                          [tuple(f.vertices) for f in mesh.polygons], material)
    finally:
        derived.to_mesh_clear()
        bpy.data.objects.remove(temp, do_unlink=True)
        bpy.data.curves.remove(curve)

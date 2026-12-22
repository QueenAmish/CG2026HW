"""R17 北入口和南门坪的局部接地修订。按现用地表世界坐标裁接。"""

from dataclasses import dataclass
import math

import bmesh
import bpy
from mathutils import Vector


EPS = 2e-6
STAGE = "R17门坪局部裁接"


@dataclass(frozen=True)
class Contact:
    code: str
    component: str
    terrain: str
    start: tuple
    along: tuple
    inset_width: float
    feather: float
    top: float

    @property
    def length(self):
        return math.dist(self.start, self.along)

    @property
    def heading(self):
        m = self.length
        return ((self.along[0] - self.start[0]) / m, (self.along[1] - self.start[1]) / m)

    @property
    def cap(self):
        return self.top - .008

    @property
    def stamp(self):
        return f"{STAGE}/{self.code}"

    def uv(self, point):
        dx, dy = point[0] - self.start[0], point[1] - self.start[1]
        x, y = self.heading
        return (dx * x + dy * y, -dx * y + dy * x)

    def xy(self, u, v):
        x, y = self.heading
        return (self.start[0] + u * x - v * y, self.start[1] + u * y + v * x)

    def weight(self, point):
        u, v = self.uv(point)
        distance = max(-u, u - self.length, -v, v - self.inset_width, 0.)
        if distance >= self.feather - EPS:
            return 0.
        unit = 1. - distance / self.feather
        return unit * unit * (3. - 2. * unit)

    def stations(self):
        for u in (.06, .20, .37, .50, .63, .80, .94):
            for v in (.12, .50, .88):
                yield self.xy(u * self.length, v * self.inset_width), True
            for v in (-self.feather - .075, self.inset_width + self.feather + .075):
                yield self.xy(u * self.length, v), False
        for u in (-self.feather - .075, self.length + self.feather + .075):
            for v in (.12, .50, .88):
                yield self.xy(u, v * self.inset_width), False


# The plan corners come from the signed building meshes, in V01 world metres.
CONTACTS = (
    Contact("000004", "site.north_main.treads.stone", "CAMPUS/TERRAIN/0/0/0",
            (117.038879, 37.637522), (120.625984, 36.910694), .282, .26, 20.158),
    Contact("000136", "site.stone_steps/limestone", "CAMPUS/TERRAIN/-1/-1/0",
            (-144.499541, -69.406890), (-123.550910, -73.578723), 1.66, .24, 15.8),
)


def component_id(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or "")


def scene_terrains(scene):
    targets = {c.terrain for c in CONTACTS}
    result = {key: [] for key in targets}
    for obj in scene.objects:
        if obj.type == "MESH":
            key = component_id(obj)
            if key in targets:
                result[key].append(obj)
    return result


def cuts(contact):
    hx, hy = contact.heading
    for axis, size in enumerate((contact.length, contact.inset_width)):
        normal = Vector((hx, hy, 0.) if axis == 0 else (-hy, hx, 0.))
        levels = [0., size]
        for t in (1 / 3, 2 / 3, 1.):
            offset = contact.feather * t
            levels.extend((-offset, size + offset))
        for level in sorted(levels):
            p = contact.xy(level, 0.) if axis == 0 else contact.xy(0., level)
            yield Vector((*p, contact.cap)), normal
    yield Vector((*contact.start, contact.cap)), Vector((0., 0., 1.))


def intersects_support(coords, c):
    if max(p.z for p in coords) <= c.cap + EPS:
        return False
    uv = [c.uv(p) for p in coords]
    pad = c.feather
    return (min(p[0] for p in uv) < c.length + pad and max(p[0] for p in uv) > -pad and
            min(p[1] for p in uv) < c.inset_width + pad and max(p[1] for p in uv) > -pad)


def displacement(c, coord):
    return max(0., coord.z - c.cap) * c.weight(coord)


def modify_terrain(obj, contact):
    if obj.library or obj.data.library:
        raise RuntimeError(f"{contact.code} 的场地需是可编辑的本地网格")
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    mesh = obj.data
    transform = obj.matrix_world.copy()
    inverse = transform.inverted()
    editable = bmesh.new()
    try:
        editable.from_mesh(mesh)
        world = {}
        def near(face):
            coords = [world.setdefault(v, transform @ v.co) for v in face.verts]
            return intersects_support(coords, contact)

        nearby = {face for face in editable.faces if near(face)}
        initial_count = len(nearby)
        incoming_faces = len(editable.faces)
        normal_to_local = transform.to_3x3().transposed()
        for point, normal in cuts(contact):
            vertices = {vert for face in nearby for vert in face.verts}
            edges = {edge for face in nearby for edge in face.edges}
            ret = bmesh.ops.bisect_plane(
                editable, geom=[*nearby, *edges, *vertices], dist=EPS,
                plane_co=inverse @ point, plane_no=(normal_to_local @ normal).normalized(),
                use_snap_center=False, clear_outer=False, clear_inner=False)
            cut_verts = {item for item in ret["geom_cut"] if isinstance(item, bmesh.types.BMVert)}
            linked = {face for vert in cut_verts for face in vert.link_faces}
            nearby = {face for face in nearby | linked if face.is_valid and near(face)}

        changes = []
        for vert in {vert for face in nearby for vert in face.verts}:
            p = (transform @ vert.co)
            shift = displacement(contact, p)
            if shift > EPS:
                p.z -= shift
                vert.co = inverse @ p
                changes.append(shift)
        new_count = len(editable.faces) - incoming_faces
        if changes:
            editable.normal_update()
            editable.to_mesh(mesh)
            mesh.update()
    finally:
        editable.free()
    return {"nearby_original_faces": initial_count, "additional_faces": new_count if changes else 0,
            "shifted_vertices": len(changes), "max_vertical_correction_m": round(max(changes, default=0.), 6)}


def surface_at(obj, xy):
    inverse = obj.matrix_world.inverted()
    start = inverse @ Vector((*xy, 120.))
    direction = inverse.to_3x3() @ Vector((0., 0., -1.))
    hit, point, _, _ = obj.ray_cast(start, direction)
    return (obj.matrix_world @ point).z if hit else None


def controls(obj, contact):
    return [{"xy_m": [round(x, 6) for x in xy], "core": inside, "z_m": surface_at(obj, xy)}
            for xy, inside in contact.stations()]


def positive_max(heights, top):
    return max([0.] + [z - top for z in heights if z is not None])


def evaluate(obj, contact):
    data = controls(obj, contact)
    core = [row["z_m"] for row in data if row["core"]]
    maximum = positive_max(core, contact.top)
    return {"code": contact.code, "terrain": contact.terrain, "component": contact.component,
            "applied": bool(obj.get(contact.stamp)), "passed": all(z is not None for z in core) and maximum < .002,
            "maximum_terrain_above_tread_m": round(maximum, 6),
            "core_ray_count": len(core), "core_ray_hits": sum(z is not None for z in core),
            "control_points": data}


def review(scene):
    owners = scene_terrains(scene)
    entries = []
    for contact in CONTACTS:
        objects = owners[contact.terrain]
        if len(objects) == 1:
            entries.append(evaluate(objects[0], contact))
        elif len(objects) > 1:
            entries.append({"code": contact.code, "terrain": contact.terrain, "passed": False,
                            "error": "场地构件标识重复"})
    return {"passed": bool(entries) and all(item["passed"] for item in entries), "sites": entries,
            "absent": [c.code for c in CONTACTS if not owners[c.terrain]]}


def apply(scene):
    owners = scene_terrains(scene)
    details = []
    for contact in CONTACTS:
        objects = owners[contact.terrain]
        if len(objects) != 1:
            continue
        obj = objects[0]
        before = evaluate(obj, contact)
        if before["applied"] and before["passed"]:
            details.append({"code": contact.code, "state": "already_applied"})
            continue
        change = modify_terrain(obj, contact)
        if change["shifted_vertices"]:
            obj[contact.stamp] = contact.component
        obj.update_tag(refresh={"DATA"})
        bpy.context.view_layer.update()
        after = evaluate(obj, contact)
        preserved = ((a["z_m"], b["z_m"]) for a, b in
                     zip(before["control_points"], after["control_points"], strict=True) if not a["core"])
        outside = max((abs(x - y) if x is not None and y is not None else (0. if x is y else math.inf)
                       for x, y in preserved), default=0.)
        details.append({"code": contact.code, **change, "outside_control_max_delta_m": round(outside, 8),
                        "state": "applied" if change["shifted_vertices"] else "already_clear",
                        "passed": after["passed"] and outside < .0001})
    result = review(scene)
    result["operations"] = details
    result["passed"] = result["passed"] and all(row.get("passed", True) for row in details)
    return result

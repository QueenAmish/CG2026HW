"""Add a reversible R10 display revision to Shansi Hall."""

import json
from math import asin, atan2, cos, pi, radians, sin

import bpy
from mathutils import Matrix, Vector
import numpy as np


WORLD = Matrix.Translation((198.889020, 360.545985, 0)) @ Matrix.Rotation(radians(-9.82671), 4, "Z")
LOCAL = WORLD.inverted()
REVISION = "SYSU-SC-R10-386-LAKE-COURT-D02"
PREFIX = "R10.386.detail."
UV_LAYER = "R10 Surface Metres"
LAKE = ("E-LAKE", "SYSU-EMBLEM", "SYSBS-MBA-20")
COURT = ("E-COURT",)
CLASS = ("E-M201-PHOTO",)


class Parts:
    def __init__(self, materials=()):
        self.materials = materials
        self.vertices = []
        self.faces = []
        self.slots = []

    def add(self, vertices, faces, slot=0):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(i + offset for i in face) for face in faces)
        self.slots.extend([slot] * len(faces))

    def box(self, low, high, slot=0):
        x, y, z = low
        u, v, w = high
        self.add([(x,y,z), (u,y,z), (u,v,z), (x,v,z), (x,y,w), (u,y,w), (u,v,w), (x,v,w)],
                 [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)], slot)

    def rod(self, a, b, radius, slot=0, count=12):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        angles = [2 * pi * i / count for i in range(count)]
        vertices = [base + radius * (u * cos(t) + v * sin(t)) for base in (a, b) for t in angles]
        faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
        for i in range(count):
            j = (i + 1) % count
            faces.append((i, j, j + count, i + count))
        self.add(vertices, faces, slot)

    def arc(self, center, ri, ro, start, end, low, high, slot=0, count=12):
        u, v = center
        t = np.linspace(start, end, count + 1)
        vertices = [(u + r*cos(a), v + r*sin(a), z) for a in t
                    for r, z in ((ri,low), (ro,low), (ro,high), (ri,high))]
        faces = [(3,2,1,0)]
        for i in range(count):
            j = i * 4
            for k in range(4):
                m = (k + 1) % 4
                faces.append((j+k, j+m, j+m+4, j+k+4))
        faces.append(tuple(count*4+i for i in range(4)))
        self.add(vertices, faces, slot)

    def mesh(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        for material in self.materials:
            mesh.materials.append(material)
        if self.materials:
            mesh.polygons.foreach_set("material_index", np.asarray(self.slots, dtype=np.int32))
        return mesh


def _linear(hex_color):
    channels = [int(hex_color[i:i+2], 16) / 255 for i in (0,2,4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in channels) + (1,)


def _input_color(material, color):
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = _linear(color)
    material.diffuse_color = _linear(color)
    return shader


def _finish(label, color, roughness=.56, metal=0, transmission=0):
    name = "R10 386 Detail · " + label
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        shader = _input_color(material, color)
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Metallic"].default_value = metal
        if transmission:
            shader.inputs["IOR"].default_value = 1.465
            shader.inputs["Transmission Weight"].default_value = transmission
        if not transmission:
            grain = material.node_tree.nodes.new("ShaderNodeTexNoise")
            grain.inputs["Scale"].default_value = 180
            grain.inputs["Detail"].default_value = 2
            coordinates = material.node_tree.nodes.new("ShaderNodeNewGeometry")
            bump = material.node_tree.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = .36
            bump.inputs["Distance"].default_value = .00007
            links = material.node_tree.links
            links.new(coordinates.outputs["Position"], grain.inputs["Vector"])
            links.new(grain.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def _existing(key):
    return next(mat for mat in bpy.data.materials if mat.get("r10_finish_part") == "000287"
                and mat.get("r10_finish_key") == key)


def _clay(label, light, dark, grout):
    name = "R10 386 Detail · " + label
    material = bpy.data.materials.get(name)
    if material is None:
        material = _existing("terracotta").copy()
        material.name = name
        del material["r10_finish_key"]
        material.diffuse_color = _linear(light)
        for node in material.node_tree.nodes:
            if node.label == "Surface reflectance":
                node.inputs[1].default_value = _linear(dark)
                node.inputs[2].default_value = _linear(light)
            if node.label == "Grout and mortar":
                node.inputs[2].default_value = _linear(grout)
    return material


def _key(obj):
    return str(obj.get("component_id", obj.name)).rsplit(":",1)[-1]


def _make_collection(parent, name):
    for child in parent.children:
        if child.name == name:
            return child
    collection = bpy.data.collections.new(name)
    collection["display_option"] = REVISION
    parent.children.link(collection)
    return collection


def _metadata(obj, code, source, role, sources, state, room=None, replaces=False):
    obj["part_id"] = source["part_id"]
    obj["entity_id"] = source["entity_id"]
    obj["source_geometry_revision"] = source.get("geometry_revision", "")
    obj["geometry_revision"] = REVISION
    obj["component_id"] = PREFIX + code
    obj["display_option"] = REVISION
    obj["level_id"] = source.get("level_id", "")
    obj["role"] = role
    obj["evidence_state"] = state
    obj["source_ids_json"] = json.dumps(sources, ensure_ascii=False)
    obj["reference_component"] = _key(source)
    if room:
        obj["room_id"] = room
    if replaces:
        obj["display_replacement_for"] = _key(source)


def _new(collection, code, parts, source, role, sources, state="photo_estimated", room=None, replaces=False):
    name = PREFIX + code
    obj = bpy.data.objects.new(name, parts.mesh(name))
    collection.objects.link(obj)
    obj.matrix_world = WORLD
    _metadata(obj, code, source, role, sources, state, room, replaces)
    return obj


def _archive(source, successor):
    if "r10_original_render_hidden" not in source:
        source["r10_original_render_hidden"] = bool(source.hide_render)
        source["r10_original_viewport_hidden"] = bool(source.hide_viewport)
        source["r10_original_layer_hidden"] = bool(source.hide_get())
    source["r10_display_successor"] = successor.get("component_id", successor.name)
    source.hide_render = True
    source.hide_set(True)


def _assign(obj, material):
    if not obj.material_slots:
        obj.data.materials.append(material)
    for slot in obj.material_slots:
        slot.link = "OBJECT"
        slot.material = material


def _coords(obj):
    transform = LOCAL @ obj.matrix_world
    return [transform @ v.co for v in obj.data.vertices]


def _bounds(obj):
    points = _coords(obj)
    return [tuple(fn(p[i] for p in points) for i in range(3)) for fn in (min, max)]


def _set_uv(obj, mode, center=(0,0), radius=1):
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    mesh = obj.data
    uv = mesh.uv_layers.get(UV_LAYER) or mesh.uv_layers.new(name=UV_LAYER, do_init=False)
    points = _coords(obj)
    cx, cy = center
    for polygon in mesh.polygons:
        selected = [points[mesh.loops[i].vertex_index] for i in polygon.loop_indices]
        if mode == "arc" and abs((obj.matrix_world.to_3x3() @ polygon.normal).z) < .55:
            angles = [atan2(p.y-cy, p.x-cx) for p in selected]
            if max(angles) - min(angles) > pi:
                angles = [a if a > 0 else a+2*pi for a in angles]
            texels = [(a*radius, p.z) for a,p in zip(angles, selected)]
        else:
            texels = [(p.x if mode == "u" else p.y, p.z) for p in selected]
        for index, coord in zip(polygon.loop_indices, texels):
            uv.uv[index].vector = coord


def _glyph_mesh(body):
    curve = bpy.data.curves.new("R10 relief template", "FONT")
    curve.body = body
    curve.extrude = .022
    curve.resolution_u = 6
    obj = bpy.data.objects.new("R10 relief template", curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph)
    vertices = [Vector((v.co.z, v.co.x, v.co.y)) for v in mesh.vertices]
    faces = [tuple(p.vertices) for p in mesh.polygons]
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(mesh)
    return vertices, faces


def _fit(parts, vertices, faces, center, width, height=None, tilt=0):
    x, y, z = center
    low = [min(v[i] for v in vertices) for i in range(3)]
    high = [max(v[i] for v in vertices) for i in range(3)]
    mid = [(a+b)*.5 for a,b in zip(low,high)]
    yscale = width / max(high[1] - low[1], .001)
    zscale = height / max(high[2] - low[2], .001) if height is not None else yscale
    c, s = cos(tilt), sin(tilt)
    positions = []
    for point in vertices:
        u, v = (point.y-mid[1])*yscale, (point.z-mid[2])*zscale
        positions.append((x + .038 * (point.x-low[0]) / max(high[0]-low[0], .001),
                          y + u*c - v*s, z + u*s + v*c))
    parts.add(positions, faces)


def _outside_sign(by, collection):
    panel = by["lake.arc.facade.sign_panel"]
    dark = _finish("Blackened cast bronze", "291810", .57, .36)
    signs = []
    for source_id, tag, y, z, width, height in (
        ("sign.lake_school", "lake.title.zh", 3.40, 18.64, 2.49, .33),
        ("sign.lake_sysbs", "lake.title.sysbs", 3.40, 17.77, 1.12, .35),
    ):
        source = by[source_id]
        parts = Parts([dark])
        _fit(parts, _coords(source), [tuple(p.vertices) for p in source.data.polygons],
             (60.184, y, z), width, height)
        new = _new(collection, tag, parts, source, "sign", LAKE, replaces=True)
        _archive(source, new)
        signs.append(new)
    english = Parts([dark])
    vertices, faces = _glyph_mesh("SUN YAT-SEN BUSINESS SCHOOL")
    _fit(english, vertices, faces, (60.184, 3.40, 18.17), 2.43, .135)
    signs.append(_new(collection, "lake.title.en", english, panel, "sign", LAKE, "documented"))

    crest = Parts([dark])
    x,y,z = 60.186, 1.60, 18.22
    for inner, outer in ((.552,.590),(.506,.527),(.336,.353)):
        steps = np.linspace(0, 2*pi, 97)[:-1]
        vertices = [(depth,y+radius*cos(t),z+radius*sin(t))
                    for depth in (x,x+.041) for radius in (inner,outer) for t in steps]
        faces = []
        n = len(steps)
        for i in range(n):
            j = (i + 1) % n
            faces.extend([(i,j,j+n,i+n), (i+2*n,i+3*n,j+3*n,j+2*n),
                          (i,i+2*n,j+2*n,j), (i+n,j+n,j+3*n,i+3*n)])
        crest.add(vertices, faces)
    center = [(0,.287),(.10,.271),(.187,.197),(.202,.125),(.29,.103),(.316,.027),
              (.286,-.080),(.223,-.119),(.176,-.104),(.132,-.20),(.074,-.235),(0,-.254)]
    silhouette = center + [(-u,v) for u,v in reversed(center[1:-1])] + [center[0]]
    for (u,v),(a,b) in zip(silhouette, silhouette[1:]):
        crest.rod((x+.020,y+u,z+v),(x+.020,y+a,z+b),.013,count=8)
    crest.box((x,y-.051,z-.178),(x+.044,y+.051,z+.176))
    crest.box((x,y-.077,z+.158),(x+.043,y+.077,z+.195))
    crest.box((x,y-.137,z-.175),(x+.044,y+.137,z-.129))
    crest.box((x,y-.111,z-.048),(x+.041,y+.111,z-.009))
    crest.box((x,y-.021,z+.194),(x+.045,y+.021,z+.221))
    for side in (-1,1):
        for i,rise in enumerate((.031,.063,.102)):
            u = side*(.117+i*.042)
            crest.rod((x+.024,y+u,z-.138),(x+.024,y+u,z-.093+rise),.012,count=8)
    letters = "SUN YAT-SEN UNIVERSITY"
    for char, theta in zip(letters, np.linspace(radians(205), radians(335), len(letters))):
        if char.strip():
            vs, fs = _glyph_mesh(char)
            _fit(crest, vs, fs, (x,y+.432*cos(theta),z+.432*sin(theta)), .037, .055, theta+pi/2)
    original = by["sign.lake_school"]
    glyphs = _coords(original)
    lo,hi = _bounds(original)
    pitch = (hi[1] - lo[1]) / 8
    for index, theta in enumerate(np.linspace(radians(132), radians(48), 4)):
        minimum = lo[1]+index*pitch
        kept = {i for i,v in enumerate(glyphs) if minimum-.006 <= v.y <= minimum+pitch+.006}
        faces = [list(p.vertices) for p in original.data.polygons if all(i in kept for i in p.vertices)]
        ids = sorted({i for face in faces for i in face})
        replace = {i:j for j,i in enumerate(ids)}
        if faces:
            _fit(crest, [glyphs[i] for i in ids], [tuple(replace[i] for i in f) for f in faces],
                 (x,y+.432*cos(theta),z+.432*sin(theta)), .078, .079, theta-pi/2)
    v1924,f1924 = _glyph_mesh("1924")
    _fit(crest, v1924, f1924, (x,y,z-.266), .133, .046)
    signs.append(_new(collection, "lake.emblem.cast", crest, panel, "sign", LAKE))
    trim = Parts([_existing("painted_trim")])
    for j in (-1.49,7.25):
        trim.box((60.153,j-.055,16.55),(60.256,j+.055,19.75))
    signs.append(_new(collection, "lake.title.inner_jambs", trim, panel, "detail", LAKE))
    return signs


def _lake_circle():
    points = np.array(((55.116,-14.566),(59.415,-6.592),(61.132,2.291),(60.287,10.553),(57.200,18.255)))
    points_sq = (points * points).sum(axis=1)
    x, y, c = np.linalg.lstsq(np.c_[points*2, np.ones(len(points))], points_sq, rcond=None)[0]
    return (float(x),float(y)), float(np.sqrt(c + x*x + y*y))


def _lake_finish(by, collection):
    center, radius = _lake_circle()
    brick = _clay("Lakeside red clay", "B77559", "87422C", "A67C67")
    charcoal = _finish("Dark bronze glazing frame", "4F4E41", .46, .18)
    glass = _finish("Shaded clerestory glazing", "B7C5BD", .116, transmission=.945)
    white = _finish("Ivory lake terrace coating", "E2DFD0", .71)
    stone = _existing("sills")
    changed = []
    for code, obj in by.items():
        if code in {"lake.arc.facade.brick_sweep", "lake.arc.facade.lower_edge",
                    "lake.arc.round_column.01", "lake.arc.round_column.02",
                    "lake.arc.round_column.06", "lake.arc.round_column.07"}:
            pole = "round_column" in code
            lo,hi = _bounds(obj) if pole else (None,None)
            origin = ((lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5) if pole else center
            _set_uv(obj, "arc", origin, .244 if pole else radius-1.22)
            _assign(obj, brick)
        elif code.startswith(("lake.arc.roof_glass_post.", "lake.arc.roof_clerestory_return.")) and (
            "post" in code or ".frame." in code
        ):
            _assign(obj, charcoal)
        elif code.startswith("lake.arc.roof_glass.") or (
            code.startswith("lake.arc.roof_clerestory_return.") and ".pane." in code
        ):
            _assign(obj, glass)
        elif code.startswith("lake.arc.round_column_cap.") and code[-2:] in {"01","02","06","07"}:
            _assign(obj, white)
        elif code == "lake.arc.round_landing":
            _assign(obj, white)
        else:
            continue
        changed.append(code)
    lower = by["lake.arc.round_landing"]
    landing = Parts([white, stone, charcoal])
    lo,hi = _bounds(lower)
    pos = ((lo[0]+hi[0])*.5, (lo[1]+hi[1])*.5)
    for a,b in zip(np.linspace(-1.78,1.78,13)[:-1], np.linspace(-1.78,1.78,13)[1:]):
        landing.arc(pos, 2.865, 3.068, a+.0009, b-.0009, 10.30, 11.36, count=4)
    landing.arc(pos, 2.843, 3.083, -1.78, 1.78, 11.36, 11.408, 1, 40)
    middle = _new(collection, "lake.lower.circular_guard", landing, lower, "handrail", LAKE)
    middle["walk_role"] = "obstacle"
    edge = Parts([white, stone, charcoal])
    outer = radius-1.12
    start, end = asin((-13.90-center[1])/outer), asin((17.66-center[1])/outer)
    angle = lambda y: asin((y-center[1])/outer)
    for a,b in ((-2.35,-.70),(6.66,8.27)):
        edge.arc(center, outer-.072, outer+.062, angle(a), angle(b), 10.30, 11.18, count=9)
        edge.arc(center, outer-.084, outer+.075, angle(a), angle(b), 11.18, 11.227, 1, 9)
    for a,b in ((start,angle(-2.35)),(angle(8.27),end)):
        edge.arc(center, outer-.028, outer+.028, a,b,11.099,11.147,2,25)
        edge.arc(center, outer-.016, outer+.016, a,b,10.67,10.70,2,25)
        for t in np.linspace(a,b,8):
            u,v = center[0]+outer*cos(t), center[1]+outer*sin(t)
            edge.box((u-.026,v-.026,10.295),(u+.026,v+.026,11.11),2)
    candidate = _new(collection, "lake.lower.side_guards", edge, by["lake.arc.low_guard"],
                     "handrail", LAKE, "inferred", replaces=True)
    candidate["walk_role"] = "obstacle"
    for code in ("lake.arc.low_guard","lake.arc.low_guard_coping"):
        _archive(by[code],candidate)
    return [middle,candidate], changed


# Axis, room-facing facade side, window stations in the 386 local frame.
# The shallow end openings in the northern corner are inferred continuations.
COURT_WALLS = {
    "M106.entry_wall": ("u", -1, ((6.50, 9.46),(11.47,15.06))),
    "L2-BREAKOUT.entry_wall": ("u", -1, ((7.31,10.51),(12.02,15.52))),
    "M311.entry_wall": ("u", -1, ((4.26,7.93),)),
    "M312.entry_wall": ("u", -1, ((12.68,16.24),)),
    "M413.entry_wall": ("u", -1, ((6.76,10.42),(11.93,15.87))),
    "M111.entry_wall": ("u", -1, ((21.76,24.62),(25.88,28.74))),
    "M205.entry_wall": ("u", -1, ((21.67,24.91),(25.89,28.64))),
    "L3-LAB.entry_wall": ("u", -1, ((21.68,24.95),(25.89,28.74))),
    "M415.entry_wall": ("u", -1, ((21.68,24.71),(25.88,28.63))),
    "M106.partition.E": ("v", 1, ((30.25,32.25),)),
    "L2-BREAKOUT.partition.E": ("v", 1, ((30.23,32.53),)),
    "M312.partition.E": ("v", 1, ((30.38,32.68),)),
    "M413.partition.E": ("v", 1, ((30.35,32.55),)),
}


def _local_box(parts, axis, a, b, near, far, low, high, slot=0):
    lo,hi = sorted((near,far))
    if axis == "u":
        parts.box((a,lo,low),(b,hi,high),slot)
    else:
        parts.box((lo,a,low),(hi,b,high),slot)


def _cut_candidate(collection, code, old, axis, side, openings, finish, sources, state):
    cutter_parts = Parts()
    low,high = _bounds(old)
    index = 1 if axis == "u" else 0
    plane = low[index] if side < 0 else high[index]
    for a,b,z0,z1 in openings:
        _local_box(cutter_parts, axis, a,b,low[index]-.14,high[index]+.14,z0,z1)
    cutter = bpy.data.objects.new("R10 temporary reveal cutter", cutter_parts.mesh("R10 temporary reveal cutter"))
    collection.objects.link(cutter)
    cutter.matrix_world = WORLD
    copied = old.copy()
    copied.name = PREFIX + code
    collection.objects.link(copied)
    copied.matrix_world = old.matrix_world.copy()
    mod = copied.modifiers.new("R10 real window apertures", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    carved = bpy.data.meshes.new_from_object(copied.evaluated_get(graph),
                                            preserve_all_data_layers=True, depsgraph=graph)
    copied.modifiers.remove(mod)
    copied.data = carved
    cutter_data = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(cutter_data)
    if len(carved.polygons) <= len(old.data.polygons):
        raise RuntimeError(f"Did not form new openings in {code}")
    for i, slot in enumerate(old.material_slots):
        carved.materials[i] = slot.material
    carved.materials.append(finish)
    for slot in copied.material_slots:
        slot.link = "DATA"
    transform = LOCAL @ copied.matrix_world
    for poly in carved.polygons:
        # Explicitly finish the masonry face exposed to the gallery. Retain interior paint.
        point = transform @ poly.center
        if abs(point[index]-plane) < .0025:
            poly.material_index = len(carved.materials)-1
    _set_uv(copied, axis)
    room = old.get("room_id") or _key(old).split(".")[0]
    _metadata(copied, code, old, "wall", sources, state, room, True)
    copied["walk_role"] = old.get("walk_role","obstacle")
    _archive(old,copied)
    return copied, plane


def _window(collection, code, old, axis, side, opening, plane, sources, shaded, state):
    a,b,z0,z1 = opening
    frame = _finish("Courtyard champagne anodised frames", "AAA18B", .43, .15)
    glass = _finish("Courtyard clear glazing", "E5EBE3", .068, transmission=.985)
    curtain = _finish("Warm woven classroom curtains", "C4AF8D", .88)
    recess = _finish("Recessed lake-window frames", "3D4037", .46, .23)
    tinted = _finish("Shaded lower lake glazing", "AAB7AE", .113, transmission=.945)
    materials = [recess if shaded else frame, tinted if shaded else glass, curtain, _existing("sills")]
    sections = Parts(materials)
    band = .051 if shaded else .057
    datum = plane-side*.048
    for u,v in ((a-.011,a+band),(b-band,b+.011)):
        _local_box(sections,axis,u,v,datum-side*.037,datum+side*.038,z0-.01,z1+.01)
    for low,high in ((z0-.012,z0+band),(z1-band,z1+.012)):
        _local_box(sections,axis,a+band,b-band,datum-side*.037,datum+side*.038,low,high)
    for u in np.linspace(a,b,4)[1:-1]:
        _local_box(sections,axis,u-.029,u+.029,datum-side*.035,datum+side*.035,z0+band,z1-band)
    track = z0+(z1-z0)*(.70 if shaded else .74)
    _local_box(sections,axis,a+band,b-band,datum-side*.033,datum+side*.039,track-.021,track+.021)
    _local_box(sections,axis,a+band*.55,b-band*.55,datum-side*.019,datum-side*.009,z0+band*.5,z1-band*.5,1)
    _local_box(sections,axis,a-.072,b+.072,plane-side*.115,plane+side*.049,z0-.056,z0-.006,3)
    if not shaded:
        for left,right in ((a+.09,a+(b-a)*.47),(a+(b-a)*.54,b-.09)):
            curtain_depth = plane-side*.146
            for u,v in zip(np.linspace(left,right,13)[:-1],np.linspace(left,right,13)[1:]):
                _local_box(sections,axis,u,v-.013,curtain_depth-side*.011,curtain_depth+side*.015,z0+.10,track-.026,2)
                _local_box(sections,axis,u+.010,u+.032,curtain_depth-side*.022,curtain_depth+side*.020,z0+.10,track-.026,2)
    room = old.get("room_id") or _key(old).split(".")[0]
    result = _new(collection, code, sections, old, "window", sources, state, room)
    result["opening_id"] = PREFIX + code
    result["walk_role"] = "obstacle"
    return result


def _court(by, collection, lake_collection):
    windows = []
    clay = _clay("Gallery exposed medium red clay", "B1744E", "844930", "AB8370")
    lake_clay = _clay("Lake lower recessed masonry", "A56A50", "713E30", "8F6B59")
    schedules = dict(COURT_WALLS)
    schedules["L1-MULTI.partition.E"] = ("v", 1, ((-2.38,1.60),(4.12,8.00)))
    for wall, (axis, side, spans) in schedules.items():
        source = by[wall]
        lake = wall.startswith("L1-MULTI.")
        shown = lake_collection if lake else collection
        evidence = LAKE if lake else COURT
        state = "inferred" if lake or ".partition.E" in wall else "photo_estimated"
        z = _bounds(source)[0][2]
        openings = [(a,b,z+(.72 if lake else 1.02),z+(2.55 if lake else 2.41)) for a,b in spans]
        proxy, plane = _cut_candidate(shown, "wall."+wall, source, axis, side, openings,
                                     lake_clay if lake else clay, evidence, state)
        windows.append(proxy)
        for i, opening in enumerate(openings,1):
            windows.append(_window(shown, f"window.{wall}.{i}", source, axis, side, opening, plane, evidence, lake, state))
        door = by.get(wall.replace(".entry_wall", ".hinged_door"))
        if door is not None and ".entry_wall" in wall:
            for slot in door.material_slots:
                if slot.material.get("r10_finish_key") == "door_wood":
                    slot.link = "OBJECT"
                    slot.material = _finish("Warm varnished gallery door", "AC6938", .43)
    return windows


def _classroom(by, collection):
    source = by["M201.lectern.top"]
    _,top = _bounds(source)
    podium_z = top[2]
    metal = _finish("Lectern laptop graphite finish", "2A2E30", .39, .30)
    display = _finish("Dark coated display", "212B31", .195)
    polymer = _finish("Keyboard and microphone polymer", "333634", .63)
    aluminium = _existing("steel")
    enamel = _existing("whiteboard")
    marker = _finish("Whiteboard marker cap blue", "3B5994", .39)
    mic = _finish("Microphone mesh dark fabric", "202422", .78)
    laptop = Parts([metal, display, polymer, aluminium])
    laptop.box((5.998,5.24,podium_z),(6.258,5.60,podium_z+.022))
    laptop.add([(6.232,5.242,podium_z+.016),(6.249,5.242,podium_z+.016),
                (6.249,5.598,podium_z+.016),(6.232,5.598,podium_z+.016),
                (6.278,5.242,podium_z+.247),(6.290,5.242,podium_z+.247),
                (6.290,5.598,podium_z+.247),(6.278,5.598,podium_z+.247)],
               [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    laptop.add([(6.236,5.259,podium_z+.042),(6.275,5.259,podium_z+.231),
                (6.275,5.580,podium_z+.231),(6.236,5.580,podium_z+.042)],[(3,2,1,0)],1)
    for x in np.linspace(6.095,6.206,5):
        for y in np.linspace(5.266,5.574,13):
            laptop.box((x-.009,y-.008,podium_z+.021),(x+.009,y+.008,podium_z+.024),2)
    laptop.box((6.019,5.367,podium_z+.021),(6.077,5.463,podium_z+.023),1)
    microphone = Parts([polymer,aluminium,mic])
    microphone.rod((6.155,5.758,podium_z),(6.155,5.758,podium_z+.016),.067)
    microphone.rod((6.155,5.758,podium_z+.01),(6.166,5.758,podium_z+.216),.012,1)
    microphone.rod((6.166,5.758,podium_z+.216),(6.102,5.747,podium_z+.278),.011)
    microphone.rod((6.102,5.747,podium_z+.278),(6.051,5.739,podium_z+.306),.024,2)
    tray = Parts([aluminium,enamel,marker,polymer])
    for a,b in ((2.20,3.51),(7.59,8.72)):
        tray.box((5.101,a,15.083),(5.254,b,15.108))
        tray.box((5.243,a,15.105),(5.260,b,15.123))
    tray.rod((5.206,2.63,15.118),(5.206,2.77,15.118),.009,1)
    tray.rod((5.206,2.753,15.118),(5.206,2.78,15.118),.010,2)
    tray.box((5.178,2.96,15.108),(5.224,3.058,15.129),3)
    return [
        _new(collection,"M201.laptop",laptop,source,"equipment",CLASS,room="M201"),
        _new(collection,"M201.lectern_microphone",microphone,source,"equipment",CLASS,room="M201"),
        _new(collection,"M201.whiteboard_trays",tray,by["M201.presentation_wall"],"equipment",CLASS,room="M201"),
    ]


def refine(objects_by_part):
    """Refine the R10 lake and gallery in the assembled scene using saved source objects."""
    by = {_key(obj): obj for obj in objects_by_part.get("000287", ()) if obj.type == "MESH"}
    if "lake.arc.facade.sign_panel" not in by:
        return {"part": "000287", "new_objects": [], "material_updates": [], "archived": []}
    existing = [obj for obj in bpy.context.scene.objects if obj.get("display_option") == REVISION]
    if existing:
        return {"part": "000287", "already_applied": True,
                "new_objects": [obj.get("component_id") for obj in existing]}
    lake = _make_collection(by["lake.arc.facade.sign_panel"].users_collection[0], "386 · R10 湖侧深化")
    interior = _make_collection(by["M413.entry_wall"].users_collection[0], "386 · R10 内院与课室深化")
    objects = _outside_sign(by, lake)
    lake_objects, changed = _lake_finish(by, lake)
    objects += lake_objects + _court(by, interior, lake) + _classroom(by, interior)
    bpy.context.view_layer.update()
    return {
        "part": "000287",
        "display_option": REVISION,
        "new_objects": [obj["component_id"] for obj in objects],
        "material_updates": changed,
        "archived": {code: obj["r10_display_successor"] for code,obj in by.items() if obj.get("r10_display_successor")},
    }

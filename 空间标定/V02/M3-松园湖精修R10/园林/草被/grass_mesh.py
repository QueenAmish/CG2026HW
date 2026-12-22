"""Closed, rolled leaf blades and low-cost instancing for the Songyuan grass cover."""

from functools import lru_cache
from math import cos, hypot, pi, sin, tau
from random import Random

import bpy
from mathutils import Quaternion, Vector
import numpy as np


FORMS = {
    "lawn": (8, (.052, .089), (.0034, .0067), (5, 7), .48, .0090),
    "shade": (7, (.055, .093), (.0037, .0074), (5, 8), .63, .0120),
    "shore": (7, (.095, .156), (.0054, .0112), (5, 8), .62, .0190),
    "crevice": (6, (.050, .091), (.0036, .0066), (4, 6), .31, .0075),
    "road": (7, (.046, .084), (.0035, .0061), (4, 7), .56, .0115),
}


def linear(s):
    def convert(v):
        a = int(v, 16) / 255.
        return a / 12.92 if a < .04045 else ((a + .055) / 1.055) ** 2.4

    return tuple(convert(s[i:i + 2]) for i in (0, 2, 4)) + (1.0,)


def leaf_material(name, colors, roughness, damp):
    material = bpy.data.materials.new("R10 草被 · " + name)
    material.diffuse_color = linear(colors[1])
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get("Principled BSDF")
    output = nodes.get("Material Output")
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Specular IOR Level"].default_value = .20
    shader.inputs["Coat Weight"].default_value = .06 if damp else .022
    shader.inputs["Coat Roughness"].default_value = .61

    along = nodes.new("ShaderNodeAttribute")
    along.attribute_name = "blade_lon"
    along.location = (-630, 120)
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-395, 115)
    first, last = ramp.color_ramp.elements
    first.position, first.color = .02, linear(colors[0])
    last.position, last.color = .99, linear(colors[2])
    ramp.color_ramp.elements.new(.54).color = linear(colors[1])
    links.new(along.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])

    translucent = nodes.new("ShaderNodeBsdfTranslucent")
    translucent.location = (-15, -85)
    links.new(ramp.outputs["Color"], translucent.inputs["Color"])
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = .09 if damp else .18
    mix.location = (250, 125)
    links.new(shader.outputs["BSDF"], mix.inputs[1])
    links.new(translucent.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    return material


def foliage_materials():
    return [leaf_material(name, colors, roughness, wet) for name, colors, roughness, wet in (
        ("短草 · 日照草绿", ("3f522e", "688247", "819950"), .73, False),
        ("短草 · 阴生橄榄", ("3a4d2d", "627943", "768e4d"), .74, False),
        ("短草 · 时令浅尖", ("4a592f", "7d8844", "a2a75e"), .76, False),
        ("短草 · 干尖旧叶", ("535332", "838049", "a79964"), .79, False),
        ("岸草 · 有光深叶", ("33472b", "537543", "77914e"), .57, True),
        ("岸草 · 湿阴叶", ("293c2b", "486541", "678453"), .60, True),
        ("岸草 · 茎节淡尖", ("4b592e", "74834d", "a0a76b"), .65, True),
    )]


def make_blade(vertices, faces, along, slots, base, azimuth, height, spread, width, roll, curl, slot):
    axis = Vector((cos(azimuth), sin(azimuth), 0.0))
    side = Vector((-sin(azimuth), cos(azimuth), 0.0))
    offset = len(vertices)
    steps = ((0., .50), (.26, 1.), (.57, .83), (.82, .58), (1., .11))
    for t, shape in steps:
        rise = height * (1.17 * t - .27 * t**3)
        sweep = spread * t**1.61
        p = Vector(base) + axis * sweep + side * (curl * sin(pi * t)) + Vector((0., 0., rise))
        aim = (axis * (1.61 * spread * t**.61) + side * (curl * pi * cos(pi * t))
               + Vector((0., 0., height * (1.17 - .81 * t**2)))).normalized()
        cross = aim.cross(axis).normalized()
        twist = Quaternion(aim, roll * (t + .18 * sin(pi * t)))
        cross = twist @ cross
        rib = aim.cross(cross).normalized()
        w, thick = width * shape / 2., width * shape * .09
        vertices.extend([tuple(p - cross * w), tuple(p - rib * thick), tuple(p + cross * w), tuple(p + rib * thick)])
        along.extend((t,) * 4)
    local = [(3, 2, 1, 0)]
    local.extend((i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j)
                 for i in range(0, 16, 4) for j in range(4))
    local.append((16, 17, 18, 19))
    faces.extend(tuple(offset + p for p in face) for face in local)
    slots.extend((slot,) * len(local))


@lru_cache(maxsize=None)
def blade_sheet(kind, variant):
    _, h, w, blades, lean, base_radius = FORMS[kind]
    shade = {"lawn": (.50, .29, .17, .04, 0, 0, 0), "shade": (.29, .55, .13, .03, 0, 0, 0),
             "road": (.45, .27, .22, .06, 0, 0, 0), "shore": (0, 0, 0, .04, .41, .45, .10),
             "crevice": (0, 0, 0, .07, .45, .35, .13)}[kind]
    seed = sum(ord(x) for x in kind) * 311 + variant * 731
    rng = Random(seed)
    vertices, faces, along, slots = [], [], [], []
    count = rng.randint(*blades)
    azimuth = rng.uniform(0., tau)
    for j in range(count):
        a = azimuth + j * tau / count + rng.uniform(-.66, .66)
        r = base_radius * rng.uniform(.24, 1.)
        base = (r * cos(a + .23), r * sin(a + .23), 0.)
        height = rng.uniform(*h) * (.66 if j >= count - 2 else 1.)
        sweep = height * lean * rng.uniform(.58, 1.53)
        roll = rng.uniform(-1.28, 1.28)
        slot = rng.choices(range(len(shade)), shade)[0]
        make_blade(vertices, faces, along, slots, base, a, height, sweep, rng.uniform(*w), roll,
                   rng.uniform(-.16, .16) * height, slot)
    xy = float(max(hypot(x, y) for x, y, z in vertices))
    z = float(max(v[2] for v in vertices))
    return vertices, faces, along, slots, count, xy, z


def prototype(kind, variant, mats):
    vertices, faces, along, slots, count, xy, z = blade_sheet(kind, variant)
    name = f"R10.GC.{kind}.{variant:02d}"
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    if mesh.validate(verbose=False):
        raise ValueError(f"Invalid grass prototype {name}")
    for mat in mats:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", slots)
    mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
    mesh.attributes.new("blade_lon", "FLOAT", "POINT").data.foreach_set("value", along)
    obj = bpy.data.objects.new(name, mesh)
    obj["component_id"] = name
    obj["actual_blades"] = count
    obj["horizontal_radius_m"] = xy
    obj["height_m"] = z
    # Check each edge has exactly two incident polygons before making it an instance source.
    ends = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("edge_index", ends)
    if not np.all(np.bincount(ends, minlength=len(mesh.edges)) == 2):
        raise ValueError(f"Open grass blade in {name}")
    return obj, {"id": name, "count": count, "horizontal_radius_m": xy, "height_m": z, "faces": len(mesh.polygons)}


def prototypes_and_nodes():
    materials = foliage_materials()
    groups = {}
    manifest = {}
    for kind, params in FORMS.items():
        source = bpy.data.collections.new("R10 草被原型 · " + kind)
        source["usage"] = "Editable dependencies for Geometry Nodes instances"
        rows = []
        for j in range(params[0]):
            obj, row = prototype(kind, j, materials)
            source.objects.link(obj)
            rows.append(row)
        manifest[kind] = rows

        group = bpy.data.node_groups.new("R10 草被 · " + kind, "GeometryNodeTree")
        group.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        nodes, links = group.nodes, group.links
        inp = nodes.new("NodeGroupInput")
        inp.location = (-550, 200)
        out = nodes.new("NodeGroupOutput")
        out.location = (440, 170)
        bank = nodes.new("GeometryNodeCollectionInfo")
        bank.location = (-535, 20)
        bank.inputs["Collection"].default_value = source
        bank.inputs["Separate Children"].default_value = True
        bank.inputs["Reset Children"].default_value = True
        instancer = nodes.new("GeometryNodeInstanceOnPoints")
        instancer.location = (210, 170)
        instancer.inputs["Pick Instance"].default_value = True
        links.new(inp.outputs["Geometry"], instancer.inputs["Points"])
        links.new(bank.outputs["Instances"], instancer.inputs["Instance"])
        for attr_name, datatype, socket, row in (("gc_variant", "INT", "Instance Index", -190),
                                                ("gc_angles", "FLOAT_VECTOR", "Rotation", -340),
                                                ("gc_scale", "FLOAT_VECTOR", "Scale", -490),
                                                ("gc_keep", "BOOLEAN", "Selection", -640)):
            attr = nodes.new("GeometryNodeInputNamedAttribute")
            attr.location = (-525, row)
            attr.data_type = datatype
            attr.inputs["Name"].default_value = attr_name
            output = attr.outputs["Attribute"]
            if socket == "Rotation":
                rotate = nodes.new("FunctionNodeEulerToRotation")
                rotate.location = (-265, row)
                links.new(output, rotate.inputs[0])
                output = rotate.outputs[0]
            links.new(output, instancer.inputs[socket])
        links.new(instancer.outputs["Instances"], out.inputs[0])
        groups[kind] = group
    return groups, manifest


def points_object(name, parent, group, xyz, variants, angles, scale, codes, source_faces, embed):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(xyz.tolist(), [], [])
    mesh.update()
    for key, datatype, channel, values in (
        ("gc_variant", "INT", "value", variants), ("gc_angles", "FLOAT_VECTOR", "vector", angles),
        ("gc_scale", "FLOAT_VECTOR", "vector", scale), ("gc_surface_code", "INT", "value", codes),
        ("gc_saved_face", "INT", "value", source_faces),
        ("gc_root_embed_m", "FLOAT", "value", embed), ("gc_keep", "BOOLEAN", "value", np.ones(len(xyz), dtype=bool)),
    ):
        attr = mesh.attributes.new(key, datatype, "POINT")
        attr.data.foreach_set(channel, np.ascontiguousarray(values).ravel())
    obj = bpy.data.objects.new(name, mesh)
    parent.objects.link(obj)
    obj.modifiers.new("真实卷曲叶簇实例", "NODES").node_group = group
    return obj

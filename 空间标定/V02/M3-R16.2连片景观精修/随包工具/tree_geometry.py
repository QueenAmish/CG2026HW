"""Editable woody axes, tapered roots and instanced meshes of leafy shoots."""

from dataclasses import dataclass
from math import cos, pi, sin, sqrt, tau
import random

import bpy
from mathutils import Vector


UP = Vector((0, 0, 1))
GOLDEN = pi * (3 - sqrt(5))


@dataclass(frozen=True)
class Habit:
    bark: str
    green: tuple
    leaf_length: float
    leaf_width: float
    branch_count: int
    first_fork: float
    branch_length: float
    twig_density: int
    shoot_scale: float
    height_profile: float


HABITS = {
    "fig": Habit("fig", (.036, .106, .025), .092, .038, 10, .29, .88, 6, 1.04, .65),
    "camphor": Habit("rough", (.046, .122, .025), .115, .044, 11, .36, .78, 6, 1.05, .78),
    "smooth": Habit("smooth", (.052, .140, .037), .125, .036, 10, .38, .76, 5, 1.03, .75),
    "open": Habit("smooth", (.049, .143, .027), .087, .033, 9, .35, .81, 5, .95, .70),
    "tiered": Habit("rough", (.073, .162, .031), .084, .033, 9, .32, .83, 4, .89, .72),
    "small": Habit("fig", (.044, .124, .023), .074, .029, 8, .28, .84, 5, .67, .66),
    "hedge": Habit("fig", (.066, .156, .024), .049, .020, 10, .10, .89, 5, .38, .51),
    "dark_hedge": Habit("fig", (.069, .068, .041), .041, .018, 10, .10, .91, 5, .33, .48),
    "fan": Habit("palm", (.071, .148, .042), .64, .04, 0, 0, 0, 0, 0, 0),
}


class Geometry:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.slots = []
        self.tones = []
        self.smooth = []

    def vertex(self, xyz):
        self.verts.append(tuple(xyz))
        return len(self.verts) - 1

    def face(self, indices, slot=0, tone=.5, smooth=True):
        self.faces.append(tuple(indices))
        self.slots.append(slot)
        self.tones.append(tone)
        self.smooth.append(smooth)

    def tube(self, points, radii, sides, rng, slot=0, ridges=.07):
        phase = rng.uniform(0, tau)
        lobes = [rng.uniform(-.5, .5) for _ in range(sides)]
        rows = []
        axis = None
        for i, (p, r) in enumerate(zip(points, radii)):
            tangent = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
            if axis is None or abs(axis.dot(tangent)) > .92:
                against = UP if abs(tangent.z) < .88 else Vector((1, 0, 0))
                axis = tangent.cross(against).normalized()
            axis = (axis - tangent * axis.dot(tangent)).normalized()
            other = tangent.cross(axis).normalized()
            loop = []
            for j, lobe in enumerate(lobes):
                angle = tau * j / sides
                uneven = 1 + ridges * (lobe + .70 * sin(3 * angle + phase + .3 * i))
                loop.append(self.vertex(p + (axis * cos(angle) + other * sin(angle)) * r * uneven))
            rows.append(loop)
        self.face(reversed(rows[0]), slot, smooth=False)
        for a, b in zip(rows, rows[1:]):
            for j in range(sides):
                k = (j + 1) % sides
                self.face((a[j], a[k], b[k], b[j]), slot)
        self.face(rows[-1], slot, smooth=False)

    def blade(self, base, direction, length, width, rng, tone, upper=1, lower=2, roll=.6):
        d = direction.normalized()
        across = d.cross(UP)
        if across.length < .04:
            across = d.cross(Vector((0, 1, 0)))
        across.normalize()
        normal = across.cross(d).normalized()
        bank = rng.uniform(-roll, roll)
        across, normal = across * cos(bank) + normal * sin(bank), normal * cos(bank) - across * sin(bank)
        curvature = rng.uniform(.045, .22)
        top = []
        bottom = []
        for t, w in [(0, .022), (.22, .74), (.54, 1.0), (.82, .60), (1, .014)]:
            center = base + d * (t * length) + normal * (sin(pi * t) * length * curvature - t ** 3 * length * .09)
            half = width * w * .5
            keel = half * (.18 + .18 * t)
            twist = width * sin(pi * t) * .07
            upper_row = [center - across * half - normal * (keel + twist), center,
                         center + across * half - normal * (keel - twist)]
            top.append([self.vertex(p + normal * length * .004) for p in upper_row])
            bottom.append([self.vertex(p - normal * length * .004) for p in upper_row])
        for a, b, c, e in zip(top, top[1:], bottom, bottom[1:]):
            for j in (0, 1):
                self.face((a[j], a[j + 1], b[j + 1], b[j]), upper, tone)
                self.face((c[j], e[j], e[j + 1], c[j + 1]), lower, tone)
            self.face((c[0], a[0], b[0], e[0]), lower, tone)
            self.face((a[2], c[2], e[2], b[2]), lower, tone)
        for j in (0, 1):
            self.face((bottom[0][j], bottom[0][j + 1], top[0][j + 1], top[0][j]), lower, tone)
            self.face((top[-1][j], top[-1][j + 1], bottom[-1][j + 1], bottom[-1][j]), lower, tone)

    def mesh(self, name, materials, with_tone=False):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        for material in materials:
            mesh.materials.append(material)
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        if with_tone:
            attribute = mesh.attributes.new("leaf_tone", "FLOAT", "FACE")
            attribute.data.foreach_set("value", self.tones)
        mesh.update()
        return mesh


def ramp(nodes, colors, positions=None):
    node = nodes.new("ShaderNodeValToRGB")
    if positions is None:
        positions = [0, 1]
    stops = node.color_ramp.elements
    for i, (position, color) in enumerate(zip(positions, colors)):
        stop = stops[i] if i < 2 else stops.new(position)
        stop.position = position
        stop.color = (*color, 1)
    return node


def bark_material(kind):
    profiles = {
        "fig": ((.066, .058, .044), (.145, .132, .101), (.255, .232, .181), .024),
        "rough": ((.051, .031, .021), (.105, .073, .046), (.185, .134, .084), .039),
        "smooth": ((.113, .092, .067), (.221, .201, .155), (.371, .356, .298), .011),
        "palm": ((.085, .054, .035), (.188, .137, .093), (.282, .226, .153), .025),
    }
    shade, middle, light, relief = profiles[kind]
    name = f"R10 · bark {kind}"
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*middle, 1)
    mat.use_nodes = True
    nt = mat.node_tree
    n = nt.nodes
    link = nt.links.new
    bsdf = n.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = .86
    tex = n.new("ShaderNodeTexCoord")
    scale = n.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (2.4, 2.4, .29) if kind != "palm" else (2.0, 2.0, .90)
    link(tex.outputs["Object"], scale.inputs[0])
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.8
    noise.inputs["Detail"].default_value = 4.1
    noise.inputs["Roughness"].default_value = .72
    link(scale.outputs["Vector"], noise.inputs["Vector"])
    creases = n.new("ShaderNodeTexVoronoi")
    creases.feature = "DISTANCE_TO_EDGE"
    creases.inputs["Scale"].default_value = 4.5
    link(scale.outputs["Vector"], creases.inputs["Vector"])
    grain = n.new("ShaderNodeMath")
    grain.operation = "MULTIPLY_ADD"
    grain.inputs[1].default_value = .59 if kind == "rough" else .42
    link(creases.outputs["Distance"], grain.inputs[0])
    link(noise.outputs["Fac"], grain.inputs[2])
    coloring = ramp(n, [shade, middle, light], [.18, .58, .85])
    link(grain.outputs[0], coloring.inputs["Fac"])
    moss = ramp(n, [(.146, .172, .061), middle], [.25, .71])
    fleck = n.new("ShaderNodeTexNoise")
    fleck.inputs["Scale"].default_value = 2.2
    fleck.inputs["Detail"].default_value = 3.8
    link(tex.outputs["Object"], fleck.inputs["Vector"])
    link(fleck.outputs["Fac"], moss.inputs["Fac"])
    axis = n.new("ShaderNodeSeparateXYZ")
    link(tex.outputs["Object"], axis.inputs["Vector"])
    damp = n.new("ShaderNodeMapRange")
    damp.inputs["From Min"].default_value = .05
    damp.inputs["From Max"].default_value = 2.8
    damp.inputs["To Min"].default_value = .59 if kind == "fig" else .26
    damp.inputs["To Max"].default_value = .02
    link(axis.outputs["Z"], damp.inputs["Value"])
    tint = n.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.label = "Moss near the root crown"
    link(damp.outputs["Result"], tint.inputs[0])
    link(coloring.outputs["Color"], tint.inputs[1])
    link(moss.outputs["Color"], tint.inputs[2])
    link(tint.outputs[0], bsdf.inputs["Base Color"])
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .40
    bump.inputs["Distance"].default_value = relief
    link(grain.outputs[0], bump.inputs["Height"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def leaf_material(name, hue, underside=False):
    label = f"R10 · {name} {'abaxial' if underside else 'adaxial'}"
    m = bpy.data.materials.get(label)
    if m is not None:
        return m
    m = bpy.data.materials.new(label)
    base = tuple(w * f for w, f in zip(hue, (1.27, 1.12, 1.43) if underside else (1, 1, 1)))
    m.diffuse_color = (*base, 1)
    m.use_nodes = True
    nt = m.node_tree
    n = nt.nodes
    link = nt.links.new
    bsdf = n.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = .69 if underside else .50
    bsdf.inputs["Specular IOR Level"].default_value = .28
    bsdf.inputs["Coat Weight"].default_value = .02 if underside else .09
    shade = tuple(x * q for x, q in zip(base, (.53, .63, .62)))
    lit = tuple(x * q for x, q in zip(base, (1.9, 1.53, 1.15)))
    tones = ramp(n, [shade, base, lit], [.11, .51, .93])
    attribute = n.new("ShaderNodeAttribute")
    attribute.attribute_name = "leaf_tone"
    link(attribute.outputs["Fac"], tones.inputs["Fac"])
    link(tones.outputs["Color"], bsdf.inputs["Base Color"])
    scatter = n.new("ShaderNodeBsdfTranslucent")
    scatter.label = "Diffuse transmission through leaf tissue"
    link(tones.outputs["Color"], scatter.inputs["Color"])
    mix = n.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = .30 if underside else .23
    link(bsdf.outputs[0], mix.inputs[1])
    link(scatter.outputs[0], mix.inputs[2])
    link(mix.outputs[0], n.get("Material Output").inputs["Surface"])
    return m


def wood_path(start, end, bend, arch, direction, steps=6):
    out = []
    for i in range(steps + 1):
        t = i / steps
        drift = sin(t * pi)
        out.append(start.lerp(end, t) + direction * (bend * drift) + UP * (arch * drift))
    return out


def point_on(points, f):
    span = f * (len(points) - 1)
    i = min(int(span), len(points) - 2)
    return points[i].lerp(points[i + 1], span - i)


def horizontal(a):
    return Vector((cos(a), sin(a), 0))


def shoot_mesh(name, habit, variant, mats):
    rng = random.Random(34019 + variant * 45629 + habit.branch_count * 1609 + int(habit.green[1] * 10000))
    g = Geometry()
    full = rng.uniform(.55, .92)
    main = [Vector((full * t, .06 * sin(t * pi * 1.3), .09 * t + .03 * sin(t * pi))) for t in (0, .24, .48, .74, 1)]
    g.tube(main, [.009, .0069, .0051, .0029, .0014], 4, rng, ridges=.02)
    for i in range(9 + variant % 3):
        f = .15 + .8 * (i + rng.uniform(0, .43)) / (9 + variant % 3)
        attach = point_on(main, f)
        skew = 1 if i % 2 else -1
        side = Vector((.51, skew * rng.uniform(.54, .91), rng.uniform(-.52, .59))).normalized()
        tip = attach + side * (rng.uniform(.17, .32) * (.77 + .35 * sin(pi * f)))
        twig = wood_path(attach, tip, rng.uniform(-.06, .06), rng.uniform(-.025, .035), UP.cross(side).normalized(), 3)
        g.tube(twig, [.0042, .0034, .0022, .00082], 4, rng, ridges=.03)
        for j in range(11):
            t = .14 + .84 * (j + rng.uniform(0, .49)) / 11
            anchor = point_on(twig, t)
            leaf_side = side.cross(UP).normalized() * (1 if j % 2 else -1)
            leaf_dir = (side * rng.uniform(.26, .78) + leaf_side * rng.uniform(.36, .94) + UP * rng.uniform(-.55, .56)).normalized()
            petiole = rng.uniform(.006, .017)
            bottom = anchor + leaf_dir * petiole
            g.tube([anchor, bottom], [.0011, .00066], 3, rng)
            g.blade(bottom, leaf_dir, habit.leaf_length * rng.uniform(.62, 1.23),
                    habit.leaf_width * rng.uniform(.67, 1.17), rng, rng.betavariate(2.3, 2.4))
    return g.mesh(name, mats, with_tone=True)


def make_shoots(kind, mesh_builder=shoot_mesh, prefix="R10"):
    habit = HABITS[kind]
    materials = [bark_material(habit.bark), leaf_material(kind, habit.green),
                 leaf_material(kind, habit.green, underside=True)]
    source = bpy.data.collections.new(f"{prefix} · {kind} edit shoot meshes")
    source["purpose"] = "Dependency only. The geometry node group places these at branch tips."
    for variant in range(5):
        name = f"{prefix} {kind} shoot {variant:02d}"
        obj = bpy.data.objects.new(name, mesh_builder(name, habit, variant, materials))
        source.objects.link(obj)
    group = bpy.data.node_groups.new(f"{prefix} · {kind} leafy shoot instancing", "GeometryNodeTree")
    group.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = group.nodes
    link = group.links.new
    node_in = n.new("NodeGroupInput")
    node_out = n.new("NodeGroupOutput")
    node_in.location = (-650, 300)
    node_out.location = (270, 300)
    prototypes = n.new("GeometryNodeCollectionInfo")
    prototypes.inputs["Collection"].default_value = source
    prototypes.inputs["Separate Children"].default_value = True
    prototypes.inputs["Reset Children"].default_value = True
    prototypes.location = (-650, 90)
    instances = n.new("GeometryNodeInstanceOnPoints")
    instances.inputs["Pick Instance"].default_value = True
    instances.location = (45, 300)
    link(node_in.outputs["Geometry"], instances.inputs["Points"])
    link(prototypes.outputs["Instances"], instances.inputs["Instance"])
    for key, datatype, target, pos in [
        ("shoot_variant", "INT", "Instance Index", -95),
        ("shoot_scale", "FLOAT_VECTOR", "Scale", -260),
        ("shoot_angles", "FLOAT_VECTOR", "Rotation", -420),
    ]:
        attr = n.new("GeometryNodeInputNamedAttribute")
        attr.data_type = datatype
        attr.inputs["Name"].default_value = key
        attr.location = (-645, pos)
        output = attr.outputs["Attribute"]
        if target == "Rotation":
            convert = n.new("FunctionNodeEulerToRotation")
            convert.location = (-360, pos)
            link(output, convert.inputs[0])
            output = convert.outputs[0]
        link(output, instances.inputs[target])
    link(instances.outputs["Instances"], node_out.inputs[0])
    return group


def shoots_on_points(label, points, group):
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata([tuple(a[0]) for a in points], [], [])
    for key, dtype, field, index in [
        ("shoot_variant", "INT", "value", 1),
        ("shoot_scale", "FLOAT_VECTOR", "vector", 2),
        ("shoot_angles", "FLOAT_VECTOR", "vector", 3),
    ]:
        values = [p[index] for p in points]
        if field == "vector":
            values = [axis for valueset in values for axis in valueset]
        mesh.attributes.new(key, dtype, "POINT").data.foreach_set(field, values)
    obj = bpy.data.objects.new(label, mesh)
    modifier = obj.modifiers.new("Leafy shoots at the distal branches", "NODES")
    modifier.node_group = group
    return obj

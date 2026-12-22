"""Editable, closed garden meshes and project-scale procedural materials."""

from math import cos, pi, sin

import bpy
from mathutils import Vector


def linear_hex(s):
    def channel(v):
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4

    return tuple(channel(int(s[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def ramp(nodes, first, second):
    node = nodes.new("ShaderNodeValToRGB")
    node.color_ramp.elements[0].position = .13
    node.color_ramp.elements[0].color = linear_hex(first)
    node.color_ramp.elements[1].position = .87
    node.color_ramp.elements[1].color = linear_hex(second)
    return node


def noise(nodes, links, vector, scale, detail=2.4, rough=.66):
    node = nodes.new("ShaderNodeTexNoise")
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    node.inputs["Roughness"].default_value = rough
    links.new(vector, node.inputs["Vector"])
    return node.outputs["Fac"]


def material(name, shades, roughness, pattern=None, coat=0.0, metallic=0.0, subsurface=0.0):
    mat = bpy.data.materials.new("R10 园林 · " + name)
    mat.diffuse_color = linear_hex(shades[1])
    mat.use_nodes = True
    tree = mat.node_tree
    nodes, links = tree.nodes, tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = .285
    bsdf.inputs["Subsurface Weight"].default_value = subsurface
    bsdf.inputs["Subsurface Scale"].default_value = .014
    if pattern is None:
        return mat

    coord = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    color_scale, bump_scale, relief, anisotropy = pattern
    if anisotropy:
        vector = nodes.new("ShaderNodeVectorMath")
        vector.operation = "MULTIPLY"
        vector.inputs[1].default_value = anisotropy
        links.new(coord, vector.inputs[0])
        coord = vector.outputs["Vector"]
    primary = noise(nodes, links, coord, color_scale, 3.3)
    contrast = ramp(nodes, *shades)
    links.new(primary, contrast.inputs["Fac"])
    links.new(contrast.outputs["Color"], bsdf.inputs["Base Color"])

    micro = noise(nodes, links, coord, bump_scale)
    rough = nodes.new("ShaderNodeMapRange")
    rough.clamp = True
    rough.inputs["To Min"].default_value = max(.09, roughness - .11)
    rough.inputs["To Max"].default_value = min(.98, roughness + .12)
    links.new(micro, rough.inputs["Value"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .48
    bump.inputs["Distance"].default_value = relief
    links.new(micro, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def pebble_surface():
    mat = material("水洗细石露骨料", ("666050", "c3b899"), .82, (8, 810, .0017, None))
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    coords = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 93.0
    vor.inputs["Randomness"].default_value = .92
    links.new(coords, vor.inputs["Vector"])
    grains = ramp(nodes, "564737", "dfd1b9")
    links.new(vor.outputs["Color"], grains.inputs["Fac"])
    grout_mask = nodes.new("ShaderNodeValToRGB")
    grout_mask.color_ramp.elements[0].position = .22
    grout_mask.color_ramp.elements[0].color = (1, 1, 1, 1)
    grout_mask.color_ramp.elements[1].position = .58
    grout_mask.color_ramp.elements[1].color = (0, 0, 0, 1)
    links.new(vor.outputs["Distance"], grout_mask.inputs["Fac"])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = linear_hex("a49983")
    links.new(grout_mask.outputs["Color"], mix.inputs["Fac"])
    links.new(grains.outputs["Color"], mix.inputs[2])
    links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    relief = nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = .33
    relief.inputs["Distance"].default_value = .007
    links.new(grout_mask.outputs["Color"], relief.inputs["Height"])
    links.new(nodes.get("Bump").outputs["Normal"], relief.inputs["Normal"])
    links.new(relief.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def garden_palette():
    stone = (11, 244, .0031, None)
    wet_stone = (9, 203, .0051, None)
    timber = (5.6, 49, .0031, (10.0, 10.0, .22))
    seat = (5.8, 75, .0019, (.24, 7.0, 8.0))
    ceramic = (13, 165, .0015, None)
    vegetation = (16, 185, .00043, (4.0, 4.0, 1.0))
    return {
        "mortar": material("灰泥缝", ("625849", "8f8675"), .9, (15, 260, .0028, None)),
        "stone_a": material("岚灰花岗岩", ("7b8176", "b7b9a9"), .83, stone),
        "stone_b": material("暖灰花岗岩", ("85796b", "b4ac99"), .82, stone),
        "stone_c": material("荫灰花岗岩", ("68776e", "a5ac9d"), .83, stone),
        "stone_d": material("浅赭砌石", ("7d7262", "a59f87"), .85, stone),
        "cap": material("浅灰细凿栏顶石", ("acafa3", "d4d0bf"), .76, (18, 390, .0020, None)),
        "stone_wet": material("含湿苔痕石脚", ("4a5243", "778272"), .70, wet_stone),
        "stone_dark": material("深灰排水围框", ("55595a", "82817a"), .82, stone),
        "plinth": material("浅赭石鼓与亭地板", ("9a8274", "c1a693"), .76, stone),
        "pebble": pebble_surface(),
        "timber": material("朱棕户外柱漆", ("4b211a", "895646"), .59, timber, .11),
        "timber_dark": material("遮蔽处朱棕木构", ("392019", "624238"), .65, timber, .07),
        "seat": material("老化油木座面", ("634535", "8c6951"), .66, seat),
        "glaze_0": material("釉瓦 · 墨绿", ("1d3e31", "426d48"), .39, ceramic, .31),
        "glaze_1": material("釉瓦 · 竹青", ("305740", "5b8059"), .36, ceramic, .34),
        "glaze_2": material("釉瓦 · 暗青", ("234636", "4e724d"), .43, ceramic, .25),
        "glaze_3": material("釉瓦 · 水绿风化", ("3b5d42", "6d9064"), .43, ceramic, .23),
        "glaze_base": material("瓦下青灰座浆", ("2e443c", "5a6d58"), .73, ceramic),
        "metal": material("杆身银灰喷涂", ("8c9087", "b4b9ae"), .46, (24, 335, .0007, None), .17, .58),
        "iron": material("湿润铸铁", ("323939", "57584e"), .61, (24, 311, .0014, None), .09, .70),
        "lens": material("灯罩磨砂透片", ("afa998", "ebe4cd"), .36, (15, 390, .0004, None), .22),
        "soil": material("林下湿土与旧叶碎", ("493c29", "766550"), .92, (18, 260, .0059, None)),
        "short_0": material("草 · 中绿", ("58683a", "7f9156"), .75, vegetation, .04, subsurface=.12),
        "short_1": material("草 · 稍深阴绿", ("3e5430", "697e45"), .72, vegetation, .05, subsurface=.11),
        "short_2": material("草 · 黄绿叶梢", ("696d3e", "9fa970"), .76, vegetation, .03, subsurface=.14),
        "short_3": material("草 · 枯浅叶", ("766140", "a59765"), .81, vegetation, .02, subsurface=.08),
        "blade_0": material("岸草 · 有光叶片", ("3e542e", "799753"), .52, vegetation, .17, subsurface=.15),
        "blade_1": material("岸草 · 湿阴叶片", ("273f2d", "5f7a45"), .54, vegetation, .13, subsurface=.15),
        "blade_2": material("岸草 · 旧叶稍黄", ("656338", "a39b5e"), .67, vegetation, .06, subsurface=.12),
    }


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def counterclockwise(points):
    pairs = zip(points, (*points[1:], points[0]), strict=True)
    return sum(cross2(a, b) for a, b in pairs) > 0


class Mesh:
    """Accumulate separate closed construction pieces into one editable datablock."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.face_material = []
        self.smooth = []

    def add(self, vertices, faces, mat, smooth=False):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(offset + index for index in face) for face in faces)
        self.face_material.extend([mat] * len(faces))
        self.smooth.extend([smooth] * len(faces))

    def rings(self, loops, mat, smooth=False):
        count = len(loops[0])
        faces = [tuple(reversed(range(count)))]
        for layer in range(len(loops) - 1):
            a, b = layer * count, (layer + 1) * count
            faces.extend((a + j, a + (j + 1) % count, b + (j + 1) % count, b + j) for j in range(count))
        start = (len(loops) - 1) * count
        faces.append(tuple(start + j for j in range(count)))
        self.add([p for loop in loops for p in loop], faces, mat, smooth)

    def prism(self, outline, lo, hi, mat):
        count = len(outline)
        bottom = [lo] * count if isinstance(lo, (int, float)) else list(lo)
        top = [hi] * count if isinstance(hi, (int, float)) else list(hi)
        if not counterclockwise(outline):
            outline, bottom, top = outline[::-1], bottom[::-1], top[::-1]
        self.rings([[(p[0], p[1], z) for p, z in zip(outline, levels, strict=True)]
                    for levels in (bottom, top)], mat)

    def chamfered_box(self, center, dimensions, tangent, mat, chamfer=.005):
        cx, cy, cz = center
        half_x, half_y, half_z = (v / 2 for v in dimensions)
        tx, ty = tangent
        cut = min(chamfer, .35 * min(half_x, half_y, half_z))

        def corners(hx, hy, z):
            profile = [(-hx + cut, -hy), (hx - cut, -hy), (hx, -hy + cut), (hx, hy - cut),
                       (hx - cut, hy), (-hx + cut, hy), (-hx, hy - cut), (-hx, -hy + cut)]
            return [(cx + tx * a - ty * b, cy + ty * a + tx * b, z) for a, b in profile]

        self.rings([corners(half_x - cut, half_y - cut, cz - half_z),
                    corners(half_x, half_y, cz - half_z + cut),
                    corners(half_x, half_y, cz + half_z - cut),
                    corners(half_x - cut, half_y - cut, cz + half_z)], mat)

    def lathe(self, xy, profile, mat, count=12):
        self.rings([[(xy[0] + r * cos(j * 2 * pi / count), xy[1] + r * sin(j * 2 * pi / count), z)
                     for j in range(count)] for z, r in profile], mat, True)

    def tube(self, points, radii, mat, count=8):
        vectors = [Vector(p) for p in points]
        loops = []
        for j, (p, radius) in enumerate(zip(vectors, radii, strict=True)):
            direction = (vectors[min(len(vectors) - 1, j + 1)] - vectors[max(0, j - 1)]).normalized()
            reference = Vector((0, 0, 1)) if abs(direction.z) < .92 else Vector((0, 1, 0))
            u = direction.cross(reference).normalized()
            v = direction.cross(u).normalized()
            loops.append([tuple(p + radius * (u * cos(2 * pi * i / count) + v * sin(2 * pi * i / count)))
                          for i in range(count)])
        self.rings(loops, mat, True)

    def solid_plate(self, points, faces, depth, mat, *, bottom=None):
        """Extrude the edges of an oriented, possibly curved top patch."""
        count = len(points)
        unmatched = {}
        for face in faces:
            for a, b in zip(face, (*face[1:], face[0]), strict=True):
                if (b, a) in unmatched:
                    del unmatched[(b, a)]
                else:
                    unmatched[(a, b)] = None
        side = [(b, a, a + count, b + count) for a, b in unmatched]
        reverse_faces = [tuple(index + count for index in reversed(face)) for face in faces]
        if bottom is None:
            bottom = [(x, y, z - depth) for x, y, z in points]
        self.add([*points, *bottom], [*faces, *side, *reverse_faces], mat)

    def blade(self, start, angle, height, length, width, thickness, curl, mat):
        x, y, z = start
        tx, ty = cos(angle), sin(angle)
        sx, sy = -ty, tx
        loops = []
        for p, factor in ((0, .60), (.27, 1.00), (.61, .84), (.87, .41), (1.0, .056)):
            a = p ** 1.65 * length
            b = sin(p * pi * .83) * curl
            h = height * (p - .29 * p ** 3)
            c = (x + tx * a + sx * b, y + ty * a + sy * b, z + h)
            w, t = width * factor / 2, thickness * factor / 2
            loops.append([(c[0] - sx * w, c[1] - sy * w, c[2]),
                          (c[0], c[1], c[2] - t),
                          (c[0] + sx * w, c[1] + sy * w, c[2]),
                          (c[0], c[1], c[2] + t)])
        self.rings(loops, mat, True)

    def object(self, name, collection, palette):
        if not self.faces:
            raise ValueError(f"Empty mesh {name}")
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        ordered = list(dict.fromkeys(self.face_material))
        for m in ordered:
            mesh.materials.append(palette[m])
        material_indices = {m: i for i, m in enumerate(ordered)}
        mesh.polygons.foreach_set("material_index", [material_indices[m] for m in self.face_material])
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()
        if mesh.validate(verbose=False):
            raise ValueError(f"Blender adjusted invalid mesh data in {name}")
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj

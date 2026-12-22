"""Editable mesh pieces and metre-scaled surface finishes for R16.2 props."""

from math import cos, pi, sin, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


PALETTE = {
    # Base colour is scene linear. Wear input comes from the individual mesh faces.
    "wood_a": ("户外木条 · 陈油棕", (.233, .109, .044), .49, 0., (.8, 37., 49.), .0014, (.56, .26, .101)),
    "wood_b": ("户外木条 · 浅色端木", (.282, .153, .074), .53, 0., (1.6, 42., 55.), .0014, (.60, .32, .13)),
    "wood_c": ("户外木条 · 微灰侧板", (.174, .096, .062), .55, 0., (1.1, 48., 49.), .0013, (.43, .26, .16)),
    "oak": ("透明漆木边", (.242, .144, .077), .37, 0., (1.3, 45., 45.), .00048, (.50, .36, .22)),
    "granite": ("花岗岩 · 细錾面", (.28, .277, .254), .71, 0., (114., 114., 114.), .00165, (.44, .426, .393)),
    "stone_edge": ("花岗岩 · 湿脚", (.212, .205, .177), .82, 0., (84., 84., 110.), .0019, (.37, .36, .32)),
    "green": ("室外粉末漆 · 深松绿", (.044, .073, .057), .43, .19, (148., 148., 106.), .00035, (.16, .17, .13)),
    "brown": ("室外粉末漆 · 褐灰", (.093, .060, .043), .44, .19, (135., 140., 120.), .00034, (.25, .19, .13)),
    "black": ("磷化金属和深灰漆", (.038, .042, .040), .40, .46, (169., 169., 137.), .00025, (.16, .153, .141)),
    "zinc": ("热镀锌 · 抛光拿握带", (.37, .395, .390), .37, .82, (88., 86., 125.), .00017, (.61, .60, .57)),
    "stainless": ("拉丝不锈钢", (.46, .474, .465), .28, .91, (240., 2.8, 145.), .00010, (.70, .70, .67)),
    "screw": ("铆钉与螺栓磨亮", (.42, .43, .41), .31, .82, (168., 168., 168.), .00016, (.64, .63, .59)),
    "rubber": ("炭黑橡胶", (.017, .016, .0145), .69, 0., (220., 220., 220.), .00044, (.067, .064, .051)),
    "pad": ("PU 肌理脚垫", (.047, .048, .043), .67, 0., (290., 290., 203.), .00022, (.12, .118, .099)),
    "bag": ("哑面 PE 袋", (.033, .040, .038), .58, 0., (176., 176., 51.), .00022, (.08, .091, .087)),
    "paper": ("纸面 · 暖白", (.78, .746, .660), .90, 0., (320., 310., 270.), .00011, (.95, .93, .88)),
    "paper_edge": ("书芯 · 纸页断面", (.609, .56, .467), .85, 0., (150., 138., 780.), .00013, (.79, .74, .638)),
    "ink": ("油墨 · 墨蓝", (.061, .084, .091), .77, 0., (210., 210., 210.), .00006, (.11, .13, .13)),
    "rule": ("油墨 · 行格", (.30, .35, .36), .87, 0., (220., 220., 210.), .00004, (.42, .47, .47)),
    "label": ("铭牌字 · 暖灰反光漆", (.80, .79, .69), .40, .13, (261., 261., 238.), .00012, (.91, .90, .83)),
    "red": ("深胭脂 · 布封面", (.221, .044, .040), .71, 0., (267., 256., 374.), .00034, (.39, .139, .11)),
    "blue": ("深青 · 书布", (.046, .103, .122), .65, 0., (267., 256., 374.), .00030, (.11, .185, .22)),
    "linen": ("麻色 · 资料夹", (.405, .290, .151), .75, 0., (267., 256., 374.), .00030, (.61, .45, .249)),
    "ochre": ("麦色 · 纸封", (.365, .26, .112), .69, 0., (232., 251., 270.), .00025, (.55, .40, .18)),
    "book_green": ("松针绿 · 书布", (.082, .163, .113), .71, 0., (275., 270., 374.), .00030, (.21, .29, .20)),
    "reflector": ("尾反光片", (.39, .040, .020), .30, .09, (330., 330., 330.), .00018, (.73, .12, .04)),
    "blue_paint": ("车架 · 灰湖蓝罩漆", (.059, .186, .214), .30, .31, (135., 146., 165.), .00015, (.15, .34, .37)),
    "cream_paint": ("车架 · 莲灰罩漆", (.48, .50, .442), .33, .27, (130., 146., 164.), .00019, (.64, .65, .59)),
    "screen": ("关屏玻璃", (.025, .038, .052), .23, .08, (312., 299., 253.), .000025, (.084, .108, .131)),
    "ceramic": ("釉陶 · 暖白", (.612, .573, .467), .30, 0., (144., 158., 141.), .00013, (.80, .75, .65)),
}


def material(code):
    label, color, rough, metal, grain, depth, worn = PALETTE[code]
    name = "R16.2 · 生活细节 · " + label
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.)
    mat.use_nodes = True
    mat["finish_basis"] = "原创建模。以米制材质模拟局部使用和介质颗粒。"
    nt = mat.node_tree
    nodes, link = nt.nodes, nt.links.new
    nodes.clear()

    def node(kind, x, y, caption):
        value = nodes.new(kind)
        value.location = (x, y)
        value.label = caption
        return value

    def math_op(operation, x, y, a, b):
        value = node("ShaderNodeMath", x, y, "")
        value.operation = operation
        for i, data in enumerate((a, b)):
            if isinstance(data, (float, int)):
                value.inputs[i].default_value = data
            else:
                link(data, value.inputs[i])
        return value.outputs[0]

    coords = node("ShaderNodeTexCoord", -960, 220, "物体局部米制坐标")
    stretch = node("ShaderNodeVectorMath", -760, 220, "随木长、纸层与拉丝方向")
    stretch.operation = "MULTIPLY"
    stretch.inputs[1].default_value = grain
    link(coords.outputs["Object"], stretch.inputs[0])
    texture = node("ShaderNodeTexNoise", -560, 224, "真实粒度")
    texture.inputs["Scale"].default_value = 1.
    texture.inputs["Detail"].default_value = 3.
    texture.inputs["Roughness"].default_value = .65
    link(stretch.outputs[0], texture.inputs["Vector"])
    broad = node("ShaderNodeTexNoise", -760, -48, "接触分布与低频色差")
    broad.inputs["Scale"].default_value = 12. if code.startswith("wood") else 7.
    broad.inputs["Detail"].default_value = 3.7
    link(coords.outputs["Object"], broad.inputs["Vector"])
    variation = math_op("MULTIPLY_ADD", -359, 275, texture.outputs["Fac"], .74)
    variation.node.inputs[2].default_value = .06
    variation = math_op("ADD", -150, 275, variation,
                        math_op("MULTIPLY", -355, 50, broad.outputs["Fac"], .25))
    color_mix = node("ShaderNodeMixRGB", 40, 275, "本色微差")
    spread = .36 if code.startswith("wood") else .25 if code in {"granite", "stone_edge"} else .13
    color_mix.inputs[1].default_value = (*(c * (1. - spread) for c in color), 1.)
    color_mix.inputs[2].default_value = (*(min(.979, c * (1. + spread)) for c in color), 1.)
    link(variation, color_mix.inputs[0])
    attr = node("ShaderNodeAttribute", -720, -350, "坐面端部、把手、翻页边及脚部的分区")
    attr.attribute_name = "局部使用痕迹"
    use_mask = math_op("MULTIPLY", -360, -193, attr.outputs["Fac"], broad.outputs["Fac"])
    finish = node("ShaderNodeMixRGB", 250, 275, "局部抛光和油漆磨薄")
    finish.inputs[2].default_value = (*worn, 1.)
    link(use_mask, finish.inputs[0])
    link(color_mix.outputs[0], finish.inputs[1])
    gloss = math_op("MULTIPLY_ADD", 23, -158, use_mask,
                    -.22 if code not in {"stone_edge", "rubber"} else -.07)
    gloss.node.inputs[2].default_value = rough
    gloss = math_op("ADD", 243, -153, gloss,
                   math_op("MULTIPLY", 23, -339, texture.outputs["Fac"], .06))
    bump = node("ShaderNodeBump", 245, -405, "毫米级表面高差")
    bump.inputs["Strength"].default_value = .32
    bump.inputs["Distance"].default_value = depth
    link(texture.outputs["Fac"], bump.inputs["Height"])
    shader = node("ShaderNodeBsdfPrincipled", 500, 245, "表面")
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Specular IOR Level"].default_value = .35 if code.startswith("paper") else .47
    if code in {"oak", "blue_paint", "cream_paint"}:
        shader.inputs["Coat Weight"].default_value = .21
        shader.inputs["Coat Roughness"].default_value = .28
    link(finish.outputs[0], shader.inputs["Base Color"])
    link(gloss, shader.inputs["Roughness"])
    link(bump.outputs[0], shader.inputs["Normal"])
    output = node("ShaderNodeOutputMaterial", 820, 240, "输出")
    link(shader.outputs[0], output.inputs[0])
    return mat


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []
        self.smooth = []
        self.wear = []

    def add(self, vertices, faces, code, wear=0., smooth=False):
        start = len(self.vertices)
        self.vertices.extend(tuple(v) for v in vertices)
        self.faces.extend(tuple(start + i for i in f) for f in faces)
        n = len(faces)
        self.materials.extend([code] * n)
        self.smooth.extend([smooth] * n)
        self.wear.extend([wear] * n)

    def join(self, other, origin=(0., 0., 0.), rotation=None):
        matrix = Matrix.Translation(Vector(origin))
        if rotation is not None:
            matrix @= rotation.to_4x4()
        start = len(self.vertices)
        self.vertices.extend(tuple(matrix @ Vector(v)) for v in other.vertices)
        self.faces.extend(tuple(start + i for i in f) for f in other.faces)
        self.materials.extend(other.materials)
        self.smooth.extend(other.smooth)
        self.wear.extend(other.wear)

    def box(self, center, size, code, radius=.003, wear=0., rotation=None, corners=3):
        x, y, z = (side / 2. for side in size)
        rv = min(radius, x * .93, y * .93, z * .93)
        rh = min(radius, x * .93, y * .93)
        rotation = rotation or Matrix.Identity(3)
        position = Vector(center)
        verts = []
        n = 4 * (corners + 1)
        rings = [(-z, 1.), (-z + rv * .293, .293), (-z + rv, 0.),
                 (z - rv, 0.), (z - rv * .293, .293), (z, 1.)]
        for zz, indent in rings:
            xr = x - rh * indent
            yr = y - rh * indent
            rad = max(.00003, rh * (1. - .66 * indent))
            for corner, (cx, cy) in enumerate(((xr-rad, yr-rad), (-xr+rad, yr-rad),
                                               (-xr+rad, -yr+rad), (xr-rad, -yr+rad))):
                for i in range(corners + 1):
                    a = (corner + i / corners) * pi / 2.
                    verts.append(position + rotation @ Vector((cx + rad*cos(a), cy + rad*sin(a), zz)))
        faces = [(r*n+i, r*n+(i+1)%n, (r+1)*n+(i+1)%n, (r+1)*n+i)
                 for r in range(len(rings)-1) for i in range(n)]
        faces.extend([tuple(reversed(range(n))), tuple(range((len(rings)-1)*n, len(rings)*n))])
        self.add(verts, faces, code, wear, False)

    def extrusion(self, outline, low, high, code, wear=0.):
        n = len(outline)
        verts = [(x, y, z) for z in (low, high) for x, y in outline]
        faces = [(i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n)]
        faces.extend([tuple(reversed(range(n))), tuple(range(n, 2*n))])
        self.add(verts, faces, code, wear)

    def tube(self, line, radii, code, sides=12, wear=0., closed=False):
        points = [Vector(v) for v in line]
        if isinstance(radii, (float, int)):
            radii = [radii] * len(points)
        verts = []
        axis = None
        for i, (p, r) in enumerate(zip(points, radii)):
            before = points[(i-1)%len(points)] if closed else points[max(i-1, 0)]
            after = points[(i+1)%len(points)] if closed else points[min(i+1, len(points)-1)]
            tangent = (after-before).normalized()
            if axis is None:
                guide = Vector((0., 0., 1.)) if abs(tangent.z) < .80 else Vector((0., 1., 0.))
                axis = tangent.cross(guide).normalized()
            else:
                axis = (axis - tangent * axis.dot(tangent)).normalized()
            b = tangent.cross(axis)
            for j in range(sides):
                a = tau*j/sides
                verts.append(p + (axis*cos(a) + b*sin(a))*r)
        steps = len(points) if closed else len(points)-1
        faces = []
        for i in range(steps):
            prev, nxt = i*sides, ((i+1)%len(points))*sides
            faces.extend((prev+j, prev+(j+1)%sides, nxt+(j+1)%sides, nxt+j) for j in range(sides))
        self.add(verts, faces, code, wear, True)
        if not closed:
            start = len(self.vertices) - len(verts)
            self.faces.extend([tuple(start+j for j in reversed(range(sides))),
                               tuple(range(start+len(verts)-sides,start+len(verts)))])
            self.materials.extend([code, code])
            self.smooth.extend([False, False])
            self.wear.extend([wear, wear])

    def lathe(self, profile, code, pos=(0., 0., 0.), sides=40, wear=0., rotation=None, closed=False):
        axis = rotation or Matrix.Identity(3)
        p = Vector(pos)
        verts = [p + axis @ Vector((r*cos(tau*j/sides), r*sin(tau*j/sides), z))
                 for z, r in profile for j in range(sides)]
        m = len(profile)
        faces = [(i*sides+j, i*sides+(j+1)%sides, ((i+1)%m)*sides+(j+1)%sides, ((i+1)%m)*sides+j)
                 for i in range(m if closed else m-1) for j in range(sides)]
        self.add(verts, faces, code, wear, True)
        if not closed:
            start = len(self.vertices) - len(verts)
            self.faces.extend([tuple(start+j for j in reversed(range(sides))),
                               tuple(range(start+len(verts)-sides, start+len(verts)))])
            self.materials.extend([code, code])
            self.smooth.extend([False, False])
            self.wear.extend([wear, wear])

    def text(self, body, pos, height, max_width, code, rotation=None):
        # Convert authored lettering to mesh so a saved scene needs no font file.
        data = bpy.data.curves.new("R162 · 临时文字", 'FONT')
        data.body = body
        data.align_x = 'CENTER'
        data.align_y = 'CENTER'
        data.resolution_u = 6
        data.extrude = .00075
        data.size = height
        font = None
        if any(ord(char) > 127 for char in body):
            available = (Path("C:/Windows/Fonts/simhei.ttf"),
                         Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"))
            path = next((item for item in available if item.is_file()), None)
            if path is None:
                raise FileNotFoundError(f"绘制 {body} 需要黑体或 Noto Sans CJK")
            font = bpy.data.fonts.load(str(path), check_existing=True)
            data.font = font
        obj = bpy.data.objects.new(data.name, data)
        bpy.context.scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        matrix = rotation or Matrix.Identity(3)
        origin = Vector(pos)
        try:
            if not mesh.vertices:
                raise ValueError(f"Empty inscription {body!r}")
            coords = np.asarray([tuple(v.co) for v in mesh.vertices])
            lo, hi = coords.min(axis=0), coords.max(axis=0)
            mid = .5 * (lo + hi)
            width = min(1., max_width / max(hi[0] - lo[0], 1e-6))
            coords[:, :2] = (coords[:, :2] - mid[:2]) * width
            self.add([origin + matrix @ Vector(v) for v in coords],
                     [tuple(f.vertices) for f in mesh.polygons], code)
        finally:
            bpy.data.meshes.remove(mesh)
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.curves.remove(data)
            if font is not None and font.users == 0:
                bpy.data.fonts.remove(font)

    def object(self, name):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.vertices, [], self.faces)
        data.validate(verbose=False)
        if len(data.polygons) != len(self.faces):
            raise ValueError(f"Invalid face in {name}")
        ids = {code: i for i, code in enumerate(dict.fromkeys(self.materials))}
        for code in ids:
            data.materials.append(material(code))
        data.polygons.foreach_set("material_index", np.asarray([ids[c] for c in self.materials], np.int32))
        data.polygons.foreach_set("use_smooth", np.asarray(self.smooth, np.bool_))
        attr = data.attributes.new("局部使用痕迹", 'FLOAT', 'FACE')
        attr.data.foreach_set("value", np.asarray(self.wear, np.float32))
        data.update()
        return bpy.data.objects.new(name, data)

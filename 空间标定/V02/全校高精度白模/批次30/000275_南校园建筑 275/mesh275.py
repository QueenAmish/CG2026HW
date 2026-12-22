"""Editable primitives and surfaces used for this single building."""

from collections import defaultdict
import json
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

from basis275 import ALONG, CAMPUS, INWARD, PART, REVISION, xyz


PALETTE = {
    # Paint, ceramic, and exposed structure
    "plaster": ("e3ded1", .76, 0.0, .09),
    "plaster_shadow": ("c9c3b6", .76, 0.0, .11),
    "cream_tile": ("d4cdbd", .63, 0.0, .075),
    "terra_tile": ("9d7264", .68, 0.0, .11),
    "terra_dark": ("825b52", .73, 0.0, .12),
    "ivory_batten": ("d5c7b7", .69, 0.0, .06),
    "plinth": ("898581", .79, 0.0, .20),
    "pave": ("b4ada0", .86, 0.0, .22),
    "step": ("a5a095", .72, 0.0, .22),
    "step_nose": ("858781", .62, .08, .16),
    "back_drip": ("979080", .90, 0.0, .21),
    "shop_floor": ("d6d0c2", .55, 0.0, .09),
    "cream_floor": ("dfd8c7", .48, 0.0, .08),
    "grey_floor": ("a7a9a2", .62, 0.0, .12),
    "roof": ("939890", .87, 0.0, .22),
    "roof_seam": ("747771", .84, 0.0, .11),
    "roof_cap": ("cdccc1", .54, .28, .11),
    "drain": ("727b79", .54, .35, .09),
    "gravel": ("9f9888", .91, 0.0, .22),
    # Glazing, brands, and signs
    "glass": ("c4d8d6", .08, .0, .0),
    "mint_glass": ("7da2a0", .15, .03, .0),
    "mirror": ("e0e9e7", .055, 1.0, .0),
    "charcoal": ("333a3c", .51, .17, .06),
    "bronze_frame": ("5e5548", .40, .65, .055),
    "silver_frame": ("b9bbaf", .37, .62, .06),
    "roller": ("9ca8a2", .47, .62, .06),
    "upper_mint": ("8ca9a5", .48, .12, .10),
    "fruit_panel": ("eee4cb", .52, .0, .07),
    "paper_panel": ("e5e3d7", .56, .0, .07),
    "bakery_panel": ("c1a083", .45, .05, .09),
    "wine": ("862831", .56, .0, .08),
    "blue_fascia": ("326678", .49, .11, .07),
    "navy_fascia": ("23384f", .49, .14, .06),
    "river_fascia": ("647f71", .52, .07, .09),
    "ochre_fascia": ("c8a34e", .53, .0, .10),
    "warm_fascia": ("e7d9bc", .56, .0, .07),
    "letter_white": ("f6f2e7", .6, .0, .02),
    "light_opal": ("fff3d0", .37, .0, .04),
    "light_cool": ("e1eaf1", .39, .0, .04),
    # Shop furniture, appliances, and stock
    "veneer": ("997952", .58, .0, .18),
    "light_wood": ("c5ad87", .63, .0, .16),
    "laminate": ("d9d3c4", .54, .0, .06),
    "stainless": ("a3aaa6", .32, .78, .06),
    "leather": ("463c37", .67, .0, .13),
    "rubber": ("363938", .82, .0, .10),
    "plume": ("73877d", .74, .0, .11),
    "product_coral": ("a75a4b", .57, .0, .12),
    "product_green": ("758852", .61, .0, .13),
    "product_gold": ("d4aa57", .57, .0, .10),
    "product_blue": ("53758a", .60, .0, .09),
    "bread": ("c88b4a", .72, .0, .19),
    "bread_dark": ("a66a43", .76, .0, .18),
    "screen": ("3a4f58", .35, .19, .07),
}

WHITE_GLASS = {"glass", "mint_glass"}
WHITE_DARK = {"charcoal", "bronze_frame", "wine", "navy_fascia", "rubber", "leather", "drain"}
WHITE_ACCENT = {"terra_tile", "terra_dark", "wood", "veneer", "roller", "roof", "roof_seam", "mirror"}


def linear(value):
    return value / 12.92 if value < .04045 else ((value + .055) / 1.055) ** 2.4


def rgb(code):
    return tuple(linear(int(code[index:index + 2], 16) / 255) for index in (0, 2, 4))


def material(key, white=False):
    name = ("275 白模 · " if white else "275 PBR · ") + key
    cached = bpy.data.materials.get(name)
    if cached:
        return cached
    color, roughness, metal, grain = PALETTE[key]
    col = rgb(color)
    surface = bpy.data.materials.new(name)
    surface.use_nodes = True
    surface["surface_key"] = key
    shader = surface.node_tree.nodes.get("Principled BSDF")
    if white:
        shade = .39 if key in WHITE_DARK else .61 if key in WHITE_ACCENT else .76
        shade = .94 if key in {"letter_white", "light_opal", "light_cool"} else shade
        col, roughness, metal, grain = (shade,) * 3, .69, .0, .0
    alpha = 1.0
    if key in WHITE_GLASS:
        shader.inputs["Transmission Weight"].default_value = .96
        shader.inputs["IOR"].default_value = 1.43
        alpha = .30 if key == "glass" else .52
        if white:
            alpha = .18 if key == "glass" else .44
        shader.inputs["Alpha"].default_value = alpha
        surface.surface_render_method = "DITHERED"
    shader.inputs["Base Color"].default_value = (*col, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    surface.diffuse_color = (*col, alpha)
    surface.roughness = roughness
    surface.metallic = metal
    if key == "light_opal" or key == "light_cool":
        shader.inputs["Emission Color"].default_value = (*col, 1)
        shader.inputs["Emission Strength"].default_value = (2.25 if key == "light_opal" else 1.43) if not white else .0
    if grain:
        nodes, links = surface.node_tree.nodes, surface.node_tree.links
        coords = nodes.new("ShaderNodeTexCoord")
        coords.location = (-630, 120)
        texture = nodes.new("ShaderNodeTexNoise")
        texture.location = (-425, 130)
        texture.inputs["Scale"].default_value = 5.0 if key != "roof" else 2.4
        texture.inputs["Detail"].default_value = 3.0
        links.new(coords.outputs["Object"], texture.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-204, 172)
        ramp.color_ramp.elements[0].position = .14
        ramp.color_ramp.elements[1].position = .86
        ramp.color_ramp.elements[0].color = (*(c * (1 - grain * .7) for c in col), 1)
        ramp.color_ramp.elements[1].color = (*(min(1, c * (1 + grain * .55)) for c in col), 1)
        links.new(texture.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], shader.inputs["Base Color"])

        grain_tex = nodes.new("ShaderNodeTexNoise")
        grain_tex.location = (-425, -190)
        grain_tex.inputs["Scale"].default_value = 125 if roughness > .5 else 230
        grain_tex.inputs["Detail"].default_value = 2.0
        links.new(coords.outputs["Object"], grain_tex.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-172, -185)
        bump.inputs["Distance"].default_value = .018 if roughness > .7 else .008
        bump.inputs["Strength"].default_value = .24 + grain
        height = grain_tex.outputs["Fac"]
        if key == "terra_tile":
            separate = nodes.new("ShaderNodeSeparateXYZ")
            separate.location = (-420, -420)
            links.new(coords.outputs["Object"], separate.inputs["Vector"])
            tile_plane = nodes.new("ShaderNodeCombineXYZ")
            tile_plane.location = (-250, -415)
            links.new(separate.outputs["X"], tile_plane.inputs["X"])
            links.new(separate.outputs["Z"], tile_plane.inputs["Y"])
            bricks = nodes.new("ShaderNodeTexBrick")
            bricks.location = (-66, -406)
            bricks.offset = 0.0
            bricks.inputs["Scale"].default_value = 1.0
            bricks.inputs["Mortar Size"].default_value = .0043
            bricks.inputs["Mortar Smooth"].default_value = .0020
            bricks.inputs["Brick Width"].default_value = .192
            bricks.inputs["Row Height"].default_value = .104
            bricks.inputs["Color2"].default_value = (*(c * .91 for c in col), 1)
            bricks.inputs["Mortar"].default_value = (*rgb("ac9a92"), 1)
            links.new(tile_plane.outputs["Vector"], bricks.inputs["Vector"])
            links.new(ramp.outputs["Color"], bricks.inputs["Color1"])
            links.new(bricks.outputs["Color"], shader.inputs["Base Color"])
            inverse = nodes.new("ShaderNodeMath")
            inverse.operation = "SUBTRACT"
            inverse.inputs[0].default_value = 1.0
            links.new(bricks.outputs["Fac"], inverse.inputs[1])
            height = inverse.outputs[0]
            bump.inputs["Distance"].default_value = .0021
        links.new(height, bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return surface


BOX_FACES = (
    (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
)


def box_geometry(a, b, c, d, p, q):
    if not (a < b and c < d and p < q):
        raise ValueError(f"Invalid box {(a, b, c, d, p, q)}")
    vertices = ((a, c, p), (b, c, p), (b, d, p), (a, d, p),
                (a, c, q), (b, c, q), (b, d, q), (a, d, q))
    return vertices, BOX_FACES


def along_prism(a, b, profile):
    # A loop in the local depth / height section, extruded along the shop row.
    area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(profile, profile[1:] + profile[:1]))
    if area < 0:
        profile = profile[::-1]
    n = len(profile)
    vertices = [(s, d, z) for s in (a, b) for d, z in profile]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    return vertices, faces


def surface_solid(rows, thickness):
    """Build a solid from an ordered array of top-edge samples, including a step riser if present."""
    nr, nc = len(rows), len(rows[0])
    top = [tuple(pt) for row in rows for pt in row]
    bottom = [(s, d, z - thickness) for s, d, z in top]
    n = len(top)
    sign = sum((top[j + 1][0] - top[j][0]) * (top[j + nc][1] - top[j][1]) -
               (top[j + 1][1] - top[j][1]) * (top[j + nc][0] - top[j][0])
               for j in range(nc - 1))
    perimeter = (list(range(nc)) + list(range(2 * nc - 1, n, nc)) +
                 list(range(n - 2, n - nc - 1, -1)) + list(range((nr - 2) * nc, 0, -nc)))
    faces = []
    for r in range(nr - 1):
        for c in range(nc - 1):
            v = r * nc + c
            face = (v, v + 1, v + nc + 1, v + nc)
            # Identical along-depths are allowed on the surveyed step nosing.
            faces.append(face)
            faces.append(tuple(j + n for j in reversed(face)))
    for a, b in zip(perimeter, perimeter[1:] + perimeter[:1]):
        faces.append((b, a, a + n, b + n))
    if sign < 0:
        faces = [face[::-1] for face in faces]
    return top + bottom, faces


def tube_geometry(points, radius, sides=12):
    """Sweep a closed round section along sampled centreline with transported frames."""
    centers = list(map(Vector, points))
    directions = [(b - a).normalized() for a, b in zip(centers, centers[1:])]
    tangents = [directions[0]]
    tangents.extend((a + b).normalized() for a, b in zip(directions, directions[1:]))
    tangents.append(directions[-1])
    normal = tangents[0].orthogonal().normalized()
    previous = tangents[0]
    vertices = []
    for center, tangent in zip(centers, tangents):
        normal = previous.rotation_difference(tangent) @ normal
        binormal = tangent.cross(normal).normalized()
        for i in range(sides):
            angle = math.tau * i / sides
            vertices.append(tuple(center + radius * (math.cos(angle) * normal + math.sin(angle) * binormal)))
        previous = tangent
    faces = [tuple(range(sides - 1, -1, -1))]
    for row in range(len(centers) - 1):
        first = row * sides
        nxt = first + sides
        faces.extend((first + i, first + (i + 1) % sides, nxt + (i + 1) % sides, nxt + i) for i in range(sides))
    faces.append(tuple(range(len(vertices) - sides, len(vertices))))
    return vertices, faces


def rounded_path(points, radius):
    values = list(map(Vector, points))
    result = [tuple(values[0])]
    for a, b, c in zip(values, values[1:], values[2:]):
        first, second = b - a, c - b
        u, v = first.normalized(), second.normalized()
        angle = u.angle(v)
        if angle < 1e-4:
            continue
        span = min(radius * math.tan(angle / 2), first.length * .42, second.length * .42)
        actual_radius = span / math.tan(angle / 2)
        start = b - u * span
        axis = u.cross(v).normalized()
        center = start + axis.cross(u) * actual_radius
        initial = start - center
        count = max(5, math.ceil(angle / .15))
        result.extend(tuple(center + Quaternion(axis, angle * i / count) @ initial) for i in range(count + 1))
    result.append(tuple(values[-1]))
    return result


def ellipsoid_geometry(center, size, sides=10, rings=5):
    x, y, z = center
    a, b, c = (value * .5 for value in size)
    vertices = [(x, y, z - c)]
    for j in range(1, rings):
        latitude = -math.pi * .5 + math.pi * j / rings
        for i in range(sides):
            angle = math.tau * i / sides
            vertices.append((x + a * math.cos(latitude) * math.cos(angle),
                             y + b * math.cos(latitude) * math.sin(angle), z + c * math.sin(latitude)))
    vertices.append((x, y, z + c))
    faces = [(0, 1 + (i + 1) % sides, 1 + i) for i in range(sides)]
    for j in range(rings - 2):
        row = 1 + j * sides
        nxt = row + sides
        faces.extend((row + i, row + (i + 1) % sides, nxt + (i + 1) % sides, nxt + i) for i in range(sides))
    row = len(vertices) - 1 - sides
    faces.extend((row + i, row + (i + 1) % sides, len(vertices) - 1) for i in range(sides))
    return vertices, faces


class MeshModel:
    def __init__(self, exterior, interior):
        self.collections = {"exterior": exterior, "interior": interior}
        self.components = {}
        self.control_points = []
        self.fixtures = defaultdict(list)

    def create(self, name, ident, vertices, faces, mats, role, *, zone="exterior", state="inferred",
               sources=("DESIGN-275",), walk=None, layer="", room=None, smooth=False, more=None):
        if ident in self.components:
            raise ValueError(f"Duplicate component ID {ident}")
        pos = tuple((min(v[axis] for v in vertices) + max(v[axis] for v in vertices)) * .5 for axis in range(3))
        rel = [(v[0] - pos[0], v[1] - pos[1], v[2] - pos[2]) for v in vertices]
        data = bpy.data.meshes.new(ident)
        data.from_pydata(rel, [], faces)
        data.update()
        ob = bpy.data.objects.new(name, data)
        self.collections[zone].objects.link(ob)
        x, y, z = xyz(*pos)
        ob.matrix_world = Matrix(((ALONG[0], INWARD[0], 0, x), (ALONG[1], INWARD[1], 0, y),
                                  (0, 0, 1, z), (0, 0, 0, 1)))
        for mat in dict.fromkeys(mats):
            data.materials.append(material(mat))
        indices = {mat: i for i, mat in enumerate(dict.fromkeys(mats))}
        for idx, face in enumerate(data.polygons):
            face.material_index = indices[mats[idx]]
            face.use_smooth = smooth and len(face.vertices) == 4
        ob["component_id"] = ident
        ob["part_id"] = PART
        ob["entity_id"] = CAMPUS["entity_id"]
        ob["geometry_revision"] = CAMPUS["geometry_revision"]
        ob["proposal_geometry_revision"] = REVISION
        ob["role"] = role
        ob["evidence_state"] = state
        ob["source_ids_json"] = json.dumps(sources, ensure_ascii=False)
        if walk:
            ob["walk_role"] = walk
        if layer:
            ob["model_level"] = layer
        if room:
            ob["room_id"] = room
            if role in {"furniture", "equipment"}:
                self.fixtures[room].append(ident)
        if more:
            for key, value in more.items():
                ob[key] = value
        self.components[ident] = ob
        return ob

    def shape(self, name, ident, geometry, mat, role, **kwargs):
        vertices, faces = geometry
        return self.create(name, ident, vertices, faces, [mat] * len(faces), role, **kwargs)

    def box(self, name, ident, extent, mat, role, **kwargs):
        return self.shape(name, ident, box_geometry(*extent), mat, role, **kwargs)

    def anchor(self, ob, index, local_vertex):
        self.control_points.append({"component_id": ob["component_id"], "vertex_index": index,
                                    "expected_xyz": xyz(*local_vertex)})


class Assembly:
    """One editable assembly whose members retain their own boundaries and finishes."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, geometry, mat):
        vertices, faces = geometry
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(i + offset for i in face) for face in faces)
        self.materials.extend([mat] * len(faces))

    def box(self, extent, mat):
        self.add(box_geometry(*extent), mat)

    def tube(self, points, radius, mat, sides=12):
        self.add(tube_geometry(points, radius, sides), mat)

    def oval(self, center, size, mat, sides=10, rings=5):
        self.add(ellipsoid_geometry(center, size, sides, rings), mat)

    def finish(self, model, name, ident, role, **kwargs):
        return model.create(name, ident, self.vertices, self.faces, self.materials, role, **kwargs)

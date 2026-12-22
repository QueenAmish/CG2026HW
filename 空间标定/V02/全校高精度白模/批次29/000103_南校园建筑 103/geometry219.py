"""Small mesh construction tools for the 219 display model."""

from collections import Counter
from math import atan2, cos, pi, sin
import json

import bmesh
import bpy
from mathutils import Matrix, Vector

import basis219 as b


FINISHES = {
    # Key: white-model gray, scene linear RGB, roughness, metallic.
    "brick": (0.72, (0.24, 0.054, 0.031), 0.87, 0.0),
    "plaster": (0.78, (0.61, 0.64, 0.61), 0.82, 0.0),
    "concrete": (0.68, (0.46, 0.45, 0.41), 0.91, 0.0),
    "sill": (0.77, (0.52, 0.51, 0.46), 0.74, 0.0),
    "ground": (0.51, (0.28, 0.28, 0.20), 0.95, 0.0),
    "paving": (0.61, (0.40, 0.40, 0.37), 0.86, 0.0),
    "roof": (0.62, (0.029, 0.155, 0.169), 0.46, 0.38),
    "trim": (0.58, (0.22, 0.27, 0.25), 0.45, 0.40),
    "frame": (0.55, (0.34, 0.38, 0.37), 0.49, 0.52),
    "glass": (0.72, (0.57, 0.69, 0.63), 0.10, 0.0),
    "rail": (0.47, (0.16, 0.19, 0.20), 0.32, 0.85),
    "car": (0.58, (0.021, 0.134, 0.33), 0.47, 0.32),
    "rail-bed": (0.61, (0.30, 0.039, 0.024), 0.58, 0.32),
    "water": (0.46, (0.068, 0.22, 0.19), 0.13, 0.0),
    "white-metal": (0.74, (0.55, 0.57, 0.55), 0.57, 0.35),
    "rubber": (0.36, (0.037, 0.041, 0.041), 0.77, 0.0),
    "timber": (0.64, (0.31, 0.215, 0.12), 0.68, 0.0),
    "safety": (0.65, (0.64, 0.30, 0.036), 0.57, 0.15),
    "screen": (0.44, (0.04, 0.085, 0.098), 0.37, 0.0),
    "lamp": (0.95, (0.88, 0.87, 0.76), 0.32, 0.0),
}


def material(key, scene_finish=False):
    tag = "219 · " + ("场景 · " if scene_finish else "白模 · ") + key
    if tag in bpy.data.materials:
        return bpy.data.materials[tag]
    gray, rgb, rough, metal = FINISHES[key]
    mat = bpy.data.materials.new(tag)
    mat["finish_key"] = key
    mat.diffuse_color = (*rgb, 1) if scene_finish else (gray, gray, gray, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = rough if scene_finish else 0.74
    if not scene_finish:
        return mat
    shader.inputs["Metallic"].default_value = metal
    if key == "brick":
        coords = nodes.new("ShaderNodeTexCoord")
        brick = nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.50
        brick.inputs["Scale"].default_value = 1.0
        brick.inputs["Brick Width"].default_value = 0.24
        brick.inputs["Row Height"].default_value = 0.068
        brick.inputs["Mortar Size"].default_value = 0.004
        brick.inputs["Mortar Smooth"].default_value = 0.01
        brick.inputs["Color1"].default_value = (0.30, 0.092, 0.056, 1.0)
        brick.inputs["Color2"].default_value = (0.15, 0.034, 0.021, 1.0)
        brick.inputs["Mortar"].default_value = (0.205, 0.164, 0.138, 1.0)
        bump = nodes.new("ShaderNodeBump")
        bump.invert = True
        bump.inputs["Strength"].default_value = 0.32
        bump.inputs["Distance"].default_value = 0.012
        links.new(coords.outputs["UV"], brick.inputs["Vector"])
        links.new(brick.outputs["Color"], shader.inputs["Base Color"])
        links.new(brick.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    elif key in {"plaster", "concrete", "paving", "ground", "sill"}:
        coords = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 7.0 if key == "ground" else 26.0
        noise.inputs["Detail"].default_value = 2.4
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.19
        bump.inputs["Distance"].default_value = 0.022 if key == "ground" else 0.005
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    elif key in {"water", "glass"}:
        shader.inputs["Transmission Weight"].default_value = 0.88 if key == "glass" else 0.87
        shader.inputs["IOR"].default_value = 1.46 if key == "glass" else 1.333
    elif key == "lamp":
        shader.inputs["Emission Color"].default_value = (*rgb, 1)
        shader.inputs["Emission Strength"].default_value = 1.8
    return mat


class MeshParts:
    """Assemble movable solid pieces under one component ID."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.finishes = []

    def append(self, vertices, faces, finish):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        for face in faces:
            self.faces.append(tuple(i + offset for i in face))
        self.finishes.extend([finish] * len(faces) if isinstance(finish, str) else finish)

    def prism(self, lower, upper, finish):
        n = len(lower)
        faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
        faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
        self.append([*lower, *upper], faces, finish)

    def box(self, x0, x1, y0, y1, z0, z1, finish):
        if not (x0 < x1 and y0 < y1 and z0 < z1):
            raise ValueError(f"Invalid box extents {(x0, x1, y0, y1, z0, z1)}")
        perimeter = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        self.prism([(x, y, z0) for x, y in perimeter], [(x, y, z1) for x, y in perimeter], finish)
        return self

    def along_x(self, x0, x1, yz, finish):
        self.prism([(x0, y, z) for y, z in yz], [(x1, y, z) for y, z in yz], finish)
        return self

    def along_y(self, y0, y1, xz, finish):
        self.prism([(x, y0, z) for x, z in xz], [(x, y1, z) for x, z in xz], finish)
        return self

    def round_sweep(self, points, radii, finish, sides=12):
        """One continuously connected tubular mesh with shared rings at bends."""
        centers = [Vector(point) for point in points]
        widths = [radii] * len(centers) if isinstance(radii, (int, float)) else radii
        vertices = []
        last_axis = None
        for i, (point, width) in enumerate(zip(centers, widths)):
            tangent = centers[min(i + 1, len(centers) - 1)] - centers[max(i - 1, 0)]
            tangent.normalize()
            ref = last_axis
            if ref is None:
                ref = Vector((0, 1, 0)) if abs(tangent.y) < 0.93 else Vector((1, 0, 0))
            u = (ref - tangent * ref.dot(tangent)).normalized()
            v = tangent.cross(u)
            vertices.extend(tuple(point + width * (cos(j * 2 * pi / sides) * u + sin(j * 2 * pi / sides) * v))
                            for j in range(sides))
            last_axis = u
        end = (len(centers) - 1) * sides
        faces = [tuple(range(sides - 1, -1, -1)), tuple(range(end, end + sides))]
        for k in range(len(centers) - 1):
            for j in range(sides):
                a = k * sides + j
                other = k * sides + (j + 1) % sides
                faces.append((a, other, other + sides, a + sides))
        self.append(vertices, faces, finish)
        return self

    def strut(self, p0, p1, width, depth, finish):
        """Square-edged beam. Depth is in the plane perpendicular to its axis."""
        head, toe = Vector(p0), Vector(p1)
        direction = (toe - head).normalized()
        ref = Vector((1, 0, 0)) if abs(direction.x) < 0.92 else Vector((0, 1, 0))
        u = (ref - direction * direction.dot(ref)).normalized() * width / 2
        v = direction.cross(u).normalized() * depth / 2
        corner = [-u - v, u - v, u + v, -u + v]
        self.prism([tuple(head + a) for a in corner], [tuple(toe + a) for a in corner], finish)
        return self


class Building:
    def __init__(self):
        scene = bpy.context.scene
        self.scene = scene
        self.model = bpy.data.collections.new("Campus_Model")
        scene.collection.children.link(self.model)
        self.outside = bpy.data.collections.new("R172_Out_000103")
        self.inside = bpy.data.collections.new("R172_In_000103")
        self.model.children.link(self.outside)
        self.model.children.link(self.inside)
        self.supports = []
        self.objects = {}
        self.placement = Matrix.Translation((*b.ORIGIN, 0.0)) @ Matrix.Rotation(atan2(*reversed(b.AXIS)), 4, "Z")

    def mesh(self, key, label, role, parts, *, interior=False, state="inferred", sources=("PLAN-219",),
             walk=None, room=None, layer=None, solid=True):
        component = f"219/{key}"
        if component in self.objects or not parts.faces:
            raise ValueError(f"Invalid component {component}")
        mesh = bpy.data.meshes.new(component)
        mesh.from_pydata(parts.vertices, [], parts.faces)
        order = list(dict.fromkeys(parts.finishes))
        index = {finish: position for position, finish in enumerate(order)}
        for finish in order:
            mesh.materials.append(material(finish))
        for face, finish in zip(mesh.polygons, parts.finishes):
            face.material_index = index[finish]
        if solid:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            bm.to_mesh(mesh)
            bm.free()
        mesh.update()

        if "brick" in index:
            uv = mesh.uv_layers.new(name="Meters")
            for poly in mesh.polygons:
                along_x = abs(poly.normal.y) >= abs(poly.normal.x)
                for i in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[i].vertex_index].co
                    uv.uv[i].vector = (co.x if along_x else co.y, co.z)
        obj = bpy.data.objects.new(label, mesh)
        (self.inside if interior else self.outside).objects.link(obj)
        obj.matrix_world = self.placement
        obj["part_id"] = b.INPUT["part_id"]
        obj["entity_id"] = b.INPUT["entity_id"]
        obj["geometry_revision"] = b.INPUT["geometry_revision"]
        obj["component_id"] = component
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(sources)
        if walk:
            obj["walk_role"] = walk
        if walk in {"support", "both"}:
            self.supports.append(obj)
        if room:
            obj["room_id"] = room
        if layer:
            obj["view_layer_hint"] = layer
        self.objects[component] = obj
        return obj

    def box(self, key, label, role, extents, finish, **kwargs):
        return self.mesh(key, label, role, MeshParts().box(*extents, finish), **kwargs)


def wall_with_openings(s0, s1, n0, n1, z0, z1, openings, *, axis="x", outer="plus",
                       outside_finish="brick", plinth_to=None):
    """Extrude a pierced elevation with single jamb, head and sill faces."""
    stations = sorted({s0, s1, *(s for hole in openings for s in hole[:2])})
    heights = {z0, z1, *(z for hole in openings for z in hole[2:])}
    if plinth_to:
        heights.add(plinth_to)
    heights = sorted(heights)
    result = MeshParts()
    seen = {}
    outlines = Counter()
    finish_by_edge = {}

    def vertex(s, n, z):
        point = (s, n, z) if axis == "x" else (n, s, z)
        if point not in seen:
            seen[point] = len(result.vertices)
            result.vertices.append(point)
        return seen[point]

    for a, c in zip(stations, stations[1:]):
        for lo, hi in zip(heights, heights[1:]):
            if any(a >= l and c <= r and lo >= foot and hi <= head for l, r, foot, head in openings):
                continue
            edges = [(a, lo), (c, lo), (c, hi), (a, hi)]
            exterior = "concrete" if plinth_to and hi <= plinth_to else outside_finish
            for n in (n0, n1):
                face = tuple(vertex(s, n, z) for s, z in edges)
                result.faces.append(face if n == n1 else tuple(reversed(face)))
                out = (n == n1 and outer == "plus") or (n == n0 and outer == "minus")
                result.finishes.append(exterior if out else "plaster")
            for start, end in zip(edges, edges[1:] + edges[:1]):
                key = tuple(sorted((start, end)))
                outlines[key] += 1
                finish_by_edge[key] = exterior if lo < z0 + 0.02 else "sill"

    for ((s, a), (t, z)), count in outlines.items():
        if count == 1:
            result.faces.append((vertex(s, n0, a), vertex(t, n0, z), vertex(t, n1, z), vertex(s, n1, a)))
            result.finishes.append(finish_by_edge[((s, a), (t, z))])
    return result

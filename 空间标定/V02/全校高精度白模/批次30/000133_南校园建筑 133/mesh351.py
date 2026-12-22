"""Meters-based solid construction and finish palettes for Northeast 351."""

from collections import Counter
from math import atan2, cos, pi, sin
import json

import bpy
from mathutils import Matrix, Vector

import basis351 as b


# Neutral value, scene-linear color, roughness, metalness.
PALETTE = {
    "ivory": (.80, (.73, .70, .63), .79, .0),
    "rose": (.70, (.53, .36, .32), .77, .0),
    "blush": (.75, (.65, .49, .44), .78, .0),
    "concrete": (.72, (.54, .54, .49), .87, .0),
    "stone": (.61, (.43, .42, .37), .83, .0),
    "plaster": (.81, (.75, .73, .67), .81, .0),
    "tile": (.74, (.63, .62, .55), .60, .0),
    "white": (.82, (.82, .81, .76), .54, .0),
    "smalltile": (.77, (.69, .70, .67), .62, .0),
    "brick_skirt": (.58, (.49, .195, .117), .81, .0),
    "dark": (.43, (.105, .127, .122), .63, .25),
    "glass": (.47, (.72, .81, .76), .12, .0),
    "metal": (.61, (.48, .52, .51), .34, .77),
    "aluminum": (.57, (.36, .42, .40), .44, .61),
    "roof": (.55, (.28, .30, .29), .91, .0),
    "wood": (.70, (.50, .34, .22), .52, .0),
    "woodlight": (.73, (.67, .52, .35), .64, .0),
    "linen": (.87, (.73, .76, .70), .91, .0),
    "fabric": (.63, (.21, .40, .37), .91, .0),
    "rubber": (.38, (.043, .048, .045), .70, .04),
    "green": (.54, (.10, .35, .11), .48, .12),
    "post": (.62, (.11, .31, .42), .51, .07),
    "orange": (.64, (.63, .30, .08), .58, .07),
    "red": (.48, (.52, .055, .033), .54, .11),
    "blue": (.57, (.11, .22, .39), .59, .0),
    "leaf": (.57, (.14, .29, .095), .83, .0),
    "leaf_young": (.59, (.176, .295, .078), .59, .0),
    "leaf_dark": (.55, (.067, .19, .057), .64, .0),
    "leaf_vein": (.625, (.159, .254, .104), .62, .0),
    "bark": (.49, (.159, .094, .068), .86, .0),
    "card": (.69, (.55, .35, .18), .92, .0),
    "water": (.67, (.29, .50, .66), .27, .0),
    "soil": (.53, (.26, .28, .19), .95, .0),
    "paving": (.63, (.45, .45, .41), .89, .0),
    "light": (.94, (.88, .88, .77), .29, .0),
}


def material(key, color=False):
    name = f"351 · {'场景' if color else '白模'} · {key}"
    cached = bpy.data.materials.get(name)
    if cached:
        return cached
    neutral, rgb, rough, metal = PALETTE[key]
    mat = bpy.data.materials.new(name)
    mat["finish_key"] = key
    mat.diffuse_color = (*rgb, 1) if color else (neutral, neutral, neutral, 1)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Roughness"].default_value = rough if color else .76
    if not color:
        return mat
    shader.inputs["Metallic"].default_value = metal
    if key in {"rose", "blush", "tile", "smalltile", "brick_skirt"}:
        uv = nodes.new("ShaderNodeTexCoord")
        grid = nodes.new("ShaderNodeTexBrick")
        grid.offset = 0
        grid.inputs["Scale"].default_value = 1
        grid.inputs["Brick Width"].default_value = {"tile":.37,"smalltile":.041,"brick_skirt":.075}.get(key,.135)
        grid.inputs["Row Height"].default_value = {"tile":.37,"smalltile":.041,"brick_skirt":.038}.get(key,.071)
        grid.inputs["Mortar Size"].default_value = .0013 if key in {"smalltile","brick_skirt"} else .0022
        grid.inputs["Mortar Smooth"].default_value = .004
        grid.inputs["Color1"].default_value = (*(v*.96 for v in rgb), 1)
        grid.inputs["Color2"].default_value = (*(v*1.045 for v in rgb), 1)
        grid.inputs["Mortar"].default_value = (*(v*.83 for v in rgb), 1)
        detail = nodes.new("ShaderNodeBump")
        detail.invert = True
        detail.inputs["Strength"].default_value = .26
        detail.inputs["Distance"].default_value = .006 if key != "tile" else .003
        links.new(uv.outputs["UV"], grid.inputs["Vector"])
        links.new(grid.outputs["Color"], shader.inputs["Base Color"])
        links.new(grid.outputs["Fac"], detail.inputs["Height"])
        links.new(detail.outputs["Normal"], shader.inputs["Normal"])
    elif key in {"ivory", "paving", "stone", "roof", "plaster", "soil", "concrete", "bark"}:
        uv = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 9 if key in {"roof", "soil"} else 85 if key == "bark" else 27
        noise.inputs["Detail"].default_value = 2.6
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = .18
        ramp.color_ramp.elements[0].color = (*(v*.83 for v in rgb), 1)
        ramp.color_ramp.elements[1].position = .83
        ramp.color_ramp.elements[1].color = (*(v*1.055 for v in rgb), 1)
        detail = nodes.new("ShaderNodeBump")
        detail.inputs["Strength"].default_value = .21
        detail.inputs["Distance"].default_value = .016 if key in {"roof", "soil"} else .009
        links.new(uv.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
        links.new(noise.outputs["Fac"], detail.inputs["Height"])
        links.new(detail.outputs["Normal"], shader.inputs["Normal"])
    elif key in {"glass", "water"}:
        shader.inputs["Transmission Weight"].default_value = .92 if key == "glass" else .38
        shader.inputs["IOR"].default_value = 1.47 if key == "glass" else 1.33
    elif key == "light":
        shader.inputs["Emission Color"].default_value = (*rgb, 1)
        shader.inputs["Emission Strength"].default_value = 2.2
    return mat


class Parts:
    """An editable assembly of one or more explicit, closed solids."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.keys = []

    def add(self, verts, faces, key):
        offset = len(self.vertices)
        self.vertices.extend(verts)
        self.faces.extend(tuple(offset + i for i in face) for face in faces)
        self.keys.extend([key]*len(faces) if isinstance(key, str) else key)
        return self

    def join(self, other):
        return self.add(other.vertices, other.faces, other.keys)

    def prism(self, bottom, top, key):
        n = len(bottom)
        faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
        faces.extend((i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n))
        return self.add([*bottom, *top], faces, key)

    def box(self, x0, x1, y0, y1, z0, z1, key):
        if min(x1-x0, y1-y0, z1-z0) <= 1e-7:
            raise ValueError(f"Degenerate solid {(x0, x1, y0, y1, z0, z1)}")
        ring = b.rect((x0, x1, y0, y1))
        return self.prism([(*p, z0) for p in ring], [(*p, z1) for p in ring], key)

    def box_from_top(self, x0, x1, y0, y1, z0, tops, key):
        ring = b.rect((x0, x1, y0, y1))
        return self.prism([(*p, z0) for p in ring], [(*p, z) for p, z in zip(ring, tops)], key)

    def slab(self, triangles, z0, z1, key, side_key=None):
        indexes = {}
        coords = []
        faces = []
        edges = Counter()
        for tri in triangles:
            ff = []
            for x, y in tri:
                xy = round(x, 8), round(y, 8)
                if xy not in indexes:
                    indexes[xy] = len(coords)
                    coords.append(xy)
                ff.append(indexes[xy])
            if len(set(ff)) < 3:
                continue
            faces.append(tuple(ff))
            edges.update(zip(ff, ff[1:] + ff[:1]))
        n = len(coords)
        sides = [(j, i, i+n, j+n) for i, j in edges if (j, i) not in edges]
        verts = [(*pt, zz) for zz in (z1, z0) for pt in coords]
        faces_reversed = [tuple(i+n for i in reversed(ff)) for ff in faces]
        return self.add(verts, [*faces, *faces_reversed, *sides],
                        [key]*(2*len(faces)) + [side_key or key]*len(sides))

    def surface(self, triangles, key):
        indexes = {}
        coords, faces = [], []
        for tri in triangles:
            ff = []
            for pt in tri:
                pt = tuple(round(v, 7) for v in pt)
                if pt not in indexes:
                    indexes[pt] = len(coords)
                    coords.append(pt)
                ff.append(indexes[pt])
            if len(set(ff)) == 3:
                faces.append(tuple(ff))
        return self.add(coords, faces, key)

    def tube(self, centers, radius, key, sides=10):
        """Sweep one continuous round mesh through linked tangent rings."""
        positions = [Vector(co) for co in centers]
        widths = [radius]*len(positions) if isinstance(radius, (float, int)) else radius
        rings = []
        u = None
        for i, (co, width) in enumerate(zip(positions, widths)):
            tangent = (positions[min(i+1, len(positions)-1)] - positions[max(i-1, 0)]).normalized()
            if u is None:
                u = Vector((1, 0, 0)) if abs(tangent.x) < .90 else Vector((0, 1, 0))
            u = (u - u.dot(tangent)*tangent).normalized()
            v = tangent.cross(u)
            rings.extend(tuple(co + width*(cos(2*pi*j/sides)*u + sin(2*pi*j/sides)*v)) for j in range(sides))
        end = (len(positions)-1)*sides
        faces = [tuple(range(sides-1, -1, -1)), tuple(range(end, end+sides))]
        faces.extend((o+j, o+(j+1) % sides, o+(j+1) % sides+sides, o+j+sides)
                     for o in range(0, end, sides) for j in range(sides))
        return self.add(rings, faces, key)

    def cylinder(self, x, y, z0, z1, radius, key, sides=12):
        return self.tube([(x, y, z0), (x, y, z1)], radius, key, sides)

    def bar(self, p0, p1, width, depth, key):
        a, c = Vector(p0), Vector(p1)
        direction = (c-a).normalized()
        ref = Vector((0, 0, 1)) if abs(direction.z) < .9 else Vector((1, 0, 0))
        u = (ref-direction.dot(ref)*direction).normalized()*width/2
        v = direction.cross(u).normalized()*depth/2
        corner = (-u-v, u-v, u+v, -u+v)
        return self.prism([tuple(a+t) for t in corner], [tuple(c+t) for t in corner], key)

    def transformed(self, frame):
        self.vertices = [frame(*p) for p in self.vertices]
        return self


class Frame:
    """Wall station s, wall depth n, height z. The depth vector points left."""

    def __init__(self, first, last):
        dx, dy = last[0]-first[0], last[1]-first[1]
        self.length = (dx*dx+dy*dy)**.5
        self.origin = first
        self.dx, self.dy = dx/self.length, dy/self.length

    def __call__(self, s, n, z):
        return self.origin[0] + self.dx*s - self.dy*n, self.origin[1] + self.dy*s + self.dx*n, z


def pierced_wall(frame, s0, s1, y0, y1, z0, z1, holes, outside, inside=None, ends=(0, 0)):
    """Extrude directly around door and window bounds, sharing every jamb edge."""
    positions = sorted({s0, s1, *(h[i] for h in holes for i in (0, 1))})
    levels = sorted({z0, z1, *(h[i] for h in holes for i in (2, 3))})
    ids, verts, faces, finishes = {}, [], [], []
    outside_key = outside
    inside_key = inside or outside
    cells = set()
    for i, (p, q) in enumerate(zip(positions, positions[1:])):
        for j, (u, v) in enumerate(zip(levels, levels[1:])):
            if not any(l-.000001 <= p and q <= r+.000001 and bot-.000001 <= u and v <= top+.000001
                       for l, r, bot, top in holes):
                cells.add((i, j))

    def index(i, j, side):
        key = i, j, side
        if key not in ids:
            n = y0 if side == 0 else y1
            s = positions[i]
            if i == 0:
                s += n*ends[0]
            elif i == len(positions)-1:
                s += n*ends[1]
            ids[key] = len(verts)
            verts.append(frame(s, n, levels[j]))
        return ids[key]

    def face(keys, finish=inside_key):
        faces.append(tuple(index(*key) for key in keys))
        finishes.append(finish)

    for i, j in sorted(cells):
        p, q, r, s = (i,j), (i+1,j), (i+1,j+1), (i,j+1)
        face([(*k,0) for k in (p,q,r,s)], outside_key)
        face([(*k,1) for k in (s,r,q,p)], inside_key)
        for (neighbor, a, c) in (((i,j-1), p,q), ((i+1,j), q,r), ((i,j+1), r,s), ((i-1,j), s,p)):
            if neighbor not in cells:
                face([(*c,0), (*a,0), (*a,1), (*c,1)])
    return Parts().add(verts, faces, finishes)


class Building:
    def __init__(self):
        self.scene = bpy.context.scene
        self.collection = self.add_collection("Campus_Model", self.scene.collection)
        self.outside = self.add_collection("R172_Out_000133", self.collection)
        self.inside = self.add_collection("R172_In_000133", self.collection)
        self.lights = self.add_collection("351 · 相机、日光和参照", self.scene.collection)
        self.groups = {}
        self.objects = {}
        self.rooms = []
        self.room_routes = []
        self.placement = Matrix.Translation((*b.ORIGIN, 0.0)) @ Matrix.Rotation(atan2(b.AXIS[1], b.AXIS[0]), 4, "Z")

    @staticmethod
    def add_collection(name, parent):
        collection = bpy.data.collections.new(name)
        parent.children.link(collection)
        return collection

    def room(self, key, level, name, use, state="inferred"):
        self.rooms.append(dict(id=key, level=level, name=name, use=use, state=state, fixture_ids=[]))
        return key

    def hierarchy(self, interior, level):
        base = self.inside if interior else self.outside
        if not level:
            return base
        key = interior, level
        if key not in self.groups:
            name = f"351 · {'室内' if interior else '外部'} · {level}"
            self.groups[key] = self.add_collection(name, base)
        return self.groups[key]

    def mesh(self, suffix, label, role, parts, *, level=None, interior=False, state="inferred",
             sources=("DESIGN-351",), walk=None, room=None, context=False):
        key = f"351/{suffix}"
        if key in self.objects or not parts.faces:
            raise ValueError(f"Invalid or repeated component {key}")
        mesh = bpy.data.meshes.new(key)
        mesh.from_pydata(parts.vertices, [], parts.faces)
        order = {finish: position for position, finish in enumerate(dict.fromkeys(parts.keys))}
        for finish in order:
            mesh.materials.append(material(finish))
        mesh.polygons.foreach_set("material_index", [order[k] for k in parts.keys])
        mesh.update()
        if {"rose", "blush", "tile", "smalltile", "brick_skirt"} & order.keys():
            uv = mesh.uv_layers.new(name="Meters")
            uv_data = uv.data
            for poly in mesh.polygons:
                nx, ny, nz = map(abs, poly.normal)
                for idx in poly.loop_indices:
                    x, y, z = mesh.vertices[mesh.loops[idx].vertex_index].co
                    uv_data[idx].uv = (x, y) if nz > max(nx, ny) else (x if ny >= nx else y, z)
        obj = bpy.data.objects.new(f"351 · {label}", mesh)
        (self.lights if context else self.hierarchy(interior, level)).objects.link(obj)
        obj.matrix_world = self.placement
        obj["part_id"] = b.CAMPUS["part_id"]
        obj["entity_id"] = b.CAMPUS["entity_id"]
        obj["geometry_revision"] = b.CAMPUS["geometry_revision"]
        obj["display_revision"] = b.REVISION
        obj["component_id"] = key
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(sources)
        if level:
            obj["level_id"] = level
        if walk:
            obj["walk_role"] = walk
        if room:
            obj["room_id"] = room
        self.objects[key] = obj
        return obj

    def box(self, key, label, role, dims, finish, **options):
        return self.mesh(key, label, role, Parts().box(*dims, finish), **options)

    def site_color(self):
        for obj in self.objects.values():
            for slot in obj.material_slots:
                slot.material = material(slot.material["finish_key"], color=True)

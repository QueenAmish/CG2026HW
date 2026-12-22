"""Metric mesh construction in the 103 axes.

The shared construction pattern for solids, slabs and cut-out walls is adapted from 106 geometry.py.
"""
from __future__ import annotations

from contextlib import contextmanager
import json
import math

import bpy
from mathutils import Vector


PALETTE = {
    "walls": (.79, .795, .783), "secondary": (.71, .725, .712), "plinth": (.58, .597, .572),
    "concrete": (.685, .690, .657), "soffit": (.87, .865, .841), "reveal": (.64, .666, .667),
    "glass": (.43, .486, .498), "frame": (.722, .748, .75), "rail": (.54, .571, .576),
    "floor": (.744, .733, .707), "carpet": (.66, .677, .664), "desk": (.86, .847, .805),
    "screen": (.34, .372, .379), "case": (.674, .687, .691), "seat": (.614, .641, .644),
    "site": (.677, .705, .66), "paving": (.725, .729, .694), "cut": (.48, .501, .491),
    "linen": (.931, .920, .889), "porcelain": (.887, .879, .849),
    "steel": (.55, .58, .58), "mattress": (.884, .875, .844),
    "chalk": (.919, .914, .881), "darker": (.29, .321, .331),
}

BOX_FACES = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


class Solid:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.materials = []

    def face(self, coords, material):
        start = len(self.verts)
        self.verts.extend(coords)
        self.faces.append(tuple(range(start, start + len(coords))))
        self.materials.append(material)

    def polyhedron(self, verts, faces, material):
        start = len(self.verts)
        self.verts.extend(verts)
        self.faces.extend(tuple(start + i for i in face) for face in faces)
        self.materials.extend([material] * len(faces))

    def box(self, u0, u1, v0, v1, z0, z1, material):
        if min(u1 - u0, v1 - v0, z1 - z0) <= 1.0e-6:
            raise ValueError((u0, u1, v0, v1, z0, z1))
        self.transformed_box(u0, u1, v0, v1, z0, z1, material, lambda u, v, z: (u, v, z))

    def transformed_box(self, u0, u1, v0, v1, z0, z1, material, transform):
        ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        verts = [transform(u, v, z) for z in (z0, z1) for u, v in ring]
        self.polyhedron(verts, BOX_FACES, material)

    def beam(self, a, b, radius, material, sides=8):
        p, q = Vector(a), Vector(b)
        axis = (q - p).normalized()
        first = axis.cross(Vector((0, 0, 1)))
        if first.length < 1e-4:
            first = axis.cross(Vector((0, 1, 0)))
        first.normalize()
        second = axis.cross(first).normalized()
        circle = [radius * (math.cos(math.tau*i/sides) * first + math.sin(math.tau*i/sides) * second)
                  for i in range(sides)]
        verts = [tuple(endpoint + offset) for endpoint in [p, q] for offset in circle]
        faces = [tuple(reversed(range(sides))), tuple(range(sides, sides*2))]
        faces.extend((i, (i+1)%sides, (i+1)%sides+sides, i+sides) for i in range(sides))
        self.polyhedron(verts, faces, material)


class Building:
    def __init__(self, campus, plan):
        self.campus, self.plan = campus, plan
        self.origin = plan["axis"]["xy_origin"]
        self.u = plan["axis"]["u_xy"]
        self.v = plan["axis"]["v_xy"]
        self.reflect_axis = None
        self.parts, self.anchors = {}, {}
        self.groups = {}
        self.rooms, self.paths, self.contacts = [], [], []
        self.required_probe = []
        self.scene = bpy.context.scene
        self.site_report = {}
        self.campus_group = bpy.data.collections.new("Campus_Model")
        self.scene.collection.children.link(self.campus_group)
        base_groups = [("exterior", "103 外立面及实体门窗"),
                       ("roof", "103 屋面及可编辑设备"),
                       ("site", "103 场地与入口")]
        story_groups = [(f"L{story}", f"103 第 {story} 层") for story in range(1, 8)]
        for key, label in base_groups + story_groups:
            group = bpy.data.collections.new(label)
            self.groups[key] = group
            self.campus_group.children.link(group)
        self.material = {}
        for name, rgb in PALETTE.items():
            material = bpy.data.materials.new(f"103 {name}")
            material.diffuse_color = (*rgb, 1)
            material.roughness = .68
            self.material[name] = material

    @contextmanager
    def reflected_plan(self,length):
        previous=self.reflect_axis
        self.reflect_axis=length
        try:
            yield
        finally:
            self.reflect_axis=previous

    def world(self, u, v, z):
        if self.reflect_axis is not None:
            u=self.reflect_axis-u
        return (self.origin[0] + self.u[0]*u + self.v[0]*v,
                self.origin[1] + self.u[1]*u + self.v[1]*v, z)

    def add(self, cid, title, solid, role, group, state="inferred", sources=("G01",),
            room=None, walk=None, level=None):
        if cid in self.parts:
            raise ValueError(f"Duplicate component {cid}")
        if not solid.faces:
            raise ValueError(f"No mesh faces for {cid}")
        vv = [self.world(*v) for v in solid.verts]
        center = tuple(sum(row[k] for row in vv)/len(vv) for k in range(3))
        verts = [tuple(q[k] - center[k] for k in range(3)) for q in vv]
        mesh = bpy.data.meshes.new(cid)
        faces = solid.faces if self.reflect_axis is None else [tuple(reversed(face)) for face in solid.faces]
        mesh.from_pydata(verts, [], faces)
        material_ids = {name: index for index, name in enumerate(dict.fromkeys(solid.materials))}
        for name in material_ids:
            mesh.materials.append(self.material[name])
        for poly, label in zip(mesh.polygons, solid.materials):
            poly.material_index = material_ids[label]
        mesh.update()
        obj = bpy.data.objects.new(title, mesh)
        self.groups[group].objects.link(obj)
        obj.location = center
        obj["part_id"] = self.campus["part_id"]
        obj["entity_id"] = self.campus["entity_id"]
        obj["geometry_revision"] = self.campus["geometry_revision"]
        obj["component_id"] = cid
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(list(sources), ensure_ascii=False)
        if room:
            obj["room_id"] = room
        if walk:
            obj["walk_role"] = walk
        if level or group.startswith("L"):
            obj["level"] = level or group
        self.parts[cid] = obj
        self.anchors[cid] = vv
        return cid

    def block(self, cid, title, dimensions, material, role, group, **props):
        solid = Solid()
        solid.box(*dimensions, material)
        return self.add(cid, title, solid, role, group, **props)

    def control(self, cid, index):
        return {"component_id": cid, "vertex_index": index, "expected_xyz": self.anchors[cid][index]}

    def trace(self, cid, level, local, clearance=.22):
        self.paths.append({"id": cid, "level": level, "clearance_m": clearance,
                           "points": [self.world(*q) for q in local]})

    def site_contact(self, cid, point):
        self.contacts.append({"id": cid, "xyz": self.world(*point)})

    def probe(self, cid, point, direction, reach, hit, role, lo=0., hi=None):
        end = self.world(*(point[k] + direction[k] for k in range(3)))
        origin = self.world(*point)
        facing = tuple(end[k] - origin[k] for k in range(3))
        self.required_probe.append({"id": cid, "origin": origin, "direction": facing,
                                    "reach_m": reach, "expect_hit": hit, "role": role,
                                    "min_hit_length_m": lo, "max_hit_length_m": hi})


def grid_shell(segments_x, segments_y, valid, transform, material, side_material=None):
    """Make the boundary of a grid of contiguous extruded cells; shared faces are internal."""
    body = Solid()
    corners = {}
    segments_x = sorted(set(segments_x))
    segments_y = sorted(set(segments_y))
    mx, my = len(segments_x) - 1, len(segments_y) - 1

    def vi(i, j, side):
        key = i, j, side
        if key not in corners:
            corners[key] = len(body.verts)
            body.verts.append(transform(segments_x[i], segments_y[j], side))
        return corners[key]

    used = {(i, j) for i in range(mx) for j in range(my)
            if valid((segments_x[i] + segments_x[i+1])/2, (segments_y[j]+segments_y[j+1])/2)}
    for i, j in sorted(used):
        south = [(i,j), (i+1,j)]
        east = [(i+1,j), (i+1,j+1)]
        north = [(i+1,j+1), (i,j+1)]
        west = [(i,j+1), (i,j)]
        loop = [south[0], east[0], north[0], west[0]]
        body.faces.append(tuple(vi(a,b,0) for a,b in reversed(loop)))
        body.materials.append(material)
        body.faces.append(tuple(vi(a,b,1) for a,b in loop))
        body.materials.append(material)
        for neighbor, edge in zip(((i,j-1), (i+1,j), (i,j+1), (i-1,j)), (south,east,north,west)):
            if neighbor in used:
                continue
            (a,b),(c,d) = edge
            body.faces.append((vi(a,b,0),vi(c,d,0),vi(c,d,1),vi(a,b,1)))
            body.materials.append(side_material or material)
    return body


def slab(rects, cavities, z0, z1, material):
    domain = [*rects, *cavities]
    xx = [value for left, right, _, _ in domain for value in [left, right]]
    yy = [value for _, _, low, high in domain for value in [low, high]]

    def within(rectangles, x, y):
        return any(lo <= x <= hi and bot <= y <= top for lo, hi, bot, top in rectangles)

    return grid_shell(xx, yy, lambda x,y: within(rects,x,y) and not within(cavities,x,y),
                      lambda u,v,side: (u,v,z1 if side else z0), material, "concrete")


def edge_transform(p, q):
    length = math.hypot(q[0]-p[0], q[1]-p[1])
    u, v = (q[0]-p[0])/length, (q[1]-p[1])/length
    def transform(s, depth, z):
        return p[0] + u*s - v*depth, p[1] + v*s + u*depth, z
    return length, transform


def wall(start, end, bottom, top, thickness, cutouts, mat="walls", miters=(0, 0)):
    length, transform = edge_transform(start, end)
    horizontal = [0., length]
    vertical = [bottom, top]
    for xa, xb, za, zb in cutouts:
        if not 0. <= xa < xb <= length or not bottom <= za < zb <= top:
            raise ValueError(("Opening outside wall", start, end, bottom, top, (xa, xb, za, zb)))
        horizontal.extend((xa, xb))
        vertical.extend((za, zb))
    def coord(s, z, outside):
        if outside:
            return transform(s, 0.0, z)
        if abs(s) < 1.0e-8:
            s += thickness * miters[0]
        if abs(s - length) < 1.0e-8:
            s -= thickness * miters[1]
        return transform(s, thickness, z)

    body = grid_shell(horizontal, vertical,
                      lambda x,y: not any(xa<x<xb and za<y<zb for xa,xb,za,zb in cutouts),
                      coord, mat, "reveal")
    return body, transform


def opening(center, width, bottom, top):
    return center - width/2, center + width/2, bottom, top


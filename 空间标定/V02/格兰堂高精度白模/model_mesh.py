"""Mesh construction in local, metre-based architectural coordinates."""

import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

TRIAL = Path(__file__).resolve().parent.parent / "格兰堂白模试制"
sys.path.insert(0, str(TRIAL))
from model_geometry import profile_prism


def prism(plan, lo, hi, axis="xy", offset=0.0, direction=1):
    item = profile_prism(plan, lo, hi)
    if axis == "xy":
        return item
    if axis == "xz":
        vertices = [(u, offset + w * direction, v) for u, v, w in item["vertices"]]
        negative = direction > 0
    else:
        vertices = [(offset + w * direction, u, v) for u, v, w in item["vertices"]]
        negative = direction < 0
    return {"vertices": vertices, "faces": [face[::-1] for face in item["faces"]] if negative else item["faces"]}


def cuboid(x0, y0, x1, y1, z0, z1):
    if not (x1 > x0 and y1 > y0 and z1 > z0):
        raise ValueError((x0, y0, x1, y1, z0, z1))
    verts = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return {"vertices": verts, "faces": [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
                                      (2, 3, 7, 6), (3, 0, 4, 7)]}


def loft(rings, closed=True):
    n = len(rings[0])
    faces = [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j)
             for i in range(len(rings)-1) for j in range(n)]
    if closed:
        faces.extend((tuple(range(n-1, -1, -1)), tuple(range((len(rings)-1)*n, len(rings)*n))))
    return {"vertices": [p for ring in rings for p in ring], "faces": faces}


def ellipse(x, y, z, rx, ry, segments=28, angle=0.0):
    return [(x+rx*math.cos(a), y+ry*math.sin(a), z)
            for a in (angle + i*math.tau/segments for i in range(segments))]


def turned(x, y, profile, sides=24):
    return loft([ellipse(x, y, h, r, r, sides) for h, r in profile])


def sphere(x, y, z, rx, ry, rz, segments=32, steps=16):
    return loft([ellipse(x, y, z+rz*math.sin(a), rx*math.cos(a), ry*math.cos(a), segments)
                 for a in np.linspace(-math.pi/2+0.015, math.pi/2-0.015, steps+1)])


def tube(points, radius, sides=14):
    """Sweep a closed circular section along a polyline in 3D."""
    p = np.asarray(points, dtype=float)
    directions = np.diff(p, axis=0)
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    tangents = np.vstack((directions[0], directions[:-1] + directions[1:], directions[-1]))
    angles = np.arange(sides)*math.tau/sides
    rings = []
    for center, v in zip(p, tangents, strict=True):
        v /= np.linalg.norm(v)
        cross = np.cross(v, (0., 0., 1.) if abs(v[2]) < .92 else (1., 0., 0.))
        cross /= np.linalg.norm(cross)
        normal = np.cross(v, cross)
        rings.append((center + radius*(np.cos(angles)[:,None]*cross + np.sin(angles)[:,None]*normal)).tolist())
    return loft(rings)


def eased_box(x0, y0, x1, y1, z0, z1, edge=.023):
    """Six closed faces with a modelled edge roll and clipped corners."""
    r = min(edge, (x1-x0)*.24, (y1-y0)*.24, (z1-z0)*.24)

    def ring(z, inset, corner):
        a, b, c, d = x0+inset, y0+inset, x1-inset, y1-inset
        return [(x, y, z) for x, y in ((a+corner,b),(c-corner,b),(c,b+corner),(c,d-corner),
                                       (c-corner,d),(a+corner,d),(a,d-corner),(a,b+corner))]

    return loft([ring(z0,r,r*.35), ring(z0+r*.28,r*.30,r*.85), ring(z0+r,0,r),
                 ring(z1-r,0,r), ring(z1-r*.28,r*.30,r*.85), ring(z1,r,r*.35)])


def elliptical_arch(c, half_width, base, spring, crown, count=80):
    rim = [(c + half_width*math.cos(a), spring + crown*math.sin(a)) for a in np.linspace(0, math.pi, count+1)]
    return Polygon([(c-half_width, base), (c+half_width, base), *rim])


def ring_segment(c, z, rx, rz, thickness, start, end, steps=8):
    a = np.linspace(start, end, steps+1)
    outer = [(c+(rx+thickness)*math.cos(t), z+(rz+thickness)*math.sin(t)) for t in a]
    inner = [(c+rx*math.cos(t), z+rz*math.sin(t)) for t in a[::-1]]
    return Polygon(outer+inner)


class Meshes:
    def __init__(self):
        self.rows = {}
        self.assemblies = defaultdict(set)

    def add(self, layer, key, material, mesh, evidence="design_inference", transform=None, smooth=False, room=None):
        id_parts = (layer, key, material)
        row = self.rows.setdefault(id_parts, {"id": f"{layer}/{key}/{material}", "layer": layer, "name": key,
                                             "material": material, "evidence": evidence, "room": room,
                                             "vertices": [], "faces": [], "smooth": smooth})
        if row["evidence"] != evidence or row["room"] != room:
            raise ValueError(f"Conflicting metadata for {id_parts}")
        offset = len(row["vertices"])
        vs = mesh["vertices"]
        row["vertices"].extend(transform(*v) for v in vs) if transform else row["vertices"].extend(vs)
        row["faces"].extend(tuple(offset+i for i in face) for face in mesh["faces"])

    def sub(self, layer, assembly, evidence="design_inference", room=None, transform=None):
        if room:
            self.assemblies[room].add(assembly)

        def add(material, mesh, smooth=False):
            self.add(layer, assembly, material, mesh, evidence=evidence, room=room, transform=transform, smooth=smooth)

        return add


def relief_bricks(add, region, axis, wall, outward, course=.112, length=.249, rise=.007):
    """Tile a wall in running bond, clipping masonry to the actual openings."""
    x0, z0, x1, z1 = region.bounds
    row_count = math.ceil((z1-z0)/course)
    for row in range(row_count):
        bottom = z0+row*course+.004
        top = min(z1-.003, bottom+course-.008)
        if top <= bottom:
            continue
        start = x0 - (row%2)*length*.5
        for i in range(math.ceil((x1-start)/length)):
            left = max(x0+.004, start+i*length+.0035)
            right = min(x1-.002, start+(i+1)*length-.0035)
            if right <= left:
                continue
            brick = box(left,bottom,right,top)
            if region.covers(brick):
                mesh = cuboid(left,bottom,right,top,0,rise)
                if axis == "xz":
                    coords = [(u, wall+w*outward, v) for u,v,w in mesh["vertices"]]
                    invert = outward > 0
                else:
                    coords = [(wall+w*outward, u, v) for u,v,w in mesh["vertices"]]
                    invert = outward < 0
                mesh = {"vertices":coords,"faces":[f[::-1] for f in mesh["faces"]] if invert else mesh["faces"]}
            else:
                clip = region.intersection(brick)
                components = clip.geoms if hasattr(clip, "geoms") else [clip]
                polygons = [p for p in components if p.geom_type == "Polygon" and p.area > 0.00012]
                if not polygons:
                    continue
                for polygon in polygons:
                    add("brick", prism(polygon,0,rise,axis,wall,outward))
                continue
            add("brick", mesh)

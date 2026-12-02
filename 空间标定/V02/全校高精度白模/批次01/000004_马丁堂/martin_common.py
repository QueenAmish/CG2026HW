"""Geometry and provenance helpers for the Martin Hall asset."""

import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
sys.path.insert(0, str(V02 / "格兰堂高精度白模"))
sys.path.insert(0, str(V02 / "M2-B3-B1"))
from model_mesh import (cuboid, eased_box, elliptical_arch, loft, prism, relief_bricks,
                        ring_segment, sphere, tube, turned)
from terrain_surface import HeightField, mesh_on_ground


W = 50.68
DEPTH = 16.14
YS = 1.515
YN = YS + DEPTH
XW, XE = -W / 2, W / 2
WALL = .46
Z = {"B1": 18.52, "L1": 20.95, "L2": 24.85, "L3": 28.61}
L1_FLOOR_DEPTH = .193
SOUTH_DOOR_WIDTH = 3.27
SOUTH_SILL_Y = (YS - .08, YS + WALL + .118)
SOUTH_SILL_ID = "site.south_main.flush_threshold"
EAVE = 32.16
ROOF_TOP = 34.22
PALETTE = {
    "brick": (.783, .757, .723), "field": (.822, .801, .759),
    "base": (.665, .652, .612), "stone": (.778, .765, .726),
    "trim": (.902, .887, .833), "frame": (.376, .422, .407),
    "frost": (.666, .735, .718), "tile": (.58, .625, .595),
    "panel": (.835, .824, .788), "interior": (.896, .886, .844),
    "floor": (.748, .712, .662), "handrail": (.49, .499, .462),
    "desk": (.798, .77, .715), "seat": (.729, .747, .695),
    "device": (.671, .704, .694), "dark": (.447, .485, .487),
    "site": (.727, .735, .674), "paved": (.79, .775, .705),
    "screen": (.945, .937, .897), "tag": (.776, .807, .766),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Hall:
    def __init__(self):
        self.campus = read(HERE / "campus_input.json")
        basis = read(HERE / "evidence.json")["geometry_basis"]
        self.origin = np.array(basis["south_footprint_midpoint_world_xy"])
        self.u = np.array(basis["u_east"])
        self.v = np.array(basis["v_north"])
        self.rows = {}
        self.rooms = []
        self.routes = []
        self.contacts = []
        self.controls = []

    def world(self, local):
        x, y, z = local
        p = self.origin + self.u * float(x) + self.v * float(y)
        return [float(p[0]), float(p[1]), float(z)]

    def local(self, world):
        p = np.array(world[:2]) - self.origin
        return [float(p @ self.u), float(p @ self.v), float(world[2])]

    def add(self, ident, material, mesh, role, sources, *, state="inferred",
            level=None, room=None, walk=None, smooth=False, notes=None):
        if not mesh["faces"]:
            return None
        component = self.rows.setdefault(ident, {
            "id": ident, "material": material, "role": role, "state": state,
            "sources": list(sources), "level": level, "room": room,
            "walk": walk, "smooth": smooth, "notes": notes,
            "vertices": [], "faces": [],
        })
        if (material, role, state, level, room, walk) != tuple(component[key] for key in
                                                              ("material", "role", "state", "level", "room", "walk")):
            raise ValueError(f"Inconsistent component metadata {ident}")
        start = len(component["vertices"])
        component["vertices"].extend(mesh["vertices"])
        component["faces"].extend(tuple(start + int(i) for i in face) for face in mesh["faces"])
        return start

    def group(self, ident, role, sources, **kwargs):
        def add(material, mesh, smooth=False):
            return self.add(f"{ident}.{material}", material, mesh, role, sources, smooth=smooth, **kwargs)
        return add

    def room(self, key, level, name, use, bounds, *, state="inferred", sources=None, entry=None):
        row = {"id": key, "level": level, "name": name, "use": use, "state": state,
               "source_ids": list(sources or ("MT-ID",)), "local_bounds_m": list(bounds), "fixture_ids": []}
        if entry:
            row["entry_xyz"] = self.world([*entry, Z[level]])
        self.rooms.append(row)
        return row

    def path(self, name, level, points, clearance=.20):
        self.routes.append({"id": name, "level": level, "points": [self.world(p) for p in points], "clearance_m": clearance})

    def contact(self, name, point):
        self.contacts.append({"id": name, "xyz": self.world(point)})

    def anchor(self, ident, index):
        self.controls.append({"component_id": ident, "vertex_index": index,
                              "expected_xyz": self.world(self.rows[ident]["vertices"][index])})


def rings_in_rect(x0, y0, x1, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def rectangle_loft(rings):
    return loft([rings_in_rect(*r) for r in rings])


def translated(mesh, x=0, y=0, z=0):
    return {"vertices": [(a + x, b + y, c + z) for a, b, c in mesh["vertices"]], "faces": mesh["faces"]}


def rotated(mesh, angle, x=0, y=0):
    c, s = math.cos(angle), math.sin(angle)
    return {"vertices": [(c*a-s*b+x, s*a+c*b+y, z) for a,b,z in mesh["vertices"]], "faces": mesh["faces"]}


def polygonal(geometry):
    if geometry.geom_type in {"Polygon", "MultiPolygon"}:
        return geometry
    return unary_union([g for g in geometry.geoms if g.geom_type in {"Polygon", "MultiPolygon"}])


def rect_outline(bounds, inset=.04):
    x0,y0,x1,y1 = bounds
    return box(x0,y0,x1,y1).difference(box(x0+inset,y0+inset,x1-inset,y1-inset))


def sweep_track(track, radius=.021, sides=10):
    return tube(track, radius, sides)


def merge_meshes(items):
    vertices, faces = [], []
    for item in items:
        offset = len(vertices)
        vertices.extend(item["vertices"])
        faces.extend(tuple(offset+i for i in face) for face in item["faces"])
    return {"vertices": vertices, "faces": faces}

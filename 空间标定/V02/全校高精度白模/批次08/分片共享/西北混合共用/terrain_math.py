"""TIN helper subset reused from batch 07 prepare_site.py."""

import math

from shapely import constrained_delaunay_triangles
from shapely.geometry import Point, Polygon, box
from shapely.strtree import STRtree

def polygons(g):
    if g.is_empty:
        return
    if g.geom_type == "Polygon" and g.area > 1e-9:
        yield g
    elif hasattr(g, "geoms"):
        for item in g.geoms:
            yield from polygons(item)


def triangles(g):
    for part in polygons(g):
        if len(part.exterior.coords) == 4 and not part.interiors:
            yield part
        else:
            yield from (p for p in constrained_delaunay_triangles(part).geoms if p.area > 1e-9)


def plane_height(vertices, x, y):
    a, b, c = vertices
    dx, dy = x - a[0], y - a[1]
    ux, uy = b[0] - a[0], b[1] - a[1]
    vx, vy = c[0] - a[0], c[1] - a[1]
    det = ux * vy - vx * uy
    s = (dx * vy - dy * vx) / det
    t = (ux * dy - uy * dx) / det
    return a[2] + s * (b[2] - a[2]) + t * (c[2] - a[2])


class Surface:
    def __init__(self, vertices, faces):
        self.rows = [[vertices[i] for i in face] for face in faces]
        self.polygons = [Polygon([v[:2] for v in row]) for row in self.rows]
        self.tree = STRtree(self.polygons)

    def z(self, x, y):
        point = Point(x, y)
        for radius in (0., 2e-7):
            for i in self.tree.query(point.buffer(radius) if radius else point):
                if self.polygons[i].distance(point) <= radius:
                    return plane_height(self.rows[i], x, y)
        raise ValueError(f"显示地形没有覆盖 {(x, y)}")


class Mesh:
    def __init__(self):
        self.vertices, self.faces, self.groups = [], [], []
        self.keys = {}

    def add(self, triangle, getz, group="ground"):
        corners = list(triangle.exterior.coords)[:-1]
        if not triangle.exterior.is_ccw:
            corners.reverse()
        ids = []
        for x, y in corners:
            key = round(x, 8), round(y, 8)
            if key not in self.keys:
                self.keys[key] = len(self.vertices)
                self.vertices.append([x, y, getz(x, y)])
            ids.append(self.keys[key])
        if len(set(ids)) == 3:
            self.faces.append(ids)
            self.groups.append(group)

    def data(self):
        return {"vertices": self.vertices, "faces": self.faces, "groups": self.groups}


def cells(bounds, pitch=1.5):
    x0, y0, x1, y1 = bounds
    for i in range(math.floor(x0 / pitch), math.ceil(x1 / pitch)):
        for j in range(math.floor(y0 / pitch), math.ceil(y1 / pitch)):
            yield box(i * pitch, j * pitch, (i + 1) * pitch, (j + 1) * pitch)



"""Metric triangle support sampling on saved terrain and court beds."""

from collections import defaultdict
import json

import numpy as np


class Ground:
    def __init__(self, vertices, indexed_faces):
        self.tris = vertices[indexed_faces[:, :3]]
        self.codes = indexed_faces[:, 3]
        self.boxes = defaultdict(list)
        minimum = np.floor(self.tris.min(1)[:, :2] / 3).astype(int)
        maximum = np.floor(self.tris.max(1)[:, :2] / 3).astype(int)
        for i, (start, stop) in enumerate(zip(minimum, maximum)):
            for x in range(start[0], stop[0] + 1):
                for y in range(start[1], stop[1] + 1):
                    self.boxes[x, y].append(i)

    @classmethod
    def load(cls, filename, bounds):
        xx, yy, XX, YY = bounds
        with np.load(filename) as file:
            verts = file["vertices"]
            faces = file["faces"]
        keep = ((verts[:, 0] >= xx - 5) & (verts[:, 0] <= XX + 5)
                & (verts[:, 1] >= yy - 5) & (verts[:, 1] <= YY + 5))
        return cls(verts, faces[keep[faces[:, :3]].any(axis=1)])

    def sample(self, x, y):
        eligible = self.boxes.get((int(x // 3), int(y // 3)), [])
        if not eligible:
            return None
        tri = self.tris[eligible]
        a, b, c = np.moveaxis(tri, 1, 0)
        u, v = b - a, c - a
        d = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
        dx, dy = x - a[:, 0], y - a[:, 1]
        d_safe = np.where(abs(d) < 1.e-10, 1, d)
        m = (dx * v[:, 1] - dy * v[:, 0]) / d_safe
        n = (u[:, 0] * dy - u[:, 1] * dx) / d_safe
        good = np.where((abs(d) > 1.e-10) & (m >= -1.e-7) & (n >= -1.e-7) & (m + n <= 1.0000001))[0]
        if not len(good):
            return None
        z = a[:, 2] + u[:, 2] * m + v[:, 2] * n
        i = max(good, key=lambda p: z[p])
        return float(z[i]), int(self.codes[eligible[i]])


def load_court(filename):
    sources = json.loads(filename.read_text(encoding="utf-8"))
    vertices = []
    triangles = []
    for index, entry in enumerate(sources):
        offset = len(vertices)
        vertices.extend(entry["vertices"])
        triangles.extend([*(vertex + offset for vertex in tri), index] for tri in entry["top_triangles"])
    return Ground(np.asarray(vertices), np.asarray(triangles)), sources

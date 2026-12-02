"""Local earthwork and smooth daylighting on a frozen terrain reference."""

from collections import Counter
from itertools import pairwise

import numpy as np
from shapely.geometry import Point

from terrain_context_imports import HeightField, mesh_on_ground, positive_integrals, xy_area_batch


def mesh_arrays(mesh):
    return np.asarray(mesh["vertices"], dtype=float), np.asarray(mesh["faces"], dtype=int)


def smooth_weight(u):
    return 1 - (u**3 * (10 + u * (-15 + 6 * u)))


def weighted_quantile(samples, weights, q):
    order = np.argsort(samples)
    total = np.cumsum(weights[order])
    return float(samples[order[np.searchsorted(total / total[-1], q)]])


def gradients(triangles):
    disp = triangles[:, 1:] - triangles[:, :1]
    return np.linalg.solve(disp[:, :, :2], disp[:, :, 2:])[..., 0]


def design_domain(footprint, pool_guard, width, platform_margin, bands):
    buffers = [footprint.buffer(platform_margin + width * i / bands, quad_segs=8) for i in range(bands + 1)]
    platform = buffers[0]
    limit = buffers[-1].difference(pool_guard)
    if limit.geom_type != "Polygon" or not limit.covers(platform):
        raise ValueError("试显坡脚范围无法完整包住平台")
    return platform, limit, [b.intersection(limit) for b in buffers]


def earthwork_layout(field, platform, limit, rings):
    raw_pad = mesh_on_ground(field, [platform])
    raw_ramp = mesh_on_ground(field, [b.difference(a) for a, b in pairwise(rings)])
    vertices, faces = mesh_arrays(raw_ramp)
    w = []
    for x, y, _ in vertices:
        point = Point(x, y)
        inner, outer = point.distance(platform), point.distance(limit.boundary)
        if inner < 1e-7:
            w.append(1.0)
        elif outer < 1e-7:
            w.append(0.0)
        else:
            w.append(smooth_weight(inner / (inner + outer)))
    return raw_pad, raw_ramp, np.asarray(w)


class CutFillModel:
    """Volumes integrate the signed design delta exactly over the display triangles."""

    def __init__(self, pad, ramp, ramp_weights):
        points, triangles = zip(mesh_arrays(pad), mesh_arrays(ramp), strict=True)
        slabs = [v[f] for v, f in zip(points, triangles, strict=True)]
        areas = [xy_area_batch(part) for part in slabs]
        pad_weights = np.ones_like(slabs[0][:, :, 2])
        self.ramp_weights = ramp_weights
        self.areas = np.concatenate(areas)
        self.terrain = np.concatenate([part[:, :, 2] for part in slabs], axis=0)
        self.weights = np.concatenate([pad_weights, ramp_weights[triangles[1]]], axis=0)
        self.effective_area = float(self.areas @ self.weights.mean(axis=1))
        self.level = float((self.areas @ (self.weights * self.terrain).mean(axis=1)) / self.effective_area)

    def volumes(self, h):
        diff = self.weights * (h - self.terrain)
        fill_area, fill = positive_integrals(self.areas, diff)
        cut_area, cut = positive_integrals(self.areas, -diff)
        return {
            "height_m": h, "cut_m3": cut, "fill_m3": fill, "total_m3": cut + fill, "net_fill_m3": fill - cut,
            "cut_area_m2": cut_area, "fill_area_m2": fill_area,
            "maximum_cut_m": float(max(0, -diff.min())), "maximum_fill_m": float(max(0, diff.max())),
        }

    def least_total(self):
        low, high = float(self.terrain.min()), float(self.terrain.max())
        for _ in range(40):
            a, b = low + (high - low) / 3, high - (high - low) / 3
            if self.volumes(a)["total_m3"] > self.volumes(b)["total_m3"]:
                low = a
            else:
                high = b
        return self.volumes((low + high) / 2)


def apply_level(mesh, weights, height):
    points, _ = mesh_arrays(mesh)
    points[:, 2] += weights * (height - points[:, 2])
    return mesh | {"vertices": points.tolist()}


def naturalness(before, after, vertex_weights):
    v0, faces = mesh_arrays(before)
    v1, _ = mesh_arrays(after)
    t0, t1 = v0[faces], v1[faces]
    g0, g1 = gradients(t0), gradients(t1)
    areas = xy_area_batch(t1)
    slope = 100 * np.linalg.norm(g1, axis=1)
    point_weights = vertex_weights[faces]
    inner_diffs, inner_lengths, outer_diffs, outer_lengths = [], [], [], []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        length = np.linalg.norm(t1[:, a, :2] - t1[:, b, :2], axis=1)
        inner = (point_weights[:, a] == 1) & (point_weights[:, b] == 1)
        outer = (point_weights[:, a] == 0) & (point_weights[:, b] == 0)
        inner_diffs.extend(100 * np.linalg.norm(g1[inner], axis=1))
        inner_lengths.extend(length[inner])
        outer_diffs.extend(100 * np.linalg.norm((g1 - g0)[outer], axis=1))
        outer_lengths.extend(length[outer])
    return {
        "transition_area_weighted_p95_grade_pct": weighted_quantile(slope, areas, .95),
        "transition_area_weighted_median_grade_pct": weighted_quantile(slope, areas, .50),
        "transition_max_grade_pct": float(max(slope)),
        "outer_edge_grade_jump_p95_percentage_points": weighted_quantile(np.asarray(outer_diffs), np.asarray(outer_lengths), .95),
        "platform_edge_grade_jump_p95_percentage_points": weighted_quantile(np.asarray(inner_diffs), np.asarray(inner_lengths), .95),
        "outer_edge_max_height_error_m": float(np.max(np.abs(v1[vertex_weights == 0, 2] - v0[vertex_weights == 0, 2]))),
        "outer_edge_compared_length_m": float(sum(outer_lengths)),
    }


def join_continuous(surfaces):
    vertices, faces, index = [], [], {}
    for mesh in surfaces:
        ids = []
        for xyz in mesh["vertices"]:
            xy = tuple(round(v, 8) for v in xyz[:2])
            if xy not in index:
                index[xy] = len(vertices)
                vertices.append(xyz)
            elif abs(vertices[index[xy]][2] - xyz[2]) > 1e-6:
                raise ValueError("相同 XY 处的整平显示高程冲突")
            ids.append(index[xy])
        faces.extend([ids[i] for i in face] for face in mesh["faces"])
    return {"vertices": vertices, "faces": faces}


def edge_integrity(mesh, extent):
    incidence = Counter(tuple(sorted(edge)) for face in mesh["faces"] for edge in pairwise([*face, face[0]]))
    boundary = [e for e, n in incidence.items() if n == 1]
    vertices = mesh["vertices"]
    unpaired = [ab for ab in boundary if extent.boundary.distance(Point((np.array(vertices[ab[0]]) + vertices[ab[1]])[:2] / 2)) > 1e-6]
    return {"internal_unpaired_edges": len(unpaired), "overused_edges": sum(v > 2 for v in incidence.values())}


def display_field(mesh):
    vertices, faces = mesh_arrays(mesh)
    return HeightField(vertices, [], faces, {})

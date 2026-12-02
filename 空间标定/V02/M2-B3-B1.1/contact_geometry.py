"""Build and compare three reversible placement geometries for the same footprint."""

from collections import Counter
from itertools import pairwise

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from terrain_surface import mesh_on_ground, parts, projected_mesh_area


def surface_vertices(mesh):
    return np.asarray(mesh["vertices"], dtype=float)


def closed_solid(lower, upper_z):
    vertices, triangles = lower["vertices"], lower["faces"]
    n = len(vertices)
    top = [[x, y, upper_z] for x, y, _ in vertices]
    directed = [(u, v) for face in triangles for u, v in pairwise([*face, face[0]])]
    counts = Counter(tuple(sorted(edge)) for edge in directed)
    sides = [[u, v, v + n, u + n] for u, v in directed if counts[tuple(sorted((u, v)))] == 1]
    faces = [face[::-1] for face in triangles] + [[i + n for i in face] for face in triangles] + sides
    incidence = Counter(tuple(sorted(edge)) for face in faces for edge in pairwise([*face, face[0]]))
    if set(incidence.values()) != {2} or min(upper_z - p[2] for p in vertices) <= 0:
        raise ValueError("展示体的上下表面与封边无法组成有效闭合壳")
    return {
        "vertices": vertices + top, "faces": faces,
        "lower_contact_native_mappings": lower["native_vertex_mappings"], "lower_vertex_count": n,
    }


def triangle_areas(xy_triangles):
    a = xy_triangles[:, 1] - xy_triangles[:, 0]
    b = xy_triangles[:, 2] - xy_triangles[:, 0]
    return np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2


def volume_under_plane(lower, upper_z):
    triangles = surface_vertices(lower)[np.asarray(lower["faces"])]
    areas = triangle_areas(triangles[:, :, :2])
    return float(areas @ (upper_z - triangles[:, :, 2].mean(axis=1)))


def constant_surface(raw_surface, height):
    return {"vertices": [[x, y, height] for x, y, _ in raw_surface["vertices"]], "faces": raw_surface["faces"],
            "support_native_mappings": raw_surface["native_vertex_mappings"]}


def positive_linear_volume(triangle):
    """Integrate the positive part of a piecewise-linear residual over one triangle."""
    polygon = []
    for a, b in pairwise([*triangle, triangle[0]]):
        if a[2] >= 0:
            polygon.append(a)
        if a[2] * b[2] < 0:
            t = a[2] / (a[2] - b[2])
            polygon.append(a + (b - a) * t)
    if len(polygon) < 3:
        return 0.0
    fans = np.asarray([[polygon[0], u, v] for u, v in pairwise(polygon[1:])])
    return float(triangle_areas(fans[:, :, :2]) @ fans[:, :, 2].mean(axis=1))


def earthwork(mesh, original):
    adjusted = surface_vertices(mesh)
    delta = adjusted[:, 2] - surface_vertices(original)[:, 2]
    residual = np.column_stack([adjusted[:, :2], delta])
    faces = np.asarray(mesh["faces"])
    additions = sum(positive_linear_volume(t) for t in residual[faces])
    residual[:, 2] *= -1
    removals = sum(positive_linear_volume(t) for t in residual[faces])
    return float(additions), float(removals), float(delta.min()), float(delta.max())


def grade_statistics(surface):
    tri = surface_vertices(surface)[np.asarray(surface["faces"])]
    changes = tri[:, 1:] - tri[:, :1]
    gradient = np.linalg.solve(changes[:, :, :2], changes[:, :, 2:])[:, :, 0]
    slope_percent = np.linalg.norm(gradient, axis=1) * 100
    zone_area = triangle_areas(tri[:, :, :2])
    order = np.argsort(slope_percent)
    weights = np.cumsum(zone_area[order]) / zone_area.sum()
    return {
        "area_weighted_median": float(slope_percent[order[np.searchsorted(weights, .50)]]),
        "area_weighted_p95": float(slope_percent[order[np.searchsorted(weights, .95)]]),
        "maximum": float(slope_percent.max()),
    }


def platform_surfaces(field, outline, view, base, config):
    inner_radius, span = config["pad_margin_m"], config["transition_width_m"]
    count = config["transition_band_count"]
    rings = [
        outline.buffer(inner_radius + span * i / count, quad_segs=config["buffer_quad_segments"])
        for i in range(count + 1)
    ]
    inner, outer = rings[0], rings[-1]
    if not view.covers(outer):
        raise ValueError("诊断平台超过局部进行比较的范围")
    pad_original = mesh_on_ground(field, [inner])
    pad = constant_surface(pad_original, base)
    transition_raw = mesh_on_ground(field, [b.difference(a) for a, b in pairwise(rings)])
    blend, weights = [], []
    for x, y, terrain in transition_raw["vertices"]:
        p = Point(x, y)
        d_in = p.distance(inner)
        d_out = p.distance(outer.boundary)
        w = 0.0 if d_in < 1e-7 else 1.0 if d_out < 1e-7 else d_in / (d_in + d_out)
        weights.append(w)
        blend.append([x, y, base + w * (terrain - base)])
    transition = {
        "vertices": blend, "faces": transition_raw["faces"], "support_native_mappings": transition_raw["native_vertex_mappings"],
        "natural_terrain_weight": weights,
    }
    remainder = mesh_on_ground(field, [view.difference(outer)])
    pad_fill, pad_cut, pad_min, pad_max = earthwork(pad, pad_original)
    ramp_fill, ramp_cut, ramp_min, ramp_max = earthwork(transition, transition_raw)
    outer_residual = [abs(p[2] - field.z_mapping(p[:2])[0]) for p, w in zip(blend, weights) if w == 1.0]
    inner_residual = [abs(p[2] - base) for p, w in zip(blend, weights) if w == 0.0]
    area = sum(projected_mesh_area(s) for s in (pad, transition, remainder))
    if not outer_residual or not inner_residual or abs(area - view.area) > .001:
        raise ValueError("整平、过渡与未整平地面无法闭合")
    metrics = {
        "flat_pad_area_m2": inner.area, "transition_area_m2": outer.area - inner.area, "influence_area_m2": outer.area,
        "pad_display_z_m": base, "cut_m3_of_display_model": pad_cut + ramp_cut,
        "fill_m3_of_display_model": pad_fill + ramp_fill,
        "extreme_display_z_delta_over_platform_and_transition_m": [min(pad_min, ramp_min), max(pad_max, ramp_max)],
        "max_transition_outer_seam_error_m": max(outer_residual),
        "max_transition_inner_seam_error_m": max(inner_residual),
        "xy_partition_area_error_m2": area - view.area,
        "retaining_wall_status": "no_geometry_in_trial", "entrance_and_step_status": "explicit_empty_interface",
        "transition_mesh_vertices": len(transition["vertices"]), "transition_mesh_faces": len(transition["faces"]),
        "transition_face_grades_percent_display_only": grade_statistics(transition),
    }
    return pad, transition, remainder, inner, outer, metrics


def profile(surface, line):
    samples = {}
    vertices = surface_vertices(surface)
    for triangle in vertices[np.asarray(surface["faces"])]:
        xy = triangle[:, :2]
        basis = np.transpose(xy[1:] - xy[0])
        if abs(np.linalg.det(basis)) < 1e-12:
            continue
        for segment in parts(line.intersection(Polygon(xy)), "LineString"):
            for endpoint in (segment.coords[0], segment.coords[-1]):
                u, v = np.linalg.solve(basis, np.asarray(endpoint) - xy[0])
                z = (1 - u - v) * triangle[0, 2] + u * triangle[1, 2] + v * triangle[2, 2]
                distance = line.project(Point(endpoint))
                k = round(distance, 7)
                if k in samples and abs(samples[k][1] - z) > 1e-5:
                    raise ValueError("同一剖面采样点在地表片之间出现异常高差")
                samples[k] = [distance, float(z)]
    return [samples[k] for k in sorted(samples)]


def footprint_projection(mesh):
    vertices = surface_vertices(mesh)
    shift = mesh.get("location", [0, 0, 0])
    polygons = []
    for face in mesh["faces"]:
        poly = Polygon((vertices[i, :2] + shift[:2] for i in face))
        if poly.area > 1e-9:
            polygons.append(poly)
    return unary_union(polygons)

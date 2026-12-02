"""Measure under-footprint contact on the frozen terrain and on two alternatives."""

import numpy as np
from pyproj import Transformer
from rasterio.io import MemoryFile
from shapely.geometry import LineString, Point

from terrain_surface import mesh_on_ground, parts

ZERO_M = 1e-9
SURFACES = ("frozen_NW_SE", "opposite_NE_SW", "native_bilinear")


def triangles(mesh):
    return np.asarray(mesh["vertices"])[np.asarray(mesh["faces"])]


def xy_area_batch(vertices):
    a = vertices[:, 1, :2] - vertices[:, 0, :2]
    b = vertices[:, 2, :2] - vertices[:, 0, :2]
    return np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2


def positive_integrals(areas, heights):
    """Integrate where the linear triangle field is positive, split at its exact zero contour."""
    lo, mid, hi = np.sort(heights, axis=1).T
    a, v = np.zeros_like(areas), np.zeros_like(areas)
    whole = (lo >= 0) & (hi > 0)
    a[whole] = areas[whole]
    v[whole] = areas[whole] * (lo[whole] + mid[whole] + hi[whole]) / 3
    crossing = (lo < 0) & (hi > 0)
    one = crossing & (mid <= 0)
    a[one] = areas[one] * (hi[one] / (hi[one] - lo[one])) * (hi[one] / (hi[one] - mid[one]))
    v[one] = a[one] * hi[one] / 3
    two = crossing & ~one
    below = areas[two] * (-lo[two] / (mid[two] - lo[two])) * (-lo[two] / (hi[two] - lo[two]))
    a[two] = areas[two] - below
    v[two] = areas[two] * (lo[two] + mid[two] + hi[two]) / 3 + below * (-lo[two]) / 3
    return float(a.sum()), float(v.sum())


def summarize_contact(vertices, terrain_z, base_z):
    areas = xy_area_batch(vertices)
    gaps = base_z - terrain_z
    zero_snapped = np.where(np.abs(gaps) <= ZERO_M, 0, gaps)
    positive_area, fill = positive_integrals(areas, zero_snapped)
    negative_area, cut = positive_integrals(areas, -zero_snapped)
    zero_area = float(areas[np.all(zero_snapped == 0, axis=1)].sum())
    if abs(positive_area + negative_area + zero_area - float(areas.sum())) > 1e-6:
        raise ValueError("建筑轮廓的正负间隙面积未闭合")
    low, high = float(gaps.min()), float(gaps.max())
    if low > ZERO_M:
        contact = "fully_positive"
    elif high < -ZERO_M:
        contact = "fully_negative"
    elif low < -ZERO_M and high > ZERO_M:
        contact = "mixed"
    else:
        contact = "tangent_or_flat"
    return {
        "terrain_min_max_z_m": [float(terrain_z.min()), float(terrain_z.max())],
        "gap_min_max_m": [low, high],
        "positive_gap_area_m2": positive_area, "negative_gap_area_m2": negative_area,
        "zero_gap_area_m2": zero_area, "footprint_area_m2": float(areas.sum()),
        "maximum_clearance_m": max(high, 0.0), "maximum_burial_depth_m": max(-low, 0.0),
        "positive_gap_integral_preview_fill_m3": fill, "negative_gap_integral_m3": cut,
        "contact_sign": contact,
    }


class BilinearNative:
    def __init__(self, raster_bytes, origin, h0):
        self.origin = [origin["easting_m"], origin["northing_m"]]
        self.h0 = h0
        with MemoryFile(raster_bytes) as memory, memory.open() as dataset:
            self.inverse_affine = ~dataset.transform
            self.to_native = Transformer.from_crs(32649, dataset.crs, always_xy=True)
            self.values = dataset.read(1, masked=True).astype(float).filled(np.nan)

    def get(self, xy):
        absolute = np.asarray(xy).reshape(-1, 2) + self.origin
        p = self.to_native.transform(absolute[:, 0], absolute[:, 1])
        u, v = (z - .5 for z in (self.inverse_affine * p))
        col, row = np.floor(u).astype(int), np.floor(v).astype(int)
        if (col.min() < 0 or row.min() < 0 or col.max() >= self.values.shape[1] - 1
                or row.max() >= self.values.shape[0] - 1):
            raise ValueError("双线性诊断超出原 DEM 的中心格网")
        dx, dy = u - col, v - row
        z = ((1 - dx) * ((1 - dy) * self.values[row, col] + dy * self.values[row + 1, col])
             + dx * ((1 - dy) * self.values[row, col + 1] + dy * self.values[row + 1, col + 1])) - self.h0
        if not np.isfinite(z).all():
            raise ValueError("双线性诊断引用了无效原生节点")
        return z.reshape(np.asarray(xy).shape[:-1])


def bisect_triangles(tri):
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return np.concatenate([np.stack((u, v, w), axis=1) for u, v, w in
                           ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))], axis=0)


def bilinear_comparison(initial, bilinear, z, levels):
    current = initial
    results = {}
    for step in range(1, max(levels) + 1):
        current = bisect_triangles(current)
        if step in levels:
            values = bilinear.get(current[:, :, :2])
            data = summarize_contact(current, values, z)
            results[str(step)] = data | {
                "maximum_sampled_abs_difference_from_frozen_m": float(np.max(np.abs(current[:, :, 2] - values))),
                "triangle_count": len(current),
            }
    last, prior = results[str(levels[-1])], results[str(levels[-2])]
    final = last | {
        "estimation_method": "bilinear_native_samples_with_piecewise_linear_contour_integration",
        "subdivision_levels_tested": levels,
        "last_refinement_absolute_differences": {
            key: abs(last[key] - prior[key]) for key in (
                "positive_gap_area_m2", "negative_gap_area_m2", "positive_gap_integral_preview_fill_m3",
                "maximum_clearance_m", "maximum_burial_depth_m", "maximum_sampled_abs_difference_from_frozen_m",
            )
        },
    }
    return final, results


def exact_triangle_surface_difference(footprint, primary, alternate):
    maximum = 0.0
    for i in primary.tree.query(footprint, predicate="intersects"):
        cut = primary.regions[i].intersection(footprint)
        for j in alternate.tree.query(cut, predicate="intersects"):
            for polygon in parts(cut.intersection(alternate.regions[j]), "Polygon"):
                if polygon.area <= 0:
                    continue
                for ring in (polygon.exterior, *polygon.interiors):
                    for xy in ring.coords:
                        diff = primary.z_mapping(xy, i)[0] - alternate.z_mapping(xy, j)[0]
                        maximum = max(maximum, abs(diff))
    return maximum


def ground_diagnostics(footprint, primary, alternate, bilinear, base_z, levels):
    main_mesh = mesh_on_ground(primary, [footprint])
    other_mesh = mesh_on_ground(alternate, [footprint])
    main = triangles(main_mesh)
    other = triangles(other_mesh)
    before = summarize_contact(main, main[:, :, 2], base_z)
    reversed_tri = summarize_contact(other, other[:, :, 2], base_z)
    refined, convergence = bilinear_comparison(main, bilinear, base_z, levels)
    if max(abs(rec["footprint_area_m2"] - footprint.area) for rec in (before, reversed_tri, refined)) > .001:
        raise ValueError("建筑轮廓超出用于诊断的冻结地形网格，或裁切面缺失")
    before["estimation_method"] = "exact_clipped_triangles"
    reversed_tri["estimation_method"] = "exact_clipped_triangles"
    reversed_tri["exact_maximum_abs_difference_from_frozen_m"] = exact_triangle_surface_difference(footprint, primary, alternate)
    assumptions = dict(zip(SURFACES, (before, reversed_tri, refined), strict=True))
    for method, measure in assumptions.items():
        measure["positive_area_change_from_frozen_m2"] = measure["positive_gap_area_m2"] - before["positive_gap_area_m2"]
        measure["negative_area_change_from_frozen_m2"] = measure["negative_gap_area_m2"] - before["negative_gap_area_m2"]
    return main_mesh, {
        "by_method": assumptions,
        "triangle_diagonal_changes_contact_sign": before["contact_sign"] != reversed_tri["contact_sign"],
        "any_interpolation_changes_contact_sign": len({row["contact_sign"] for row in assumptions.values()}) > 1,
        "bilinear_refinement": convergence,
    }


def edge_slopes(geometry, field, radius):
    band = geometry.buffer(radius).difference(geometry)
    weights, grades = [], []
    for index in field.tree.query(band, predicate="intersects"):
        area = band.intersection(field.regions[index]).area
        if area <= 1e-6:
            continue
        tri = field.nodes[field.faces[index]]
        grad = np.linalg.solve(tri[1:, :2] - tri[0, :2], tri[1:, 2] - tri[0, 2])
        weights.append(area)
        grades.append(np.linalg.norm(grad) * 100)
    order = np.argsort(grades)
    cumulative = np.cumsum(np.asarray(weights)[order]) / sum(weights)
    return {
        "outer_band_radius_m": radius, "raw_triangle_facets": len(grades),
        "reference_band_coverage_pct": 100 * sum(weights) / band.area,
        "min_percent": float(min(grades)), "max_percent": float(max(grades)),
        "area_weighted_median_percent": float(grades[order[np.searchsorted(cumulative, .5)]]),
        "area_weighted_p95_percent": float(grades[order[np.searchsorted(cumulative, .95)]]),
        "method": "gradient_of_frozen_facets_weighted_by_intersection_in_outer_band",
    }


def cross_section(geometry, surface, primary, alternate, bilinear, base_z, axis_basis):
    raw = np.asarray(surface["vertices"])
    a, b = raw[np.argmin(raw[:, 2]), :2], raw[np.argmax(raw[:, 2]), :2]
    direction = b - a
    if np.linalg.norm(direction) < .01:
        direction = np.array([1.0, 0.0])
        b = a + direction
    unit = direction / np.linalg.norm(direction)
    line = LineString([a - unit * 2, b + unit * 2])
    positions = {}
    for field in (primary, alternate):
        for x, y, z in field.line(line, max_step=.4):
            positions[round(line.project(Point(x, y)), 8)] = (x, y)
    ordered = sorted(positions.items())
    coords = [xy for _, xy in ordered]
    approximate = bilinear.get(coords)
    data = [[s, base_z - primary.z_mapping(xy)[0], base_z - alternate.z_mapping(xy)[0], base_z - float(h)]
            for (s, xy), h in zip(ordered, approximate, strict=True)]
    intervals = [[line.project(Point(piece.coords[0])), line.project(Point(piece.coords[-1]))]
                 for piece in parts(line.intersection(geometry), "LineString")]
    return {"horizontal_axis": "plan_distance_m", "section_axis_used_terrain_extrema": axis_basis,
            "line_local_xy": list(line.coords), "footprint_intervals_m": intervals,
            "columns": ["distance_m", *SURFACES], "samples": data}

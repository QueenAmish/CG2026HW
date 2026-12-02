"""Measure source raster coverage and test display-base sampling without assigning heights."""

from dataclasses import dataclass

import numpy as np
import shapely
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.io import MemoryFile
from shapely.geometry import Polygon, box, mapping
from shapely.ops import transform, unary_union

DEM = "south-campus-fabdem-v1-2.tif"
WORLDCOVER = "south-campus-esa-worldcover-2021.tif"
CANOPY = "south-campus-meta-wri-canopy-height.tif"
UTM = "EPSG:32649"


def raster_summary(content, scope, kind, thresholds=()):
    with MemoryFile(content) as memory, memory.open() as raster:
        to_native = Transformer.from_crs(UTM, raster.crs, always_xy=True)
        from_native = Transformer.from_crs(raster.crs, UTM, always_xy=True)
        native_scope = transform(to_native.transform, scope)
        bounds = transform(from_native.transform, box(*raster.bounds).segmentize(max(raster.res) * 16))
        band = raster.read(1, masked=True)
        inner = geometry_mask([mapping(native_scope)], band.shape, raster.transform, invert=True)
        valid = inner & ~np.ma.getmaskarray(band) & np.isfinite(band.data)
        values = band.data[valid]
        result = {
            "native_crs": str(raster.crs),
            "native_grid_step": list(raster.res),
            "native_nodata": raster.nodata,
            "raster_extent_coverage_pct": 100 * scope.intersection(bounds).area / scope.area,
            "pixel_centers_in_scope": int(inner.sum()),
            "valid_numeric_pixels": int(len(values)),
            "valid_center_pct": 100 * len(values) / int(inner.sum()) if inner.any() else None,
        }
    if not len(values):
        return result
    if kind == "classes":
        codes, counts = np.unique(values, return_counts=True)
        result["classes"] = {
            str(code): {"count": int(count), "pct_of_valid_centers": 100 * int(count) / len(values)}
            for code, count in zip(codes, counts)
        }
        return result
    result["numeric_summary_m"] = distribution(values)
    result["zero_value_pixels"] = int(np.count_nonzero(values == 0))
    for limit in thresholds:
        over = values[values >= limit]
        result[f"at_least_{limit}m"] = {
            "count": int(len(over)),
            "pct_of_valid_centers": 100 * len(over) / len(values),
            "conditional_height_m": distribution(over),
        }
    return result


def distribution(values):
    if not len(values):
        return None
    quantiles = [0, .10, .25, .50, .75, .90, 1]
    names = ["min", "p10", "q1", "median", "q3", "p90", "max"]
    result = dict(zip(names, map(float, np.quantile(values, quantiles))))
    result["iqr"] = result["q3"] - result["q1"]
    result["range"] = result["max"] - result["min"]
    return result


def exterior_support(geometry):
    parts = [geometry] if geometry.geom_type == "Polygon" else geometry.geoms
    return unary_union([Polygon(p.exterior) for p in parts])


@dataclass
class GroundGrid:
    row_col: np.ndarray
    xy: np.ndarray
    height: np.ndarray
    invalid: np.ndarray
    outside_campus: np.ndarray
    building_contact: np.ndarray
    water_contact: np.ndarray

    @classmethod
    def load(cls, content, campus, buildings, water):
        with MemoryFile(content) as memory, memory.open() as raster:
            if raster.crs.to_epsg() != 4326 or raster.tags().get("VERTICAL_DATUM") != "EGM2008":
                raise ValueError("FABDEM CRS or height datum differs from V01")
            band = raster.read(1, masked=True)
            height = band.data.ravel()
            invalid = np.ma.getmaskarray(band).ravel() | ~np.isfinite(height)
            rows, cols = np.indices(band.shape).reshape(2, -1)
            project = Transformer.from_crs(raster.crs, UTM, always_xy=True)

            def positions(dx, dy):
                lon, lat = raster.transform * (cols + dx, rows + dy)
                return np.column_stack(project.transform(lon, lat))

            xy = positions(.5, .5)
            corners = np.stack([positions(*offset) for offset in ((0, 0), (1, 0), (1, 1), (0, 1))], axis=1)
        cells = shapely.polygons(corners)
        shapely.prepare(campus)
        outside = ~shapely.covers(campus, cells)

        def contact(footprints):
            shapely.prepare(footprints)
            hit = shapely.intersects(footprints, cells)
            hit[hit.copy()] = shapely.area(shapely.intersection(footprints, cells[hit])) > 1e-6
            return hit

        return cls(np.column_stack([rows, cols]), xy, height, invalid, outside, contact(buildings), contact(water))

    def measure(self, geometry, radius_m):
        exterior = exterior_support(geometry)
        distance = shapely.distance(shapely.points(self.xy), exterior)
        nearby = (distance > 0) & (distance <= radius_m)
        valid = nearby & ~(self.invalid | self.outside_campus | self.building_contact | self.water_contact)
        center = exterior.centroid
        quadrant = (self.xy[valid, 0] >= center.x).astype(int) + 2 * (self.xy[valid, 1] >= center.y).astype(int)
        return {
            "radius_m": radius_m,
            "centers_in_exterior_ring": int(nearby.sum()),
            "excluded_flags_may_overlap": {
                key: int(np.count_nonzero(nearby & mask))
                for key, mask in (("invalid", self.invalid), ("outside_campus_cell", self.outside_campus),
                                  ("building_cell", self.building_contact), ("water_cell", self.water_contact))
            },
            "valid_native_pixels": int(valid.sum()),
            "quadrants_occupied": len(set(quadrant)),
            "valid_indices_row_col_0_based": self.row_col[valid].tolist(),
            "sample_egm2008_m": distribution(self.height[valid]),
        }


def base_trial(grid, geometry, policy):
    inner, outer = (grid.measure(geometry, policy[key]) for key in ("inner_radius_m", "outer_radius_m"))

    def failures(sample):
        numbers = sample["sample_egm2008_m"]
        checks = {
            "too_few_pixels": sample["valid_native_pixels"] < policy["min_valid_native_pixels"],
            "too_few_quadrants": sample["quadrants_occupied"] < policy["min_quadrants"],
            "iqr_too_large": numbers is not None and numbers["iqr"] > policy["max_iqr_m"],
            "range_too_large": numbers is not None and numbers["range"] > policy["max_range_m"],
        }
        return [label for label, failed in checks.items() if failed]

    for sample in (inner, outer):
        sample["failed_checks"] = failures(sample)
    a, b = [sample["sample_egm2008_m"] for sample in (inner, outer)]
    difference = abs(a["median"] - b["median"]) if a and b else None
    blockers = []
    if inner["valid_native_pixels"] < policy["min_inner_support_if_using_outer"]:
        blockers.append("too_few_nearby_pixels")
    if difference is not None and difference > policy["max_inner_outer_median_difference_m"]:
        blockers.append("medians_disagree")
    qualifier = next((sample for sample in (inner, outer) if not sample["failed_checks"]), None)
    return {
        "inner": inner,
        "outer": outer,
        "absolute_median_difference_m": difference,
        "cross_radius_blockers": blockers,
        "passing_radius_m": qualifier["radius_m"] if qualifier and not blockers else None,
        "status": "diagnostic_only",
    }

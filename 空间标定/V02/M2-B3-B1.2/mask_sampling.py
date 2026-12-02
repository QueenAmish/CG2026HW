"""Keep OSM and Overture masks separate and audit exclusions on the source lattice."""

import hashlib
import json
from zipfile import ZipFile

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from rasterio.io import MemoryFile
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

from analyze_candidates import to_geographic, to_utm
from raster_diagnostics import GroundGrid, base_trial, exterior_support

OVERTURE_MEMBER = "south-campus-overture-buildings.geojson"
AREA_LIMIT_M2 = 1e-6
BITS = {"confirmed_building": 1, "potential_building": 2, "water": 4, "outside_campus": 8, "invalid": 16}


def read_potential(package_path):
    with ZipFile(package_path) as package:
        metadata = json.loads(package.read("sources.json"))["files"][OVERTURE_MEMBER]
        contents = package.read(OVERTURE_MEMBER)
    if hashlib.sha256(contents).hexdigest() != metadata["sha256"]:
        raise ValueError("Overture 冻结条目指纹不符")
    source = json.loads(contents)["features"]
    features = [f for f in source if not any(s.get("dataset") == "OpenStreetMap" for s in f["properties"]["sources"])]
    ids = [f["id"] for f in features]
    geoms = [to_utm(shape(f["geometry"])) for f in features]
    if len(source) != 462 or len(set(ids)) != len(ids) or len(geoms) != 166 or not all(g.is_valid for g in geoms):
        raise ValueError("补充掩膜与 V01 的 166 个独立来源轮廓不一致")
    return features, geoms, metadata


def native_cells(content, row_col):
    with MemoryFile(content) as memory, memory.open() as dem:
        convert = Transformer.from_crs(dem.crs, 32649, always_xy=True)
        corners = np.stack([
            np.column_stack(convert.transform(*(dem.transform * (row_col[:, 1] + dx, row_col[:, 0] + dy))))
            for dx, dy in ((0, 0), (1, 0), (1, 1), (0, 1))
        ], axis=1)
        return shapely.polygons(corners), dem.transform, dem.crs, (dem.height, dem.width)


def clipped_areas(mask, cells):
    hit = shapely.intersects(mask, cells)
    areas = np.zeros(len(cells))
    areas[hit] = shapely.area(shapely.intersection(mask, cells[hit]))
    return areas


class ExclusionAudit:
    def __init__(self, raster_bytes, campus, registered_parts, potential_features, potential_geometries, water_parts):
        self.confirmed_features = [r for r in registered_parts if r["geometry"] is not None]
        self.potential_features = potential_features
        confirmed = unary_union([r["geometry"] for r in self.confirmed_features])
        water = unary_union([r["geometry"] for r in water_parts])
        potential = unary_union(potential_geometries)
        self.baseline = GroundGrid.load(raster_bytes, campus, confirmed, water)
        self.cells, self.affine, self.crs, self.shape = native_cells(raster_bytes, self.baseline.row_col)
        self.areas = {name: clipped_areas(mask, self.cells) for name, mask in (
            ("confirmed_building", confirmed), ("potential_building", potential), ("water", water),
        )}
        self.flags = {name: area > AREA_LIMIT_M2 for name, area in self.areas.items()}
        self.flags.update(outside_campus=self.baseline.outside_campus, invalid=self.baseline.invalid)
        if not (np.array_equal(self.flags["confirmed_building"], self.baseline.building_contact)
                and np.array_equal(self.flags["water"], self.baseline.water_contact)):
            raise ValueError("像元整格面积规则与旧口径的基础掩膜不一致")
        self.potential_only = self.flags["potential_building"] & ~(
            self.baseline.building_contact | self.baseline.water_contact | self.baseline.outside_campus | self.baseline.invalid
        )
        self.conservative = GroundGrid(
            self.baseline.row_col, self.baseline.xy, self.baseline.height, self.baseline.invalid,
            self.baseline.outside_campus, self.baseline.building_contact | self.flags["potential_building"],
            self.baseline.water_contact,
        )
        self.codes = sum(a.astype("uint8") * BITS[key] for key, a in self.flags.items())
        self.locations = {tuple(map(int, ij)): i for i, ij in enumerate(self.baseline.row_col)}
        self.points = shapely.points(self.baseline.xy)
        tree = shapely.STRtree(potential_geometries)
        self.potential_sources = {}
        for i in np.flatnonzero(self.flags["potential_building"]):
            cell = self.cells[i]
            rows = []
            for j in sorted(tree.query(cell, predicate="intersects")):
                area = cell.intersection(potential_geometries[j]).area
                if area > 0:
                    rows.append({"id": potential_features[j]["id"], "intersection_m2": area})
            self.potential_sources[int(i)] = rows

    def summarize(self):
        return {
            "full_native_cells": len(self.cells),
            "flags_are_independent_and_can_overlap": True,
            "counts_by_flag": {k: int(np.sum(a)) for k, a in self.flags.items()},
            "potential_only_new_unsuitable_cells": int(np.sum(self.potential_only)),
            "outside_and_nodata_are_evaluated_even_when_other_flags_match": True,
            "grid_is_not_resampled": True,
        }

    def measure(self, geometry, policy):
        old = base_trial(self.baseline, geometry, policy)
        revised = base_trial(self.conservative, geometry, policy)
        exterior = exterior_support(geometry)
        dist = shapely.distance(self.points, exterior)
        diffs = {}
        for name in ("inner", "outer"):
            a, b = old[name], revised[name]
            inside = (dist > 0) & (dist <= a["radius_m"])
            a["excluded_flags_may_overlap"]["potential_building_cell_not_used_by_original"] = int(np.sum(
                inside & self.flags["potential_building"]))
            b["excluded_flags_may_overlap"] = {k: int(np.sum(inside & flag)) for k, flag in self.flags.items()}
            for ring in (a, b):
                ring["quadrants"] = self.quadrants(ring, exterior.centroid)
            old_ids = set(map(tuple, a["valid_indices_row_col_0_based"]))
            new_ids = set(map(tuple, b["valid_indices_row_col_0_based"]))
            removed = []
            if not new_ids <= old_ids:
                raise ValueError("增加掩膜后有效像元不应增加")
            for ij in sorted(old_ids - new_ids):
                i = self.locations[ij]
                if not self.potential_only[i]:
                    raise ValueError("复查时存在潜在建筑掩膜之外的样本口径变动")
                removed.append({"row": ij[0], "col": ij[1], "H_EGM2008_m": float(self.baseline.height[i]),
                                "potential_overlap_m2": float(self.areas["potential_building"][i]),
                                "potential_sources": self.potential_sources[i]})
            h0 = a["sample_egm2008_m"]
            h1 = b["sample_egm2008_m"]
            diffs[name] = {
                "valid_count_after_minus_before": len(new_ids) - len(old_ids),
                "quadrants_lost": sorted(set(a["quadrants"]) - set(b["quadrants"])),
                "median_after_minus_before_m": h1["median"] - h0["median"] if h0 and h1 else None,
                "removed_previously_valid_native_pixels": removed,
            }
        return old, revised, diffs

    def quadrants(self, ring, center):
        zones = set()
        for ij in ring["valid_indices_row_col_0_based"]:
            x, y = self.baseline.xy[self.locations[tuple(ij)]]
            zones.add(("N" if y >= center.y else "S") + ("E" if x >= center.x else "W"))
        return sorted(zones)

    def export(self, output, metadata, dump):
        confirmed_features = [{
            "type": "Feature", "id": r["part_id"], "geometry": mapping(to_geographic(r["geometry"])),
            "properties": {"mask_role": "confirmed_mask_input_only", "part_id": r["part_id"],
                           "source_id": r["source_id"], "geometry_revision": r["geometry_revision"]},
        } for r in self.confirmed_features]
        dump(output / "Confirmed_Building_Mask.geojson", {
            "type": "FeatureCollection", "name": "Confirmed Building Mask / B1.1 OSM",
            "data_source": "B1.1 296 OSM-based registered polygons", "features": confirmed_features,
        })
        potentials = [f | {"properties": f["properties"] | {"mask_role": "potential_contamination_only",
                                                             "registration_status": "unconfirmed_reference"}}
                      for f in self.potential_features]
        dump(output / "Potential_Building_Mask_Overture.geojson", {
            "type": "FeatureCollection", "name": "Potential Building Mask / Overture non-OSM",
            "source_metadata": metadata, "area_rule_epsg32649_m2": AREA_LIMIT_M2, "features": potentials,
        })
        with rasterio.open(output / "FABDEM_原生像元排除掩膜.tif", "w", driver="GTiff", width=self.shape[1],
                           height=self.shape[0], count=1, dtype="uint8", crs=self.crs, transform=self.affine) as raster:
            raster.write(self.codes.reshape(self.shape), 1)
            raster.update_tags(mask_bits=json.dumps(BITS), rule="intersection_area_m2 > 0.000001")
        rows = []
        for i, (row, col) in enumerate(self.baseline.row_col):
            x, y = self.baseline.xy[i]
            rows.append({
                "row": int(row), "col": int(col), "center_EPSG32649_m": [float(x), float(y)],
                "H_EGM2008_m": None if self.flags["invalid"][i] else float(self.baseline.height[i]),
                "bit_code": int(self.codes[i]), "excluded_flags": {k: bool(v[i]) for k, v in self.flags.items()},
                "source_overlap_area_m2": {k: float(v[i]) for k, v in self.areas.items()},
                "overture_intersections": self.potential_sources.get(i, []),
            })
        dump(output / "逐像元排除原因.json", {
            "coordinate_system": "EPSG:32649", "native_raster_crs": str(self.crs), "native_grid_shape": list(self.shape),
            "cell_geometry": "four original raster corners individually projected to UTM", "native_affine": list(self.affine)[:6],
            "area_threshold_m2": AREA_LIMIT_M2, "flag_bits": BITS, "summary": self.summarize(), "cells": rows,
        })

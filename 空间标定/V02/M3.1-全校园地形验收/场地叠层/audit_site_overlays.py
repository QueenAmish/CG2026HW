"""Compare the R06 saved exterior mesh tops to the campus terrain in project XY/Z."""

import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import GeometryCollection, Polygon, box, shape
from shapely.strtree import STRtree


ROOT = Path(__file__).resolve().parent
V02 = ROOT.parent.parent
R05 = V02 / "M3-中轴景观道精修R05"
R06 = V02 / "M3-入口与场地精修R06"
R07 = V02 / "M3-北门广场精修R07"
INVENTORY = R07 / "R06场地保存网格.json.gz"
SURFACE = R06 / "精修后连续地表.npz"
ASSEMBLY = R06 / "入口装配数据.json.gz"
FOOTPRINTS = R05 / "冻结空间索引.json"
AREA_EPS = 1e-10
NEAR = .002
THRESHOLDS = (-.03, -.01, -NEAR, 0., NEAR, .01, .03)


def read(path):
    opener = gzip.open if path.suffix == ".gz" else Path.open
    with opener(path, "rt", encoding="utf-8-sig") as stream:
        return json.load(stream)


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def part_key(row):
    return row["part"], row["component"]


def orient(xy):
    a, b = np.moveaxis(xy[:, 1:] - xy[:, :1], 1, 0)
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


class Planes:
    def __init__(self, triangles, materials, source_ids=None):
        det = orient(triangles[:, :, :2])
        keep = np.abs(det) > 1e-12
        self.tri = triangles[keep]
        self.material = materials[keep]
        self.source_ids = (np.arange(len(triangles)) if source_ids is None else source_ids)[keep]
        a, b = np.moveaxis(self.tri[:, 1:] - self.tri[:, :1], 1, 0)
        dx = (a[:, 2] * b[:, 1] - a[:, 1] * b[:, 2]) / det[keep]
        dy = (a[:, 0] * b[:, 2] - a[:, 2] * b[:, 0]) / det[keep]
        self.gradient = np.column_stack((dx, dy))
        self.poly = sh.polygons(self.tri[:, :, :2])

    def heights(self, face_ids, xy):
        starts = self.tri[face_ids, 0]
        return starts[:, 2] + np.sum((xy - starts[:, :2]) * self.gradient[face_ids], axis=1)

    def height(self, face_id, xy):
        start = self.tri[face_id, 0]
        return start[2] + (np.asarray(xy) - start[:2]) @ self.gradient[face_id]

    def height_at(self, xy, tree=None):
        tree = STRtree(self.poly) if tree is None else tree
        ids = tree.query(sh.Point(xy), predicate="intersects")
        if not len(ids):
            return None
        return float(max(self.heights(ids, np.broadcast_to(xy, (len(ids), 2)))))


class Terrain:
    def __init__(self, path):
        with np.load(path) as data:
            self.vertices = data["vertices"]
            self.faces = data["faces"]
        xy = self.vertices[self.faces[:, :3], :2]
        self.low = xy.min(axis=1)
        self.high = xy.max(axis=1)

    def window(self, bounds):
        low = np.asarray(bounds[:2])
        high = np.asarray(bounds[2:])
        ids = np.flatnonzero(((self.low <= high) & (self.high >= low)).all(axis=1))
        material = self.faces[ids, 3]
        result = Planes(self.vertices[self.faces[ids, :3]], material, ids)
        return result, STRtree(result.poly)


def top_planes(row):
    vertices = np.asarray(row["vertices"], dtype=float)
    faces = np.asarray(row["faces"], dtype=np.int64)
    ids = np.asarray(row["top_ids"], dtype=np.int64)
    return Planes(vertices[faces[ids, :3]], faces[ids, 3], ids)


class Footprints:
    def __init__(self, rows):
        self.polygons = np.asarray([sh.make_valid(shape(row["shape"])) for row in rows])
        self.tree = STRtree(self.polygons)

    def at(self, bounds):
        ids = self.tree.query(box(*bounds), predicate="intersects")
        return sh.union_all(self.polygons[ids])


def polygon_parts(geometry):
    if geometry.geom_type == "Polygon":
        if geometry.area > AREA_EPS:
            yield geometry
    elif geometry.geom_type in {"MultiPolygon", "GeometryCollection"}:
        for part in geometry.geoms:
            yield from polygon_parts(part)


def clip_height(polygon, pivot, gradient, at_pivot, limit):
    """Clip a convex triangle intersection to z_site - z_surface <= limit."""
    xy = np.asarray(polygon.exterior.coords)[:-1]
    distance = (xy - pivot) @ gradient + at_pivot - limit
    out = []
    for i, current in enumerate(xy):
        last = xy[i - 1]
        before, after = distance[i - 1], distance[i]
        if (before <= 0.) != (after <= 0.):
            out.append(last + (current - last) * before / (before - after))
        if after <= 0.:
            out.append(current)
    if len(out) < 3:
        return GeometryCollection()
    clip = Polygon(out)
    return clip if clip.is_valid and clip.area > AREA_EPS else GeometryCollection()


class Comparison:
    """Positive-area intersections and signed planar height differences."""

    def __init__(self, site, terrain, tree, buildings):
        self.site, self.terrain, self.buildings = site, terrain, buildings
        si, ti = tree.query(site.poly, predicate="intersects")
        overlaps = sh.intersection(site.poly[si], terrain.poly[ti])
        positive = sh.area(overlaps) > AREA_EPS
        self.si, self.ti, self.xy = si[positive], ti[positive], overlaps[positive]
        self.exterior = sh.difference(self.xy, buildings)
        self.area = sh.area(self.xy)
        self.exterior_area = sh.area(self.exterior)
        self.extent = sh.area(sh.difference(site.poly, buildings))
        self.pivot = site.tri[self.si, 0, :2]
        self.dz = site.tri[self.si, 0, 2] - terrain.heights(self.ti, self.pivot)
        self.gradient = site.gradient[self.si] - terrain.gradient[self.ti]

    def extrema(self, polygons):
        xy, row = sh.get_coordinates(polygons, return_index=True)
        dz = self.dz[row] + np.einsum("ij,ij->i", xy - self.pivot[row], self.gradient[row])
        low, high = np.full(len(polygons), np.inf), np.full(len(polygons), -np.inf)
        np.minimum.at(low, row, dz)
        np.maximum.at(high, row, dz)
        return low, high

    def at_most(self, exterior, thresholds):
        polygons = self.exterior if exterior else self.xy
        area = self.exterior_area if exterior else self.area
        low, high = self.extrema(polygons)
        totals = np.empty((len(thresholds), len(area)))
        for index, limit in enumerate(thresholds):
            totals[index] = np.where(high <= limit, area, 0.)
            for i in np.flatnonzero((low < limit) & (high > limit) & (area > AREA_EPS)):
                clip = self.height_clip(i, limit)
                if exterior:
                    clip = clip.difference(self.buildings)
                totals[index, i] = clip.area
        return totals, low, high

    def height_clip(self, index, limit):
        return clip_height(self.xy[index], self.pivot[index], self.gradient[index], self.dz[index], limit)


def statistics(row, cmp, palette):
    below, low, high = cmp.at_most(True, THRESHOLDS)
    comparable = float(cmp.exterior_area.sum())
    covered = np.bincount(cmp.si, weights=cmp.exterior_area, minlength=len(cmp.site.tri))
    near = below[4] - below[2]
    material_areas = []
    groups = cmp.terrain.material[cmp.ti]
    for code in np.unique(groups):
        match = groups == code
        area = float(cmp.exterior_area[match].sum())
        if area >= .002:
            material_areas.append({"code": int(code), "name": palette[code]["name"],
                                   "area_m2": area, "near_area_m2": float(near[match].sum())})
    relevant = cmp.exterior_area > AREA_EPS
    return {
        "part": row["part"], "name": row["name"], "component": row["component"], "role": row["role"],
        "top_faces": len(row["top_ids"]), "all_faces": len(row["faces"]),
        "top_projected_area_m2": float(sh.area(cmp.site.poly).sum()),
        "exterior_area_m2": float(cmp.extent.sum()), "surface_intersection_area_m2": comparable,
        "area_m2_without_tin": float(np.maximum(0., cmp.extent - covered).sum()),
        "area_m2_with_multiple_tin_pieces": float(np.maximum(0., covered - cmp.extent).sum()),
        "near_area_m2": float(near.sum()),
        "near_fraction_of_intersection": float(near.sum()) / comparable if comparable else 0.,
        "exterior_signed_z_min_max_m": [float(low[relevant].min()), float(high[relevant].max())]
        if relevant.any() else None,
        "exterior_area_below_height_limits_m2": dict(zip(map(str, THRESHOLDS), map(float, below.sum(axis=1)))),
        "surface_material_areas": sorted(material_areas, key=lambda record: -record["area_m2"]),
    }


def compare_rows(rows, terrain, footprints, palette):
    by_part = defaultdict(list)
    for row in rows:
        by_part[row["part"]].append(row)
    for part, records in by_part.items():
        xy = np.concatenate([np.asarray(row["vertices"])[:, :2] for row in records])
        bbox = (*xy.min(axis=0), *xy.max(axis=0))
        planes, tree = terrain.window(bbox)
        buildings = footprints.at(bbox)
        for row in records:
            site = top_planes(row)
            cmp = Comparison(site, planes, tree, buildings)
            yield row, cmp, statistics(row, cmp, palette)
        print("compared", part, len(records), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", action="append")
    parser.add_argument("--output", type=Path, default=ROOT / "场地叠层审计.json")
    args = parser.parse_args()
    inventory, palette = read(INVENTORY), read(ASSEMBLY)["palette"]
    rows = [row for row in inventory["ground_candidates"] if not args.part or row["part"] in args.part]
    terrain = Terrain(SURFACE)
    footprints = Footprints(read(FOOTPRINTS)["mass_outlines"])
    results = [record for _, _, record in compare_rows(rows, terrain, footprints, palette)]
    with args.output.open("w", encoding="utf-8") as stream:
        json.dump({"r06_scene_sha256": inventory["scene_sha256"], "near_distance_m": NEAR,
                   "inputs": {f.name: file_sha(f) for f in (INVENTORY, SURFACE, ASSEMBLY, FOOTPRINTS)},
                   "saved_part_count": len(inventory["building_parts"]), "candidate_count": len(rows),
                   "candidates": results}, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()

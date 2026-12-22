"""Compare precise display patches, road clearance, and adjacent archived footprints."""

import argparse
import gzip
import json
from pathlib import Path

from shapely.geometry import Point, Polygon, shape
from shapely.ops import unary_union


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def survey(folder):
    model = read(folder / "model.json")
    source = read(folder / "campus_input.json")
    site = json.loads(gzip.decompress((folder / "site_display.json.gz").read_bytes()))
    patch = shape(site["replacement_outline"])
    prepared = unary_union([Polygon([site["site"]["vertices"][i][:2] for i in face])
                           for face in site["site"]["faces"]])
    if patch.symmetric_difference(prepared).area > .00001:
        raise ValueError(f"{model['part_id']} 准备的地形网格与裁切记录不符")
    overlap = {}
    for row in source["nearby_roads"]:
        ident, width = row["osm_id"], site["protected_road_widths_m"].get(row["osm_id"])
        if width is None:
            continue
        protected = shape(row["geometry_local"]).buffer(width / 2.)
        cross = patch.intersection(protected).area
        if cross > .00001:
            raise ValueError(f"{model['part_id']} 场地补片侵入路肩 {ident}")
        overlap[ident] = round(cross, 9)
    protected = {r["part_id"]: shape(r["shape"]) for r in source["nearby_buildings"]}
    dist = {}
    for ident, neighbor in protected.items():
        if patch.intersection(neighbor).area > .00001:
            raise ValueError(f"{model['part_id']} 场地补片进入相邻建筑 {ident}")
        dist[ident] = round(patch.distance(neighbor), 5)
    point = Point(model["entry_approach"]["outer_foot_xyz_m"][:2])
    road_center = shape(next(r for r in source["nearby_roads"] if r["osm_id"] ==
                            model["entry_approach"]["road_id"])["geometry_local"])
    shoulder = road_center.distance(point)
    if not .94 < shoulder < 1.24:
        raise ValueError(f"{model['part_id']} 入口外端到实际支路中线 {shoulder:.4f} m")
    return patch, {"part_id": model["part_id"], "fitted_patch_area_m2": round(patch.area, 6),
                   "road_overlap_m2": overlap, "patch_to_frozen_buildings_m": dist,
                   "entry_path_to_road_centerline_m": round(shoulder, 6),
                   "site_grid_area_m2": round(prepared.area, 6),
                   "cut_m3": site["estimated_cut_m3"], "fill_m3": site["estimated_fill_m3"],
                   "max_cut_m": site["largest_cut_m"], "max_fill_m": site["largest_fill_m"]}


def check(first, second, archives):
    p, a = survey(first)
    q, b = survey(second)
    cross = p.intersection(q).area
    if cross > .00001:
        raise ValueError("133 与 134 场地补片重叠")
    checked = []
    for folder in archives:
        neighbor = read(folder / "model.json")
        old = shape(neighbor["site_replacement_outline"])
        for new, report in ((p, a), (q, b)):
            if new.intersection(old).area > .00001:
                raise ValueError("本片地形侵入邻接已验宿舍场地")
            checked.append({"part_id": report["part_id"], "archived_part_id": neighbor["part_id"],
                            "nearest_patch_distance_m": round(new.distance(old), 6)})
    return {"passed": True, "slice_patch_overlap_m2": round(cross, 9),
            "closest_distance_across_lane_m": round(p.distance(q), 6),
            "archived_site_patches_compared": checked, "parts": [a, b]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("archives", type=Path, nargs="*")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(check(args.first, args.second, args.archives), ensure_ascii=False, indent=2) + "\n"
    print(report, end="")
    if args.output:
        args.output.write_text(report, encoding="utf-8")

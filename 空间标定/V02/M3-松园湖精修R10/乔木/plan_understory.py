"""Place a supplementary woodland and register the curved clipped hedge."""

from hashlib import file_digest
import json
from math import hypot

from shapely.geometry import LineString, Point
from shapely.ops import nearest_points, unary_union

from planting_plan import DOMAIN, GARDEN_SITE, GROUND, HERE, PLANTING_CODES, candidate_offsets, clearances, read
from surface import Ground


ANCHORS = {
    "WS": [
        (196.7, 323.8, "camphor", 13.8, 5.5, 4.26, .61, 32, .87),
        (204.5, 325.3, "fig", 13.2, 5.7, 5.27, .74, 64, .81),
        (211.5, 322.3, "smooth", 15.4, 5.68, 4.43, .55, 48, .89),
        (219.6, 324.3, "camphor", 14.9, 5.91, 4.75, .61, 16, 1.16),
        (228.4, 324.3, "fig", 13.6, 5.36, 4.51, .63, 28, .97),
        (238.3, 323.1, "fig", 11.8, 4.53, 3.84, .53, 12, .73),
    ],
    "SW": [
        (222.9, 332.3, "open", 8.6, 3.56, 3.40, .34, 36, .31),
        (225.9, 338.4, "small", 6.35, 2.71, 2.47, .20, 39, .43),
        (230.7, 330.1, "open", 8.1, 3.70, 2.87, .33, 203, .42),
        (232.6, 344.3, "small", 6.5, 2.85, 2.61, .25, 242, .40),
        (237.1, 329.6, "small", 6.1, 2.76, 2.53, .22, 18, .42),
        (239.6, 339.3, "small", 5.55, 2.23, 2.31, .17, 18, .36),
        (246.6, 331.5, "small", 5.28, 2.18, 2.14, .21, 57, .24),
        (229.5, 344.2, "hedge", 1.86, 1.11, .95, .086, 47, .07),
        (234.8, 332.2, "hedge", 1.83, .97, 1.13, .08, 92, .05),
        (238.9, 343.0, "small", 2.55, 1.27, 1.10, .091, 72, .14),
        (241.1, 336.4, "hedge", 1.90, 1.02, 1.15, .085, 38, .08),
        (248.2, 325.5, "hedge", 1.77, .92, 1.18, .079, 64, .06),
        (253.3, 326.1, "small", 3.80, 1.76, 1.49, .109, 169, .18),
        (234.3, 312.8, "small", 5.15, 3.01, 2.52, .18, 63, .26),
        (226.65, 314.4, "small", 4.60, 2.86, 2.32, .16, 45, .25),
        (217.5, 314.3, "small", 5.40, 2.91, 2.48, .21, 114, .32),
        (222.0, 320.5, "small", 4.81, 2.53, 2.46, .18, 13, .26),
        (211.75, 326.3, "small", 5.10, 2.66, 2.48, .18, 41, .32),
        (200.8, 314.7, "open", 5.85, 2.83, 2.58, .20, 21, .31),
    ],
    "NB": [
        (248.3, 407.1, "camphor", 13.3, 5.29, 4.65, .57, 283, .81),
        (261.2, 407.1, "fig", 14.8, 6.31, 4.7, .72, 258, 1.18),
        (274.0, 410.1, "smooth", 15.6, 5.6, 4.93, .53, 225, .80),
        (287.7, 408.1, "camphor", 12.8, 5.86, 4.18, .52, 245, .68),
        (266.2, 402.7, "small", 4.65, 2.26, 1.72, .16, 195, .23),
        (280.3, 396.5, "small", 4.50, 1.94, 1.81, .14, 213, .26),
    ],
}


def fingerprint(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def plan():
    garden = read(GARDEN_SITE)
    parent_plan = read(HERE / "placement.json")
    ground = Ground.load(GROUND, DOMAIN)
    project, build, wet, shore, entrances = clearances()
    routes = [LineString(row["centerline_xy_m"]).buffer(row["clear_width_m"] / 2 + .24) for row in garden["footpaths"]]
    paths = unary_union([entrances, *routes])
    old = [row for row in parent_plan["plants"] if row["zone"] != "PH"]
    result = []
    rejects = []
    for sector, rows in ANCHORS.items():
        for i, (ax, ay, form, height, rx, ry, dbh, lean_deg, lean) in enumerate(rows, 1):
            name = f"R10-U-{sector}-{i:02d}"
            upper = height >= 8
            radius_limit = max(1.05, dbh * 1.32)
            road_keepout = max(.36, dbh * 1.48, .58 * rx if height < 3 else .0)
            for dx, dy in candidate_offsets(3.0):
                x, y = ax + dx, ay + dy
                pt = Point(x, y)
                if not project.covers(pt) or build.distance(pt) < radius_limit:
                    reason = "building projection or study boundary"
                    continue
                if min(wet.distance(pt), shore.distance(pt)) < radius_limit:
                    reason = "water or bank edge"
                    continue
                if paths.distance(pt) < road_keepout:
                    reason = "kept walking/road strip"
                    continue
                overlap = [hypot(x - row["xy_z_m"][0], y - row["xy_z_m"][1]) for row in [*old, *result]]
                if overlap and min(overlap) < (3.38 if upper else 1.53):
                    reason = "existing woody stem"
                    continue
                hit = ground.sample(x, y)
                if hit is None or hit[1] not in PLANTING_CODES or hit[1] == 142:
                    reason = f"saved terrain material {hit}"
                    continue
                z, code = hit
                break
            else:
                rejects.append({"id": name, "at": (ax, ay), "reason": reason})
                continue
            row = {
                "id": name, "zone": "FR" if sector == "WS" else sector, "sector": sector, "form": form,
                "height_m": height, "crown_radii_m": [rx, ry], "dbh_m": dbh, "lean_bearing_deg": lean_deg,
                "lean_m": lean, "feature": False, "seed": int(fingerprint_seed(name), 16),
                "xy_z_m": [round(q, 6) for q in (x, y, z)], "intended_xy_m": [ax, ay],
                "saved_surface_code": code, "route_clearance_to_root_m": round(paths.distance(pt) - dbh * .80, 4),
                "position_status": "inferred", "species_status": "inferred",
                "sources": ["P01", "P03", "P06", "UNDER-R10"],
            }
            distance = build.distance(pt)
            if distance < max(rx, ry) + 1.3:
                wall = nearest_points(build, pt)[0]
                row["crown_wall_clearance"] = {
                    "away_from_wall": ((x - wall.x) / distance, (y - wall.y) / distance),
                    "distance_to_projection_m": distance,
                    "canopy_overhang_allowed_above_display_m": 34.5,
                }
            result.append(row)

    soil = next(r for r in garden["components"] if r["component_id"] == "R10.GARDEN.pavilion.planter.soil")
    bench = next(r for r in garden["components"] if r["component_id"] == "R10.GARDEN.pavilion.rest_bench")
    centerline = LineString(garden["planter_arc"]["centerline_xy_m"])
    length = centerline.length
    retained = [row for row in parent_plan["plants"] if row["zone"] == "PH"]
    stations = sorted((centerline.project(Point(row["xy_z_m"][:2])), row["id"], row["xy_z_m"]) for row in retained)
    chains = [[.13, stations[3][0] + .30], [stations[4][0] - .26, length - .13]]
    shrub_arc = {
        "id": "R10-U-PH-HEDGE", "geometry_revision": "R10-U-R02",
        "sources": ["P01", "P06", "R10G", "UNDER-R10"], "position_status": "photo_estimated",
        "soil_component": soil["component_id"], "soil_top_m": soil["bounds_m"][1][2],
        "centerline_xy_m": garden["planter_arc"]["centerline_xy_m"], "arc_length_m": length,
        "leafed_intervals_along_arc_m": chains, "bench_clear_interval_m": chains[1][0] - chains[0][1],
        "bench_bounds_m": bench["bounds_m"], "existing_stems": stations,
        "target_canopy_height_above_soil_m": [.51, .66], "target_canopy_width_m": [.49, .63],
    }
    path = HERE / "understory_placement.json"
    path.write_text(json.dumps({
        "collection": "R10_Understory",
        "coordinate_system": "V01 · EPSG:32649 · +X east +Y north +Z up · EGM2008 display · 1 unit/m",
        "plants": result, "arc_hedge": shrub_arc, "skipped_candidates": rejects,
        "inputs_sha256": {file.name: fingerprint(file) for file in
                          (GROUND, GARDEN_SITE, HERE / "placement.json", HERE / "trees.blend")},
    }, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")
    print(f"Supplementary woody specimens {len(result)}. Arc {chains}. Withdrawn {rejects}")


def fingerprint_seed(name):
    from hashlib import sha256
    return sha256(name.encode("ascii")).hexdigest()[:8]


if __name__ == "__main__":
    plan()

"""Read the locked R09 display surfaces without opening Blender or editing a baseline."""

import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Point, shape


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R09 = V02 / "M3-核心区步行接合R09"
R04 = V02 / "M3-全校园环境精修"
BASE = V02 / "M3-全校园环境集成"
WATER_REVIEW = V02 / "M3.1-全校园地形验收" / "道路水岸"
sys.path.insert(0, str(WATER_REVIEW))
from survey import MeshProbe, TiledTin, digest, line_parts, read, write_gzip


TIN = R09 / "接地网格" / "精修后连续地表.npz"
FROZEN = R09 / "冻结空间索引.json"
ASSEMBLY = R09 / "R09接地措施.json.gz"
SCREEN = HERE / "R09连续地表全校量化复核.json.gz"
ENVIRONMENT = BASE / "全校园环境构件.json.gz"
R04_PATCH = R04 / "精修场地网格.json.gz"
AXIS = R09 / "中轴精修装配数据.json.gz"
ENTRIES = R09 / "入口装配数据.json.gz"
R08_PATCH = R09 / "R08场地装配.json.gz"
R09_WALK = R09 / "R09保存版复核.json"
SAME_LEVEL = {"road_finish_updated_from_documented_context", "existing_grade_display_surface"}
WET_ROLES = {"water", "water_connection"}
HARD_R03 = {"walk_reference", "finish_stone", "paving", "walk_bed", "extension_bed",
            "legacy_pilot_walk", "legacy_pilot_square", "legacy_pilot_joint"}
RICH_TRANSECT = {"way/301016473", "way/301016488", "way/301016494", "way/301016477",
                 "way/301016508", "way/301016520", "way/301016524", "way/301016529", "way/301016530",
                 "way/301016531", "way/301016533", "way/301016537", "way/1075559584"}
ROAD_LEVEL_TOLERANCE_M = 0.03


def hard_material_codes(palette):
    markers = ("步行", "车行", "pave", "paver", "paving", "road", "tarmac", "court", "walk", "lining",
               "stone", "path", "铺", "花岗岩", "混凝土校道", "沥青", "石面", "石缝", "切石边", "石材",
               "r05 景观道缝底", "r06 一教西门 铺缝", "r06 怀士堂北门 铺缝")
    return {i: item["name"] for i, item in enumerate(palette)
            if any(marker in item["name"].lower() for marker in markers)}


def display_layers():
    base, r04, axis, entries, r08 = [read(path) for path in (ENVIRONMENT, R04_PATCH, AXIS, ENTRIES, R08_PATCH)]
    omitted = set(r04["omit_environment_ids"] + axis["omit_environment_ids"])
    replaced = {item["feature_id"]: item for item in r08["environment_actions"]}
    paving, land, water = [], [], []
    for obj in base:
        role, object_id = obj["role"], obj["id"]
        if role == "granite_slabs" and object_id not in omitted:
            paving.append(axis["paving_grade_updates"].get(object_id, obj))
        if obj["sources"] == ["R03-SAVED"]:
            if role in WET_ROLES:
                water.append(obj)
            else:
                land.append(obj)
        if role in HARD_R03:
            paving.append(obj)
    for obj in r04["new_objects"] + axis["new_objects"] + entries["objects"]:
        if obj["role"] in {"polished_road_stone", "axis_granite_units", "entry_stone_paving"}:
            paving.append(replaced.get(obj["id"], obj))
    return paving, land, water


def layer_top(records, points):
    result = np.full(len(points), np.nan)
    for obj in records:
        vertices = np.asarray(obj["vertices"])
        low = vertices[:, :2].min(axis=0)
        high = vertices[:, :2].max(axis=0)
        mask = np.all((points >= low) & (points <= high), axis=1)
        if not mask.any():
            continue
        values = MeshProbe(vertices, obj["faces"]).top(points[mask])
        values[~np.isfinite(values)] = np.nan
        result[mask] = np.fmax(result[mask], values)
    return result


def sample_road_stations(screen, frozen):
    indexed = {row["osm_id"]: list(line_parts(shape(row["geometry_local"]))) for row in frozen["roads"]}
    records = []
    windows = []
    transects = []
    start = 0
    for row in screen["roads"]:
        road_id = row["id"]
        if row["mode"] not in SAME_LEVEL:
            continue
        detailed = bool(row["name"] or road_id in RICH_TRANSECT)
        scales = np.linspace(-.70, .70, 29) if detailed else np.array([-.38, 0., .38])
        for index, (line, path) in enumerate(zip(indexed[road_id], row["paths"], strict=True)):
            fields = path["station_fields"]
            stations = np.array([[s[fields.index(f)] for f in ("s_m", "x", "y", "width_m", "on_grade_screen")]
                                 for s in path["stations"]])
            position = stations[:, 0]
            tangent = (sh.get_coordinates(sh.line_interpolate_point(line, np.minimum(position + .25, line.length))) -
                       sh.get_coordinates(sh.line_interpolate_point(line, np.maximum(position - .25, 0.))))
            normal = tangent[:, ::-1] * [-1, 1] / np.linalg.norm(tangent, axis=1)[:, None]
            expanded = stations[:, None, 1:3] + normal[:, None, :] * stations[:, None, 3:4] * scales[None, :, None]
            coords = expanded.reshape(-1, 2)
            windows.append(slice(start, start + len(coords)))
            start += len(coords)
            transects.append(coords)
            records.append((row, index, stations, scales))
    return records, windows, np.concatenate(transects)


def readout_runs(mask, stations, severity=None):
    indices = np.flatnonzero(mask)
    if not len(indices):
        return []
    groups = np.split(indices, np.flatnonzero(np.diff(indices) != 1) + 1)
    output = []
    for group in groups:
        first, last = group[[0, -1]]
        representative = group[len(group) // 2] if severity is None else group[np.argmax(severity[group])]
        output.append({"s_from_m": round(float(stations[first, 0]), 3),
                       "s_to_m": round(float(stations[last, 0]), 3), "stations": len(group),
                       "representative_xy_m": stations[representative, 1:3].round(4).tolist(),
                       "severity": None if severity is None else round(float(severity[representative]), 5)})
    return output


def classify_roads(records, windows, points, data, native_paving, extra, hard_codes, scope):
    result = []
    for (source, index, stations, scales), window in zip(records, windows, strict=True):
        n = len(scales)
        center = n // 2
        profile = data["z"][window].reshape(-1, n)
        materials = data["material"][window].reshape(-1, n)
        upper_mesh = extra[window].reshape(-1, n)
        paved_mesh = native_paving[window].reshape(-1, n)
        top = np.fmax(profile, upper_mesh)
        bottom_open = ~np.isfinite(top)
        hard = np.isin(materials, list(hard_codes)) | (np.isfinite(paved_mesh) &
                (~np.isfinite(top) | (paved_mesh >= top - ROAD_LEVEL_TOLERANCE_M)))
        available = stations[:, 4].astype(bool)
        inner_border = np.flatnonzero(np.abs(scales) <= .381)[[0, -1]]
        uncertain = available & np.isfinite(top[:, center]) & ~hard[:, center]
        grade = np.divide(np.diff(top[:, center]), np.diff(stations[:, 0]),
                          out=np.full(len(stations)-1, np.nan), where=np.diff(stations[:, 0]) > 1.e-7)
        transition = np.r_[np.abs(grade), np.nan]
        grade_limit = .18 if source["highway"] == "footway" else .16 if source["highway"] == "pedestrian" else .15
        valid_grade = available & np.r_[available[1:], False]
        cross = np.abs(top[:, inner_border[1]] - top[:, inner_border[0]]) / (
            stations[:, 3] * (scales[inner_border[1]] - scales[inner_border[0]]))
        out = {"road_id": source["id"], "name": source["name"], "highway": source["highway"],
               "surface_tag": source["source_tags"].get("surface"), "path": index,
               "stations": len(stations), "in_ground_screen": int(available.sum()),
               "left_or_right_support_missing": readout_runs(available & bottom_open[:, inner_border].any(axis=1), stations),
               "center_without_hard_class": readout_runs(uncertain, stations),
               "left_or_right_without_hard_class": readout_runs(available & hard[:, center] &
                    ~hard[:, inner_border].all(axis=1), stations),
               "display_grade_alerts": readout_runs(valid_grade & (transition > grade_limit), stations, transition),
               "display_crossfall_alerts": readout_runs(available & (cross > .13), stations, cross),
               "center_surface_class_counts": {str(int(k)): int(count) for k, count in zip(*np.unique(
                    materials[available, center], return_counts=True), strict=True)}}
        side_misses = (available[:, None] & bottom_open[:, inner_border])
        uncovered_xy = points[window].reshape(-1, n, 2)[:, inner_border][side_misses]
        out["missing_side_probes"] = [
            {"probe_xy_m": xy.tolist(), "inside_frozen_scope": bool(sh.contains_xy(scope, *xy)),
             "distance_to_scope_boundary_m": float(scope.boundary.distance(Point(xy)))} for xy in uncovered_xy]
        if n > 3:
            contiguous = np.cumprod(hard[:, center:], axis=1).sum(axis=1) + np.cumprod(
                hard[:, center::-1], axis=1).sum(axis=1) - 2
            width = np.maximum(contiguous, 0) * (scales[1] - scales[0]) * stations[:, 3]
            out["continuous_visible_hard_width_lt_70pct"] = readout_runs(
                available & hard[:, center] & (width < .7 * stations[:, 3]), stations, stations[:, 3] - width)
            out["transect_fields"] = ["station_m", "x_m", "y_m", "basis_width_m", "hard_width_lower_bound_m",
                                      "center_elevation_m", "center_palette_code"]
            rows = np.column_stack([stations[:, :4], width, top[:, center], materials[:, center]])
            out["transects"] = [[round(float(value), 5) if np.isfinite(value) else None for value in line]
                                for line in rows]
        result.append(out)
    return result


def evaluate_east_lake(tin, frozen, screen, bank_meshes, water_meshes):
    row = next(item for item in frozen["water"] if item["osm_id"] == "way/262345157")
    reference = shape(row["geometry_local"]).buffer(-1.15)
    west, south, east, north = reference.bounds
    x, y = np.meshgrid(np.arange(west + .9, east, 1.7), np.arange(south + .9, north, 1.7))
    xy = np.column_stack([x.ravel(), y.ravel()])
    xy = xy[sh.contains_xy(reference, *xy.T)]
    tile_misses = np.asarray([xy for tile in screen["tile_coverage"] for xy in tile["gap_xy"]]).reshape(-1, 2)
    pairs = np.concatenate([xy, tile_misses])
    native = tin.sample(pairs, full=True)
    merged_wet = np.fmax(native["water_z"], layer_top(water_meshes, pairs))
    merged_dry = np.fmax(native["dry_z"], layer_top(bank_meshes, pairs))
    level = next(item["water_level_m"] for item in screen["water_bodies"] if item["id"] == row["osm_id"])
    wet = np.isfinite(merged_wet[:len(xy)])
    dry = np.isfinite(merged_dry[:len(xy)])
    return {"id": row["osm_id"], "inner_probes": len(xy),
            "tin_only_wet_hits": int(np.isfinite(native["water_z"][:len(xy)]).sum()),
            "combined_wet_hits": int(wet.sum()), "dry_or_bank_only_hits": int((~wet & dry).sum()),
            "dry_above_water_m": [[*p, float(d-w)] for p, d, w in zip(xy, merged_dry, merged_wet)
                                  if d-w > ROAD_LEVEL_TOLERANCE_M],
            "water_level_m": level,
            "water_level_max_error_m": float(np.max(np.abs(merged_wet[:len(xy)][wet]-level), initial=0)),
            "no_bank_or_water_xy_m": xy[~wet & ~dry].tolist(),
            "independent_wet_feature_ids": [item["id"] for item in water_meshes],
            "r03_support_at_continuous_surface_grid_misses": [
                {"xy_m": p.tolist(), "wet_z_m": float(wet_z) if np.isfinite(wet_z) else None,
                 "dry_z_m": float(dry_z) if np.isfinite(dry_z) else None}
                for p, wet_z, dry_z in zip(tile_misses, merged_wet[len(xy):], merged_dry[len(xy):], strict=True)]}


def run():
    frozen, screen, assembly = [read(path) for path in (FROZEN, SCREEN, ASSEMBLY)]
    if digest(TIN) != assembly["terrain_sha256"]:
        raise ValueError("R09 连续地表与装配指纹不同")
    if not any(item["sha256"] == assembly["terrain_sha256"] for item in screen["sources"]):
        raise ValueError("R09 全校量化复核用了不同的地表")
    scope = shape(frozen["terrain_clip_local_xy"])
    matched = [(r["id"], xy) for r in screen["roads"] for path in r["paths"] for xy in path["center_gaps_xy"]]
    directions = np.column_stack([np.cos(np.arange(24)*np.pi/12), np.sin(np.arange(24)*np.pi/12)])
    clip = []
    tin = TiledTin(TIN)
    if matched:
        near = [np.asarray(xy) + .02 * directions for _, xy in matched]
        probes = [points[sh.contains_xy(scope, *points.T)] for points in near]
        support = tin.sample(np.concatenate(probes))["z"]
        for (road, xy), values in zip(matched, np.split(support, np.cumsum([len(p) for p in probes])[:-1]), strict=True):
            clip.append({"road_id": road, "xy_m": xy, "distance_to_scope_boundary_m": scope.boundary.distance(Point(xy)),
                         "inward_probes": len(values), "inward_support_hits": int(np.isfinite(values).sum())})
    paving, banks, water = display_layers()
    records, windows, points = sample_road_stations(screen, frozen)
    data = tin.sample(points)
    hard_codes = hard_material_codes(assembly["palette"])
    paving_z = layer_top(paving, points)
    combined_z = np.fmax(paving_z, layer_top(banks, points))
    roads = classify_roads(records, windows, points, data, paving_z, combined_z, hard_codes, scope)
    lake = evaluate_east_lake(tin, frozen, screen, banks, water)
    report = {"coordinate_contract": screen["coordinate_contract"], "R09_scene_sha256": read(R09_WALK)["blend_sha256"],
              "inputs": [{"path": p.relative_to(V02).as_posix(), "sha256": digest(p)} for p in
                         (TIN, FROZEN, SCREEN, ASSEMBLY, ENVIRONMENT, R04_PATCH, AXIS, ENTRIES, R08_PATCH, R09_WALK)],
              "readback_scope": "连续地表, R03 岸面, 选定 R04–R08 独立铺面; R09 单栋楼外场和桥、隧道、台阶另查",
              "hard_class_caveat": "地表三角材质和选定独立铺面代理。路幅仅为显示最小估计，硬面类别无法命中亦可是留白、单栋铺地、转弯、边界或实景存疑",
              "hard_material_class": hard_codes, "transect_probe_count": len(points),
              "center_scope_clip_inward_checks": clip, "east_lake": lake, "roads": roads}
    write_gzip(HERE / "道路与园东湖分层回读.json.gz", report)
    print(f"道路横断 {len(points):,} 点，{len(roads)} 个独立线段；园东湖水层 {lake['combined_wet_hits']}/{lake['inner_probes']}。")


if __name__ == "__main__":
    run()

"""Balance a graded platform, then build a walkable preview around 000128."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pyproj import Transformer
from rasterio.io import MemoryFile
from shapely.geometry import LineString, Point, box, mapping, shape
from shapely.geometry.polygon import orient
from shapely.ops import transform, unary_union

sys.dont_write_bytecode = True
from graded_surface import (CutFillModel, HeightField, apply_level, design_domain, display_field, earthwork_layout,
                            edge_integrity, join_continuous, mesh_on_ground, naturalness)

HERE = Path(__file__).resolve().parent
V02 = HERE.parent
PROJECT = V02.parents[1]
DECISION = V02 / "样板区选区决策.json"
GIS = V02 / "M2-B3-A" / "gis" / "B3A-01.geojson"
EARLIER_C = V02 / "M2-B3-B1.1" / "实验几何与来源.json.gz"
EARLIER_C_AUDIT = V02 / "M2-B3-B1.1" / "原型复核与策略比较.json"
LATEST = V02 / "M2-B3-B1.2" / "000128隔离试验几何.json.gz"
REFERENCE_HASHES = V02 / "M2-B3-B1.2" / "输入和输出哈希清单.json"
OLD_BLEND = V02 / "M2-B3-B1.2" / "000128_保守基底接地隔离诊断.blend"
ARCHIVE = PROJECT / "资料" / "南校园_空间标定补充数据.zip"
CANOPY = "south-campus-meta-wri-canopy-height.tif"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def inflate(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def locked_inputs():
    previous = read(REFERENCE_HASHES)
    required = (DECISION, GIS, EARLIER_C, EARLIER_C_AUDIT, LATEST, OLD_BLEND, ARCHIVE, REFERENCE_HASHES,
                V02 / "M2-B3-B1" / "terrain_surface.py", V02 / "M2-B3-B1" / "blender_prototype.py",
                V02 / "M2-B3-B1.2" / "terrain_contact.py", V02 / "M2-B3-B1.1" / "blender_grounding.py",
                HERE / "试验配置.json")
    known = previous["inputs"] | {
        (V02 / "M2-B3-B1.2" / key).relative_to(PROJECT).as_posix(): value for key, value in previous["outputs"].items()
    }
    result = {}
    for p in required:
        relative = p.relative_to(PROJECT).as_posix()
        result[relative] = digest(p)
        require(relative not in known or known[relative] == result[relative], f"冻结资产与上一轮哈希不符 {relative}")
    return result


def context_geometry(origin):
    forward = Transformer.from_crs("EPSG:4326", "EPSG:32649", always_xy=True)

    def local(x, y):
        e, n = forward.transform(x, y)
        return e - origin["easting_m"], n - origin["northing_m"]

    return {
        (f["properties"]["kind"], f["properties"]["stable_id"]): {
            "shape": transform(local, shape(f["geometry"])), "properties": f["properties"],
        }
        for f in read(GIS)["features"] if f["geometry"] is not None
    }


def role(name, stable_id, layer, mesh, color, provenance):
    return {"name": name, "stable_id": stable_id, "layer": layer, "mesh": mesh, "color": color, "provenance": provenance}


def grade_candidates(field, footprint, pool, road, extent, reference_h, cfg):
    trials, details = [], {}
    guard = pool.buffer(cfg["planar_pool_margin_for_preview_m"])
    for width in cfg["transition_candidate_widths_m"]:
        pad, limit, rings = design_domain(footprint, guard, width, cfg["platform_outer_margin_m"], cfg["transition_bands"])
        raw_pad, raw_ramp, weights = earthwork_layout(field, pad, limit, rings)
        model = CutFillModel(raw_pad, raw_ramp, weights)
        applied = apply_level(raw_pad, np.ones(len(raw_pad["vertices"])), model.level)
        ramp = apply_level(raw_ramp, weights, model.level)
        outside = mesh_on_ground(field, [extent.difference(limit)])
        joined = join_continuous((outside, applied, ramp))
        terrain_continuity = edge_integrity(joined, extent)
        topo_ok = all(v == 0 for v in terrain_continuity.values())
        collision = limit.intersection(pool).area
        require(collision < 1e-6 and extent.covers(limit), "整平伸入参考泳池或超出局部范围")
        row = {
            "max_ramp_width_m": width, "flat_pad_area_m2": pad.area, "influence_area_m2": limit.area,
            "balanced": model.volumes(model.level), "same_surface_fixed_14_31": model.volumes(reference_h),
            "least_total": model.least_total(), "naturalness": naturalness(raw_ramp, ramp, weights),
            "mesh_continuity": terrain_continuity, "usable_whole_mesh": topo_ok,
            "mapped_pool_overlap_area_m2": collision, "distance_to_mapped_pool_outline_m": limit.distance(pool),
            "distance_to_mapped_footway_axis_m": limit.distance(road),
        }
        trials.append(row)
        details[width] = {"plane": joined, "pad": pad, "limit": limit, "model": model}
    chosen = min((t for t in trials if t["usable_whole_mesh"]),
                 key=lambda m: (m["naturalness"]["transition_max_grade_pct"],
                                m["naturalness"]["transition_area_weighted_p95_grade_pct"], m["balanced"]["total_m3"]))
    return chosen, trials, details[chosen["max_ramp_width_m"]]


def reconnect_footway(road, footprint, extent, plane, cfg):
    path = road.intersection(extent)
    require(path.geom_type == "LineString", "源步行道在样片内应为一条连续线")
    tail = Point(path.coords[-1])
    head = Point(path.coords[0])
    coords = list(path.coords if tail.distance(footprint) < head.distance(footprint) else list(path.coords)[::-1])
    tail = Point(coords[-1])
    wall = footprint.boundary.interpolate(footprint.boundary.project(tail))
    direction = np.asarray(wall.coords[0]) - np.asarray(tail.coords[0])
    endpoint = np.asarray(wall.coords[0]) - direction / np.linalg.norm(direction) * cfg["walk_end_clearance_to_wall_m"]
    connection_origin = np.asarray(coords[-1])
    initial_heading = connection_origin - np.asarray(coords[-2])
    initial_heading /= np.linalg.norm(initial_heading)
    length = np.linalg.norm(endpoint - connection_origin)
    final_heading = direction / np.linalg.norm(direction)
    a = connection_origin + initial_heading * (.30 * length)
    b = endpoint - final_heading * (.24 * length)
    extension = [connection_origin]
    for t in np.linspace(0, 1, 15)[1:]:
        t0 = 1 - t
        extension.append(t0**3 * connection_origin + 3 * t0**2 * t * a + 3 * t0 * t**2 * b + t**3 * endpoint)
    suggested = LineString(extension)
    combined = LineString([*coords, *extension[1:]])
    walkway = combined.buffer(cfg["walkway_preview_width_m"] / 2, cap_style="flat", join_style="round").intersection(extent)
    require(walkway.intersection(footprint).area < 1e-6, "试显连接碰到建筑主体")
    elevations = plane.line(combined, max_step=.33)
    samples = []
    for x, y, z in elevations:
        pin = Point(x, y)
        samples.append({"s_m": combined.project(pin), "x_m": x, "y_m": y, "z_ground_m": z,
                        "z_eye_m": z + cfg["walk_eye_height_m"], "part": "mapped_alignment_preview_width"
                        if suggested.distance(pin) > 1e-6 else "procedural_connector"})
    xy = np.asarray([[p["x_m"], p["y_m"], p["z_ground_m"]] for p in samples])
    step = np.diff(xy, axis=0)
    grades = 100 * np.abs(step[:, 2]) / np.linalg.norm(step[:, :2], axis=1)
    data = {
        "mapped_way_id": cfg["mapped_walkway_id"], "mapped_segment_length_m": path.length,
        "connector_length_m": suggested.length, "full_length_m": combined.length,
        "max_visible_profile_grade_pct": float(max(grades)), "mapped_width_status": "display_assumption",
        "endpoint_clearance_to_footprint_m": Point(endpoint).distance(footprint),
        "connector_status": "procedural_preview_not_surveyed",
        "width_m": cfg["walkway_preview_width_m"], "sample_count": len(samples),
        "samples": samples, "proposed_centerline": mapping(suggested), "mapped_centerline": mapping(LineString(coords)),
    }
    return walkway, data


def suggest_vegetation(field, origin, extent, protect, cfg):
    with ZipFile(ARCHIVE) as pack:
        metadata = json.loads(pack.read("sources.json"))["files"][CANOPY]
        canopy = pack.read(CANOPY)
    require(hashlib.sha256(canopy).hexdigest() == metadata["sha256"], "遥感树冠源的指纹变动")
    rng = np.random.default_rng(cfg["procedural_vegetation_seed"])
    x0, y0, x1, y1 = extent.bounds
    cx, cy = np.meshgrid(np.arange(x0 + 3.7, x1 - 3.5, 5.2), np.arange(y0 + 3.7, y1 - 3.5, 5.2))
    points = np.column_stack((cx.ravel(), cy.ravel()))
    points += rng.uniform(-1.2, 1.2, points.shape)
    with MemoryFile(canopy) as memory, memory.open() as raster:
        converter = Transformer.from_crs(32649, raster.crs, always_xy=True)
        coords = np.column_stack(converter.transform(points[:, 0] + origin["easting_m"], points[:, 1] + origin["northing_m"]))
        heights = [float(v[0]) for v in raster.sample(coords)]
    style_bias = rng.uniform(0, 2.8, len(points))
    candidates = sorted(range(len(points)), key=lambda i: heights[i] + style_bias[i], reverse=True)
    retained = []
    for index in candidates:
        pt = Point(points[index])
        if heights[index] < 3.4 or protect.covers(pt) or any(pt.distance(Point(t["xyz"][:2])) < 5.0 for t in retained):
            continue
        x, y = pt.coords[0]
        z = field.z_mapping((x, y))[0]
        tree_h = min(10.5, max(3.4, heights[index] * .75))
        retained.append({"procedural_id": f"veg_{index:03d}", "xyz": [x, y, z], "display_height_m": tree_h,
                         "crown_radius_m": tree_h * float(rng.uniform(.175, .235)),
                         "variant_seed": int(rng.integers(1, 1000000000)), "nearby_CHM_H_m": heights[index],
                         "position_status": "procedural_environment_from_canopy_context"})
        if len(retained) == cfg["max_procedural_trees"]:
            break
    return {"source_data": CANOPY, "source_sha256": metadata["sha256"], "placement_seed": cfg["procedural_vegetation_seed"],
            "count": len(retained), "trees": retained, "source_role": "vegetation_context_not_trunk_positions"}


def verge_plants(designed, route, guard, cfg):
    rng = np.random.default_rng(cfg["procedural_vegetation_seed"] + 1)
    samples = route["samples"]
    axis = LineString([(row["x_m"], row["y_m"]) for row in samples])
    result = []
    for chainage in np.linspace(2.2, axis.length - 2.2, 8):
        for sign in (-1, 1):
            if rng.random() < .26:
                continue
            station = chainage + rng.uniform(-.62, .62)
            one, two = [np.asarray(axis.interpolate(station + offset).coords[0]) for offset in (-.38, .38)]
            toward = two - one
            side = np.array([-toward[1], toward[0]]) / np.linalg.norm(toward)
            middle = np.asarray(axis.interpolate(station).coords[0])
            xy = middle + side * sign * float(rng.uniform(1.71, 2.15))
            if guard.covers(Point(xy)):
                continue
            result.append({"procedural_id": f"verge_{len(result)+1:02d}", "xyz": [*xy, designed.z_mapping(xy)[0]],
                           "display_height_m": float(rng.uniform(.28, .57)), "radius_m": float(rng.uniform(.33, .62)),
                           "variant_seed": int(rng.integers(1, 1000000000)), "position_status": "procedural_landscape_design"})
    return result


def facade_study(geometry, base, relative_height):
    shell = orient(geometry, sign=1).exterior.coords
    window_panels, frame_panels = [], []
    for a, b in zip(shell, list(shell)[1:]):
        a, b = np.asarray(a), np.asarray(b)
        edge = b - a
        length = np.linalg.norm(edge)
        tangent = edge / length
        normal = np.array([tangent[1], -tangent[0]])
        if length < 6 or normal[1] > -.16:
            continue
        modules = max(2, int((length - 2) / 2.55))
        for station in np.linspace(1.4, length - 1.4, modules):
            midpoint = a + tangent * station
            for panels, width, offset, shade in (
                (frame_panels, 1.68, .018, .84), (window_panels, 1.54, .034, .70),
            ):
                u, v = midpoint + normal * offset - tangent * width / 2, midpoint + normal * offset + tangent * width / 2
                z = base + relative_height * .68
                panels.append([[*u, z - shade / 2], [*v, z - shade / 2], [*v, z + shade / 2], [*u, z + shade / 2]])
    objects = []
    for panels, uid, name, color in (
        (frame_panels, "WORLD/facade_frames", "立面色带 · 艺术试显", "#b3b7a8"),
        (window_panels, "WORLD/facade_panels", "高窗色带 · 艺术试显", "#687f80"),
    ):
        if panels:
            mesh = {"vertices": [p for row in panels for p in row],
                    "faces": [[i, i + 1, i + 2, i + 3] for i in range(0, len(panels) * 4, 4)]}
            objects.append(role(name, uid, "Procedural_Facade_Preview", mesh, color,
                                {"geometry_status": "art_direction_only", "n_modules": len(panels)}))
    return objects


def sections(axes, original, old, new, pad, limit):
    results = {}
    for name, line in axes.items():
        offsets = set()
        for reference in (original, old, new):
            offsets.update(round(line.project(Point(p[:2])), 8) for p in reference.line(line, max_step=.30))
        values = []
        for s in sorted(offsets):
            p = line.interpolate(s)
            xy = p.coords[0]
            values.append([s, *[f.z_mapping(xy)[0] for f in (original, old, new)]])
        results[name] = {"axis_xy": list(line.coords), "z_profiles": values,
                         "design_limit_intersections_wkt": line.intersection(limit).wkt, "flat_pad_intersection_wkt": line.intersection(pad).wkt}
    return results


def write_table(folder, trials):
    with (folder / "坡宽与挖填对照.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["最大过渡宽m", "平衡场地Z_m", "平衡挖方m3", "平衡填方m3", "总挖填m3", "净填方m3",
                         "固定14.31总量m3", "最低总量m3", "最低总量方案净填m3", "面坡P95%", "峰值坡度%",
                         "外缘坡度突变P95百分点", "内部未配对边", "参与最终排序"])
        for t in trials:
            a, b, c = t["balanced"], t["least_total"], t["naturalness"]
            writer.writerow([t["max_ramp_width_m"], a["height_m"], a["cut_m3"], a["fill_m3"], a["total_m3"], a["net_fill_m3"],
                             t["same_surface_fixed_14_31"]["total_m3"], b["total_m3"], b["net_fill_m3"],
                             c["transition_area_weighted_p95_grade_pct"], c["transition_max_grade_pct"],
                             c["outer_edge_grade_jump_p95_percentage_points"], t["mesh_continuity"]["internal_unpaired_edges"],
                             t["usable_whole_mesh"]])


def run(output):
    before = locked_inputs()
    cfg = read(HERE / "试验配置.json")
    decision = read(DECISION)
    require(decision["selected_region_id"] == cfg["region_id"] and decision["active_display_profile"] is None,
            "试验须保持已选区以及待审批显示状态")
    current, former = inflate(LATEST), inflate(EARLIER_C)
    native, origin = current["terrain_reference"], current["origin_v01"]
    require(native == former["terrain_reference"], "新旧场地的冻结参考数据不同")
    site = context_geometry(origin)
    part = site["building", cfg["part_id"]]
    require(part["properties"]["geometry_revision"] == cfg["geometry_revision"], "建筑轮廓版本变化")
    footprint = part["shape"]
    pool = site["open_space", cfg["mapped_pool_envelope_id"]]["shape"]
    footway = site["road", cfg["mapped_walkway_id"]]["shape"]
    extent = box(*current["scope_view_bounds"])
    field = HeightField(np.asarray(native["vertices"]), np.asarray(native["native_rows_cols_H"]), native["faces"], native["native_grid"])
    fixed_h = current["new_preview_base_z_m"]
    chosen, trials, design = grade_candidates(field, footprint, pool, footway, extent, fixed_h, cfg)
    balance, designed = chosen["balanced"], display_field(design["plane"])
    require(abs(balance["net_fill_m3"]) < 1e-8, "试显几何没有达到设计挖填平衡")
    choices = former["variants"]["C"]
    old_grade = join_continuous([x["mesh"] for x in choices if x["layer"] != "Building_Body"])
    old = display_field(old_grade)
    template_body = next(r for r in current["variants"]["NEW_REF"] if r["layer"] == "Building_Body")
    base = balance["height_m"]
    body = template_body | {
        "stable_id": template_body["stable_id"] + "/site_grade_preview", "name": "000128 · 局部探索试显",
        "mesh": template_body["mesh"] | {"location": [*template_body["mesh"]["location"][:2], base]},
        "provenance": template_body["provenance"] | {"display_base_z_m": base, "profile_approval": "unapproved",
                                                     "base_role": "balanced_site_preview_not_observed"},
    }
    former_body = next(r for r in choices if r["layer"] == "Building_Body")
    palette_ground = "#8d9d70"
    palette_building = "#d4c1a2"
    body["color"] = palette_building
    former_body = former_body | {"color": palette_building}
    earth_details = {"reference": "frozen B3 NW-SE", "geometry_status": cfg["profile_status"], "vertical_datum": "EGM2008",
                     "part_id": cfg["part_id"], "grade_height_preview_m": base,
                     "outside_reference_changed": False, "grading_weight_curve": "quintic smoothstep"}
    original_obj = role("旧C整平试面", "EARTHWORK/old_c", "Terrain_Display", old_grade, palette_ground,
                        {"geometry_status": "archived_plan_C_preview"})
    new_obj = role("挖填平衡的显示地形", "EARTHWORK/balanced", "Terrain_Display", design["plane"], palette_ground, earth_details)
    roadway, route = reconnect_footway(footway, footprint, extent, designed, cfg)
    pool_symbol = pool.boundary.buffer(.46).intersection(extent).difference(roadway)
    require(roadway.intersection(pool).area < 1e-6, "试显步行连接进入泳池轮廓")
    surround = unary_union([roadway, pool_symbol])
    terrain_look = mesh_on_ground(designed, [extent.difference(surround)])
    track = mesh_on_ground(designed, [roadway])
    marker = mesh_on_ground(designed, [pool_symbol])
    planting_guard = unary_union([footprint.buffer(3.4), design["pad"].buffer(1.4), roadway.buffer(2.7), pool.buffer(1.2)])
    planting = suggest_vegetation(designed, origin, extent, planting_guard, cfg)
    planting["verge_clusters"] = verge_plants(designed, route, unary_union([pool.buffer(.7), footprint.buffer(.9)]), cfg)
    world = [
        body,
        role("连续场地显示面", "WORLD/terrain", "Terrain_Display", terrain_look, palette_ground, earth_details),
        role("步行连接与原步行道", "WORLD/path", "Procedural_Path_Preview", track, "#b9ab8e",
             {k: route[k] for k in ("mapped_way_id", "mapped_width_status", "connector_status", "width_m")}),
        role("泳池范围参考", "WORLD/pool_outline", "Reference_Site", marker, "#79aaaf",
             {"source_id": cfg["mapped_pool_envelope_id"], "geometry_status": "mapped_outline_ground_symbol"}),
        role("外围原地形背景", "WORLD/backdrop", "Reference_Site",
             mesh_on_ground(field, [extent.buffer(21).envelope.difference(extent)]), palette_ground,
             {"geometry_status": "unchanged_B3_terrain_display_context", "source": "frozen B3 NW-SE"}),
    ]
    art = facade_study(footprint, base, current["display_h_m"])
    world.extend(art)
    old_metrics = read(EARLIER_C_AUDIT)["study"]["C"]
    u0, v0, u1, v1 = extent.bounds
    axes = {"沿步行连接": LineString([(449.2, v0 + 2), (453.6, v1 - 3)]),
            "横过场地": LineString([(u0 + 2, 96), (u1 - 2, 96)])}
    display_stats = {
        "project_decision": decision, "part_id": cfg["part_id"], "geometry_revision": cfg["geometry_revision"],
        "horizontal_crs": "EPSG:32649", "vertical_datum": "EGM2008", "h0_display_m": 0.0,
        "reference_input_sha256": before, "model_state": cfg["profile_status"], "candidate_trials": trials,
        "selected": chosen, "original_C": old_metrics, "archived_display_height_m": fixed_h,
        "trial_body_vertical_displacement_m_from_14_31": base - fixed_h,
        "walkway": route, "vegetation": planting,
        "facade_panel_modules": sum(a["provenance"]["n_modules"] for a in art if a["stable_id"].endswith("facade_panels")),
        "profiles": sections(axes, field, old, designed, design["pad"], design["limit"]),
    }
    layouts = {"boundary": mapping(extent), "earthwork_limit": mapping(design["limit"]), "flat_pad": mapping(design["pad"]),
               "building": mapping(footprint), "pool_reference": mapping(pool.intersection(extent)),
               "pool_outline_axis": mapping(pool.boundary.intersection(extent)),
               "walkway": mapping(roadway), "pool_outline_symbol": mapping(pool_symbol), "axis_xy": {k: list(v.coords) for k, v in axes.items()}}
    payload = {"origin": origin, "native_reference": native, "scenes": {"OLD_C": [original_obj, former_body],
                "BALANCED": [new_obj, body], "WALK": world}, "grade_base_z_m": base,
               "footprint": list(footprint.exterior.coords), "local_extent": list(extent.bounds),
               "walkway": route, "vegetation": planting, "reference": layouts}
    for r in (world[1], world[2], world[3]):
        r["mesh"].pop("native_vertex_mappings")  # These meshes take Z from the graded TIN, not the native raster indices.
    output.mkdir(parents=True, exist_ok=True)
    save(output / "挖填平衡与环境试验.json", display_stats)
    (output / "场景生成数据.json.gz").write_bytes(gzip.compress(
        json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8"), mtime=0))
    write_table(output, trials)
    with (output / "行走样线.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(route["samples"][0]))
        writer.writeheader()
        writer.writerows(route["samples"])
    require(before == locked_inputs(), "读取期间冻结输入变化")
    print(f"{chosen['max_ramp_width_m']} m blend, Z={base:.4f}, cut={balance['cut_m3']:.2f}, fill={balance['fill_m3']:.2f}; "
          f"{planting['count']} trees, {len(planting['verge_clusters'])} verge clusters, {route['full_length_m']:.1f} m walk")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    run(args.output)

"""Prepare the B3-B1 meshes and inspectable provenance from frozen GIS inputs."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from rasterio.io import MemoryFile
from shapely import to_wkb
from shapely.affinity import translate
from shapely.geometry import shape
from shapely.ops import unary_union

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
B3A = HERE.parent / "M2-B3-A"
sys.path.insert(0, str(B3A))
from analyze_candidates import (CALIBRATION, PAYLOAD, REVIEW, fingerprints, load_project, read_json,
                                require, sha256_file, source_vectors, to_utm, write_json)
from raster_diagnostics import CANOPY, DEM, WORLDCOVER, GroundGrid, base_trial
from site_geometry import boundaries, build_sections, building_contact, road_previews
from terrain_surface import HeightField, native_window, mesh_on_ground, parts, projected_mesh_area

REFERENCE_SEED = B3A / "gis/B3A-01.geojson"
B3A_HOLD = B3A / "只读输入校验.json"
B3A_FILES = [REFERENCE_SEED, B3A_HOLD, *(B3A / name for name in (
    "候选区配置.json", "垂直采样诊断.json", "显示集成参数草案.json", "analyze_candidates.py", "raster_diagnostics.py",
))]
MATERIALS = {
    "terrain": "#d9ddcd", "building": "#ba632e", "road": "#49586b", "square": "#bea6d7",
    "shore": "#217e8f", "reference": "#5c7184", "unresolved_food": "#bc693c", "unresolved_dorm": "#66419b",
}
WORLD_COVER_COLORS = {
    10: (55, 108, 71), 20: (160, 147, 69), 30: (150, 185, 100), 40: (222, 200, 112), 50: (199, 193, 184),
    60: (219, 204, 166), 70: (242, 247, 247), 80: (56, 149, 185), 90: (100, 164, 130),
    95: (39, 114, 102), 100: (188, 178, 133),
}
CANOPY_RAMP = [(0, (238, 233, 221)), (5, (181, 210, 174)), (10, (116, 180, 154)),
               (18, (59, 130, 139)), (28, (31, 69, 108))]


def protected_inputs():
    before = fingerprints()
    require(read_json(B3A_HOLD)["frozen_files_sha256"] == before, "冻结输入与 B3-A 审计记录不符")
    return {**before, **{p.relative_to(CALIBRATION.parent).as_posix(): sha256_file(p) for p in B3A_FILES}}


def gis_seed(origin):
    rows = read_json(REFERENCE_SEED)["features"]
    layers = {}
    for row in rows:
        if row["geometry"] is None:
            continue
        attrs = row["properties"]
        local = local_xy(to_utm(shape(row["geometry"])), origin)
        layers[attrs["kind"], attrs["stable_id"]] = {**attrs, "geometry": local}
    return layers


def local_xy(geometry, origin):
    return translate(geometry, xoff=-origin["easting_m"], yoff=-origin["northing_m"])


def mesh_object(layer, key, name, color, geometry, source, active=True, **properties):
    return {
        "representation": "mesh", "collection": layer, "stable_id": key, "name": name,
        "default_visible": active, "color": MATERIALS[color], "properties": source | properties, **geometry,
    }


def line_object(layer, key, name, color, paths, field, source, radius=.16, default_visible=False):
    return {
        "representation": "line", "collection": layer, "stable_id": key, "name": name,
        "default_visible": default_visible, "color": MATERIALS[color], "symbol_radius_m": radius,
        "paths": [field.line(p) for p in paths], "properties": source,
    }


def metadata(feature):
    return {k: v for k, v in feature.items() if k in {
        "source_id", "source_version", "source_record_id", "part_id", "entity_id", "geometry_revision",
        "grouping_status", "osm_tags", "node_ids",
    }}


def raster_artifact(member, content, kind, scope, origin, surface, ref_meta, output):
    folder = output / "数据" / "原生栅格"
    folder.mkdir(parents=True, exist_ok=True)
    tif, png = [folder / f"{kind}_B3A01.{ext}" for ext in ("tif", "png")]
    with MemoryFile(content) as memory, memory.open() as src:
        window = native_window(src, scope, origin, 2)
        band = src.read(1, window=window, masked=True)
        affine = src.window_transform(window)
        valid = ~np.ma.getmaskarray(band)
        with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True), rasterio.open(
            tif, "w", driver="GTiff", height=band.shape[0], width=band.shape[1], count=1,
            dtype=band.dtype, crs=src.crs, transform=affine, nodata=src.nodata, compress="deflate",
        ) as cropped:
            cropped.write(band.data, 1)
            if not valid.all():
                cropped.write_mask(valid.astype("uint8") * 255)
            cropped.update_tags(**src.tags(), SOURCE_WINDOW=",".join(map(str, window.flatten())))
        coords = np.asarray(surface["vertices"])
        project = Transformer.from_crs("EPSG:32649", src.crs, always_xy=True)
        x, y = project.transform(coords[:, 0] + origin["easting_m"], coords[:, 1] + origin["northing_m"])
        c, r = ~affine * (x, y)
        uv = np.column_stack([c / band.shape[1], 1 - r / band.shape[0]])
        require(uv.min() > -1e-6 and uv.max() < 1 + 1e-6, "原生纹理窗覆盖范围不足")
        info = {
            "source_id": member, "source_version": ref_meta["title"], "source_sha256": ref_meta["sha256"],
            "source_crs": str(src.crs), "source_window_col_row_width_height": list(window.flatten()),
            "pixel_count": int(band.size), "valid_count": int(valid.sum()), "zero_value_count": int((valid & (band.data == 0)).sum()),
            "native_nodata": src.nodata, "source_native_crop": tif.relative_to(output).as_posix(),
            "palette_image": png.relative_to(output).as_posix(), "native_crop_sha256": sha256_file(tif),
            "texture_filter": "nearest", "vertical_status": "coverage_texture_on_display_terrain",
            "status": "independent_remote_sensing_reference",
        }
    if kind == "WorldCover":
        rgb = np.full((*band.shape, 3), 236, dtype=np.uint8)
        for code, color in WORLD_COVER_COLORS.items():
            rgb[band.data == code] = color
        codes, counts = np.unique(band.data[valid], return_counts=True)
        info["native_values"] = {str(code): int(n) for code, n in zip(codes, counts)}
        info["description"] = "原生分类代码。颜色按类别渲染。"
    else:
        ramp_h, ramp_rgb = zip(*CANOPY_RAMP)
        channels = [np.interp(band.data, ramp_h, c) for c in zip(*ramp_rgb)]
        rgb = np.stack(channels, axis=-1).astype(np.uint8)
        info["raw_canopy_min_max_m"] = [int(band.data[valid].min()), int(band.data[valid].max())]
        info["description"] = "原生冠层离地高度栅格。0 未在源文件被单独标为 NoData。"
    rgb[~valid] = [220, 220, 220]
    Image.fromarray(rgb).save(png)
    return info, uv.tolist()


def build_preview(cfg, field, buildings, raster_bytes, campus, water, origin):
    part_cfg = cfg["building"]
    part_id = part_cfg["part_id"]
    selected = next(b for b in buildings if b["part_id"] == part_id)
    outline = local_xy(selected["geometry"], origin)
    rev = part_cfg["geometry_revision"]
    require(selected["geometry_revision"] == rev and selected["b21_xy_readback_passed"], "000128 的登记几何版本未通过回读")
    frozen = next(r for r in read_json(PAYLOAD)["objects"] if r["part_id"] == part_id)
    checked = next(r for r in read_json(REVIEW) if r["part_id"] == part_id)
    require(frozen["geometry_revision"] == checked["geometry_revision"] == rev and checked["passed"]
            and frozen["display_approval_id"] is None, "B2 样件版本或显示状态不符")
    policy = read_json(B3A / "显示集成参数草案.json")["base_sampling"]
    grid = GroundGrid.load(raster_bytes, campus, unary_union([b["geometry"] for b in buildings if b["geometry"] is not None]),
                           unary_union([w["geometry"] for w in water]))
    trial = base_trial(grid, selected["geometry"], policy)
    baseline = read_json(B3A / "垂直采样诊断.json")["by_region"][cfg["region_id"]]["building_base"][part_id]
    require(trial == {key: value for key, value in baseline.items() if key != "geometry_revision"},
            "重新试算的原生外围像元与 B3-A 采样不符")
    sample = next((v for v in (trial["inner"], trial["outer"]) if v["radius_m"] == trial["passing_radius_m"]), None)
    require(sample is not None, "建筑基底样本未通过草案门槛，垂直装配暂停")
    median = sample["sample_egm2008_m"]["median"]
    height_h = round(median, part_cfg["base_precision_decimals"])
    base_z = height_h - cfg["h0_display_m"]
    result = {**frozen, "location": [*frozen["location"][:2], base_z], "display_base_m": base_z}
    xy_hash = hashlib.sha256(to_wkb(selected["geometry"], byte_order=1)).hexdigest()
    used_pixels = []
    for row, col in sample["valid_indices_row_col_0_based"]:
        idx = field.original[row, col]
        x, y, _ = field.nodes[idx]
        used_pixels.append({"row": row, "col": col, "local_xy_m": [float(x), float(y)],
                            "H_EGM2008_m": float(field.raw[idx, 2])})
    config = {
        "status": part_cfg["base_status"], "part_id": part_id, "osm_source_id": frozen["osm_source_id"],
        "geometry_revision": rev, "frozen_horizontal_geometry_wkb_sha256": xy_hash,
        "raw_source_id": DEM, "vertical_datum": cfg["vertical_datum"], "h0_display_m": cfg["h0_display_m"],
        "display_base_H_EGM2008_m": height_h, "display_base_z_m": base_z,
        "display_height_above_base_m": result["display_height_m"],
        "display_height_method": frozen["display_height_method"], "height_evidence_ids": frozen["height_evidence_ids"],
        "display_height_status": frozen["display_height_status"], "display_approval_id": None,
        "display_top_z_m": base_z + result["display_height_m"],
        "method": "native_perimeter_median_preview",
        "rounding_decimals_for_display_only": part_cfg["base_precision_decimals"],
        "sampling_policy": policy, "perimeter_trial": trial, "pixel_samples_from_frozen_dem": used_pixels,
    }
    return result, outline, config


def export_raw_nodes(output, field, origin):
    with (output / "数据" / "原生地形节点.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("reference_vertex_index", "row_0", "col_0", "E_m", "N_m", "H_EGM2008_m", "X_m", "Y_m", "Z_display_m"))
        for i, ((x, y, z), (r, c, h)) in enumerate(zip(field.nodes, field.raw, strict=True)):
            writer.writerow((i, int(r), int(c), origin["easting_m"] + x, origin["northing_m"] + y, h, x, y, z))


def prepare(output):
    before = protected_inputs()
    cfg = read_json(HERE / "原型配置.json")
    reference, buildings, elements, campus_geo, rasters, sources, _, relations = load_project()
    origin = reference["origin"]
    require(cfg["horizontal_crs"] == reference["projected_crs"] == "EPSG:32649"
            and cfg["vertical_datum"] == "EGM2008" and origin["reference_height_m"] == cfg["h0_display_m"] == 0,
            "本轮加载器只接受任务书的 V01 XY 和 H0_display = 0")
    seed = gis_seed(origin)
    scope = seed[("analysis_scope", cfg["region_id"])]["geometry"]
    road_srcs = {key: feature for (kind, key), feature in seed.items() if kind == "road"}
    _, water, _, true_nodes = source_vectors(elements, campus_geo)
    local_nodes = {n: (x - origin["easting_m"], y - origin["northing_m"]) for n, (x, y) in true_nodes.items()}
    field = HeightField.load(rasters[DEM], scope, origin, cfg["h0_display_m"], cfg["terrain_context_m"])
    b, footprint, base = build_preview(cfg, field, buildings, rasters[DEM], to_utm(campus_geo), water, origin)
    contact = building_contact(field, footprint, b["location"][2])
    roads, joints = road_previews(cfg["roads"], road_srcs, local_nodes, scope, field, cfg["road_max_station_spacing_m"])
    lake_f = seed["water", cfg["lake_id"]]
    square_f = seed["open_space", cfg["square_id"]]
    require(square_f["open_kind"] == "square" and road_srcs[cfg["square_id"]]["route_role"] == "area_boundary",
            "亲新广场需要使用原始多边形")
    lake, square = lake_f["geometry"], square_f["geometry"]
    require(scope.buffer(1e-6).covers(lake) and scope.buffer(1e-6).covers(square), "岸线与广场应完整进入样板范围")
    shore_marker = lake.boundary.buffer(cfg["shoreline_symbol_width_m"] / 2, quad_segs=3).intersection(scope)
    road_union = unary_union([r["surface"] for r in roads])
    require(max(road_union.intersection(square).area, road_union.intersection(shore_marker).area,
                square.intersection(shore_marker).area) < 1e-7, "样板表面之间发生需人工处理的平面冲突")
    ground_surface = scope.difference(unary_union([road_union, square, shore_marker]))
    drape_source = {"source_id": DEM, "source_version": sources[DEM]["title"], "source_sha256": sources[DEM]["sha256"],
                    "vertical_datum": "EGM2008", "h0_display_m": cfg["h0_display_m"]}
    common = {"elevation_source_id": DEM, "vertical_datum": "EGM2008", "h0_display_m": cfg["h0_display_m"],
              "vertical_method": "native_facet_linear_display_only"}
    objects = []
    objects.append(mesh_object("Terrain_Reference", "DEM/FABDEM/native", "FABDEM 原生参考节点", "terrain",
                               field.reference(), drape_source, False, status="raw_native_points"))
    objects.append(mesh_object("Terrain_Display", "DEM/FABDEM/refined", "原生三角面 · 独立加密", "terrain", field.refined(),
                               drape_source, False, status="piecewise_linear_preview_reference_full_window"))
    ground = mesh_on_ground(field, [ground_surface])
    objects.append(mesh_object("Terrain_Display", "DEM/FABDEM/inlay-ground", "显示地形 · 同高程嵌合底面", "terrain",
                               ground, drape_source, status="draped_surface_partition"))
    b_source = {k: v for k, v in b.items() if k not in {"vertices", "edges", "faces", "location", "qa", "name"}}
    objects.append(mesh_object(
        "Buildings_Preview", b["part_id"], "000128 · 体量待审", "building",
        {k: b[k] for k in ("vertices", "edges", "faces", "location")}, b_source | common,
        status="isolated_display_preview", source_version=b["geometry_revision"], base_config="基底试显配置.json",
        native_base_preview_H_m=base["display_base_H_EGM2008_m"], base_status=base["status"],
    ))
    unresolved = set(cfg["unresolved_parts"])
    for (kind, key), f in seed.items():
        if kind != "building" or key == b["part_id"]:
            continue
        pending = key in unresolved
        props = metadata(f) | common | {"source_version": f["geometry_revision"],
                                       "status": "pending_relationship_outline_only" if pending else "reference_outline_only"}
        if pending:
            props["relationship_ids_pending"] = [
                r["relationship_id"] for r in relations if key in (r["subject_part_id"], r["object_part_id"])
            ]
        color = ("unresolved_food" if key == cfg["unresolved_parts"][0] else "unresolved_dorm") if pending else "reference"
        clipped_outline = f["geometry"].boundary.intersection(scope)
        objects.append(line_object("Buildings_Unresolved" if pending else "Buildings_Reference", key,
                                   f'{key[-6:]} · {f["name"]}参考边界', color, parts(clipped_outline, "LineString"),
                                   field, props, radius=.48 if pending else .34))
    road_metrics = []
    for road in roads:
        source = road["source"]
        key = source["stable_id"]
        attributes = metadata(source) | common
        line = source["geometry"]
        objects.append(line_object("Roads_Reference", f"{key}/centerline", f'{source["name"]} · 原中心线', "reference",
                                   [line], field, attributes | {"status": "source_xy_draped_line_symbol"}, radius=.33))
        road_mesh = mesh_on_ground(field, road["cells"])
        objects.append(mesh_object("Roads_Display", f"{key}/surface", f'{source["name"]} · 试显路面', "road",
                                   road_mesh, attributes, status="display_width_pending_review",
                                   preview_total_width_m=road["width_m"], width_method="explicit_prototype_configuration"))
        stations = np.asarray(road["stations_xyz"])
        max_spacing = float(np.max(np.linalg.norm(np.diff(stations[:, :2], axis=0), axis=1)))
        require(max_spacing <= cfg["road_max_station_spacing_m"] + 1e-9, "道路显示纵向站距超限")
        road_metrics.append({
            "way_id": key, "name": source["name"], "source_centerline_xy_m": [list(p) for p in line.coords],
            "centerline_length_m": line.length, "preview_width_m": road["width_m"],
            "station_count": len(stations), "max_station_spacing_m": max_spacing,
            "stations_xyz_m": road["stations_xyz"],
            "mesh_area_m2": projected_mesh_area(road_mesh), "expected_area_m2": road["surface"].area,
            "min_max_z_m": [float(stations[:, 2].min()), float(stations[:, 2].max())],
            "grade_tags": source["grade_tags"],
        })
    shore_source = metadata(lake_f) | common | {"water_elevation_status": "unknown"}
    shore_exact = line_object("Water_Reference", f'{cfg["lake_id"]}/boundary', "园东湖 · 完整岸线", "shore",
                              boundaries(lake), field, shore_source | {"status": "reference_boundary_only"}, radius=.33)
    objects.append(shore_exact)
    shore_surface = mesh_on_ground(field, [shore_marker])
    objects.append(mesh_object("Water_Reference", f'{cfg["lake_id"]}/symbol', "园东湖 · 地形岸线标记", "shore",
                               shore_surface, shore_source, status="shoreline_symbol_only",
                               symbol_width_m=cfg["shoreline_symbol_width_m"]))
    square_source = metadata(square_f) | common | {"semantic_type": "open_space_polygon"}
    objects.append(line_object("OpenSpace_Reference", f'{cfg["square_id"]}/boundary', "亲新广场 · 原始面界", "reference",
                               boundaries(square), field, square_source | {"status": "draped_reference_boundary"}, radius=.30))
    square_surface = mesh_on_ground(field, [square])
    objects.append(mesh_object("OpenSpace_Display", f'{cfg["square_id"]}/surface', "亲新广场 · 地形贴合试显", "square",
                               square_surface, square_source, status="provisional_terrain_following_surface"))
    actual_partition_area = (
        projected_mesh_area(ground) + projected_mesh_area(shore_surface) + projected_mesh_area(square_surface)
        + sum(r["mesh_area_m2"] for r in road_metrics)
    )
    require(abs(actual_partition_area - scope.area) < .001, "地形与试显面嵌合存在缺口或重叠")

    (output / "数据").mkdir(parents=True, exist_ok=True)
    core = mesh_on_ground(field, [scope])
    objects.append(mesh_object("Terrain_Display", "DEM/FABDEM/core-full", "显示地形 · 完整范围诊断", "terrain",
                               core, drape_source, False, status="draped_surface_uncolored_diagnostic"))
    vegetation = {}
    for member, kind in ((WORLDCOVER, "WorldCover"), (CANOPY, "Canopy")):
        info, uv = raster_artifact(member, rasters[member], kind, scope, origin, core, sources[member], output)
        vegetation[kind] = info
        objects.append(mesh_object(f"Vegetation_{kind}", f"VEG/{kind}/native-reference", f"{kind} · 独立栅格参考", "terrain",
                                   core | {"uv": uv, "texture": info["palette_image"]}, info | common, False))

    shore_xyz = [p for path in shore_exact["paths"] for p in path]
    sections = build_sections(cfg, field, b, footprint, roads, lake, square)
    coordinate_note = {
        "crs": cfg["horizontal_crs"], "origin_v01": origin, "vertical_datum": cfg["vertical_datum"],
        "vertical_crs": cfg["vertical_crs"], "h0_display_m": cfg["h0_display_m"],
        "v01_fabdem_formula": reference["terrain_vertical_formula"], "v01_plan_status": reference["plan_vertical_status"],
        "v01_vertical_scope": reference["vertical_preview_reference"],
        "figure_plane_interpretation": "Z=0 of V01 plan layers is a drawing plane with unknown H",
        "display_terrain_conversion": "Z_B3 = Z_V01_terrain + H0_V01_terrain - H0_display",
        "formal_parent_selection": read_json(B3A / "候选区配置.json")["selected_region_id"],
        "site_scope_basis": "B3-B1 request specifies B3A-01 as isolated prototype scope",
    }
    diagnostics = {
        "status": cfg["status"], "coordinates": coordinate_note,
        "terrain": {
            **field.meta, "native_vertices": len(field.nodes), "native_triangles": len(field.faces),
            "refined_vertices": len(objects[1]["vertices"]), "refined_faces": len(objects[1]["faces"]),
            "display_scope_area_m2": scope.area, "display_partition_mesh_area_residual_m2": actual_partition_area - scope.area,
            "method": "original_nodes_and_exact_linear_midpoints_no_smoothing",
        },
        "building": {"part_id": b["part_id"], **contact},
        "roads": road_metrics, "road_junctions": joints,
        "water": {
            "way_id": cfg["lake_id"], "V01_plan_footprint_area_m2": lake.area, "shoreline_length_m": lake.length,
            "draped_shoreline_z_range_m": [min(p[2] for p in shore_xyz), max(p[2] for p in shore_xyz)],
            "centerline_cross_water_m": sum(r["source"]["geometry"].intersection(lake).length for r in roads),
            "water_elevation_status": "unknown", "horizontal_water_surface_generated": False,
        },
        "square": {
            "way_id": cfg["square_id"], "area_m2": square.area, "display_area_m2": projected_mesh_area(square_surface),
            "display_z_range_m": [min(v[2] for v in square_surface["vertices"]), max(v[2] for v in square_surface["vertices"])],
            "semantic_type": "open_space_polygon", "method": "facets_on_shared_terrain",
        },
        "vegetation": vegetation,
        "unresolved": {key: [r["relationship_id"] for r in relations if key in (r["subject_part_id"], r["object_part_id"])]
                       for key in unresolved},
    }
    payload = {
        "schema_version": 1,
        "config": cfg,
        "coordinates": coordinate_note,
        "scope_xy": list(scope.exterior.coords),
        "scope_bounds_local_m": list(scope.bounds),
        "objects": objects,
    }
    require(before == protected_inputs(), "原型准备过程中冻结输入发生变化")
    export_raw_nodes(output, field, origin)
    write_json(output / "基底试显配置.json", base)
    write_json(output / "高程采样及异常.json", diagnostics)
    write_json(output / "剖面数据.json", {"vertical_datum": "EGM2008", "h0_display_m": cfg["h0_display_m"],
                                       "dem_corridor_m_each_side": cfg["section_dem_corridor_m_each_side"], "sections": sections})
    payload_path = output / "数据" / "场景几何与映射.json.gz"
    payload_path.write_bytes(gzip.compress(json.dumps(payload, ensure_ascii=False, allow_nan=False,
                                                       separators=(",", ":")).encode("utf-8"), mtime=0))
    write_json(output / "只读输入校验.json", {"status": "after_gis_preparation", "frozen_files_sha256": before})
    print(f"assembled {len(objects)} object records; {len(field.nodes)} raw DEM nodes; {len(joints)} road junctions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    prepare(parser.parse_args().output)

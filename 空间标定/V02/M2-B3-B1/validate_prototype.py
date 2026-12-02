"""Validate the saved B3-B1 scene, frozen raster derivations, and delivery figures."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import rasterio
from PIL import Image
from rasterio.io import MemoryFile
from rasterio.windows import Window
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

sys.dont_write_bytecode = True
from draw_prototype import SECTION_FILENAMES
from prepare_prototype import (DEM, HERE, PAYLOAD, gis_seed, protected_inputs, read_json,
                               require, sha256_file, write_json)
from prepare_calibration import PACK

BLEND = "B3-B1_园东湖亲新广场_垂直原型.blend"
FIGURES = ("正射俯瞰.png", "三维斜视.png", "建筑000128接合.png", "图层显隐测试.png", *SECTION_FILENAMES)


def projected_surface(vertices, faces):
    triangles = [Polygon([vertices[i][:2] for i in ids]) for ids in faces]
    return unary_union([p for p in triangles if p.area > 0])


def validate_sources(output, data, native, base):
    with ZipFile(PACK) as package:
        with MemoryFile(package.read(DEM)) as memory, memory.open() as source:
            band = source.read(1)
            for r, c, h in native["native_rows_cols_H"]:
                require(float(band[r, c]) == h, "原生 DEM 节点高程有变化")
            for cell in base["pixel_samples_from_frozen_dem"]:
                require(float(band[cell["row"], cell["col"]]) == cell["H_EGM2008_m"],
                        "基底试算的原始像元有变化")
        for item in data["vegetation"].values():
            with (MemoryFile(package.read(item["source_id"])) as archived, archived.open() as source):
                win = Window(*item["source_window_col_row_width_height"])
                path = output / item["source_native_crop"]
                with rasterio.open(path) as tile:
                    require(tile.transform == source.window_transform(win) and tile.crs == source.crs and
                            tile.nodata == source.nodata and np.array_equal(tile.read(1), source.read(1, window=win))
                            and np.array_equal(tile.read_masks(1), source.read_masks(1, window=win)),
                            f"原生植被裁切改变了值、掩膜或坐标 {tile.name}")


def validate_images(output, views):
    for filename in FIGURES:
        with Image.open(output / filename) as image:
            image.verify()
    for key in ("reference", "worldcover", "canopy"):
        require(views[key]["ortho_scale_m"] == views["top"]["ortho_scale_m"]
                and views[key]["camera_matrix_world"] == views["top"]["camera_matrix_world"],
                "图层对照使用不同正射相机")
    signatures = set()
    for key in ("top", "reference", "worldcover", "canopy"):
        path = output / views[key]["image"]
        signatures.add(sha256_file(path))
        with Image.open(path) as image:
            require(tuple(image.size) == tuple(views[key]["res_px"]), "渲染输出分辨率变更")
            require(len(image.getcolors(32768) or range(32769)) > 4, "图层渲染没有可辨图形")
    require(len(signatures) == 4, "图层切换渲染重复")


def validate(output):
    lock_file = output / "只读输入校验.json"
    fingerprint = protected_inputs()
    require(read_json(lock_file)["frozen_files_sha256"] == fingerprint, "Blender 运行前后冻结输入有改动")
    with gzip.open(output / "数据" / "场景几何与映射.json.gz", "rt", encoding="utf-8") as stream:
        payload = json.load(stream)
    objs = {r["stable_id"]: r for r in payload["objects"]}
    require(len(objs) == len(payload["objects"]), "同一稳定 ID 有多个对象")
    base = read_json(output / "基底试显配置.json")
    audit = read_json(output / "高程采样及异常.json")
    blender = read_json(output / "Blender回读校验.json")
    require(blender["status"] == "passed" and len(blender["objects"]) == len(objs), "缺 Blender 回读验证")
    site = gis_seed(payload["coordinates"]["origin_v01"])

    building = objs[base["part_id"]]
    frozen = next(r for r in read_json(PAYLOAD)["objects"] if r["part_id"] == base["part_id"])
    require(all(building[k] == frozen[k] for k in ("vertices", "edges", "faces")) and
            building["location"][:2] == frozen["location"][:2] and
            building["properties"]["display_approval_id"] is None and
            building["properties"]["height_evidence_ids"] == frozen["height_evidence_ids"],
            "B2 样件除试显 Z 外发生变化")
    e = blender["building"]
    footprint = projected_surface(e["vertices_world_xyz_m"], e["faces"])
    target = site["building", base["part_id"]]["geometry"]
    iou = footprint.intersection(target).area / footprint.union(target).area
    hausdorff = footprint.boundary.hausdorff_distance(target.boundary)
    require(iou >= .99999 and hausdorff <= .001 and math.isclose(e["z_base_m"], base["display_base_z_m"], abs_tol=.001),
            "000128 实际水平投影或试显基底与配置不符")

    native = objs["DEM/FABDEM/native"]
    refined = objs["DEM/FABDEM/refined"]
    refined_lookup = {tuple(round(v, 6) for v in row) for row in refined["vertices"]}
    require(all(tuple(round(v, 6) for v in row) in refined_lookup for row in native["vertices"]),
            "独立加密网格丢失了原生采样节点")
    validate_sources(output, audit, native, base)
    scope = Polygon(payload["scope_xy"])
    included = [r for r in objs.values() if r["default_visible"] and r["representation"] == "mesh"
                and r["stable_id"] != base["part_id"]]
    surfaces = [projected_surface(r["vertices"], r["faces"]) for r in included]
    union = unary_union(surfaces)
    symdiff = union.symmetric_difference(scope).area
    overlap = sum(p.area for p in surfaces) - union.area
    require(symdiff < .001 and abs(overlap) < .001, "显示地表存在嵌合缝隙或叠面")

    water_id = payload["config"]["lake_id"]
    shore = site["water", water_id]["geometry"].boundary
    outline = unary_union([LineString([p[:2] for p in line]) for line in objs[water_id + "/boundary"]["paths"]])
    shore_err = outline.hausdorff_distance(shore)
    require(shore_err <= .001 and abs(outline.length - shore.length) <= .001 and
            audit["water"]["water_elevation_status"] == "unknown" and not audit["water"]["horizontal_water_surface_generated"],
            "园东湖完备岸线或水位未知状态改动")
    sq_id = payload["config"]["square_id"]
    square = objs[sq_id + "/surface"]
    require(square["collection"] == "OpenSpace_Display" and all(
        not k.startswith(sq_id) or r["collection"] not in {"Roads_Reference", "Roads_Display"} for k, r in objs.items()),
        "亲新广场被生成为道路")

    sections = read_json(output / "剖面数据.json")["sections"]
    require([r["id"] for r in sections] == ["S1", "S2", "S3"] and all(
        r["raw_points_projected_within_corridor"] and r["terrain_display_curve_s_z_m"] for r in sections),
        "剖面未同时包含实际 DEM 参考点和显示地形取值")
    validate_images(output, read_json(output / "数据" / "视图与显隐.json"))
    final = protected_inputs()
    require(final == fingerprint, "复核过程中冻结输入变化")
    write_json(lock_file, {"status": "before_and_after_match", "frozen_files_sha256": final})
    write_json(output / "原型自动化验收.json", {
        "status": "numerical_and_provenance_checks_passed_contact_pending",
        "blend_sha256": sha256_file(output / BLEND), "frozen_input_file_count": len(final), "figures_verified": len(FIGURES),
        "terrain_original_nodes_retained_in_refined_mesh": len(native["vertices"]),
        "ground_2d_partition_symmetric_difference_m2": symdiff, "ground_2d_partition_overlap_m2": overlap,
        "building_xy_mesh_iou": iou, "building_xy_boundary_hausdorff_m": hausdorff, "shoreline_xy_hausdorff_m": shore_err,
        "scene_object_count": len(objs), "simulated_relative_floor_gap_m": audit["building"]["perimeter_z_residual_signed_base_minus_ground_m"],
        "texture_rasters_verified_equal_to_native_windows": True, "selected_region_id_written_to_b3a": None,
    })
    print(f"verified {len(objs)} objects, {len(final)} protected files, {len(FIGURES)} figures and two native raster windows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    validate(parser.parse_args().output)

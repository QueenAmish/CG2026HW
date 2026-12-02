"""Validate the B3-A candidate exports and optionally replay the GIS build."""

import argparse
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from shapely.geometry import shape

sys.dont_write_bytecode = True
from analyze_candidates import (HERE, V01_METADATA, fingerprints, main as analyze, read_json, require, to_utm, v01)
from draw_candidates import main as render

RESULTS = ("候选区域指标.json", "候选区域统计.csv", "候选区域对象ID.csv", "垂直采样诊断.json",
           "只读输入校验.json", "数据来源.json", "三处候选区校内索引.png",
           *(f"gis/B3A-0{i}.geojson" for i in (1, 2, 3)), *(f"B3A-0{i}_GIS.png" for i in (1, 2, 3)))


def validate(output):
    stats = read_json(output / "候选区域指标.json")
    diagnostics = read_json(output / "垂直采样诊断.json")
    review = read_json(output / "只读输入校验.json")
    require(review["initial_and_final_match"] and review["frozen_files_sha256"] == fingerprints(), "冻结指纹差异")
    require(stats["selected_region_id"] is None and diagnostics["status"] == "display_only_no_assignment",
            "候选审查产物不应有已选区域或生效基底")
    point_errors = []
    for p in read_json(V01_METADATA)["validation"]["points"]:
        point_errors.append(math.dist(v01.local_xy(*p["lon_lat"]), p["expected_xyz_m"][:2]))
    require(len(point_errors) == 11 and max(point_errors) <= .001, "V01 平面检查点复算失败")

    water_ids = set()
    for s in stats["candidates"]:
        region_id = s["id"]
        features = read_json(output / "gis" / f"{region_id}.geojson")["features"]
        ids = [f["id"] for f in features]
        require(len(ids) == len(set(ids)), f"候选区对象键重复 {region_id}")

        def by_kind(kind):
            return [f for f in features if f["properties"]["kind"] == kind]

        geo = shape(by_kind("analysis_scope")[0]["geometry"])
        projected = to_utm(geo)
        require(geo.is_valid and geo.geom_type == "Polygon" and math.isclose(projected.area, s["area_m2"], abs_tol=.002)
                and math.dist(projected.bounds, s["analysis_bounds_epsg32649_en_m"]) < .001, f"候选区坐标复算失败 {region_id}")
        buildings = {f["properties"]["part_id"]: f for f in by_kind("building")}
        roads = {f["properties"]["stable_id"]: f for f in by_kind("road")}
        lakes = {f["properties"]["stable_id"]: f for f in by_kind("water")}
        require(set(buildings) == set(s["buildings"]["part_ids"]) and set(roads) == set(s["roads"]["way_ids"])
                and set(lakes) == set(s["water"]["water_ids"]), f"导出 ID 与统计不一致 {region_id}")
        require({f["properties"]["entity_id"] for f in buildings.values()} == set(s["buildings"]["draft_entity_ids"]),
                f"导出建筑实体与统计不一致 {region_id}")
        require(all(f["geometry"] is not None and shape(f["geometry"]).is_valid for f in buildings.values()),
                f"实际建筑轮廓无效 {region_id}")
        for f in by_kind("geometry_issue"):
            if f["properties"]["issue_kind"] == "missing_footprint":
                require(f["properties"]["part_id"] not in buildings and
                        (f["geometry"] is None or f["geometry"]["type"] == "Point"), "缺轮廓问题出现了面")
        diag = diagnostics["by_region"][region_id]
        require(set(diag["building_base"]) == set(buildings) and set(diag["perimeter_ground_near_water"]) == set(lakes),
                f"显示基底或水岸原像元缺记录 {region_id}")
        require(all(r["status"] == "diagnostic_only" for r in diag["building_base"].values())
                and all(r["water_elevation_status"] == "unknown" for r in diag["perimeter_ground_near_water"].values()),
                f"诊断记录被当作有效显示赋值 {region_id}")
        require(all(f["properties"]["display_approved"] is False for f in buildings.values()), "已冻结的显示审批计数有变化")
        require(math.isclose(sum(s["roads"]["shared_node_connectivity"]["component_lengths_m"]),
                             s["roads"]["centerline_length_m"], abs_tol=.01), f"路网长度核对失败 {region_id}")
        water_ids.update(lakes)
        print(f"{region_id} · scope and feature IDs checked · {len(buildings)} parts / {len(roads)} ways / {len(lakes)} lakes")
    require(len(water_ids) == stats["global_frozen_counts"]["water_footprints"] == 6, "候选图集漏掉水体或计数变化")
    for name in RESULTS:
        path = output / name
        require(path.is_file(), f"缺少文件 {name}")
        if path.suffix == ".png":
            with Image.open(path) as picture:
                picture.verify()
    print(f"{len(review['frozen_files_sha256'])} input hashes and {len(point_errors)} V01 XY check points verified")


def replay(output):
    with TemporaryDirectory(prefix="sysu-b3a-replay-") as directory:
        rebuilt = Path(directory)
        analyze(rebuilt)
        render(rebuilt)
        for name in RESULTS:
            require((output / name).read_bytes() == (rebuilt / name).read_bytes(), f"重建产物存在差异 {name}")
    print(f"{len(RESULTS)} regenerated files match byte-for-byte")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--replay", action="store_true")
    options = parser.parse_args()
    validate(options.output)
    if options.replay:
        replay(options.output)

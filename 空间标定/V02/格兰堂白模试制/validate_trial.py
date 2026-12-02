"""Validate the Grant Hall trial, its provenance and optional geometry replay."""

import argparse
import csv
import gzip
import json
import re
import tempfile
from pathlib import Path

from PIL import Image

from build_grant_hall import HERE, PLAN, RECORD, ROOT, digest, freeze_inputs, read, require, run, save


REPLAY_FILES = (
    "格兰堂试制场景数据.json.gz",
    "几何证据与试显量.json",
    "首段体验线路.json",
    "冻结输入核验.json",
)
VISUAL_BOARDS = ("外立面与门厅试制.png", "首段动线与取证范围.png")
PROJECT_SOURCES = {"PROJECT/CampusTerrain", "PROJECT/R001", "OSM/way/301016481"}
VALIDATION = "交付验证.json"
MANIFEST = "输入输出哈希清单.json"


def verify_image(path, expected=None):
    with Image.open(path) as image:
        require(expected is None or list(image.size) == expected, f"图像尺寸不符 {path.name}")
        image.verify()


def validate(replay):
    inputs = freeze_inputs()
    require(read(HERE / "冻结输入核验.json") == {"sha256": inputs, "unchanged": True}, "输入哈希不一致")
    inventory = read(HERE / "资料台账.json")
    sources = inventory["sources"]
    photos = read(HERE / inventory["photo_index"])["photos"]
    licenses_path = HERE / inventory["licensed_binary_assets_index"]
    photos_open = read(licenses_path)
    all_ids = {row["id"] for row in sources + photos}
    require(len(all_ids) == len(sources) + len(photos), "来源 ID 重复")
    for row in photos_open:
        path = licenses_path.parent / row["file"]
        require(bool(row["license"] and row["terms"]) and digest(path) == row["sha256"], f"开放照片与许可登记不符 {path.name}")
        verify_image(path, row["original_pixels"])

    with gzip.open(HERE / REPLAY_FILES[0], "rt", encoding="utf-8") as stream:
        data = json.load(stream)
    parameters = read(HERE / "试制参数.json")
    require(data["config"] == parameters, "构建参数与登记不符")
    part_id = parameters["registered_part_id"]
    part = next(row for row in read(RECORD)["parts"] if row["part_id"] == part_id)
    require(part["geometry_revision"] == parameters["registered_geometry_revision"], "试制未引用冻结 R001")
    require(any(row["part_id"] == part_id for row in read(PLAN)["mass_outlines"]), "登记平面缺失")

    evidence = read(HERE / REPLAY_FILES[1])
    require(evidence == data["analytics"] and evidence["part_id"] == part_id, "模型证据与交付数据不符")
    require(all(evidence[key] is None for key in ("true_entrance_threshold_H_m", "true_foyer_dimensions_m", "true_first_gallery_boundary")),
            "未取得的实测值应保持为空")
    require(evidence["state"] == "visual_prototype_not_metric_as_built", "试制状态变更")
    records = {row["id"]: row for row in data["records"]}
    require(len(records) == len(data["records"]) == 20, "试制构件数或 ID 异常")
    for row in records.values():
        require(row["source_ids"] and set(row["source_ids"]).issubset(all_ids | PROJECT_SOURCES), f"构件的来源缺失 {row['id']}")
    require(records["first-gallery"]["geometry_status"] == "room_shape_and_connection_unknown",
            "首展厅的边界或方向应保持推定")

    stations = read(HERE / REPLAY_FILES[2])
    require(stations == data["route"] and stations[-1]["segment"] == "illustrative_first_gallery_connection", "首段路线或推定端点不符")
    check = read(HERE / "Blender试制回读.json")
    require(check["passed_visual_trial"] and check["part_id"] == part_id and check["mesh_count"] == len(records) and
            check["tested_route_stations"] == len(stations) == 47 and check["wall_intersections"] == 0 and
            check["max_display_floor_error_m"] < 0.003 and check["coordinate_reopen_error_m"] < 0.001,
            "Blender 网格及路线回读未通过")
    require(check["source_references_preserved"] and check["provisional_gallery_layer_preserved"] and
            not check["survey_geometry_approved"] and not check["first_gallery_shape_confirmed"], "当前 Blender 审核状态不符")
    for row in read(HERE / "相机与渲染.json").values():
        verify_image(HERE / row["file"], row["size"])
    for name in VISUAL_BOARDS:
        verify_image(HERE / name)

    with (HERE / "首段现场核尺表.csv").open(encoding="utf-8-sig", newline="") as stream:
        field_steps = list(csv.DictReader(stream))
    require(len(field_steps) >= 8 and all(not row["实测值"] for row in field_steps), "现场核尺表字段缺失或被填入未核实值")
    if replay:
        with tempfile.TemporaryDirectory(prefix="sysu-grant-replay-") as directory:
            output = Path(directory)
            run(output)
            for name in REPLAY_FILES:
                require(digest(HERE / name) == digest(output / name), f"重建结果不一致 {name}")

    # Validate targets after both generated JSON reports are available.
    reports = ("资料核验与白模试制报告.md", "调档与采集请求草稿.md")
    for name in reports:
        for target in re.findall(r"\]\(([^\s)]+)\)", (HERE / name).read_text(encoding="utf-8")):
            if not target.startswith(("http://", "https://")) and target not in (VALIDATION, MANIFEST):
                require((HERE / target).is_file(), f"报告链接缺失 {target}")

    results = {"validated": True, "part_id": part_id, "geometry_revision": part["geometry_revision"],
               "input_hashes_verified": len(inputs), "written_sources": len(sources), "current_photo_links": len(photos),
               "licensed_original_photos": len(photos_open), "survey_dimensions_confirmed": False,
               "active_display_profile": None, "geometry_replay_byte_identical": replay,
               "blender_readback": check}
    save(HERE / VALIDATION, results)
    files = {path.relative_to(ROOT).as_posix(): digest(path) for path in sorted(HERE.rglob("*"))
             if path.is_file() and path.name != MANIFEST and "__pycache__" not in path.parts}
    save(HERE / MANIFEST, {"algorithm": "SHA-256", "relative_to": "项目根目录", "inputs": inputs, "outputs": files})
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="Regenerate geometry in an independent temp directory and compare hashes.")
    validate(parser.parse_args().replay)

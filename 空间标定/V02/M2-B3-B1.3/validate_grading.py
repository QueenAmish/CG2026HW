"""Verify the accepted trial geometry, earthwork math and local scene replays."""

import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir

import numpy as np
from PIL import Image
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

from grade_site import DECISION, HERE, LATEST, digest, inflate, locked_inputs, read, require, run, save
from graded_surface import edge_integrity
from terrain_context_imports import HeightField, positive_integrals, xy_area_batch

FIGURES = ("整平前后同视角.png", "步行体验.png", "挖填分布图.png", "顺坡剖面.png")


def plan_projection(mesh):
    points = mesh["vertices"]
    return unary_union([Polygon([points[i][:2] for i in face]) for face in mesh["faces"]])


def independent_volumes(payload):
    native = payload["native_reference"]
    original = HeightField(np.asarray(native["vertices"]), np.asarray(native["native_rows_cols_H"]),
                           native["faces"], native["native_grid"])
    earth = next(r["mesh"] for r in payload["scenes"]["BALANCED"] if r["layer"] == "Terrain_Display")
    v, f = np.asarray(earth["vertices"]), np.asarray(earth["faces"])
    delta = v[:, 2] - np.asarray([original.z_mapping(xy)[0] for xy in v[:, :2]])
    differences = delta[f]
    area = xy_area_batch(v[f])
    _, fill = positive_integrals(area, differences)
    _, cut = positive_integrals(area, -differences)
    return earth, cut, fill


def repro_check(folder):
    base = Path(gettempdir()).resolve(strict=True)
    with TemporaryDirectory(prefix="sysu-b3b13-replay-", dir=base) as work:
        destination = Path(work).resolve(strict=True)
        require(destination.parent == base and destination.name.startswith("sysu-b3b13-replay-"), "复核临时目录异常")
        run(destination)
        outputs = ("坡宽与挖填对照.csv", "行走样线.csv", "场景生成数据.json.gz", "挖填平衡与环境试验.json")
        for name in outputs:
            require(digest(destination / name) == digest(folder / name), f"重建的数据与原生成结果不同 {name}")
    return len(outputs)


def validate(folder, replay):
    audit = read(folder / "挖填平衡与环境试验.json")
    payload = inflate(folder / "场景生成数据.json.gz")
    scene = read(folder / "场景回读验证.json")
    inputs = locked_inputs()
    selected = audit["selected"]
    old = audit["original_C"]
    require(inputs == audit["reference_input_sha256"] and read(DECISION)["active_display_profile"] is None, "冻结输入或审批状态变化")

    mesh, cut, fill = independent_volumes(payload)
    require(abs(cut - selected["balanced"]["cut_m3"]) < 1e-8 and abs(fill - selected["balanced"]["fill_m3"]) < 1e-8,
            "发布网格上的挖填量与求解值不一致")
    require(abs(cut - fill) < 1e-8 and cut + fill < selected["same_surface_fixed_14_31"]["total_m3"],
            "试显挖填未平衡或总移动量未减小")
    require(selected["naturalness"]["outer_edge_max_height_error_m"] < .001
            and selected["naturalness"]["transition_max_grade_pct"] < old["transition_face_grades_percent_display_only"]["maximum"],
            "外缘接边或过渡坡面改善数值检查失败")
    extent = shape(payload["reference"]["boundary"])
    require(all(n == 0 for n in edge_integrity(mesh, extent).values()), "整平显示网格在内部未合并")
    art_grade = plan_projection(mesh)
    require(art_grade.symmetric_difference(extent).area < .001, "整平显示网格面积与范围有偏差")
    world = {r["stable_id"]: r for r in payload["scenes"]["WALK"]}
    surface = [plan_projection(world[key]["mesh"]) for key in ("WORLD/terrain", "WORLD/path", "WORLD/pool_outline")]
    combined = unary_union(surface)
    require(combined.symmetric_difference(extent).area < .001 and abs(sum(v.area for v in surface) - combined.area) < .001,
            "步行环境地表材料分区重叠或有缺失")
    source_body = next(r for r in inflate(LATEST)["variants"]["NEW_REF"] if r["layer"] == "Building_Body")
    body = next(r for r in world.values() if r["layer"] == "Building_Body")
    require(body["mesh"]["vertices"] == source_body["mesh"]["vertices"] and body["mesh"]["faces"] == source_body["mesh"]["faces"]
            and body["mesh"]["location"][:2] == source_body["mesh"]["location"][:2],
            "试显改变了来源建筑 XY 或相对楼高")
    require(body["provenance"]["profile_approval"] == "unapproved"
            and world["WORLD/path"]["provenance"]["connector_status"] == "procedural_preview_not_surveyed",
            "推断对象审批或来源标签丢失")
    source_overlap = shape(payload["reference"]["building"])
    pool = shape(payload["reference"]["pool_reference"])
    require(surface[1].intersection(source_overlap).area <= 1e-6 and surface[1].intersection(pool).area <= 1e-6,
            "步道占用既有建筑或泳池平面范围")
    with (folder / "行走样线.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    values = [float(r["s_m"]) for r in rows]
    require(len(rows) == payload["walkway"]["sample_count"] and all(a < b for a, b in zip(values, values[1:])),
            "行走路线站号不连续")
    require(scene["passed"] and scene["native_nodes_preserved"] == 315
            and scene["max_route_surface_z_error_m"] < .001 and scene["max_eye_height_error_m"] < .001,
            "BLENDER 贴地与动画未通过回读")
    camera = read(folder / "视角与行走动画.json")["views"]
    require(camera["OLD_C"]["camera_matrix_world"] == camera["BALANCED"]["camera_matrix_world"], "整平对照相机不同")
    for name in FIGURES:
        with Image.open(folder / name) as image:
            image.verify()
    repeat = repro_check(folder) if replay else None
    require(inputs == locked_inputs(), "上游冻结资料变化")
    save(folder / "自动化验收.json", {
        "status": "passed_exploration_preview_profile_unapproved",
        "frozen_inputs": len(inputs), "independent_mesh_cut_m3": cut, "independent_mesh_fill_m3": fill,
        "internal_ground_gap_edges": 0, "reference_terrain_nodes": scene["native_nodes_preserved"],
        "path_ground_check_count": scene["walkway_samples_tested"], "figures_verified": len(FIGURES),
        "repeatable_output_files": repeat,
        "blender_sha256": digest(folder / "000128_挖填平衡与步行场景.blend"),
        "project_active_display_profile": None,
    })
    lock = "输入输出哈希清单.json"
    save(folder / lock, {"algorithm": "SHA-256", "inputs": inputs,
                         "outputs": {p.relative_to(folder).as_posix(): digest(p) for p in sorted(folder.rglob("*"))
                                     if p.is_file() and p.name != lock and "__pycache__" not in p.parts}})
    print(f"validated balanced grade, {len(rows)} walking stations, {len(inputs)} inputs, and independent preview assets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    validate(args.output, args.replay)

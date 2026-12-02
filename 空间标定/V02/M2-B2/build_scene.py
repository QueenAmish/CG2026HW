"""Create a bounded, georeferenced Blender sample from the B2 display plan."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from display_approval import approve
from geometry_mesh import build_mesh
from registry_input import (DEFAULT_DATABASE, HERE, REGISTRY_SHA256, canonical_json, read_json,
                            read_registry, require, sha256_file, verify_inputs, write_json)

DEFAULT_BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
RESULTS = HERE / "results"
PARAMETERS = HERE / "geometry_parameters.json"
PLAN = RESULTS / "display_preview.json"
MAX_B2_PARTS = 12

CASES = [
    ("怀士堂", "普通轮廓", "way/301319540"),
    ("叶保定堂", "庭院贯通", "relation/4003088"),
    ("109 栋饭堂", "独立部件试显", "way/952731576"),
    ("109 栋宿舍", "独立核查，待核叠置", "way/301183606"),
    ("生命科学楼 1 号楼", "整体体量代理", "way/1554041545"),
]


def sample_ids(rows, audit, sampling):
    by_osm = {r["osm_source_id"]: r["part_id"] for r in rows}
    keys = [by_osm[key] for key in sampling["required_osm_source_ids"] if key in by_osm]
    records = sorted((r for r in audit["records"] if r["part_id"] in {row["part_id"] for row in rows}),
                     key=lambda r: (r["height_m"], r["part_id"]))
    ordinary = [r for r in records if r["part_id"] not in keys]
    examples = {}
    if ordinary:
        by_feature = {"low_height": ordinary[0], "middle_height": ordinary[len(ordinary) // 2],
                      "high_height": ordinary[-1], "lowest_iou": min(ordinary, key=lambda r: r["iou_epsg32649"])}
        for purpose in sampling["gba_representatives"]:
            key = by_feature[purpose]["part_id"]
            if key not in keys:
                keys.append(key)
                examples[key] = purpose
    return keys, examples


def mesh_payload(plan_path=PLAN, review=None, database=DEFAULT_DATABASE, parameters=PARAMETERS, included=()):
    plan = approve(plan_path, review) if review else read_json(plan_path)
    cfg = read_json(parameters)
    parts, origin, source_ids, _ = read_registry(database)
    require(plan["input_sha256"]["registry"] == REGISTRY_SHA256 and plan["origin"] == origin, "计划与登记库空间基准不一致")
    require(plan["state"] in ("isolated_unapproved_preview", "human_approved_display_plan"), "未知显示计划状态")
    by_id = {p.part_id: p for p in parts}
    displayed = {r["part_id"]: r for r in plan["rows"]}
    require(len(displayed) == len(plan["rows"]), "计划存在重复部件")
    if included:
        picked, examples = list(included), {}
    else:
        picked, examples = sample_ids(plan["rows"], read_json(Path(plan_path).parent / "height_audit.json"), cfg["sampling"])
    require(0 < len(picked) <= min(MAX_B2_PARTS, cfg["sampling"]["maximum_parts"])
            and len(picked) == len(set(picked)), "B2 批次须为不重复的少量样本")
    objects, skipped = [], []
    before = verify_inputs()
    for key in picked:
        require(key in displayed and key in by_id, f"部件缺少获选的显示记录 {key}")
        row = displayed[key]
        part = by_id[key]
        require(row["entity_id"] == part.entity_id and row["geometry_revision_id"] ==
                (part.revision["geometry_revision_id"] if part.revision else None), "部件归属或轮廓版本不一致")
        if part.geometry is None:
            skipped.append({"part_id": key, "reason": "missing_footprint"})
            continue
        alt = cfg["alternate_evidence_by_part_id"].get(key)
        evidence_ids = list(row["height_evidence_ids"])
        height, method = row["display_height_m"], row["display_height_method"]
        status, interval = row["display_height_status"], row["display_height_range_m"]
        if alt:
            require(review is None, "待审替代候选限于预览模式")
            candidates = [c for c in row["alternate_preview_candidates"] if c["evidence_id"] == alt]
            require(len(candidates) == 1, "指定替代估高记录无效")
            candidate = candidates[0]
            height = candidate["height_value_m"]
            width = max(5.0, .35 * height)
            interval = [max(1.0, height - width), height + width]
            method, status, evidence_ids = "alternate_candidate", "preview_pending_review", [alt]
        mode = cfg["mode_by_part_id"].get(key, "extrude")
        require(mode in ("extrude", "footprint"), "不支持的几何模式")
        if mode == "footprint" or height is None:
            height, method, status, evidence_ids, interval = None, "flat_footprint", "flat_review_outline", [], None
        base = cfg["display_base_by_part_id"].get(key, cfg["default_display_base_m"])
        evidences = {h["evidence_id"]: h for h in part.heights}
        require(set(evidence_ids) <= set(evidences), "显示策略引用其他部件的高度证据")
        refs = {evidences[e]["source_record_id"] for e in evidence_ids} | set(row["source_record_ids"])
        require(part.revision["source_record_id"] in refs and refs <= source_ids, "Mesh 记录包含不明来源")
        separate = part.osm_source_id in cfg["separate_preview_osm_source_ids"]
        data = {
            "entity_id": part.entity_id, "part_id": key, "name": part.name, "osm_source_id": part.osm_source_id,
            "geometry_revision": row["geometry_revision_id"], "source_record_ids": sorted(refs),
            "height_evidence_ids": evidence_ids, "display_height_m": height, "display_height_range_m": interval,
            "display_height_method": method, "display_height_status": status, "display_approval_id": row["display_approval_id"],
            "display_base_m": base, "vertical_status": cfg["vertical_status"], "grouping_status": part.grouping_status,
            "separate_preview": separate, "sample_role": examples.get(key, "case_or_explicit_sample"),
        }
        data.update(build_mesh(part.geometry, origin, height, base, cfg["checks"]))
        objects.append(data)
    require(bool(objects), "样本没有可生成轮廓")
    require(before == verify_inputs(), "冻结输入变化")
    return {
        "state": plan["state"], "registry_sha256": REGISTRY_SHA256, "source_plan_sha256": sha256_file(plan_path),
        "origin": origin, "render": cfg["render"], "tolerance_m": cfg["checks"]["blender_world_tolerance_m"],
        "case_parts": [r["part_id"] for r in objects if r["osm_source_id"] in {key for _, _, key in CASES}],
        "objects": objects, "skipped": skipped,
        "mesh_payload_sha256": hashlib.sha256(canonical_json(objects).encode("utf-8")).hexdigest(),
    }


def run_blender(executable, backend, *arguments):
    return subprocess.run([str(executable), "--background", "--factory-startup", "--python-exit-code", "1", "--python",
                           str(backend), "--", *map(str, arguments)], check=True)


def compose_tile_views(output, payload):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
    objects = {row["osm_source_id"]: row for row in payload["objects"]}
    tile_meta = read_json(output / "view_tiles.json")
    available = [(title, subtitle, objects[key]) for title, subtitle, key in CASES if key in objects]
    if not available:
        return
    for projection, file, title in (
        ("top", "B2_正射俯瞰.png", "建筑样本正射俯瞰"),
        ("oblique", "B2_三维斜视.png", "建筑样本三维斜视"),
    ):
        fig, grid = plt.subplots(2, 3, figsize=(12.3, 8.5), facecolor="#f4f6f8")
        fig.subplots_adjust(top=.87, bottom=.09, left=.048, right=.952, hspace=.42, wspace=.13)
        fig.suptitle(title, fontsize=22, fontweight="bold", color="#182833", y=.965)
        fig.text(.5, .914, "B2 隔离预览 · V01 坐标 · 各窗聚焦原位置", ha="center", color="#4b5b66", fontsize=12)
        for ax, (name, subtitle, row) in zip(grid.flat, available):
            ax.imshow(plt.imread(output / tile_meta[row["part_id"]][projection]["image"]))
            ax.set_axis_off()
            value = f"{row['display_height_m']:.2f} m" if row["display_height_m"] is not None else "平面轮廓"
            ax.set_title(f"{name}  ·  {value}", fontsize=13, color="#182833", loc="left", pad=7)
            info = tile_meta[row["part_id"]][projection]
            if projection == "top":
                ax.annotate("N", (.92, .88), xycoords="axes fraction", fontsize=10, ha="center", color="#213643")
                ax.annotate("", (.92, .86), (.92, .74), xycoords="axes fraction",
                            arrowprops={"arrowstyle": "-|>", "color": "#213643"})
                step = 10 if info["ortho_scale_m"] < 85 else 20
                fraction = step / info["ortho_scale_m"]
                ax.plot([.07, .07 + fraction], [.1, .1], transform=ax.transAxes, color="#213643", linewidth=2.5)
                ax.text(.07, .13, f"{step} m", transform=ax.transAxes, fontsize=9, color="#213643")
            ax.text(.01, -.11, subtitle, transform=ax.transAxes, fontsize=10, color="#4b5b66")
        for ax in list(grid.flat)[len(available):]:
            ax.set_axis_off()
        if len(available) < 6:
            ax = list(grid.flat)[len(available)]
            ax.text(.06, .82, "来源口径", fontsize=13, fontweight="bold", transform=ax.transAxes, color="#182833")
            ax.text(.06, .65, "蓝色  GBA 待审候选", fontsize=11, transform=ax.transAxes, color="#325c75")
            ax.text(.06, .49, "棕色  楼层统计推断", fontsize=11, transform=ax.transAxes, color="#80562d")
            ax.text(.06, .25, "各窗独立缩放\n109 两个部件分别取景",
                    fontsize=10, transform=ax.transAxes, color="#4b5b66", linespacing=1.6)
        fig.text(.05, .023, "米制预览体量。室外地坪待实测，显示基底采用局部预览平面。", color="#4b5b66", fontsize=9)
        fig.savefig(output / file, dpi=165, facecolor=fig.get_facecolor())
        plt.close(fig)


def build(output, executable, *, plan=PLAN, review=None, database=DEFAULT_DATABASE, parameters=PARAMETERS,
          include=(), render=True):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    require(not (output / "B2_建筑样本.blend").exists(), "请选择新的场景输出目录")
    payload = mesh_payload(plan, review, database, parameters, include)
    filename = output / "mesh_payload.json"
    write_json(filename, payload)
    backend = HERE / "blender_backend.py"
    run_blender(executable, backend, "build", filename, output, "render" if render else "no_render")
    run_blender(executable, backend, "verify", filename, output, "no_render")
    if render:
        compose_tile_views(output, payload)
    return read_json(output / "blender_readback.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "scene")
    parser.add_argument("--blender", type=Path, default=DEFAULT_BLENDER)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--review", type=Path, help="仅使用明确的人类显示审批")
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--parameters", type=Path, default=PARAMETERS)
    parser.add_argument("--part", action="append", default=[])
    parser.add_argument("--no-render", action="store_true")
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.blender, plan=args.plan, review=args.review, database=args.database,
                           parameters=args.parameters, include=args.part, render=not args.no_render), ensure_ascii=False))

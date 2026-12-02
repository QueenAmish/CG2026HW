"""Independently compare saved Blender surfaces to exact B1.1 revisions."""

import argparse
import csv
import gzip
import json
import sys
from pathlib import Path
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path as MplPath
from shapely import from_wkb, hausdorff_distance, orient_polygons
from shapely.affinity import translate
from shapely.geometry import Polygon
from shapely.ops import transform, unary_union

HERE = Path(__file__).resolve().parent
B2 = HERE.parent / "M2-B2"
sys.dont_write_bytecode = True
sys.path.insert(0, str(B2))
from registry_input import DEFAULT_DATABASE, MATCH_PATH, ROOT, Registry, read_json, sha256_file, verify_inputs, write_json

sys.path.insert(0, str(HERE.parent / "M2审查"))
import audit_m2

RESULTS = B2 / "results"
BLEND = RESULTS / "scene" / "B2_建筑样本.blend"
PLAN = RESULTS / "display_preview.json"
PAYLOAD = RESULTS / "scene" / "mesh_payload.json"
FOOD = "SYSU-SC-DRAFT-PART-000279"
DORM = "SYSU-SC-DRAFT-PART-000062"
YE = "SYSU-SC-DRAFT-PART-000286"
NAMES = {FOOD: "109 栋学五饭堂", DORM: "109 栋宿舍部件", YE: "叶葆定堂等院楼（范围待核）",
         "SYSU-SC-DRAFT-PART-000284": "408 栋生命科学楼 1 号楼"}
FIELDS = (
    "entity_id", "part_id", "geometry_revision", "source_record_ids", "height_evidence_ids",
    "display_height_m", "display_height_range_m", "display_height_method", "display_height_status",
    "display_approval_id", "display_base_m", "vertical_status", "grouping_status", "separate_preview",
    "osm_source_id", "sample_role",
)
IDENTITY_SOURCE = "https://lifesciences.sysu.edu.cn/zh-hans/article/2828"
MAP_SOURCE = "https://www.sysu.edu.cn/images/map-south-2024-10.jpg"
TOL = read_json(B2 / "geometry_parameters.json")["checks"]["blender_world_tolerance_m"]
BLACK, RED, COMMON = "#202628", "#bf2e38", "#c1e2d4"
FOOD_COLOR, DORM_COLOR = "#a16b3e", "#396d8c"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def setup_plot():
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["axes.titlecolor"] = "#17242b"


def polygon_parts(g):
    if g.geom_type == "Polygon":
        return [g] if not g.is_empty else []
    return [p for item in getattr(g, "geoms", ()) for p in polygon_parts(item)]


def signature(g):
    ps = polygon_parts(g)
    return {"polygon_type": g.geom_type, "components": len(ps), "inner_rings": sum(len(p.interiors) for p in ps),
            "boundary_vertices": sum(len(p.exterior.coords) - 1 + sum(len(r.coords) - 1 for r in p.interiors) for p in ps)}


def projection(mesh, z_plane=None):
    v = mesh["world_vertices"]
    triangles = []
    for indices in mesh["loop_triangles"]:
        pts = [v[i] for i in indices]
        if z_plane is not None and any(abs(p[2] - z_plane) > 1e-7 for p in pts):
            continue
        polygon = Polygon([p[:2] for p in pts])
        if polygon.area > 1e-13:
            triangles.append(polygon)
    return unary_union(triangles)


def compare(a, b):
    intersection = a.intersection(b).area
    difference = a.symmetric_difference(b).area
    union = a.union(b).area
    return {
        "a_area_m2": a.area, "b_area_m2": b.area, "intersection_m2": intersection,
        "iou": intersection / union, "symmetric_difference_m2": difference,
        "hausdorff_boundary_m": float(hausdorff_distance(a.boundary, b.boundary, densify=.25)),
        "centroid_shift_m": a.centroid.distance(b.centroid), "a": signature(a), "b": signature(b),
    }


def source_geometries(wanted, origin):
    with gzip.open(ROOT / "资料" / "南校园_OSM快照_2026-11-30.json.gz", "rt", encoding="utf-8") as stream:
        els = json.load(stream)["elements"]
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in els if e["type"] == "node"}
    ways = {e["id"]: e for e in els if e["type"] == "way"}
    raw = {audit_m2.reference_id(e): e for e in els}
    results = {}
    for key in wanted:
        inputs = []
        original = audit_m2.repaired_polygon

        def record(shape):
            inputs.append(shape)
            return original(shape)

        with patch.object(audit_m2, "repaired_polygon", side_effect=record):
            repaired = audit_m2.osm_polygon(raw[key], nodes, ways)
        require(len(inputs) == 1, f"原轮廓进入修复的次数异常 {key}")
        def projected(g):
            return translate(transform(audit_m2.v01.FORWARD.transform, g),
                             xoff=-origin["easting_m"], yoff=-origin["northing_m"])
        results[key] = (raw[key], projected(inputs[0]), projected(repaired))
    return results


def reviewed_meshes(raw):
    staged = read_json(PAYLOAD)
    plan = read_json(PLAN)
    seen = {m["part_id"]: m for m in raw["meshes"]}
    chosen = {m["part_id"]: m for m in staged["objects"]}
    by_plan = {p["part_id"]: p for p in plan["rows"]}
    require(len(seen) == len(raw["meshes"]) == len(chosen) == 9 and set(seen) == set(chosen), "实际 Mesh 数量或标识集合异常")
    require(raw["unit_scale_m"] == 1.0, "场景单位偏离 V01")
    require(raw["scene_properties"]["mesh_payload_sha256"] == staged["mesh_payload_sha256"]
            and raw["scene_properties"]["registry_sha256"] == sha256_file(DEFAULT_DATABASE)
            and staged["source_plan_sha256"] == sha256_file(PLAN), "场景输入指纹不匹配")
    origin = plan["origin"]
    reconstructed = source_geometries({row["osm_source_id"] for row in chosen.values()}, origin)
    output = []
    with Registry() as registry:
        authorized = 0
        for part_id, expected in chosen.items():
            m = seen[part_id]
            recipe = by_plan[part_id]
            binding = registry.baseline(m["osm_source_id"])
            part = registry.part(part_id)
            entity = registry.entity(part["entity_id"])
            revision, = [row for row in registry.geometry_revisions(part_id)
                         if row["geometry_revision_id"] == m["geometry_revision"]]
            require(revision["horizontal_epsg"] == 32649, "几何版 CRS 异常")
            require(m["entity_id"] == part["entity_id"] == binding["entity_id"] == recipe["entity_id"]
                    and part_id == binding["part_id"] and m["geometry_revision"] == recipe["geometry_revision_id"],
                    f"实体、部件或几何版不一致 {part_id}")
            require(all(m[field] == expected[field] for field in FIELDS), f"实际 Blender 属性与生成记录不一致 {part_id}")
            require(all(m[key] == recipe[key] for key in ("display_height_m", "display_height_method", "display_height_status",
                                                         "display_approval_id", "height_evidence_ids", "source_record_ids")),
                    f"显示属性与隔离计划不一致 {part_id}")
            require(revision["source_record_id"] in m["source_record_ids"]
                    and all(registry.source(key) is not None for key in m["source_record_ids"]), "来源记录缺失")
            evidence = {e["evidence_id"]: e for e in registry.heights(part_id)}
            require(set(m["height_evidence_ids"]) <= evidence.keys()
                    and all(evidence[k]["source_record_id"] in m["source_record_ids"] for k in m["height_evidence_ids"]),
                    f"高度证据归属有误 {part_id}")
            authorized += len(registry.generation_heights(part_id))
            g = translate(from_wkb(revision["geometry_wkb"]), xoff=-origin["easting_m"], yoff=-origin["northing_m"])
            element, before, after = reconstructed[m["osm_source_id"]]
            gis = compare(after, g)
            repair = compare(before, after) if before.is_valid and not before.is_empty else None
            actual = projection(m)
            projected = compare(g, actual)
            heights = [v[2] for v in m["world_vertices"]]
            roof = projection(m, max(heights))
            floor = projection(m, min(heights))
            cap_checks = [compare(g, cap) for cap in (roof, floor)]
            holes = [Polygon(ring) for p in polygon_parts(g) for ring in p.interiors]
            linear = np.array(m["matrix_world"])[:3, :3]
            scale = np.linalg.norm(linear, axis=0)
            from_input = np.array(expected["vertices"]) + np.array(expected["location"])
            actual_position = np.array(m["world_vertices"])
            vertex_error = float(np.max(np.abs(from_input - actual_position)))
            passed = (projected["hausdorff_boundary_m"] <= TOL
                      and projected["a"]["components"] == projected["b"]["components"]
                      and projected["a"]["inner_rings"] == projected["b"]["inner_rings"]
                      and all(c["hausdorff_boundary_m"] <= TOL and c["a"]["inner_rings"] == c["b"]["inner_rings"]
                              and c["a"]["components"] == c["b"]["components"] for c in cap_checks)
                      and gis["hausdorff_boundary_m"] <= 1e-8 and gis["symmetric_difference_m2"] <= 1e-8
                      and np.max(np.abs(scale - 1)) <= 1e-7 and vertex_error <= TOL
                      and m["polygons"] == expected["faces"])
            metrics = {
                "revision": m["geometry_revision"], "passed": bool(passed), "projection": projected,
                "roof": cap_checks[0], "bottom": cap_checks[1],
                "roof_courtyard_overlap_m2": sum(roof.intersection(hole).area for hole in holes),
                "source_before_valid": before.is_valid, "source_after_valid": after.is_valid,
                "source_before_repair": signature(before), "source_after_repair": signature(after),
                "source_repair": repair, "source_rebuild_vs_registry": gis,
                "matrix_axis_scale": list(scale), "max_vertex_delta_axis_m": vertex_error,
                "min_display_z_m": min(heights), "max_display_z_m": max(heights),
                "raw_source_version": element.get("version"), "modifiers": m["modifiers"],
                "mesh_vertex_count": len(m["world_vertices"]), "mesh_edge_count": m["edge_count"],
                "mesh_face_count": len(m["polygons"]),
            }
            official = "叶葆定堂（394 栋）" if part_id == YE else None
            names = {
                "entity_id": m["entity_id"], "part_id": part_id, "geometry_revision": m["geometry_revision"],
                "frozen_osm_id": m["osm_source_id"], "frozen_osm_name": element.get("tags", {}).get("name"),
                "registry_entity_name": entity["name"], "registry_part_name": part["name"],
                "blender_object_name": m["blender_object_name"], "proposed_review_display_name": NAMES.get(part_id, entity["name"]),
                "official_wing_name": official, "official_wing_name_source": IDENTITY_SOURCE if official else None,
                "reference_map": MAP_SOURCE if official else None,
                "scope_review": "官方栋名用于394栋。整个围合轮廓可能含其他院楼，分部归属待核。" if official else
                                ("109 两部件草案归组，竖向关系待核。" if part_id in (FOOD, DORM) else
                                 "沿用已有项目称呼。用部件 ID 查找唯一 Mesh。"),
                "source_record_ids": m["source_record_ids"], "height_evidence_ids": m["height_evidence_ids"],
                "display_height_m": m["display_height_m"], "display_height_method": m["display_height_method"],
                "display_height_status": m["display_height_status"], "display_approval_id": m["display_approval_id"],
            }
            output.append((names, metrics, g, actual))
        require(authorized == 0, "只读核对发现正式高度审批状态有变化")
    return output


def draw_boundaries(ax, shape, color, style, width):
    for p in polygon_parts(shape):
        for ring in (p.exterior, *p.interiors):
            x, y = np.array(ring.coords).T
            ax.plot(x, y, color=color, linestyle=style, linewidth=width)


def fill_overlap(ax, shape):
    for p in polygon_parts(orient_polygons(shape)):
        verts, codes = [], []
        for ring in (p.exterior, *p.interiors):
            coords = list(ring.coords)
            verts.extend(coords)
            codes.extend([MplPath.MOVETO, *([MplPath.LINETO] * (len(coords) - 2)), MplPath.CLOSEPOLY])
        ax.add_patch(PathPatch(MplPath(verts, codes), facecolor=COMMON, edgecolor="none", alpha=.85))


def format_axis(ax, bounds):
    ax.set_xlim(bounds[0], bounds[2])
    ax.set_ylim(bounds[1], bounds[3])
    ax.set_aspect("equal")
    ax.set_xlabel("X 东向（m）", fontsize=8)
    ax.set_ylabel("Y 北向（m）", fontsize=8)
    ax.tick_params(labelsize=8, width=.5)
    ax.grid(linestyle=":", linewidth=.55, color="#dfe5e7")


def overlay_plot(ax, name, metrics, g, m, *, detail):
    bounds = g.union(m).bounds
    margin = 0.12 * max(bounds[2] - bounds[0], bounds[3] - bounds[1])
    fill_overlap(ax, g.intersection(m))
    draw_boundaries(ax, g, BLACK, "-", 2.2)
    draw_boundaries(ax, m, RED, (0, (5, 3)), 1.35)
    format_axis(ax, (bounds[0] - margin, bounds[1] - margin, bounds[2] + margin, bounds[3] + margin))
    title = name["proposed_review_display_name"]
    p = metrics["projection"]
    ax.set_title(f"{title}  ·  {name['part_id'][-6:]}", loc="left", fontsize=11, pad=19 if detail else 9)
    label = f"IoU {p['iou']:.9f}   |   Hausdorff {p['hausdorff_boundary_m'] * 1000:.4f} mm"
    ax.text(.01, 1.005 if detail else -.34, label, transform=ax.transAxes, fontsize=8, color="#39515c",
            va="bottom" if detail else "top")


def overlays(rows):
    images = HERE / "逐部件叠加"
    images.mkdir(exist_ok=True)
    legend = [Line2D([], [], color=BLACK, lw=2, label="B1.1 轮廓"),
              Line2D([], [], color=RED, lw=1.4, linestyle="--", label="实际 Mesh 投影"),
              Patch(facecolor=COMMON, edgecolor="none", label="重合区")]
    for item in rows:
        fig, ax = plt.subplots(figsize=(7, 5.8), facecolor="#f7faf9")
        fig.subplots_adjust(left=.14, right=.95, top=.84, bottom=.20)
        overlay_plot(ax, *item, detail=True)
        fig.legend(handles=legend, loc="lower center", ncols=3, frameon=False, fontsize=9, bbox_to_anchor=(.5, .03))
        fig.savefig(images / f"{item[0]['part_id'][-6:]}.png", dpi=160)
        plt.close(fig)
    fig, axes = plt.subplots(3, 3, figsize=(14.5, 14), facecolor="#f7faf9")
    fig.subplots_adjust(left=.07, right=.98, top=.852, bottom=.10, hspace=.92, wspace=.40)
    fig.suptitle("九个 Mesh 的水平轮廓复核", x=.07, y=.974, ha="left", fontsize=25, fontweight="bold", color="#17242b")
    fig.text(.07, .921, "按实际 Blender 世界坐标投影 · V01 局部米制坐标 · 各窗独立取景",
             fontsize=11, color="#41545e")
    fig.legend(handles=legend, loc="upper left", ncols=3, frameon=False, fontsize=10, bbox_to_anchor=(.07, .902))
    for ax, item in zip(axes.flat, rows, strict=True):
        overlay_plot(ax, *item, detail=False)
    fig.savefig(HERE / "九个Mesh轮廓叠加.png", dpi=150)
    plt.close(fig)


def review_109(rows, camera, scratch):
    by_part = {item[0]["part_id"]: item for item in rows}
    food, dorm = by_part[FOOD], by_part[DORM]
    expected = compare(food[2], dorm[2])
    actual = compare(food[3], dorm[3])
    with Registry() as registry:
        relation = registry.relationships(food[0]["entity_id"])
        review = registry.entity(food[0]["entity_id"])["grouping_status"]
        registered_z = {p: registry.vertical_extents(p) for p in (FOOD, DORM)}
    metrics = {
        "entity_id": food[0]["entity_id"], "grouping_status": review, "relationships": relation,
        "parts": [{"name": item[0]["proposed_review_display_name"], "part_id": item[0]["part_id"],
                   "geometry_revision": item[0]["geometry_revision"], "display_height_m": item[0]["display_height_m"],
                   "display_z_m": [item[1]["min_display_z_m"], item[1]["max_display_z_m"]]}
                  for item in (food, dorm)],
        "gis_overlap": expected, "mesh_overlap": actual,
        "gis_dorm_coverage_ratio": expected["intersection_m2"] / expected["b_area_m2"],
        "mesh_dorm_coverage_ratio": actual["intersection_m2"] / actual["b_area_m2"],
        "registered_physical_vertical_extents": registered_z,
        "camera": camera,
    }
    write_json(HERE / "109共坐标数值.json", metrics)
    x, y, _ = camera["camera_target_in_original_blender_world"]
    half = camera["ortho_scale_m"] / 2
    fy = half * camera["resolution_px"][1] / camera["resolution_px"][0]
    fig, ax = plt.subplots(figsize=(9.8, 7.0), facecolor="#f7faf9")
    fig.subplots_adjust(left=.12, top=.83, right=.97, bottom=.18)
    fill_overlap(ax, food[3].intersection(dorm[3]))
    draw_boundaries(ax, food[3], FOOD_COLOR, "-", 2.7)
    draw_boundaries(ax, dorm[3], DORM_COLOR, "--", 2.0)
    format_axis(ax, (x - half, y - fy, x + half, y + fy))
    ax.annotate("N", xy=(.93, .84), xytext=(.93, .72), xycoords="axes fraction", ha="center",
                arrowprops={"arrowstyle": "-|>", "color": "#203642"}, color="#203642")
    fig.suptitle("109 栋实际 Mesh 轮廓叠加", fontsize=21, x=.08, y=.95, ha="left", fontweight="bold")
    fig.text(.08, .895, f"共同 XY · 宿舍面覆盖率 {actual['intersection_m2'] / actual['b_area_m2']:.2%} · IoU {actual['iou']:.4f}",
             fontsize=11, color="#41545e")
    fig.legend(handles=[Line2D([], [], color=FOOD_COLOR, lw=2, label="饭堂"),
                        Line2D([], [], color=DORM_COLOR, lw=2, linestyle="--", label="宿舍"),
                        Patch(facecolor=COMMON, label="投影重合")], loc="lower center",
               ncols=3, bbox_to_anchor=(.5, .069), frameon=False)
    fig.text(.08, .035, "各部件保留原 R001。上下层关系与地坪仍待核。", fontsize=9, color="#41545e")
    fig.savefig(HERE / "109_轮廓叠加.png", dpi=160)
    plt.close(fig)
    for projection_key, label in (("top", "正射俯瞰"), ("oblique", "三维斜视")):
        fmt = camera["views"][projection_key]["images"]
        fig, axes = plt.subplots(1, 3, figsize=(14.65, 5.5), facecolor="#f7faf9")
        fig.subplots_adjust(left=.05, right=.96, top=.77, bottom=.18, wspace=.09)
        fig.suptitle(f"109 栋共同坐标 · {label}", x=.05, y=.955, ha="left", fontsize=23,
                     fontweight="bold", color="#17242b")
        fig.text(.05, .845, f"原世界坐标 · 同一投影内相机锁定 · 正交画幅宽 {camera['ortho_scale_m']:.2f} m",
                 color="#41545e", fontsize=11)
        for ax, (key, title) in zip(axes, (("food", "饭堂 7.16 m"), ("dorm", "宿舍 20.473 m"), ("both", "同基底诊断")), strict=True):
            ax.imshow(plt.imread(scratch / fmt[key]))
            ax.set_axis_off()
            ax.set_title(title, fontsize=13, loc="left", pad=8)
            if projection_key == "top":
                frac = 10 / camera["ortho_scale_m"]
                ax.plot([.07, .07 + frac], [.10, .10], color="#203642", lw=2.1, transform=ax.transAxes)
                ax.text(.07, .124, "10 m", transform=ax.transAxes, color="#203642", fontsize=9)
                ax.annotate("N", (.91, .86), (.91, .70), xycoords="axes fraction", ha="center",
                            arrowprops={"arrowstyle": "-|>", "color": "#203642"}, color="#203642")
        fig.text(.05, .085, "第三窗的两体量均处于原 B2 的 Z＝0 预览基底，体量相交用于检查，不作已确认竖向关系。",
                 fontsize=11, color="#41545e")
        fig.text(.05, .045, "仅切换可见性，保留饭堂 000279 R001 与宿舍 000062 R001 的变换和显示高度。",
                 fontsize=9, color="#41545e")
        fig.savefig(HERE / f"109_共同坐标{label}.png", dpi=158)
        plt.close(fig)


def export_metrics(rows):
    write_json(HERE / "几何误差详情.json", [{**names, **metrics} for names, metrics, _, _ in rows])
    write_json(HERE / "建筑标识与别名.json", {
        "scope": "B2.1 复核显示称呼建议。源库、OSM、原场景属性原样保留。",
        "building_meshes": [names for names, _, _, _ in rows],
        "id_lookup_key": ["part_id", "geometry_revision"],
    })
    table = []
    for n, r, _, _ in rows:
        p, repair = r["projection"], r["source_repair"]
        table.append({
            "part_id": n["part_id"], "source_osm_id": n["frozen_osm_id"], "geometry_revision": n["geometry_revision"],
            "name": n["proposed_review_display_name"], "gis_area_m2": p["a_area_m2"], "mesh_area_m2": p["b_area_m2"],
            "IoU": p["iou"], "symmetric_difference_m2": p["symmetric_difference_m2"],
            "Hausdorff_boundary_m": p["hausdorff_boundary_m"], "centroid_shift_m": p["centroid_shift_m"],
            "gis_inner_rings": p["a"]["inner_rings"], "mesh_inner_rings": p["b"]["inner_rings"],
            "gis_components": p["a"]["components"], "mesh_components": p["b"]["components"],
            "source_pre_repair_valid": r["source_before_valid"], "source_post_repair_valid": r["source_after_valid"],
            "pre_repair_area_m2": repair["a_area_m2"] if repair else None,
            "post_repair_area_m2": repair["b_area_m2"] if repair else None,
            "repair_symmetric_difference_m2": repair["symmetric_difference_m2"] if repair else None,
            "repair_Hausdorff_m": repair["hausdorff_boundary_m"] if repair else None,
            "roof_courtyard_overlap_m2": r["roof_courtyard_overlap_m2"],
            "max_vertex_delta_axis_m": r["max_vertex_delta_axis_m"], "passed": r["passed"],
        })
    with (HERE / "九个Mesh几何误差.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)


def main(scratch):
    setup_plot()
    before = verify_inputs()
    paths = [BLEND, PLAN, PAYLOAD, DEFAULT_DATABASE, ROOT / MATCH_PATH]
    hashes = {str(p): sha256_file(p) for p in paths}
    raw = read_json(HERE / "Blender实际回读.json")
    rows = reviewed_meshes(raw)
    overlays(rows)
    review_109(rows, raw["shared_coordinate_camera"], scratch)
    export_metrics(rows)
    require(before == verify_inputs() and hashes == {str(p): sha256_file(p) for p in paths}, "复核期间冻结文件变化")
    write_json(HERE / "只读校验.json", {"mesh_count": len(rows), "tolerance_m": TOL, "source_hashes": hashes,
                                      "locked_input_count": len(before), "initial_and_final_match": True,
                                      "geometry_checks_passed": sum(r["passed"] for _, r, _, _ in rows)})
    return [{"part": n["part_id"][-6:], "iou": r["projection"]["iou"], "area_diff": r["projection"]["symmetric_difference_m2"],
             "hd_mm": r["projection"]["hausdorff_boundary_m"] * 1000,
             "repair_diff": r["source_repair"]["symmetric_difference_m2"] if r["source_repair"] else None,
             "holes": r["projection"]["b"]["inner_rings"], "passed": r["passed"]} for n, r, _, _ in rows]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scratch", type=Path, required=True, help="Blender 临时 109 渲染文件目录")
    args = parser.parse_args()
    print(json.dumps(main(args.scratch), ensure_ascii=False, indent=2))

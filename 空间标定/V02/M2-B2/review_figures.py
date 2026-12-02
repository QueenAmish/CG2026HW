"""Export a map atlas of actual intersecting source footprints and a validation plot."""

import argparse
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.backends.backend_pdf import PdfPages

from registry_input import DEFAULT_DATABASE, HERE, load_comparisons, load_gba, read_json, read_registry, sha256_file

RESULTS = HERE / "results"
CNBH = HERE / "references" / "CNBH10m_X113Y23_campus.tif"
COLORS = {"OSM": "#202938", "GBA": "#437cb2", "cmab_v7": "#e0873f", "globfp_2264": "#31896b",
          "GBA 历史": "#9861a5"}


def draw_geometry(ax, geom, origin, color, line, width):
    parts = geom.geoms if geom.geom_type == "MultiPolygon" else (geom,)
    for poly in parts:
        for ring in (poly.exterior, *poly.interiors):
            xy = np.asarray(ring.coords) - origin
            ax.plot(xy[:, 0], xy[:, 1], color=color, linewidth=width, linestyle=line)


def associated_footprints(part, review, references, gba, special):
    data = []
    if part.baseline["selected_gba_source_id"]:
        source = gba[part.baseline["selected_gba_source_id"]]
        data.append(("GBA", source["geometry"], f"GBA {source['height_m']:.2f} m"))
    if special:
        for evidence in part.heights:
            if evidence["evidence_class"] == "historical_reference":
                old = gba[evidence["source_record_id"].removeprefix("SRC/gba_v01/")]
                data.append(("GBA 历史", old["geometry"], f"旧 GBA {old['height_m']:.2f} m · 零交叠"))
        hits = review.get("external_intersections", review.get("comparison_candidates", []))
        for dataset, prefix in (("cmab_v7", "CMAB"), ("globfp_2264", "3D-GloBFP")):
            featured = next((r for r in hits if r["dataset"] == dataset), None)
            if featured is None:
                identifier = next((r["source_record_id"].removeprefix(f"SRC/{dataset}/") for r in part.heights
                                   if r["source_record_id"].startswith(f"SRC/{dataset}/")), None)
                if identifier in references[dataset]:
                    item = references[dataset][identifier]
                    data.append((dataset, item["geometry"], f"{prefix} {item['height_m']:.2f} m · 邻近"))
            else:
                item = references[dataset][featured["source_key"]]
                data.append((dataset, item["geometry"], f"{prefix} {item['height_m']:.2f} m · IoU {featured['iou']:.3f}"))
        return data
    for hit in review["comparison_candidates"]:
        if hit["comparable"]:
            item = references[hit["dataset"]][hit["source_key"]]
            label = "CMAB" if hit["dataset"] == "cmab_v7" else "3D-GloBFP"
            data.append((hit["dataset"], item["geometry"], f"{label} {item['height_m']:.2f} m · IoU {hit['iou']:.3f}"))
    return data


def plot_tile(ax, part, record, references, gba, special, raster):
    origin = np.asarray(part.geometry.centroid.coords[0])
    x0, y0, x1, y1 = np.asarray(part.geometry.bounds) - np.tile(origin, 2)
    if special and raster:
        values, extent = raster
        a, b, c, d = extent
        ax.imshow(values, extent=(a - origin[0], b - origin[0], c - origin[1], d - origin[1]),
                  cmap="YlGnBu", vmin=0, vmax=40, alpha=.22, interpolation="nearest", zorder=0)
    drawn = associated_footprints(part, record, references, gba, special)
    draw_geometry(ax, part.geometry, origin, COLORS["OSM"], "-", 2.25)
    # The target sets the map window, so one weak overlapping neighbor cannot hide the target at tiny scale.
    span_x, span_y = x1 - x0, y1 - y0
    pad = max(7, min(35, max(span_x, span_y) * .27))
    ax.set_xlim(x0 - pad, x1 + pad)
    ax.set_ylim(y0 - pad, y1 + pad)
    for key, geom, _ in drawn:
        draw_geometry(ax, geom, origin, COLORS[key], "--" if key.startswith("GBA") else "-.", 1.35)
    ax.set_aspect("equal", adjustable="box")
    ax.tick_params(labelsize=7, width=.5, color="#6a737d")
    ax.grid(visible=True, linestyle=":", linewidth=.55, color="#dce3eb")
    suffix = part.part_id[-6:]
    ax.set_title(f"{part.name}  ·  {suffix}", loc="left", fontsize=10.4, pad=6)
    for rank, (key, _, label) in enumerate(drawn[:4]):
        ax.text(.01, -.16 - rank * .108, label, transform=ax.transAxes, ha="left", va="center", fontsize=8,
                color=COLORS[key])
    if special:
        number = record.get("display_height_m")
        ax.text(.01, -.16 - min(4, len(drawn)) * .108, f"当前隔离试显 {number:.2f} m", transform=ax.transAxes,
                ha="left", va="center", fontsize=8, color="#4a555f")


def make_atlas(output, source_rows, references, gba, raster):
    filename = output / "candidate_overlays.pdf"
    with PdfPages(filename, metadata={"Title": "南校园建筑高度空间对照", "Author": "Campus M2 B2",
                                    "CreationDate": datetime(2026, 12, 1, tzinfo=timezone.utc)}) as document:
        pages = 0
        for kind, items in source_rows.items():
            for offset in range(0, len(items), 6):
                fig, grid = plt.subplots(2, 3, figsize=(13.3, 9.8), facecolor="#fcfdff")
                fig.subplots_adjust(left=.075, right=.974, top=.877, bottom=.21, wspace=.36, hspace=1.05)
                fig.suptitle(kind, fontsize=20, fontweight="bold", color="#202938", y=.965)
                fig.text(.075, .925, "黑色为 V01 来源面。坐标以目标质心为原点，单位米，北向上。", fontsize=10, color="#566473")
                chunk = items[offset:offset + 6]
                for ax, (part, record) in zip(grid.flat, chunk):
                    plot_tile(ax, part, record, references, gba, kind.startswith("专项"), raster)
                for ax in list(grid.flat)[len(chunk):]:
                    ax.set_axis_off()
                fig.text(.075, .065, "各窗独立取景。离开窗口的邻近源面不作目标高度使用。", color="#566473", fontsize=9)
                fig.text(.925, .065, f"{pages + 1}", ha="right", fontsize=10, color="#566473")
                document.savefig(fig)
                plt.close(fig)
                pages += 1
    return pages


def floor_plot(output):
    m = read_json(output / "floor_calibration.json")
    rows = m["out_of_fold"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), facecolor="#f4f6f8")
    names = {"campus_unspecified": "校园用途未细分", "dormitory": "宿舍", "dining": "餐饮",
             "teaching_research": "教学科研", "public": "公共建筑", "commercial": "商业", "unknown": "用途未知"}
    for key in sorted({r["use_class"] for r in rows}):
        group = [r for r in rows if r["use_class"] == key]
        axes[0].scatter([r["height_m"] for r in group], [r["prediction_m"] for r in group], s=42, alpha=.85,
                        label=names[key])
        axes[1].scatter([r["floors"] for r in group], [r["residual_m"] for r in group], s=42, alpha=.85)
    upper = max(max(r["height_m"], r["prediction_m"]) for r in rows) + 3
    axes[0].plot([0, upper], [0, upper], color="#6b7280", linestyle="--", linewidth=1)
    axes[0].set(xlabel="GBA 参考估高（米）", ylabel="折外预测（米）", xlim=(0, upper), ylim=(0, upper))
    axes[1].axhline(0, color="#6b7280", linestyle="--", linewidth=1)
    axes[1].set(xlabel="OSM 楼层数", ylabel="参考值减折外预测（米）")
    axes[0].legend(loc="lower right", fontsize=8)
    for ax in axes:
        ax.grid(linestyle=":", linewidth=.6)
    fig.suptitle(f"逐实体留一验证  ·  n={m['training_count']}  ·  MAE {m['mae_m']:.2f} m  ·  RMSE {m['rmse_m']:.2f} m",
                 fontsize=16, color="#182833", fontweight="bold", y=.97)
    fig.text(.5, .02, "验证目标为冻结 GBA 估高，不代表与现场实测的一致性。", ha="center", color="#566473", fontsize=10)
    fig.tight_layout(rect=(0, .08, 1, .92))
    fig.savefig(output / "floor_model_validation.png", dpi=165)
    plt.close(fig)


def run(output, raster_path):
    output = Path(output)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["pdf.fonttype"] = 42
    parts, _, _, _ = read_registry(DEFAULT_DATABASE)
    by_id = {p.part_id: p for p in parts}
    gba, (references, _) = load_gba(), load_comparisons()
    audit = read_json(output / "height_audit.json")
    cases = read_json(output / "unknown_evidence_review.json")
    known = {row["part_id"] for row in cases}
    plan = read_json(output / "display_preview.json")
    dorm = next(r for r in plan["rows"] if r["osm_source_id"] == "way/301183606")
    dorm_review = next(r for r in audit["records"] if r["part_id"] == dorm["part_id"])
    cases.append({**dorm, "comparison_candidates": dorm_review["comparison_candidates"]})
    known.add(dorm["part_id"])
    comparable = [r for r in audit["records"] if r["part_id"] not in known and any(x["comparable"] for x in r["comparison_candidates"])]
    raster = None
    if raster_path.is_file():
        with rasterio.open(raster_path) as src:
            values = src.read(1).astype(float)
            values[values <= 0] = np.nan
            raster = (np.ma.masked_invalid(values), (src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top))
    source_rows = {"专项候选和历史轮廓": [(by_id[r["part_id"]], r) for r in cases],
                   "GBA 与外部可比源面": [(by_id[r["part_id"]], r) for r in comparable]}
    pages = make_atlas(output, source_rows, references, gba, raster)
    floor_plot(output)
    return {"pages": pages, "special_parts": len(cases), "regular_comparable_parts": len(comparable),
            "cnbh_background_sha256": sha256_file(raster_path) if raster_path.is_file() else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--cnbh", type=Path, default=CNBH)
    args = parser.parse_args()
    print(run(args.output, args.cnbh))

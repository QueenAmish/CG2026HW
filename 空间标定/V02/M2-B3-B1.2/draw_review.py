"""Create the status map and visual diagnostics from the verified local outputs."""

import argparse
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path as DrawPath
from matplotlib.ticker import MultipleLocator
from shapely.geometry import shape
from shapely.geometry.polygon import orient

HERE = Path(__file__).resolve().parent
INK, SOFT, PAPER = "#172e31", "#4c6266", "#f6f7f1"
GRAY, ORANGE, RED, BLUE, YELLOW = "#c7cfd0", "#e4ad72", "#ca7d74", "#8fa7cb", "#f2d597"
STYLES = {"B": (ORANGE, "#934b21"), "C": (RED, "#873f3d"), "D": (BLUE, "#3f5781"), "E": (GRAY, "#657277")}
def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sheet(size, title, subtitle):
    figure = plt.figure(figsize=size, facecolor=PAPER)
    figure.text(.058, .955, title, color=INK, fontsize=24, va="top", weight="bold")
    figure.text(.059, .893, subtitle, color=SOFT, fontsize=10.0, va="top")
    return figure


def save(fig, path):
    fig.savefig(path, dpi=155, facecolor=PAPER)
    plt.close(fig)


def comparison(output, diagnostics, result, interpolation):
    views = read(output / "000128对照相机与原图.json")
    contact = next(p for p in diagnostics["parts"] if p["part_id"].endswith("000128"))
    trial = next(p for p in result["sampling_records"] if p["part_id"] == contact["part_id"])
    a, b = (round(trial[k + "_candidate_H_m"], 2) for k in ("original", "conservative"))
    low, high = contact["frozen_NW_SE"]["terrain_min_max_z_m"]
    scenarios = {
        "OLD_REF": (f"原口径 {a:.2f} m · 主体", f"冻结面下的间隙 {a-high:+.3f} 至 {a-low:+.3f} m"),
        "OLD_A": (f"原口径 {a:.2f} m · 填隙试显", "保留原隔离实验形态"),
        "NEW_REF": (f"保守口径 {b:.2f} m · 主体", f"冻结面下的间隙 {b-high:+.3f} 至 {b-low:+.3f} m"),
        "NEW_A": (f"保守口径 {b:.2f} m · 填隙试显", "只与冻结 NW–SE 地形配套"),
    }
    fig = sheet((13.2, 10.1), "000128 · 保守基底试显对照", "同一建筑轮廓、冻结 NW–SE 地形与正交相机")
    positions = ((.056, .515), (.513, .515), (.056, .123), (.513, .123))
    for (key, (title, caption)), (x, y) in zip(scenarios.items(), positions, strict=True):
        ax = fig.add_axes([x, y, .426, .305])
        ax.imshow(plt.imread(output / views[key]["image"]), interpolation="none")
        ax.axis("off")
        fig.text(x, y + .311, title, color=INK, fontsize=12.5, weight="bold")
        fig.text(x, y - .018, caption, color=SOFT, fontsize=9.6)
    old_n, new_n = [trial[k]["outer"]["valid_native_pixels"] for k in ("original", "conservative")]
    negative = interpolation["parts"][contact["part_id"]]["by_method"]["opposite_NE_SW"]["negative_gap_area_m2"]
    fig.text(.058, .044, f"60 米有效样本 {old_n} → {new_n}。反向 NE–SW 地形下有约 {negative:.2f} m² 发生埋入，试显体保留隔离状态。",
             color="#873e34", fontsize=10, weight="bold")
    save(fig, output / "000128_保守基底方案对照.png")


def draw_sections(output, diagnostics):
    records = read(output / "代表性剖面数据.json")
    by_id = {r["part_id"]: r for r in diagnostics["parts"]}
    parts = {key[-6:]: value for key, value in records.items()}
    fig = sheet((13.2, 9.5), "有符号间隙 · 代表性剖面", "带色区域为建筑轮廓内。各图纵轴独立，零线为试显底面接触参考地形的位置。")
    panels = [
        ("000107", "大正间隙", "#edd1ab"), ("000118", "整体埋入", "#d7e3f3"),
        ("000059", "正负混合", "#f5d9cf"), ("000128", "换对角线后局部变号", "#f5e7b9"),
    ]
    curves = (("#214f52", "-", 2.0), ("#ad4c34", "--", 1.8), ("#4d5fb0", "-.", 1.7))
    for (uid, name, tint), (x, y) in zip(panels, ((.090, .515), (.551, .515), (.090, .126), (.551, .126)), strict=True):
        record = parts[uid]
        diag = next(case for key, case in by_id.items() if key.endswith(uid))
        ax = fig.add_axes([x, y, .382, .297], facecolor="white")
        for lo, hi in record["footprint_intervals_m"]:
            ax.axvspan(lo, hi, facecolor=tint, alpha=.48, zorder=0)
        points = np.asarray(record["samples"])
        for i, (color, style, width) in enumerate(curves, start=1):
            ax.plot(points[:, 0], points[:, i], c=color, ls=style, lw=width, zorder=3)
        ax.axhline(0, color="#7e8486", lw=.85, ls=":")
        ax.grid(axis="y", color="#dee4df", lw=.8)
        ax.set_xlim(0, points[-1, 0])
        ax.set_title(f"{uid} · {name}   |   H = {diag['diagnostic_base_z_m']:.2f} m", fontsize=11.5, loc="left",
                     pad=10, color=INK, weight="bold")
        if uid in ("000107", "000059"):
            ax.set_ylabel("有符号间隙（m）", color=SOFT, fontsize=8.5)
        ax.set_xlabel("剖面里程（m）", color=SOFT, fontsize=8.5)
        ax.tick_params(colors=SOFT, labelsize=8)
        for side in ("right", "top"):
            ax.spines[side].set_visible(False)
        for side in ("bottom", "left"):
            ax.spines[side].set_color("#b3c1be")
    names = ["冻结 NW–SE", "反向 NE–SW", "原生格网双线性"]
    fig.legend(handles=[Line2D([0], [0], color=c, ls=s, lw=w, label=label) for (c, s, w), label in zip(curves, names, strict=True)],
               loc="lower center", bbox_to_anchor=(.50, .032), ncol=3, frameon=False, labelcolor=INK, fontsize=9.6)
    save(fig, output / "代表性建筑接地剖面.png")


def regions(geometry):
    return list(geometry.geoms) if geometry.geom_type.startswith("Multi") else [geometry]


def paint(ax, geometry, **kwargs):
    for polygon in regions(geometry):
        p = orient(polygon, sign=1)
        lines = [DrawPath(list(r.coords), closed=True) for r in (p.exterior, *p.interiors)]
        ax.add_patch(PathPatch(DrawPath.make_compound_path(*lines), **kwargs))


def state_map(output, result):
    geo = read(output / "最终基底状态图数据.json")
    by_id = {p["part_id"]: p for p in result["final_status"]}
    scope, campus = shape(geo["scope"]), shape(geo["campus"])
    fig = sheet((14, 9.0), "B3A-01 · 37 个部件最终基底状态", "园东湖—亲新广场　｜　以完整来源轮廓计数　｜　V01 局部米制坐标")
    ax = fig.add_axes([.079, .126, .654, .710], facecolor="white")
    paint(ax, campus, facecolor="#edf0eb", edgecolor="#5f7272", linestyle="--", linewidth=.8, zorder=1)
    paint(ax, scope, facecolor="white", edgecolor="none", zorder=2)
    for entry in geo["open_space"]:
        paint(ax, shape(entry), facecolor="#dae8d5", edgecolor="#a1b299", linewidth=.5, zorder=3)
    for entry in geo["water"]:
        paint(ax, shape(entry), facecolor="#8dc5dc", edgecolor="#4f8faa", linewidth=.8, zorder=4)
    for entry in geo["roads"]:
        for line in regions(shape(entry)):
            ax.plot(*line.xy, color="#7d8e91", linewidth=.85, zorder=4)
    label_config = {
        "000001": (3, -20), "000059": (-15, 17), "000107": (20, -15), "000118": (0, 17),
        "000128": (-5, 19), "000295": (0, 16), "000084": (-17, 9), "000095": (8, -16),
    }
    labels, drawn_bounds = [], []
    for entry in geo["buildings"]:
        uid = entry["id"][-6:]
        status = by_id[entry["id"]]["grounding_class"]
        geometry = shape(entry["shape"])
        drawn_bounds.append(geometry.bounds)
        fill, border = (YELLOW, "#997020") if uid == "000128" else STYLES[status]
        paint(ax, geometry, facecolor=fill, edgecolor=border, linewidth=1.2 if uid in label_config else .8, zorder=5)
        if uid in label_config:
            point = geometry.representative_point()
            labels.append((uid, (point.x, point.y), border, label_config[uid]))
    paint(ax, scope, facecolor="none", edgecolor="#55428d", linewidth=1.7, linestyle=(0, (5, 2)), zorder=6)
    for uid, xy, color, offset in labels:
        ax.annotate(uid, xy, xytext=offset, textcoords="offset points", color=color, fontsize=8.9, weight="bold", zorder=8,
                    ha="center", va="center", bbox={"boxstyle": "round,pad=.20", "facecolor": "white", "edgecolor": "#d0d9d8"},
                    arrowprops={"arrowstyle": "-", "color": color, "lw": .72})
    x0, y0, x1, y1 = scope.bounds
    left, bottom, right, top = np.asarray(drawn_bounds).T
    ax.set(xlim=(min(x0 - 43, left.min() - 15), max(x1 + 50, right.max() + 15)),
           ylim=(min(y0 - 48, bottom.min() - 15), max(y1 + 44, top.max() + 15)),
           aspect="equal", xlabel="东向 X（m）", ylabel="北向 Y（m）")
    ax.xaxis.set_major_locator(MultipleLocator(100))
    ax.yaxis.set_major_locator(MultipleLocator(100))
    ax.tick_params(labelsize=8.6, colors=SOFT)
    ax.grid(color="#e5eae5", linewidth=.6)
    ax.text(.949, .945, "N", transform=ax.transAxes, ha="center", color=INK, fontsize=10, weight="bold")
    ax.annotate("", (.949, .927), (.949, .852), xycoords="axes fraction", arrowprops={"arrowstyle": "-|>", "lw": 1.15, "color": INK})
    bx, by = x0 - 18, y0 - 29
    ax.plot([bx, bx + 50], [by, by], color=INK, lw=2.1, zorder=9)
    ax.text(bx + 25, by + 6, "50 m", ha="center", fontsize=8.6, color=INK, zorder=9)
    for spine in ax.spines.values():
        spine.set_color("#bbc8c3")

    counts = result["summary"]["counts"]
    classes = Counter(row["grounding_class"] for row in result["final_status"])
    fig.text(.753, .794, f"常规装配 {counts['approved_normal_3d_assembly']} / {counts['parts']}", fontsize=17.5, color=INK, weight="bold")
    fig.text(.754, .738, f"外围过筛 {counts['conservative_perimeter_pass']}　｜　整面诊断 {counts['diagnosed_full_footprint']}", fontsize=10, color=SOFT)
    legends = [
        Patch(facecolor=ORANGE, edgecolor="#934b21", label=f"B · 大正间隙 · {classes['B']}"),
        Patch(facecolor=RED, edgecolor="#873f3d", label=f"C · 正负混合 · {classes['C']}"),
        Patch(facecolor=BLUE, edgecolor="#3f5781", label=f"D · 整体埋入 · {classes['D']}"),
        Patch(facecolor=YELLOW, edgecolor="#997020", label="E · 插值变号 · 000128"),
        Patch(facecolor=GRAY, edgecolor="#657277", label=f"E · 外围采样未过 · {counts['parts'] - counts['conservative_perimeter_pass']}"),
        Line2D([0], [0], c="#55428d", ls="--", label="已选样板区边界"),
        Patch(facecolor="#8dc5dc", edgecolor="#4f8faa", label="水面参考"),
        Patch(facecolor="#dae8d5", edgecolor="#a1b299", label="开放空间参考"),
    ]
    fig.legend(handles=legends, frameon=False, fontsize=9.8, labelcolor=INK, loc="upper left", bbox_to_anchor=(.747, .695),
               labelspacing=.82)
    fig.text(.753, .254, "000128 仅在独立诊断场景试显。", fontsize=9.6, color=SOFT)
    fig.text(.082, .048, "道路以参考中心线绘制　｜　接地分类采用各部件完整轮廓　｜　© OpenStreetMap contributors",
             color=SOFT, fontsize=8.6)
    save(fig, output / "37部件最终基底状态图.png")


def draw(output):
    plt.rcParams.update({"font.sans-serif": ["Microsoft YaHei", "Noto Sans CJK SC", "DejaVu Sans"],
                         "axes.unicode_minus": False})
    result = read(output / "修订采样与最终状态.json")
    diagnostics = read(output / "候选部件完整接地诊断.json")
    comparison(output, diagnostics, result, read(output / "候选部件插值敏感性.json"))
    draw_sections(output, diagnostics)
    state_map(output, result)
    print("wrote three review figures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    draw(parser.parse_args().output)

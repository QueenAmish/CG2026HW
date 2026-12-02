"""Draw technical comparison sheets from the four saved Blender views and section data."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon

HERE = Path(__file__).resolve().parent
INK, PAPER, MUTED = "#172d30", "#f6f7f2", "#486067"
BUILDING, GROUND, FOUNDATION, SITE = "#a06543", "#526970", "#467f89", "#637b4a"
CASES = {
    "REF": "原型 · 保留试显间隙",
    "A": "A · 水平主体与独立基础",
    "B": "B · 底面贴合诊断",
    "C": "C · 水平平台与过渡坡面",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sheet(size, title, subtitle):
    fig = plt.figure(figsize=size, facecolor=PAPER)
    fig.text(.057, .966, title, va="top", fontsize=24, weight="bold", color=INK)
    fig.text(.058, .910, subtitle, va="top", fontsize=10.5, color=MUTED)
    return fig


def save(fig, path):
    fig.savefig(path, facecolor=PAPER, dpi=155)
    plt.close(fig)


def draw_views(directory, audit):
    views = read(directory / "共同相机与渲染.json")
    metrics = audit["study"]
    lower, upper = metrics["A"]["foundation_thickness_min_max_m"]
    captions = {
        "REF": f"水平底面 14.32 m　｜　参考间隙 {lower:.3f}–{upper:.3f} m",
        "A": f"主体原样保留　｜　基础试显厚 {lower:.3f}–{upper:.3f} m",
        "B": "屋面保持水平　｜　底部按参考地形重建",
        "C": f"独立平台 {metrics['C']['flat_pad_area_m2']:.1f} m²　｜　过渡坡面 {metrics['C']['transition_area_m2']:.1f} m²",
    }
    fig = sheet((13.4, 10.5), "000128 · 建筑接地策略对照", "四组 Blender 实际渲染　｜　同一原生 DEM、世界坐标、相机与比例")
    for (key, title), (x, y) in zip(CASES.items(), ((.056, .505), (.514, .505), (.056, .110), (.514, .110)), strict=True):
        ax = fig.add_axes([x, y, .429, .319])
        ax.imshow(plt.imread(directory / views[key]["image"]), interpolation="none")
        ax.axis("off")
        fig.text(x, y + .323, title, fontsize=13.2, color=INK, weight="bold")
        fig.text(x, y - .022, captions[key], fontsize=9.3, color=MUTED)
    fig.text(.058, .036, "接地、基座和场地处理均为研究试显。用于比较几何接口，实地基底与结构仍待核。",
             fontsize=9, color=MUTED)
    save(fig, directory / "000128_方案对照.png")


def style_axes(ax):
    for name in ("top", "right"):
        ax.spines[name].set_visible(False)
    for name in ("bottom", "left"):
        ax.spines[name].set_color("#bac8c3")
    ax.tick_params(labelsize=8, colors=MUTED)
    ax.grid(axis="y", color="#dde5df", lw=.8)


def draw_sections(directory, audit, payload):
    sec = audit["section"]
    start, finish = sec["footprint_s_interval_m"]
    ground_curve = np.asarray(sec["terrain_curve"])
    platform_curve = np.asarray(sec["platform_curve"])
    transition_curve = np.asarray(sec["transition_curve"])
    base = payload["body_preview_base_z_m"]
    span = sec["distance_m"]
    upper = base + .41
    ground_at = lambda x: np.interp(x, ground_curve[:, 0], ground_curve[:, 1])
    interior = [start, *[s for s, z in ground_curve if start < s < finish], finish]
    fig = sheet((13, 9.8), "000128 · 接地剖面对照", "同一 42 米剖线　｜　统一水平与垂直刻度　｜　聚焦底部接触区")
    for (key, title), (x, y) in zip(CASES.items(), ((.088, .515), (.543, .515), (.088, .13), (.543, .13)), strict=True):
        ax = fig.add_axes([x, y, .399, .309], facecolor="white")
        ax.plot(*ground_curve.T, color=GROUND, linestyle="--" if key == "C" else "-", lw=1.7, zorder=3)
        if key == "B":
            ax.fill_between(interior, ground_at(interior), upper, color=BUILDING, alpha=.32, zorder=2)
            ax.plot(interior, ground_at(interior), c=BUILDING, lw=2.4, zorder=5)
        else:
            ax.fill_between([start, finish], base, upper, color=BUILDING, alpha=.32, zorder=2)
            ax.hlines(base, start, finish, color=BUILDING, lw=2, zorder=6)
        if key == "A":
            ax.fill_between(interior, ground_at(interior), base, color=FOUNDATION, alpha=.52, zorder=4)
        if key == "C":
            left = transition_curve[:, 0] <= platform_curve[0, 0] + 1e-7
            right = transition_curve[:, 0] >= platform_curve[-1, 0] - 1e-7
            for layer in (transition_curve[left], platform_curve, transition_curve[right]):
                ax.plot(*layer.T, color=SITE, lw=2.5, zorder=5)
                ax.fill_between(layer[:, 0], ground_at(layer[:, 0]), layer[:, 1], color=SITE, alpha=.19, zorder=1)
        ax.set_xlim(0, span)
        ax.set_ylim(min(ground_curve[:, 1]) - .10, upper)
        ax.set_title(title, loc="left", fontsize=11.2, color=INK, weight="bold", pad=9)
        ax.set_xlabel("距剖面起点（m）", fontsize=8.5, color=MUTED)
        if key in {"REF", "B"}:
            ax.set_ylabel("显示 Z（m）", fontsize=8.5, color=MUTED)
        style_axes(ax)
    handles = [
        Line2D([0], [0], color=GROUND, lw=1.8, label="原显示地形"),
        Patch(facecolor="#dac2b3", label="建筑体量"),
        Patch(facecolor=FOUNDATION, alpha=.52, label="独立基础"),
        Line2D([0], [0], color=SITE, lw=2.5, label="整平与过渡"),
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.50, .030), ncol=4, frameon=False,
               labelcolor=INK, fontsize=9.3)
    save(fig, directory / "000128_接地剖面对照.png")


def draw_native(directory, audit, payload):
    prototype = audit["prototype_check"]
    cells = prototype["raw_pixels_touching_outline_area"]
    fig = sheet((12, 8.4), "000128 · 原生 DEM 像元与建筑轮廓", "四个原生像元覆盖建筑范围，四个像元中心均位于轮廓外。")
    ax = fig.add_axes([.081, .138, .569, .686], facecolor="white")
    shade = ["#e0e9d7", "#e2eddc", "#cfdfc6", "#d7e3ed"]
    for cell, tint in zip(cells, shade, strict=True):
        ax.add_patch(Polygon(cell["pixel_corners_local_xy_m"], facecolor=tint, edgecolor="#728a88", linewidth=1.2))
        x, y = cell["center_xy_local_m"]
        ax.scatter(x, y, s=23, color=GROUND, zorder=5)
        ax.annotate(f'{cell["row"]}, {cell["col"]}\n{cell["H_EGM2008_m"]:.2f} m',
                    (x, y), xytext=(1, 10), textcoords="offset points", ha="center", fontsize=9.1, color=INK, zorder=6)
    footprint = payload["outline_local_xy"]
    ax.add_patch(Polygon(footprint, facecolor="#bf7b5850", edgecolor=BUILDING, linewidth=2.6, zorder=4))
    ax.text(.935, .955, "N", transform=ax.transAxes, ha="center", color=INK, fontsize=10, weight="bold")
    ax.annotate("", (.935, .94), (.935, .858), xycoords="axes fraction",
                arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.1})
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.set_xlabel("V01 局部 X（m）", color=MUTED)
    ax.set_ylabel("V01 局部 Y（m）", color=MUTED)
    ax.tick_params(labelsize=8.5, colors=MUTED)
    for name in ax.spines:
        ax.spines[name].set_color("#adbcb7")
    fig.text(.697, .786, "原生网格", color=INK, fontsize=12.5, weight="bold")
    fig.text(.698, .715, "约 28.47 × 30.77 m\n标签为零基行列与 EGM2008 高程", color=MUTED, fontsize=9.6, linespacing=1.6)
    fig.text(.697, .595, "轮廓下方参考面", color=INK, fontsize=12.5, weight="bold")
    fig.text(.698, .527, "13.808–14.246 m\n原 B3 网格经分片线性插值得到", color=MUTED, fontsize=9.6, linespacing=1.6)
    fig.text(.697, .393, "对插值方式敏感", color=INK, fontsize=12.5, weight="bold")
    fig.text(.698, .325, "对调三角剖分方向后\n对照点最大变化约 0.327 m", color=MUTED, fontsize=9.6, linespacing=1.6)
    fig.legend(handles=[Patch(facecolor="#bf7b5850", edgecolor=BUILDING, label="冻结 R001 建筑轮廓"),
                        Line2D([0], [0], marker="o", color=GROUND, ls="", label="原生像元中心")],
               loc="lower left", bbox_to_anchor=(.685, .135), frameon=False, fontsize=9, labelcolor=INK)
    fig.text(.081, .045, "像元范围用于说明原生采样支撑。实际建筑接触面仍需现场测点。", color=MUTED, fontsize=9)
    save(fig, directory / "000128_原生像元对照.png")


def draw(output):
    plt.rcParams.update({"font.sans-serif": ["Microsoft YaHei", "Noto Sans CJK SC", "DejaVu Sans"],
                         "axes.unicode_minus": False})
    audit = read(output / "原型复核与策略比较.json")
    with gzip.open(output / "实验几何与来源.json.gz", "rt", encoding="utf-8") as archive:
        payload = json.load(archive)
    draw_views(output, audit)
    draw_sections(output, audit, payload)
    draw_native(output, audit, payload)
    print("wrote Blender comparison, section, and native DEM sheets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    draw(parser.parse_args().output)

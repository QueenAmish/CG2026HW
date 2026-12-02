"""Draw the engineering comparison and real Blender views of the local world."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
from shapely import contains_xy
from shapely.geometry import shape

from terrain_context_imports import HeightField

HERE = Path(__file__).resolve().parent
INK, GRAY, PAPER = "#1b322c", "#52625d", "#f6f6f0"
DESIGN, ORIGINAL, OLD = "#247b66", "#64717b", "#b47943"


def header(size, title, subtitle):
    figure = plt.figure(figsize=size, facecolor=PAPER)
    figure.text(.058, .960, title, weight="bold", fontsize=24, color=INK, va="top")
    figure.text(.059, .902, subtitle, color=GRAY, fontsize=10.5, va="top")
    return figure


def finish(figure, path):
    figure.savefig(path, dpi=155, facecolor=PAPER)
    plt.close(figure)


def shot(figure, area, path):
    axis = figure.add_axes(area)
    axis.imshow(plt.imread(path), interpolation="none")
    axis.axis("off")


def compare(output, data):
    old, selected = data["original_C"], data["selected"]
    new = selected["balanced"]
    fig = header((14.2, 7.0), "000128 · 整平前后同视角", "同一 R001 轮廓、同一原生地形与相机")
    folder = output / "Blender原始渲染"
    for x, case, title, caption in (
        (.056, "OLD_C", "上一版 C · 固定试显标高 14.32 m",
         f"模型填方 {old['fill_m3_of_display_model']:.2f} m³ · 坡面峰值 {old['transition_face_grades_percent_display_only']['maximum']:.2f}%"),
        (.518, "BALANCED", f"挖填平衡 · 整平试显标高 {new['height_m']:.2f} m",
         f"模型挖、填各 {new['cut_m3']:.2f} m³ · 坡面峰值 {selected['naturalness']['transition_max_grade_pct']:.2f}%"),
    ):
        fig.text(x, .783, title, color=INK, fontsize=12.2, weight="bold")
        shot(fig, [x, .150, .422, .600], folder / f"{case}.png")
        fig.text(x, .127, caption, color=GRAY, fontsize=9.5)
    fig.text(.057, .051, "新试面在外缘复接原地形，内缘渐变至水平平台。建筑相对楼高沿用冻结版本。",
             color=GRAY, fontsize=9.3)
    finish(fig, output / "整平前后同视角.png")


def more_walk(output, data):
    route = data["walkway"]
    folder = output / "Blender原始渲染"
    fig = header((14.1, 12.0), "从原步行道走向 000128", f"{route['full_length_m']:.1f} m 局部步行路线　｜　Blender 行人高度试显")
    shot(fig, [.058, .440, .880, .425], folder / "WALK.png")
    for x, filename, label in (
        (.056, "approach.png", "原步行道接上新连接段"), (.516, "transition.png", "经过顺坡进入平台边缘"),
    ):
        fig.text(x, .399, label, color=INK, weight="bold", fontsize=11)
        shot(fig, [x, .100, .427, .285], folder / filename)
    fig.text(.057, .046, "步行连接、高窗色带和路侧绿化为可独立开关的生成层。青线标示已登记的泳池范围。",
             color=GRAY, fontsize=9.4)
    finish(fig, output / "步行体验.png")


def outlines(ax, geom, **kwargs):
    if geom.is_empty:
        return
    if geom.geom_type == "Polygon":
        for ring in (geom.exterior, *geom.interiors):
            ax.plot(*ring.xy, **kwargs)
    elif geom.geom_type in {"LineString", "LinearRing"}:
        ax.plot(*geom.xy, **kwargs)
    else:
        for part in geom.geoms:
            outlines(ax, part, **kwargs)


def work_map(output, payload, data):
    native = payload["native_reference"]
    raw = HeightField(np.asarray(native["vertices"]), np.asarray(native["native_rows_cols_H"]), native["faces"], native["native_grid"])
    terrain = next(row["mesh"] for row in payload["scenes"]["BALANCED"] if row["layer"] == "Terrain_Display")
    points, triangles = np.asarray(terrain["vertices"]), np.asarray(terrain["faces"])
    delta = points[:, 2] - np.array([raw.z_mapping(v[:2])[0] for v in points])
    delta[np.abs(delta) < 1e-7] = 0
    reference = payload["reference"]
    grade, pad = shape(reference["earthwork_limit"]), shape(reference["flat_pad"])
    centers = points[triangles][:, :, :2].mean(axis=1)
    mesh = mtri.Triangulation(points[:, 0], points[:, 1], triangles=triangles,
                              mask=~contains_xy(grade, centers[:, 0], centers[:, 1]))
    fig = header((13.6, 8.9), "局部挖填分布", "新显示地形减原参考地形　｜　以既有轮廓和步道定位")
    ax = fig.add_axes([.088, .172, .585, .663], facecolor="#fafaf6")
    cmap = LinearSegmentedColormap.from_list("cut_fill", ["#457da5", "#aed4df", "#faf7e8", "#eda75f", "#c7683e"])
    high = float(np.ceil(max(abs(delta)) / .05) * .05)
    levels = np.linspace(-high, high, 19)
    colors = ax.tricontourf(mesh, delta, levels=levels, norm=TwoSlopeNorm(vmin=-high, vcenter=0, vmax=high), cmap=cmap)
    signs = delta[triangles]
    crossing = (signs.min(axis=1) < 0) & (signs.max(axis=1) > 0)
    contour = mtri.Triangulation(points[:, 0], points[:, 1], triangles=triangles, mask=mesh.mask | ~crossing)
    ax.tricontour(contour, delta, levels=[0], colors=["#626359"], linewidths=[.7])
    route = payload["walkway"]
    layers = [
        (shape(reference["building"]), "#1d322e", "-", "已登记建筑轮廓"),
        (grade, "#366e5a", "--", "顺坡接外缘"), (pad, "#485854", ":", "水平平台边缘"),
        (shape(reference["pool_outline_axis"]), "#79a9ad", "-", "已登记泳池范围"),
        (shape(route["mapped_centerline"]), "#716b5b", "--", "原步行道对齐"),
        (shape(route["proposed_centerline"]), "#a2682b", "-", "生成的步行连接"),
    ]
    for geom, color, style, label in layers:
        outlines(ax, geom, c=color, lw=1.5, ls=style, zorder=5)
    for xy in reference["axis_xy"].values():
        x, y = np.asarray(xy).T
        ax.plot(x, y, color="#637375", lw=.7, ls="-.", alpha=.75)
    x0, y0, x1, y1 = payload["local_extent"]
    ax.set(xlim=(x0, x1), ylim=(y0, y1), aspect="equal", xlabel="局部东向 X（m）", ylabel="局部北向 Y（m）")
    ax.tick_params(colors=GRAY, labelsize=8.5)
    for side in ax.spines.values():
        side.set_color("#b3c2bd")
    ax.text(.951, .945, "N", transform=ax.transAxes, ha="center", fontsize=10, color=INK, weight="bold")
    ax.annotate("", (.951, .930), (.951, .866), xycoords="axes fraction", arrowprops={"arrowstyle": "-|>", "lw": 1.1, "color": INK})
    bar = fig.add_axes([.223, .091, .323, .019])
    fig.colorbar(colors, cax=bar, orientation="horizontal", ticks=np.linspace(-high, high, 7), format="%.2f").set_label(
        "有符号地形改变量（m） · 左侧挖方，右侧填方", fontsize=9)
    balance = data["selected"]["balanced"]
    fig.text(.698, .792, f"挖 {balance['cut_m3']:.2f} m³", fontsize=20, color="#285f85", weight="bold")
    fig.text(.698, .717, f"填 {balance['fill_m3']:.2f} m³", fontsize=20, color="#9c5529", weight="bold")
    fig.text(.699, .654, f"总量 {balance['total_m3']:.2f} m³", fontsize=11, color=GRAY)
    fig.legend(handles=[Line2D([0], [0], color=c, ls=s, lw=1.6, label=n) for _, c, s, n in layers],
               loc="upper left", bbox_to_anchor=(.689, .594), frameon=False, fontsize=9.6, labelcolor=INK, labelspacing=.83)
    fig.text(.695, .210, "量值来自显示网格的几何积分。\n原生 DEM 高程保留在参考层。",
             fontsize=8.9, color=GRAY, linespacing=1.6)
    finish(fig, output / "挖填分布图.png")


def profiles(output, results):
    fig = header((13.3, 7.7), "顺坡与原地形接边", "同一剖线比较原参考地形、上一版整平和新平衡试面")
    styles = ((ORIGINAL, "--", "原参考地形"), (OLD, "-.", "旧 C 试面"), (DESIGN, "-", "平衡后"))
    for (title, row), y in zip(results["profiles"].items(), (.510, .135), strict=True):
        ax = fig.add_axes([.093, y, .848, .288], facecolor="white")
        values = np.asarray(row["z_profiles"])
        for i, (c, ls, label) in enumerate(styles, start=1):
            ax.plot(values[:, 0], values[:, i], lw=2.0 if i == 3 else 1.5, color=c, ls=ls, label=label)
        ax.set_xlim(0, values[-1, 0])
        ax.set_title(title, loc="left", color=INK, weight="bold", fontsize=10.9, pad=8)
        ax.set_ylabel("显示 Z（m）", fontsize=8.9, color=GRAY)
        ax.set_xlabel("剖面里程（m）", fontsize=8.9, color=GRAY)
        ax.grid(axis="y", color="#e5e9e4", lw=.65)
        ax.tick_params(colors=GRAY, labelsize=8.4)
        ax.spines["right"].set_visible(False)
        ax.spines["top"].set_visible(False)
    fig.legend(handles=[Line2D([0], [0], color=color, ls=ls, lw=2, label=name) for color, ls, name in styles],
               loc="lower center", bbox_to_anchor=(.50, .032), ncol=3, frameon=False, labelcolor=INK, fontsize=9.0)
    finish(fig, output / "顺坡剖面.png")


def draw(output):
    plt.rcParams.update({"font.sans-serif": ["Microsoft YaHei", "Noto Sans CJK SC", "DejaVu Sans"],
                         "axes.unicode_minus": False})
    row = json.loads((output / "挖填平衡与环境试验.json").read_text(encoding="utf-8"))
    with gzip.open(output / "场景生成数据.json.gz", "rt", encoding="utf-8") as stream:
        scene = json.load(stream)
    compare(output, row)
    more_walk(output, row)
    work_map(output, scene, row)
    profiles(output, row)
    print("wrote four engineering and environment figures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    draw(parser.parse_args().output)

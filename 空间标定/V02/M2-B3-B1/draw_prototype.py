"""Make annotated engineering figures from actual Blender renders and section data."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

HERE = Path(__file__).resolve().parent
INK, SOFT, PAPER = "#162a2d", "#455c63", "#f7f8f3"
ROAD, SHORE, SQUARE, BLDG, TERRAIN = "#49586b", "#217e8f", "#bea6d7", "#ba632e", "#d9ddcd"
SECTION_COLORS = ("#8c4619", "#177788", "#673f90")
SECTION_FILENAMES = ("剖面_S1_建筑—道路.png", "剖面_S2_道路—湖岸.png", "剖面_S3_广场—地形.png")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def heading(size, title, subtitle):
    fig = plt.figure(figsize=size, facecolor=PAPER)
    fig.text(.063, .958, title, color=INK, va="top", fontsize=24, fontweight="bold")
    fig.text(.064, .894, subtitle, color=SOFT, va="top", fontsize=10.5)
    return fig


def finish(fig, filename):
    fig.savefig(filename, dpi=160, facecolor=PAPER)
    plt.close(fig)


def render_image(ax, output, view, map_extent=False):
    properties = {"interpolation": "none"}
    if map_extent:
        x, y, _ = view["target_xyz_m"]
        width = view["ortho_scale_m"]
        height = width * view["res_px"][1] / view["res_px"][0]
        properties["extent"] = [x - width / 2, x + width / 2, y - height / 2, y + height / 2]
    px = plt.imread(output / view["image"])
    ax.imshow(px, **properties)
    ax.set_axis_off()


def draw_top(output, views, sections):
    fig = heading((12.8, 10.3), "园东湖—亲新广场 · 正射俯瞰", "B3-B1 独立原型　｜　Blender 实际渲染　｜　全校 V01 XY + EGM2008 显示高程")
    ax = fig.add_axes([.063, .132, .874, .738])
    render_image(ax, output, views["top"], map_extent=True)
    for row, color in zip(sections, SECTION_COLORS, strict=True):
        a, b = row["a_xy"], row["b_xy"]
        ax.plot([a[0], b[0]], [a[1], b[1]], c=color, linewidth=1.3, linestyle="--", zorder=5)
        ax.scatter([a[0], b[0]], [a[1], b[1]], s=17, color=color, linewidth=.4, edgecolor="white", zorder=5)
        ax.annotate(row["id"], a, xytext=(-8, 8), textcoords="offset points", color=color,
                    fontsize=9.8, fontweight="bold", zorder=6,
                    bbox={"boxstyle": "round,pad=.14", "fc": PAPER, "ec": "none", "alpha": .88})
    labels = [
        ("000128 · 体量试显", (449, 99), (-15, 26)), ("园东路", (585, 80), (34, 10)),
        ("岭南路", (502, -11.3), (-40, 17)), ("康乐路", (427, -134), (-38, -22)),
        ("园东湖 · 岸线", (531, -87), (0, 0)), ("亲新广场", (624, -9), (37, 22)),
    ]
    for text, xy, offset in labels:
        ax.annotate(text, xy, xytext=offset, textcoords="offset points", color=INK, zorder=7, fontsize=9.7,
                    ha="center", va="center", bbox={"boxstyle": "round,pad=.24", "fc": PAPER, "ec": "#bfcaca"},
                    arrowprops={"arrowstyle": "-", "color": SOFT, "lw": .7, "shrinkA": 4} if any(offset) else None)
    ax.text(.963, .935, "N", transform=ax.transAxes, color=INK, fontweight="bold", ha="center")
    ax.annotate("", (.963, .926), (.963, .854), xycoords="axes fraction",
                arrowprops={"arrowstyle": "-|>", "lw": 1.35, "color": INK})
    x0, y0 = ax.get_xlim()[0] + 24, ax.get_ylim()[0] + 24
    ax.plot([x0, x0 + 50], [y0, y0], color=INK, linewidth=2.4)
    for x, name in ((x0, "0"), (x0 + 50, "50 m")):
        ax.text(x, y0 + 5, name, color=INK, fontsize=8, ha="center")
    items = [
        Patch(facecolor=BLDG, label="000128 预览"), Patch(facecolor=ROAD, label="道路试显"),
        Line2D([0], [0], color=SHORE, lw=2, label="湖岸参考"), Patch(facecolor=SQUARE, label="广场试显"),
    ]
    fig.legend(handles=items, loc="lower center", bbox_to_anchor=(.50, .059), ncol=4, frameon=False,
               labelcolor=INK, fontsize=10)
    fig.text(.065, .034, "S1–S3 为垂直剖面位置　｜　水位、路宽与建筑基底仍待核　｜　© OpenStreetMap contributors",
             color=SOFT, fontsize=8.5)
    finish(fig, output / "正射俯瞰.png")


def draw_oblique(output, views):
    fig = heading((12.8, 9.9), "园东湖—亲新广场 · 三维斜视", "Blender Workbench 实际渲染　｜　与接合诊断使用同一组显示对象")
    ax = fig.add_axes([.062, .134, .875, .727])
    render_image(ax, output, views["oblique"])
    items = [
        Patch(facecolor=BLDG, label="000128 预览"), Patch(facecolor=ROAD, label="三条道路试显"),
        Line2D([0], [0], color=SHORE, lw=2, label="岸线"), Patch(facecolor=SQUARE, label="亲新广场"),
        Patch(facecolor=TERRAIN, label="FABDEM 显示地形"),
    ]
    fig.legend(handles=items, loc="lower center", bbox_to_anchor=(.50, .065), ncol=5, frameon=False,
               labelcolor=INK, fontsize=9.7)
    fig.text(.065, .038, "原生像元中心三角面 · 分片线性插值 · 无高程平滑　｜　范围内水面标高未知",
             color=SOFT, fontsize=8.7)
    finish(fig, output / "三维斜视.png")


def style_axis(ax):
    ax.tick_params(colors=SOFT, labelsize=9)
    ax.grid(axis="y", color="#dce4e1", linewidth=.8)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color("#a4b4b4")


def section_curve(ax, row, marks, color="#2a6262", curve_width=2):
    curve = np.asarray(row["terrain_display_curve_s_z_m"])
    for feature in row["feature_intervals"]:
        lo, hi = feature["s0_m"], feature["s1_m"]
        category = feature["class"]
        shade = {"road": ROAD, "lake": SHORE, "square": SQUARE, "building": BLDG}[category]
        ax.axvspan(lo, hi, color=shade, alpha=.11, linewidth=0, zorder=0)
        if category == "building":
            base, top = row["building_display_base_m"], row["building_display_top_m"]
            ax.add_patch(Rectangle((lo, base), hi - lo, top - base, facecolor="#f5d6be", edgecolor=BLDG,
                                   linewidth=1.3, zorder=2))
            ax.hlines(base, lo, hi, color=BLDG, linewidth=1.7, linestyle="--", zorder=5)
            if marks:
                ax.text((lo + hi) / 2, (base + top) / 2, "000128\n体量试显", ha="center", va="center",
                        color="#713a24", fontsize=9, zorder=3)
        elif category in {"road", "square"}:
            selected = curve[(curve[:, 0] > lo) & (curve[:, 0] < hi)]
            x = [lo, *selected[:, 0], hi]
            z = np.interp(x, curve[:, 0], curve[:, 1])
            ax.plot(x, z, c=shade if category == "road" else "#7852a3", lw=5, zorder=3, solid_capstyle="round")
            if marks:
                mid = (lo + hi) / 2
                ax.annotate(feature["name"], (mid, float(np.interp(mid, x, z))),
                            xytext=(0, 34 if category == "square" else 27), textcoords="offset points",
                            ha="center", color=INK, fontsize=9.5,
                            arrowprops={"arrowstyle": "-", "color": shade, "lw": .85})
        elif marks:
            ax.axvline(lo, color=SHORE, ls=":", lw=1)
            ax.axvline(hi, color=SHORE, ls=":", lw=1)
            ax.text((lo + hi) / 2, .93, "园东湖岸线之间\n水位待核", transform=ax.get_xaxis_transform(),
                    ha="center", va="top", color=SHORE, fontsize=9)
    ax.plot(curve[:, 0], curve[:, 1], c=color, lw=curve_width, zorder=4)
    if marks:
        raw = row["raw_points_projected_within_corridor"]
        ax.scatter([r["s_m"] for r in raw], [r["z_display_m"] for r in raw], facecolor="white", edgecolor=INK,
                   linewidth=1.2, s=35, zorder=6)


def draw_section(output, row, half_width, filename):
    title_text = {"S1": "显示基底与地形曲线之间存在间隙",
                  "S2": "岸界两侧采用同一地形取值规则",
                  "S3": "广场区域用多边形作为地形贴合面"}[row["id"]]
    fig = heading((12.0, 6.5), f'{row["id"]} · {row["name"]}', f"{title_text}　｜　EGM2008　｜　H0_display＝0.0 m")
    ax = fig.add_axes([.091, .205, .86, .619], facecolor="white")
    section_curve(ax, row, marks=True)
    style_axis(ax)
    ax.set_xlim(0, row["length_m"])
    z = [v[1] for v in row["terrain_display_curve_s_z_m"]] + [p["z_display_m"] for p in row["raw_points_projected_within_corridor"]]
    if row["id"] == "S1":
        z.append(row["building_display_top_m"])
    ax.set_ylim(min(z) - .4, max(z) + max(.7, (max(z) - min(z)) * .2))
    ax.set_xlabel("距剖面起点（m）", color=SOFT, fontsize=10, labelpad=8)
    ax.set_ylabel("Z_display（m）", color=SOFT, fontsize=10, labelpad=8)
    samples = len(row["raw_points_projected_within_corridor"])
    markers = [Line2D([0], [0], color="#2a6262", lw=2, label="显示地形 · 原网格分片线性"),
               Line2D([0], [0], color=INK, marker="o", mfc="white", ls="", label=f"原生 DEM 中心 · {samples} 点")]
    fig.legend(handles=markers, loc="lower right", bbox_to_anchor=(.95, .05), ncol=2, frameon=False, fontsize=9,
               labelcolor=INK)
    fig.text(.091, .054, f"原生样点从剖面两侧各 {half_width:g} 米投影至里程轴。纵轴按标值读取。",
             color=SOFT, fontsize=8.4)
    finish(fig, output / filename)


def draw_contact(output, views, section, diag):
    b = diag["building"]
    fig = heading((13.4, 7.6), "000128 · 建筑接合诊断", "同一 Blender 接合场景 + S1 基底局部细看")
    ax = fig.add_axes([.06, .124, .603, .74])
    render_image(ax, output, views["building"])
    d = fig.add_axes([.708, .285, .25, .44], facecolor="white")
    section_curve(d, section, marks=False, curve_width=1.8)
    style_axis(d)
    limits = next(f for f in section["feature_intervals"] if f["class"] == "building")
    d.set(xlim=(limits["s0_m"] - 4, limits["s1_m"] + 4), ylim=(13.6, 14.55),
          xlabel="S1 里程（m）", ylabel="显示 Z（m）")
    d.set_title("试显基底与参考地形", fontsize=11, loc="left", pad=9, color=INK)
    fig.text(.708, .197, "试显基底 14.32 m　｜　相对高度 3.514 m", color=SOFT, fontsize=9.4)
    gap = b["perimeter_z_residual_signed_base_minus_ground_m"]
    fig.text(.708, .146, f"整个轮廓下方的局部间隙 {gap[0]:.2f}–{gap[1]:.2f} m",
             color="#8c4619", fontsize=10.4, fontweight="bold")
    fig.text(.063, .061, "体量用于验证装配。基底、地形与实地接触关系仍待核验。", fontsize=9, color=SOFT)
    finish(fig, output / "建筑000128接合.png")


def draw_layers(output, views):
    fig = heading((13.2, 11.0), "图层显隐测试", "同一正射相机、同一比例　｜　四组实际 Blender 渲染")
    choices = [("top", "装配试显", "000128、道路、广场和湖岸"),
               ("reference", "参考轮廓与中心线", "含 109 两条待审核轮廓"),
               ("worldcover", "ESA WorldCover", "地表类别 · 10 米级原生像元"),
               ("canopy", "Meta/WRI 树冠", "冠层离地高度 · 米级原生像元")]
    positions = ((.06, .515), (.515, .515), (.06, .105), (.515, .105))
    for (key, title, subtitle), (x, y) in zip(choices, positions, strict=True):
        ax = fig.add_axes([x, y, .423, .324])
        render_image(ax, output, views[key])
        fig.text(x, y + .336, title, color=INK, fontsize=13, fontweight="bold")
        fig.text(x, y - .019, subtitle, color=SOFT, fontsize=8.6)
    wc_legend = [Patch(facecolor=color, label=label) for color, label in (
        ("#376c47", "树木覆盖"), ("#96b964", "草地"), ("#c7c1b8", "建成区"), ("#dbcca6", "裸地或稀疏植被"))]
    fig.legend(handles=wc_legend, frameon=False, ncol=4, bbox_to_anchor=(.051, .026), loc="lower left",
               fontsize=7.7, handlelength=1.25, columnspacing=1.1, labelcolor=SOFT)
    key = fig.add_axes([.656, .049, .239, .013])
    heights = (0, 5, 10, 18, 28)
    scales = np.array([[238, 233, 221], [181, 210, 174], [116, 180, 154], [59, 130, 139], [31, 69, 108]])
    cols = np.array([np.interp(np.linspace(0, 28, 150), heights, scales[:, i]) for i in range(3)]).T
    key.imshow(np.asarray([cols / 255]), aspect="auto", extent=(0, 28, 0, 1))
    key.set_yticks([])
    key.set_xticks([0, 10, 20, 28], ["0", "10", "20", "28 m"])
    key.tick_params(colors=SOFT, labelsize=7.8, length=2)
    for spine in key.spines.values():
        spine.set_visible(False)
    finish(fig, output / "图层显隐测试.png")


def draw(output):
    plt.rcParams.update({"font.sans-serif": ["Microsoft YaHei", "Noto Sans CJK SC", "DejaVu Sans"],
                         "axes.unicode_minus": False})
    views = read(output / "数据" / "视图与显隐.json")
    d = read(output / "剖面数据.json")
    section_list = d["sections"]
    draw_top(output, views, section_list)
    draw_oblique(output, views)
    draw_contact(output, views, section_list[0], read(output / "高程采样及异常.json"))
    draw_layers(output, views)
    for row, filename in zip(section_list, SECTION_FILENAMES, strict=True):
        draw_section(output, row, d["dem_corridor_m_each_side"], filename)
    print("wrote seven review figures including three ground sections")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    draw(parser.parse_args().output)

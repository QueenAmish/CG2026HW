"""Produce the coordinate overlay and entry-section drawing for the evidence review."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Polygon, Rectangle

from basis275 import (
    CAMPUS, DEPTH, FRONT_TIE, GROUND_UNITS, HERE, L2, LENGTH, POLYGON,
    ROOF_TOP, STAIR_END, STAIR_START, UPPER_WALL, xyz,
)


FONT = FontProperties(fname="C:/Windows/Fonts/Deng.ttf")


def title(ax, wording):
    ax.set_title(wording, loc="left", fontproperties=FONT, fontsize=13, pad=12)


def style(ax, xlabel, ylabel):
    ax.set_xlabel(xlabel, fontproperties=FONT, fontsize=9)
    ax.set_ylabel(ylabel, fontproperties=FONT, fontsize=9)
    ax.grid(alpha=.16, lw=.55, color="#6f8790")
    ax.spines[["top", "right"]].set_visible(False)


def plan(ax, grade):
    title(ax, "V01 同坐标 · 园东路东侧商业")
    for item in CAMPUS["nearby_buildings"]:
        geometry = item["shape"]["coordinates"][0]
        ax.add_patch(Polygon(geometry, closed=True, facecolor="#dce1e0", edgecolor="#8e9b9b", lw=.85))
        tag = item["part_id"][-3:]
        for suffix, label in [("133", "351 栋"), ("028", "134 栋"), ("021", "132 栋")]:
            if suffix == tag:
                x, y = geometry[0]
                ax.text(x + 3, y - 3, label, fontsize=8.4, fontproperties=FONT, color="#47595e")
    for item in CAMPUS["nearby_roads"]:
        pts = item["geometry_local"]["coordinates"]
        ax.plot(*zip(*pts), color="#b9b4a7", linewidth=11, zorder=0)
        ax.plot(*zip(*pts), color="#fbfbf8", linewidth=.7, linestyle="--", zorder=1)
    ax.plot(*zip(*POLYGON), color="#947460", lw=2, label="冻结投影")
    outline = [xyz(s, d, 0)[:2] for s, d in ((0, 0), (LENGTH, 0), (LENGTH, DEPTH), (0, DEPTH), (0, 0))]
    ax.add_patch(Polygon(outline, closed=True, linewidth=1.05, edgecolor="#31636f",
                         facecolor="#9dc7ca", alpha=.85, label="两层方案墙脚"))
    for record in grade["entry_aprons"]:
        steps = record["front_edge_xyz"]
        ax.plot(*zip(*(p[:2] for p in steps)), color="#8b5940", lw=1.3)
    xs, ys = xyz((STAIR_START + STAIR_END) / 2, DEPTH, 0)[:2]
    ax.annotate("中段外梯", (xs - 4.8, ys - .6), (xs + 7.2, ys + 4), ha="left", fontproperties=FONT,
                arrowprops={"arrowstyle": "->", "color": "#304d55", "linewidth": .9})
    ax.text(560.2, 199.3, "园东路", rotation=82, ha="right", fontproperties=FONT, color="#605c51")
    ax.text(532, 159.5, "松园路", fontproperties=FONT, color="#605c51")
    ax.annotate("南端与路口之间留通路", xyz(LENGTH + 10, 0, 0)[:2], (594, 174), fontproperties=FONT,
                arrowprops={"arrowstyle": "->", "linewidth": .8, "color": "#304d55"})
    ax.annotate("北", (515, 248), (515, 239), ha="center", fontproperties=FONT,
                arrowprops={"arrowstyle": "-|>", "linewidth": .9, "color": "#304d55"})
    ax.set_xlim(507, 627)
    ax.set_ylim(155, 253)
    ax.set_aspect("equal")
    ax.legend(loc="upper right", frameon=True, prop=FONT)
    style(ax, "东 X / m", "北 Y / m")


def longitudinal(ax, grade):
    title(ax, "西立面分段 · 从北端向南")
    frozen = CAMPUS["display_roof_z_m"]
    ax.plot([0, LENGTH], [frozen, frozen], color="#947460", lw=1.1, linestyle="--")
    ax.text(.4, frozen + .12, "冻结显示顶 23.615 m", color="#7a5b45", fontproperties=FONT, fontsize=9)
    palette = ["#e7b79c", "#aeb9c5", "#d7adad", "#99b5c9", "#dfc291",
               "#9abbc1", "#e8c5a9", "#8a9bb5", "#dfbd97", "#dfbd97"]
    labels = ("水果", "眼镜", "文具", "维修", "照相", "生活", "礼品", "咖啡", "烘焙", "后场")
    for unit, color, label in zip(GROUND_UNITS, palette, labels):
        z = grade["unit_floor_z_m"][unit.id]
        ax.add_patch(Rectangle((unit.start, z), unit.end - unit.start, L2 - z, facecolor=color,
                               edgecolor="white", linewidth=.75))
        ax.text(unit.center, z + .64, label, ha="center", fontproperties=FONT, fontsize=9, color="#273d45")
    ax.add_patch(Rectangle((STAIR_START, 13.72), STAIR_END - STAIR_START, L2 - 13.72,
                           edgecolor="#47747a", facecolor="#dcebea", lw=1))
    ax.text((STAIR_START + STAIR_END) / 2, 14.4, "外梯", ha="center", fontproperties=FONT, fontsize=9)
    ax.fill_between((0, LENGTH), (L2, L2), (L2 + .79, L2 + .79), color="#ad7d68")
    ax.fill_between((0, LENGTH), (L2 + .79, L2 + .79), (ROOF_TOP, ROOF_TOP), color="#c6d9d7")
    ax.text(LENGTH / 2, 19.00, "上廊与退入店面", fontproperties=FONT, ha="center", fontsize=10, color="#2f5459")
    ax.plot([0, LENGTH], [ROOF_TOP, ROOF_TOP], lw=2.5, color="#3e6c73")
    ax.set_xlim(-.3, LENGTH + .4)
    ax.set_ylim(12.95, 24.2)
    style(ax, "沿街距离 / m", "显示高程 / m")


def cross_section(ax, grade):
    title(ax, "商铺到东路缘 · 代表性法向断面")
    chosen = next(row for row in grade["entry_aprons"] if row["id"] == "L1-STAIR")
    road = chosen["cross_sections"][len(chosen["cross_sections"]) // 2]
    wire = [(road["local_road_edge_m"], road["xyz"][2]), (FRONT_TIE, road["building_tie_xyz"][2]),
            (1.13, chosen["floor_z_m"])]
    ax.fill_between((-8, wire[0][0]), (wire[0][1], wire[0][1]), (13.0, 13.0), color="#c8c9c2")
    ax.plot(*zip(*wire), linewidth=2.1, color="#a06b4d")
    deck_west = -.20
    ax.add_patch(Rectangle((deck_west, L2 - .23), DEPTH - deck_west, .23,
                           color="#47747a", linewidth=0))
    ax.add_patch(Rectangle((-.65, ROOF_TOP - .26), DEPTH + .65, .26, color="#47747a", linewidth=0))
    ax.plot([UPPER_WALL, UPPER_WALL], [L2, ROOF_TOP], color="#47747a", lw=2)
    ax.plot([DEPTH, DEPTH], [13.58, ROOF_TOP], color="#47747a", lw=2)
    ax.plot([-.1, -.1], [L2, L2 + 1.02], color="#a67865", lw=3)
    ax.text(-6.7, 14.0, "园东路", fontproperties=FONT, fontsize=9)
    ax.text(-3.2, 14.28, "公共步道", fontproperties=FONT, fontsize=9)
    ax.text(-.65, 14.58, "建筑接坡", fontproperties=FONT, fontsize=9)
    ax.text(.05, 17.7, "二层外廊", fontproperties=FONT, fontsize=9)
    ax.set_xlim(-8, 7)
    ax.set_ylim(13.05, 21.3)
    style(ax, "向东进深 / m", "显示高程 / m")


def main():
    grade = json.loads((HERE / "site_grade.json").read_text(encoding="utf-8"))
    figure = plt.figure(figsize=(13.3, 8.0), layout="constrained", facecolor="white")
    grid = figure.add_gridspec(2, 2, width_ratios=(1, 1.05))
    plan(figure.add_subplot(grid[:, 0]), grade)
    longitudinal(figure.add_subplot(grid[0, 1]), grade)
    cross_section(figure.add_subplot(grid[1, 1]), grade)
    figure.savefig(HERE / "同坐标轮廓及通行草图.png", dpi=155, facecolor="white")


if __name__ == "__main__":
    main()

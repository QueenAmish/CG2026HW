"""Plot the evidence and display scheme in common project coordinates."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon, Rectangle

import basis219 as b


font_path = Path("C:/Windows/Fonts/msyh.ttc")
if font_path.is_file():
    font_manager.fontManager.addfont(str(font_path))
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=font_path).get_name()
plt.rcParams["axes.unicode_minus"] = False

INK = "#1d2c34"
OLD = "#a34528"
BUILD = "#176664"
POOL = "#579ac5"
CONTEXT = "#d3d9d8"
CAD = "#7356aa"


def ground_plan(ax, detailed=False):
    for record in b.INPUT["nearby_buildings"]:
        for ring in record["shape"]["coordinates"]:
            ax.add_patch(Polygon(ring, fc="#e4e8e7", ec=CONTEXT, lw=0.8, zorder=1))
    for record in b.INPUT["nearby_roads"]:
        ax.plot(*zip(*record["geometry_local"]["coordinates"]), color="#c3ccce", lw=2.0, zorder=1)

    ax.plot(*zip(*(b.world(*pt) for pt in b.SITE_RING)), color="#92ad9a", lw=1.1,
            ls=":", label="场地补片边界", zorder=2)
    ax.add_patch(Polygon([b.world(x, y) for x, y in b.WALL_RING],
                         fc="#cbe2de", ec=BUILD, lw=2, label="219 显示墙脚", zorder=3))
    x0, x1, y0, y1 = b.POOL_BEGIN, b.POOL_END, -b.POOL_EDGE, b.POOL_EDGE
    pool = [b.world(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    ax.add_patch(Polygon(pool, fc="#b6daee", ec=POOL, lw=1.0, label="池内净边界", zorder=4))
    ax.plot(*zip(b.world(b.DEEP_END, y0), b.world(b.DEEP_END, y1)), color=POOL, lw=1.3, zorder=5)
    ax.plot(*zip(*b.FROZEN_RING), lw=1.4, ls="--", c=OLD, label="冻结墙脚", zorder=6)
    ax.plot(*zip(*b.CAD_RING_FRAGMENT), lw=1.5, ls="-.", c=CAD, label="CAD21 直接配准片段", zorder=7)
    ax.scatter(*b.world(b.EAST, b.ENTRY_Y), color=INK, s=16, zorder=8)
    if not detailed:
        ax.annotate("东端卷门（方位推定）", b.world(b.EAST, b.ENTRY_Y), (518, -310),
                    arrowprops=dict(arrowstyle="-", color=INK), ha="center", fontsize=8)
        ax.annotate("西端退进", b.world(b.JOIN, b.ANNEX_NORTH), (359, -272),
                    arrowprops=dict(arrowstyle="-", color=INK), ha="center", fontsize=8)
        ax.text(*b.world(152, 0.1), "浅段 104 m", size=7, ha="center", va="center", color=INK, zorder=7)
        ax.text(*b.world(64, 0.1), "深段 100 m", size=7, ha="center", va="center", color=INK, zorder=7)
        ax.text(463, -270, "球场、田径场一侧", size=8, ha="center", color=INK)
        ax.annotate("北", xy=(542, -261), xytext=(542, -271), ha="center", color=INK,
                    arrowprops=dict(arrowstyle="-|>", color=INK, lw=1))
        ax.plot([487, 507], [-318, -318], color=INK, lw=2)
        ax.text(497, -315, "20 m", ha="center", size=7)
        ax.legend(loc="lower left", ncol=3, frameon=False, fontsize=7)
        ax.set_xlim(300, 552)
        ax.set_ylim(-329, -259)
    else:
        ax.set_xlim(305, 356)
        ax.set_ylim(-306, -273)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("V01 东向 X（m）", fontsize=8)
    ax.set_ylabel("V01 北向 Y（m）", fontsize=8)
    ax.tick_params(labelsize=8, colors=INK)
    ax.grid(alpha=0.13)


def cross_section(ax):
    old_roof = b.INPUT["display_roof_z_m"]
    ax.add_patch(Rectangle((-4.805, 15.55), 9.61, old_roof - 15.55, ec=OLD, fc="none", lw=1.1, ls="--"))
    for wall in (-5.34, 5.02):
        ax.add_patch(Rectangle((wall, b.WALL_FOOT), b.WALL, b.EAVE_BEARING - b.WALL_FOOT,
                               fc="#c5dedb", ec=BUILD, lw=1))
    ax.plot([-b.ROOF_HALF, 0, b.ROOF_HALF], [b.EAVE, b.RIDGE, b.EAVE], color=BUILD, lw=2)
    ax.plot([-5.02, -3.4], [b.FLOOR] * 2, color=BUILD, lw=2)
    ax.plot([3.4, 5.02], [b.FLOOR] * 2, color=BUILD, lw=2)
    ax.plot([-3,-3,3,3], [b.CURB_TOP,b.DEEP_Z,b.DEEP_Z,b.CURB_TOP], color=BUILD, lw=1.4)
    ax.fill_between([-3, 3], [b.DEEP_Z] * 2, [b.WATER_Z] * 2, color="#b6daee", alpha=0.8)
    ax.plot([-3,3], [b.SHALLOW_Z]*2, color=POOL, ls=":", lw=1.3)
    ax.annotate("旧平顶 +33.87", (4.8, old_roof), (6.0, 32.5), color=OLD, fontsize=8,
                arrowprops=dict(arrowstyle="-", color=OLD))
    ax.annotate("主脊 +22.12", (0, b.RIDGE), (1.9, 24.0), color=BUILD, fontsize=8,
                arrowprops=dict(arrowstyle="-", color=BUILD))
    ax.annotate("走道 +16.44", (4.2, b.FLOOR), (5.8, 18.0), color=BUILD, fontsize=8,
                arrowprops=dict(arrowstyle="-", color=BUILD))
    ax.text(0, 14.3, "深水 3.30 m", size=7, ha="center", color=INK)
    ax.set_xlim(-9.5, 11.5)
    ax.set_ylim(12, 35.3)
    ax.set_xlabel("局部横距（m，右为北）", fontsize=8)
    ax.set_ylabel("项目显示标高（m）", fontsize=8)
    ax.tick_params(labelsize=8, colors=INK)
    ax.grid(alpha=0.13)


if __name__ == "__main__":
    fig = plt.figure(figsize=(13.5, 7.5), facecolor="#fafcfb", layout="constrained")
    fig.suptitle("219 栋拖曳水池 · 同坐标轮廓与标高", color=INK, fontsize=19)
    grid = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.0])
    plan = fig.add_subplot(grid[0, :])
    west = fig.add_subplot(grid[1, 0])
    section = fig.add_subplot(grid[1, 1])
    ground_plan(plan)
    ground_plan(west, detailed=True)
    cross_section(section)
    west.set_title("西段放大 · CAD 端部比例与配准偏移", color=INK, fontsize=10)
    section.set_title("代表性横剖 · 两代显示高度", color=INK, fontsize=10)
    for axes in (plan, west, section):
        axes.set_facecolor("#fafcfb")
        axes.spines[["top", "right"]].set_visible(False)
    fig.savefig(b.ROOT / "轮廓核对.png", dpi=160)

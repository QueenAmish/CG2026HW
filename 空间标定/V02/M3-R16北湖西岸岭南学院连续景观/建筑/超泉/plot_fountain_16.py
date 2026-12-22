"""Draw the footprint comparison and north–south section from the saved mockup."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import numpy as np


HERE = Path(__file__).resolve().parent
R09 = HERE.parents[2] / "M3-核心区步行接合R09"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def plan(ax, review):
    layers = read(HERE / "接地与通行留白.geojson")
    shapes = {f["properties"]["role"]: f["geometry"]["coordinates"][0] for f in layers["features"]}
    axial = shapes["north_approach_keep_clear"][0][0] + .9
    ax.add_patch(Polygon(shapes["garden_bed_transition"], facecolor="#dbeee3", edgecolor="#539b77",
                         lw=1.05, label="岸带接地范围"))
    for i, label in enumerate(("north_approach_keep_clear", "south_approach_keep_clear")):
        ax.add_patch(Polygon(shapes[label], facecolor="#f7eacc", edgecolor="#af8540", lw=.95,
                             label="南北通道留白" if i == 0 else None))
    ax.add_patch(Polygon(shapes["basin_outer_control"], facecolor="#dceef2", edgecolor="#28657c",
                         lw=1.7, label="R16 八边池沿"))
    source = read(R09 / "冻结空间索引.json")["water"]
    before = next(item for item in source if item["osm_id"] == "way/301035486")
    ax.plot(*np.asarray(before["geometry_local"]["coordinates"][0]).T, color="#7c8694",
            linewidth=1.15, linestyle=(0, (4, 3)), label="R09 冻结池界")
    ports = np.asarray([p["xy_m"] for p in review["nozzle_and_plinth_support"]])
    ax.scatter(*ports.T, s=5, c="#2f6478", edgecolors="none", label="保存喷口")
    ax.plot([axial, axial], [319.95, 350.9], color="#56646d", alpha=.8, lw=.8, ls=":")
    ax.set(xlim=(99.3, 127.9), ylim=(319.2, 351.7), xlabel="V01 东 X（m）", ylabel="V01 北 Y（m）",
           aspect="equal", title="池界及南北通道")
    ax.annotate("北", xy=(126.08, 350.1), xytext=(126.08, 347.0), ha="center", fontsize=9,
                arrowprops={"arrowstyle": "-|>", "color": "#3e5059", "lw": .85})
    ax.legend(loc="lower left", fontsize=7.5, ncols=2, frameon=True)


def section(ax, review):
    before = review["original_section"]
    after = review["saved_section"]
    y = np.asarray([p["offset_y_m"] for p in after])
    ax.plot(y, [p["R09"] for p in before], color="#798596", lw=1.25, ls="--", label="修前地表")
    ground = [p["APRON"] if p["APRON"] is not None else p["NATIVE"] for p in after]
    ax.plot(y, ground, color="#347956", lw=1.9, label="保存岸带与外地表")
    for key, label, color, width in (("WATER", "静水面", "#227fa2", 1.45),
                                     ("COPING", "分块压顶", "#68583a", 2.10),
                                     ("BASIN", "池底与池壁", "#6f5d41", 1.30),
                                     ("BEDDING", "池底承座", "#ada397", .85)):
        tops = np.asarray([p[key] for p in after], dtype=float)
        bottom = key + "_bottom"
        if bottom in after[0]:
            lows = np.asarray([p[bottom] for p in after], dtype=float)
            ax.fill_between(y, lows, tops, color=color, alpha=.17)
        ax.plot(y, tops, color=color, lw=width, label=label)
    for target, text, label_xy in (
        ((0., 13.83352), "静水 13.83352 m", (-3.15, 14.11)),
        ((-8.55, 14.27), "压顶 14.270 m", (-13.85, 14.55)),
        ((1.6, 13.38), "池底约 13.38 m", (2.85, 13.24)),
    ):
        ax.annotate(text, xy=target, xytext=label_xy, fontsize=9, va="center",
                    arrowprops={"arrowstyle": "-", "color": "#61717b", "lw": .7})
    ax.set(xlim=(-14.8, 14.8), ylim=(12.96, 15.22), xlabel="距超泉中心的北向距离（m）",
           ylabel="项目显示标高（m）", title="从保存网格读取的南北剖面")
    ax.legend(loc="upper right", fontsize=7.6, ncols=2, frameon=True)


def main():
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        font_manager.fontManager.addfont(font)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams.update({"axes.unicode_minus": False, "axes.edgecolor": "#9eabb5",
                         "axes.labelcolor": "#344650", "text.color": "#202c34"})
    review = read(HERE / "独立保存复验.json")
    graphic, axes = plt.subplots(1, 2, figsize=(12, 5.35), constrained_layout=True)
    graphic.suptitle("岭南堂南轴超泉的池沿平面与接地剖面", fontsize=16, fontweight="bold")
    plan(axes[0], review)
    section(axes[1], review)
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(color="#e4e9ed", lw=.6)
        ax.tick_params(color="#a7b2b8", labelcolor="#344650", labelsize=8.5)
    graphic.savefig(HERE / "同坐标平面与南北剖面.png", facecolor="white", dpi=180)


if __name__ == "__main__":
    main()

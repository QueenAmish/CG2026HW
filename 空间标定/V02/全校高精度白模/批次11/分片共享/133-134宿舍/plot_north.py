"""Plot the documented sketch, frozen baseline, and reopened attachment in V01 space."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import fontManager, FontProperties
from matplotlib.ticker import MultipleLocator

from north_plan import Courtyard133, Plate134


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def draw(folder):
    source = read(folder / "campus_input.json")
    options = read(folder / "design.json")
    model = read(folder / "model.json")
    checked = read(folder / "加梯及构造保存网格回读.json")
    site = json.loads(gzip.decompress((folder / "site_display.json.gz").read_bytes()))
    is_133 = options["tag"] == "D133"
    name = options["tag"][1:]
    frame = (Courtyard133(source["frozen_plan"], options) if is_133 else Plate134(source["frozen_plan"]))
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        fontManager.addfont(font)
        plt.rcParams["font.family"] = FontProperties(fname=font).get_name()
    plt.rcParams.update({"axes.unicode_minus": False, "font.size": 10, "axes.edgecolor": "#9ba6a9",
                         "xtick.color": "#3d4a4d", "ytick.color": "#3d4a4d"})
    figure = plt.figure(figsize=(13.7, 8.5), facecolor="#f8f9f8")
    grid = figure.add_gridspec(2, 2, height_ratios=(1.53, 1.), hspace=.43, wspace=.27)
    axis = figure.add_subplot(grid[0, :])
    section = figure.add_subplot(grid[1, 0])
    approach = figure.add_subplot(grid[1, 1])
    figure.suptitle(f"园东区 {name} 栋 | 平面注册、屋面高度和入口坡脚", fontsize=17, x=.12, ha="left")
    for plot in (axis, section, approach):
        plot.set_facecolor("#fdfefd")
        plot.grid(color="#e1e7e5", linewidth=.7)
        plot.set_axisbelow(True)

    def line(coords, label, **kwargs):
        x, y = zip(*coords)
        axis.plot(x, y, label=label, **kwargs)

    if is_133:
        # Control readings from the vector plan, using its outer west end.
        draw_local = [(0., 0.), (2.96, 0.), (2.96, -1.13), (45.45, -1.13),
                      (45.45, 0.), (48.39, 0.), (48.42, 15.69), (41.80, 15.70),
                      (41.68, 7.20), (6.60, 7.19), (6.68, 15.79), (.05, 15.76), (0., 0.)]
        origin_note = "盖章轮廓从西端原点量读。点线标出图示南边中段约 1.13 m 的前出。"
    else:
        # Normalize the documented sketch to the same end and northern anchor.
        du, dv = frame.length - 48.60, frame.depth - 13.54
        draw_local = [(u + du, v + dv) for u, v in
                      [(0., 0.), (48.60, 0.), (48.47, 13.47), (7.296, 13.581),
                       (7.276, 8.202), (7.296, 13.581), (-.073, 13.601), (0., 0.)]]
        origin_note = "盖章轮廓以东端及北缘对齐。北廊内退线和矩形投影并列。"
    line([frame.xy(*p) for p in draw_local], "盖章图量读线", color="#a46932", linewidth=1.4, linestyle=":")
    line(source["frozen_plan"]["coordinates"][0], "R001 冻结轮廓", color="#6f7d81", linewidth=1.9, linestyle="--")
    line(model["primary_display_outline"]["coordinates"][0], "采用的主体显示轮廓", color="#294c59", linewidth=2.2)
    for key, color, label in (("shaft", "#158079", "保存井道"), ("gallery", "#64799a", "保存连廊")):
        xy = checked["saved_lift_xy_projection_m"][key]
        axis.fill(*zip(*xy), facecolor=color, alpha=.19, zorder=3)
        line(xy, label, color=color, linewidth=1.6, zorder=4)
    for wing in checked["first_floor_only_link_wings"]:
        xy = wing["world_xy_projection"]
        line(xy, "保存首层连接翼" if wing["side"] == "west" else "_nolegend_", color="#7d5b89", linewidth=1.7)
    outside = next(row for row in model["paths"] if row["id"] == "public-road-to-entry")
    line([p[:2] for p in outside["points"]], "入口步行路线", color="#8b3d39", linewidth=1.6, zorder=5)
    axis.set_aspect("equal", adjustable="datalim")
    axis.set_xlabel("V01 东 X（m）")
    axis.set_ylabel("V01 北 Y（m）")
    axis.set_title(origin_note, loc="left", fontsize=10, color="#3d4a4d")
    axis.xaxis.set_major_locator(MultipleLocator(10))
    axis.yaxis.set_major_locator(MultipleLocator(5))
    axis.legend(loc="upper center", bbox_to_anchor=(.5, -0.17), ncol=7, frameon=False, fontsize=9)

    elevations = model["design_display_elevations_m"]
    section.axhline(source["display_roof_z_m"], linestyle="--", linewidth=1.5, color="#6f7d81",
                    label=f"冻结 GBA 候选 {source['display_roof_z_m']:.2f} m")
    for row in model["levels"]:
        section.hlines(row["floor_z_m"], 0., frame.length, color="#b3bec0", linewidth=1.)
    section.hlines(elevations["main_roof"], 0., frame.length, color="#294c59", linewidth=2.,
                   label=f"主屋面 {elevations['main_roof']:.2f} m")
    left, _, right, _ = model["elevator_attachment"]["shaft_local_uv_bounds_m"]
    section.vlines((left, right), elevations["first_floor"], checked["lift_top_actual_z_m"],
                   color="#158079", linewidth=1.6)
    section.hlines(checked["lift_top_actual_z_m"], left, right, color="#158079", linewidth=2.1,
                   label=f"保存井道顶 {checked['lift_top_actual_z_m']:.2f} m")
    section.set_xlabel("楼栋长轴 u（m）")
    section.set_ylabel("项目显示 Z（m）")
    section.set_title("保存层位与冻结高度", loc="left", fontsize=11)
    section.legend(frameon=False, fontsize=8, loc="lower right")

    chain, old, edited = zip(*site["entry"]["section"])
    approach.plot(chain, old, "--", color="#6f7d81", linewidth=1.4, label="冻结地面")
    approach.plot(chain, edited, color="#158079", linewidth=2., label="局部显示地面")
    e = site["entry"]
    distance = e["wall_to_top_platform_end_m"]
    xs = [0., distance, *[distance + i * e["stair_tread_m"] for i in range(1, e["steps"] + 1)]]
    ys = [elevations["first_floor"], elevations["first_floor"],
          *[elevations["first_floor"] - i * e["step_rise_m"] for i in range(1, e["steps"] + 1)]]
    approach.step(xs, ys, where="post", color="#8b3d39", linewidth=1.6, label="入口踏步")
    approach.set_xlabel("入口轴距（m，正值向室外）")
    approach.set_ylabel("项目显示 Z（m）")
    approach.set_title(f"入口中心轴 | 挖约 {site['estimated_cut_m3']:.2f} m³，填约 {site['estimated_fill_m3']:.2f} m³",
                       loc="left", fontsize=11)
    approach.legend(frameon=False, fontsize=8)
    figure.subplots_adjust(left=.09, right=.96, top=.913, bottom=.09)
    figure.savefig(folder / "visual" / "配准与高度对照.png", dpi=145, facecolor=figure.get_facecolor())
    plt.close(figure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    draw(parser.parse_args().folder.resolve())

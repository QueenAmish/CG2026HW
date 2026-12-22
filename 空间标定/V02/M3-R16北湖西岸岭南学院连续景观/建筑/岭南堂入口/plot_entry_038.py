"""Plot the registered entrance repair plan and the independently saved section."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sample_old_surface(xy):
    with np.load(HERE.parent / "000038_自带地表三角.npz") as mesh:
        tris = mesh["vertices"][mesh["faces"]]
    near = (tris[:, :, 0].min(1) < 135.) & (tris[:, :, 0].max(1) > 132.)
    near &= (tris[:, :, 1].min(1) < 424.) & (tris[:, :, 1].max(1) > 419.)
    a, b, c = tris[near].transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    good = abs(det) > 1.e-10
    a, u, v, det = a[good], u[good], v[good], det[good]
    levels = []
    for point in xy:
        dx, dy = (point - a[:, :2]).T
        lu = (dx * v[:, 1] - dy * v[:, 0]) / det
        lv = (dy * u[:, 0] - dx * u[:, 1]) / det
        active = (lu >= -1.e-7) & (lv >= -1.e-7) & (lu + lv <= 1.0000001)
        z = a[:, 2] + lu * u[:, 2] + lv * v[:, 2]
        levels.append(z[active].max() if active.any() else np.nan)
    return np.asarray(levels)


def plan(ax, memo, section):
    site = memo["assembly"]["footprint"]["features"][0]["geometry"]["coordinates"][0]
    ax.add_patch(Polygon(site, facecolor="#dcebe8", edgecolor="#388880", linestyle="--", lw=1.0,
                         label="前院显示修正范围"))
    path = ROOT / "建筑/室外接地保留域.geojson"
    candidates = load(path)["features"]
    original = next(f for f in candidates if f["properties"]["part_id"].endswith("000038")
                    and f["properties"]["source_component"] == "site.stair.N/limestone")
    old_stair = original["geometry"]["coordinates"]
    outside = [old_stair[0]] if original["geometry"]["type"] == "Polygon" else [p[0] for p in old_stair]
    for i, ring in enumerate(outside):
        ax.add_patch(Polygon(ring, facecolor="#b3bfcc", edgecolor="#657689", lw=.9,
                             label="原北门主阶" if i == 0 else None))
    generated = memo["saved_low_nosings"]
    for i, line in enumerate(generated):
        x, y = np.asarray(line["world_xy_m"]).T
        ax.plot(x, y, color="#9b4c32", lw=1.45, label="保存弧阶前缘" if i == 0 else None)
    path = ROOT / "道路/道路原地表与冻结路网断面.json"
    way = next(f for f in load(path)["inventory"] if str(f["osm_id"]) == "way/1554041546")
    road_x, road_y = np.asarray(way["geometry_local"]["coordinates"]).T
    ax.plot(road_x, road_y, color="#496482", lw=2., label="北侧服务路中心")
    xy = np.asarray([r["world_xy_m"] for r in section])
    ax.plot(*xy.T, color="#151d2b", lw=1.4, linestyle=":", label="入口检查轴线")
    ax.set(xlim=(125, 142), ylim=(412.7, 426.0), aspect="equal",
           xlabel="V01 东 X（m）", ylabel="V01 北 Y（m）", title="同坐标平面")
    ax.annotate("北", xy=(141.1, 425.4), xytext=(141.1, 423.9), ha="center", va="center",
                arrowprops={"arrowstyle": "-|>", "color": "#25313b", "lw": 1.0})
    ax.legend(loc="lower left", fontsize=8, frameon=True, ncols=2)


def profile(ax, section):
    v = np.asarray([r["local_v_m"] for r in section])
    xy = np.asarray([r["world_xy_m"] for r in section])
    z = np.asarray([r["support"]["xyz_m"][2] for r in section])
    keep = (v > 20.19) & (v < 23.5)
    old = sample_old_surface(xy[keep])
    ax.plot(v[keep] - 15.22, old, color="#758496", lw=1.6, linestyle="--",
            label="修前 038 自带地表")
    steps = v < 21.56
    ax.plot(v[steps] - 15.22, z[steps], color="#a64e35", lw=2., drawstyle="steps-mid", label="修后保存支承")
    transition_x = [*v[~steps], 21.56, 21.56, v[steps][0]]
    transition_z = [*z[~steps], 10.325, 10.404, z[steps][0]]
    ax.plot(np.asarray(transition_x) - 15.22, transition_z, color="#a64e35", lw=2.)
    for x, y, label, offset in [
        (0., 12.235, "门槛 12.235", (.15, .17)),
        (20.41 - 15.22, 10.641, "狮座平台 10.641", (-2.60, -.13)),
        (21.60 - 15.22, 10.326, "低阶脚 10.325", (-1.40, -.29)),
        (24.28 - 15.22, 10.683, "北侧道路 10.68", (-2.08, .27)),
    ]:
        ax.annotate(label, xy=(x, y), xytext=(x + offset[0], y + offset[1]), fontsize=9,
                    arrowprops={"arrowstyle": "-", "lw": .8, "color": "#61707a"})
    ax.set(xlim=(-1.55, 9.43), ylim=(9.94, 12.62), xlabel="相对门槛的北向距离（m）",
           ylabel="项目显示标高（m）", title="入口轴向断面")
    ax.legend(loc="upper right", fontsize=9, frameon=True)


def main():
    cjk = Path("C:/Windows/Fonts/msyh.ttc")
    if cjk.exists():
        font_manager.fontManager.addfont(cjk)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=cjk).get_name()
    plt.rcParams.update({"axes.unicode_minus": False, "axes.edgecolor": "#9eabb5",
                         "axes.labelcolor": "#354752", "text.color": "#202c34"})
    memo = load(HERE / "独立保存复验.json")
    section = next(r["section_points"] for r in memo["routes"] if r["local_u_m"] == 0.)
    figure, axes = plt.subplots(1, 2, figsize=(12, 5.05), constrained_layout=True)
    figure.suptitle("577 岭南堂北入口弧阶与接地", fontsize=16, fontweight="bold")
    plan(axes[0], memo, section)
    profile(axes[1], section)
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(color="#e3e8eb", lw=.65)
        ax.tick_params(color="#9eabb5", labelcolor="#354752", labelsize=9)
    figure.savefig(HERE / "同坐标平面与轴剖.png", dpi=180, facecolor="white")


if __name__ == "__main__":
    main()

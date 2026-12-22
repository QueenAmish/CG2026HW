"""Draw survey plan and support sections from the before/after mesh controls."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
import numpy as np
from shapely.geometry import shape
from shapely.ops import substring

from 预审道路网 import FROZEN, HERE, read


COLOR_PLAN = "#295c55"
COLOR_DIFFERENCE = "#9e563e"
COLOR_REFERENCE = "#859392"


def run():
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    package = read(HERE / "道路白模补件.json.gz")
    frozen = read(FROZEN)
    roads = {row["osm_id"]: shape(row["geometry_local"]) for row in frozen["roads"]}
    fig, panels = plt.subplots(2, 2, figsize=(12, 8), layout="constrained",
                               gridspec_kw={"width_ratios": [1.10, 1.]})
    fig.patch.set_facecolor("#f6f7f3")
    fig.suptitle("R17 南校园道路补件 · 平面与支承剖面", fontweight="bold", fontsize=18)
    for (plan, section), repair in zip(panels, package["repairs"], strict=True):
        way = roads[repair["way_id"]]
        center = substring(way, repair["station_bounds_m"][0]-4, repair["station_bounds_m"][1]+4)
        extent = center.buffer(repair["width_m"]/2, cap_style="flat")
        for road in roads.values():
            near = road.intersection(extent.buffer(3.))
            for part in (list(near.geoms) if hasattr(near, "geoms") else [near]):
                if part.geom_type == "LineString" and not part.is_empty:
                    plan.plot(*part.xy, color=COLOR_REFERENCE, ls="--", lw=.8, zorder=2)
        plan.fill(*extent.exterior.xy, color="#dfe5dd", ec="#869b91", lw=.6)
        for geom in repair["domains"]:
            plan.fill(*shape(geom).exterior.xy, color=COLOR_PLAN, lw=0)
        checks = np.asarray(repair["checks"])
        plan.scatter(checks[:, 0], checks[:, 1], s=4, marker="o", color=COLOR_DIFFERENCE, zorder=3)
        plan.set_title(repair["name"], loc="left", fontsize=11, fontweight="bold")
        plan.set_aspect("equal", adjustable="datalim")
        plan.margins(.14)
        plan.set_xlabel("V01 X 东 (m)")
        plan.set_ylabel("V01 Y 北 (m)")
        plan.legend(handles=[Line2D([], [], color=COLOR_PLAN, lw=5, label="可编辑补件投影"),
                             Line2D([], [], lw=0, marker="o", markersize=4, color=COLOR_DIFFERENCE, label="承托点")],
                    loc="upper left", frameon=False, fontsize=8)
        offset = (checks[:, 3] - checks[:, 2]) * 1000
        track = np.asarray([way.project(shape({"type": "Point", "coordinates": xy})) for xy in checks[:, :2]])
        start = repair["station_bounds_m"][0]
        section.axhline(30, lw=1, ls="--", color=COLOR_REFERENCE, label="承托差检验上限")
        section.axhline(0, lw=.8, color="#a6aca4")
        section.scatter(track-start, offset, s=13, color=COLOR_DIFFERENCE, label="补面顶高出原承托")
        section.set_title(f"承托点 {len(checks)}，高差 {offset.min():.2f}–{offset.max():.2f} mm",
                          loc="left", fontsize=11, fontweight="bold")
        section.set_ylim(-2, 35)
        section.set_xlabel(f"沿原 OSM 中线距离 (m)，零点为 s{start:.2f}")
        section.set_ylabel("相对保存基线 (mm)")
        section.grid(axis="y", color="#e0e5de", lw=.7)
        section.legend(loc="upper right", frameon=False, fontsize=8)
        for panel in (plan, section):
            panel.spines[["top", "right"]].set_visible(False)
    fig.savefig(HERE / "道路白模补件平剖图.png", dpi=156)


if __name__ == "__main__":
    run()

"""Draw the candidate and source shore on one registered longitudinal section."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely.geometry import Point, shape

from 预审道路网 import FROZEN, HERE, TIN, read
from survey import TiledTin


def run():
    proof = json.loads((HERE / "R17道路白模保存版回读.json").read_text(encoding="utf-8"))["bridge_candidate"]
    pkg = read(HERE / "园西湖桥白模补件.json.gz")
    line = shape(next(row["geometry_local"] for row in read(FROZEN)["roads"] if row["osm_id"] == pkg["source_osm_way"]))
    start, end = (np.array(xy) for xy in line.coords)
    tangent = (end-start) / line.length
    distance = np.linspace(0., line.length, 251)
    xy = start + distance[:, None]*tangent
    terrain = TiledTin(TIN).sample(xy, full=True)
    body = np.array(pkg["repairs"][0]["vertices"])
    body = body[:len(body)//2]
    s = (body[:, :2] - start) @ tangent
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    fig, (section, base) = plt.subplots(2, 1, figsize=(11, 6.6), layout="constrained",
                                         gridspec_kw={"height_ratios": [1.95, 1.]})
    fig.set_facecolor("#f6f7f3")
    fig.suptitle("园西湖 · 石拱桥候选白模纵剖", fontweight="bold", fontsize=16)
    section.fill(s, body[:,2], color="#c4b5a0", ec="#655344", lw=1.1, label="三跨推定石桥剖面")
    section.plot(distance, terrain["dry_z"], color="#536849", lw=1.65, label="R09 实际干岸")
    section.plot(distance, terrain["water_z"], color="#387b89", lw=1.65, label="R09 显示水位")
    for i, (a,b,_) in enumerate(pkg["spans_m"], 1):
        section.annotate(f"推定拱跨 {i}", ((a+b)/2,pkg["water_level_m"]+.30), ha="center", fontsize=9)
    section.set_ylabel("EGM2008 项目显示高程 (m)")
    section.set_xlim(0, line.length)
    section.set_ylim(12.12,14.78)
    section.text(.5,14.44,"东北侧上桥踏步",fontsize=9)
    section.text(line.length-.6,14.44,"西南侧下桥踏步",ha="right",fontsize=9)
    section.legend(loc="lower center", ncols=3, frameon=False, fontsize=9)
    checked = proof["abutments"]
    support_s = [line.project(Point(row["xy_m"])) for row in checked]
    embed = [row["embedded_m"] for row in checked]
    base.scatter(support_s, embed, s=17, color="#9e563e", zorder=3)
    a,b=pkg["showing_water_stations_m"]
    base.axvspan(a, b, facecolor="#dce8e9", zorder=0, label="既有显示湿侧 · 未测湖底")
    base.axhline(0, color="#859392", lw=.8)
    base.set_xlim(0, line.length)
    base.set_ylabel("干岸桥台底入地 (m)")
    base.set_xlabel("沿冻结中心线的距离 (m)，零点为东北端")
    base.legend(loc="upper center",frameon=False,fontsize=9)
    for axes in (section,base):
        axes.spines[["top","right"]].set_visible(False)
        axes.grid(axis="y", color="#e3e5de", lw=.6)
    fig.savefig(HERE / "园西湖桥白模纵剖.png", dpi=166)


if __name__ == "__main__":
    run()

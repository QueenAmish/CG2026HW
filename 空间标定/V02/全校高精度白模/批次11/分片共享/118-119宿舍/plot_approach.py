"""Plot the frozen and design display surfaces on each entry centerline."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt


HERE=Path(__file__).resolve().parent
BATCH=HERE.parents[1]


def plot(building):
    with gzip.open(building/"site_display.json.gz","rt",encoding="utf-8") as stream:
        site=json.load(stream)
    model=json.loads((building/"model.json").read_text(encoding="utf-8"))
    entry=site["entry"]
    distance,native,design=zip(*entry["section"])
    floor=site["floor_z_m"]
    start,pitch,rise=entry["wall_to_top_platform_end_m"],entry["stair_tread_m"],entry["step_rise_m"]
    marks=[-.8,start,*[start+i*pitch for i in range(1,entry["steps"]+1)]]
    stair=[floor,*[floor-i*rise for i in range(entry["steps"]+1)]]
    limit=entry["shoulder_edge_distance_m"]
    fig,axes=plt.subplots(figsize=(10.2,4.0),layout="constrained")
    axes.plot(distance,native,label="冻结地形",color="#68727b",linestyle="--",linewidth=2.1)
    axes.plot(distance,design,label="显示地形与铺地",color="#24695f",linewidth=2.25)
    axes.step(marks,stair,where="post",label="平台及实体台阶",color="#9b462e",linewidth=2.35)
    axes.axvline(0,color="#a6a6a6",linewidth=1.)
    axes.axvline(limit,color="#b2b2b2",dash_capstyle="round",linestyle=":",linewidth=1.3)
    lo,hi=min(min(native),min(design)),max(floor,max(native))
    axes.set_ylim(lo-.08,hi+.16)
    axes.text(.035,hi+.095,"外墙",color="#444444",verticalalignment="center")
    axes.text(limit-.02,hi+.095,"道路保护边界",color="#444444",horizontalalignment="right",verticalalignment="center")
    axes.set_title(model["display_name"]+"入口纵剖面",loc="left",fontsize=16,pad=12)
    axes.set_xlabel("距成品墙的水平距离 (m)")
    axes.set_ylabel("显示高程 (m)")
    axes.grid(axis="y",color="#dedede",linewidth=.6)
    axes.legend(loc="lower center",bbox_to_anchor=(.66,-.34),ncol=3,frameon=False)
    axes.spines[["top","right"]].set_visible(False)
    fig.savefig(building/"入口场地剖面.png",dpi=175)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("buildings",nargs="*",type=Path)
    args=parser.parse_args()
    plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei","DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"]=False
    for root in args.buildings or (BATCH/"000063_南校园建筑 063",BATCH/"000029_南校园建筑 029"):
        plot(root)

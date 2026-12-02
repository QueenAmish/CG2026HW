"""Visual sheets for the reference-constrained Grant Hall prototype."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
PAPER, INK, SOFT = "#f6f6f0", "#20322e", "#556964"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def board(dimensions, title, subtitle):
    fig = plt.figure(figsize=dimensions, facecolor=PAPER)
    fig.text(.059,.956,title,color=INK,fontsize=23,weight="bold",va="top")
    fig.text(.06,.886,subtitle,color=SOFT,fontsize=10.5,va="top")
    return fig


def image(fig, axes, file):
    ax = fig.add_axes(axes)
    ax.imshow(plt.imread(file), interpolation="none")
    ax.axis("off")


def compare(folder):
    figs = board((14.5,7.4),"格兰堂 · 外立面与二楼门厅","以 2024 年开馆后的外观与门厅照片为参照，统一校园坐标与入口。")
    specs = [(.053,"outside","南立面 · 踏跺、五拱券和钟楼"),(.519,"foyer","二楼 · 入口轴线与双侧净空")]
    for x, key, caption in specs:
        figs.text(x,.785,caption,color=INK,weight="bold",fontsize=12)
        image(figs,[x,.137,.428,.607],folder/"Blender原图"/f"{key}.png")
    figs.text(.057,.063,"尺寸为可替换的试显参数。左侧蓝灰展厅是连接测试空间。",fontsize=9.6,color=SOFT)
    figs.savefig(folder/"外立面与门厅试制.png",dpi=155,facecolor=PAPER)
    plt.close(figs)


def route_sheet(folder):
    f = read(folder/"几何证据与试显量.json")
    p = read(folder/"首段体验线路.json")
    c = read(folder/"试制参数.json")
    fig = board((14.4,8.5),"从室外走进格兰堂","首段路线与取证范围　｜　当前图示为 Blender 试制几何")
    ax = fig.add_axes([.072,.14,.38,.66],facecolor="white")
    w,d = f["source_R001_axis_extents_m"]
    ax.add_patch(Rectangle((-w/2,0),w,d,edgecolor="#7c8b83",facecolor="#f1f0e8",lw=1.3))
    steps=shape(f["trial_stair_outline_local"])
    xv,yv=steps.exterior.xy
    ax.fill(xv,yv,facecolor="#dbd7c6",edgecolor="#998d69")
    foyer_width=c["foyer_width_m_provisional"]
    ax.add_patch(Rectangle((-foyer_width/2,1.55),foyer_width,c["foyer_depth_m_provisional"],
                           facecolor="#dfe4cd",edgecolor="#78905f",lw=1.15))
    ux,uy=shape(f["first_gallery_candidate_plan"]).exterior.xy
    ax.fill(ux,uy,facecolor="#d3e2e6",edgecolor="#71919e",ls="--",lw=1.3)
    uv=np.asarray([q["local_uvH"][:2] for q in p])
    limit=next(i for i,q in enumerate(p) if q["segment"]=="illustrative_first_gallery_connection")
    ax.plot(*uv[:limit+1].T,color="#376e65",lw=2.05,zorder=3)
    ax.plot(*uv[limit-1:].T,color="#476786",lw=2.0,ls="--",zorder=3)
    ax.annotate("",xy=uv[15],xytext=uv[9],arrowprops={"arrowstyle":"-|>","color":"#376e65","lw":1.5})
    for x,y,text in [(-1.5,-10.0,"步道试显"),(5.7,-2.7,"踏跺"),(3.06,3.35,"二楼门厅"),(-6.8,12.4,"推定首展厅")]:
        ax.text(x,y,text,fontsize=9,color=INK,ha="center",
                bbox={"boxstyle":"round,pad=.2","fc":"#f6f6f1","ec":"none","alpha":.8})
    ax.set(xlim=(-21,21),ylim=(-14,20),aspect="equal",xlabel="立面方向（m）",ylabel="向楼内方向（m）")
    ax.tick_params(labelsize=8,color=SOFT)
    for side in ax.spines.values():
        side.set_color("#b9c2b9")
    fig.text(.493,.792,"二楼剖开 · 同一份试模",fontsize=12,color=INK,weight="bold")
    image(fig,[.490,.173,.465,.588],folder/"Blender原图/cutaway.png")
    fig.text(.070,.061,"实线为照片支持的进馆关系。虚线连接和蓝灰区域标示室内推定。图上米值为试显尺寸。",
             fontsize=9.5,color=SOFT)
    fig.savefig(folder/"首段动线与取证范围.png",dpi=155,facecolor=PAPER)
    plt.close(fig)


def draw(folder):
    plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","Noto Sans CJK SC","DejaVu Sans"],"axes.unicode_minus":False})
    compare(folder)
    route_sheet(folder)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE)
    draw(parser.parse_args().output)

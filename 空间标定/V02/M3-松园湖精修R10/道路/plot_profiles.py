"""Plot transverse gradients and representative sections from the saved road receipt."""

import json
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
import numpy as np


ROOT=Path(__file__).resolve().parent
OLD="#ad6c45"
NEW="#236876"
TEXT="#253b3e"
SECOND="#5e7070"
EDGE="#d3d9d0"
PAPER="#f6f7f1"


def font():
    candidate=Path("C:/Windows/Fonts/msyh.ttc")
    if candidate.exists():
        fontManager.addfont(candidate)
        return FontProperties(fname=candidate).get_name()
    return "sans-serif"


def format_axis(axis):
    for name in ("top","right"):
        axis.spines[name].set_visible(False)
    for name in ("left","bottom"):
        axis.spines[name].set_color(EDGE)
    axis.tick_params(length=3,width=.7,labelsize=9)
    axis.grid(axis="y",color=EDGE,linewidth=.6,alpha=.7)
    axis.set_axisbelow(True)


def main():
    mpl.rcParams.update({"font.family":font(),"axes.unicode_minus":False,"axes.labelcolor":SECOND,
                         "text.color":TEXT,"xtick.color":SECOND,"ytick.color":SECOND,
                         "figure.facecolor":PAPER,"axes.facecolor":PAPER})
    report=json.loads((ROOT/"道路保存复核.json").read_text(encoding="utf-8"))
    rows=report["road_revision"]["estimated_outline_walks"]
    fig,grid=plt.subplots(nrows=3,ncols=2,figsize=(13,9.6),gridspec_kw={"width_ratios":[1.48,1.]})
    fig.subplots_adjust(left=.09,right=.96,bottom=.08,top=.846,hspace=.80,wspace=.35)
    fig.text(.069,.952,"松园路与松涛园连接路",weight="bold",fontsize=27)
    fig.text(.070,.914,"显示调坡前后复核  ·  等距中心桩与横断面",fontsize=13,color=SECOND)
    before_line=mpl.lines.Line2D([0],[0],color=OLD,ls=(0,(4,3)),lw=2,label="调坡前")
    after_line=mpl.lines.Line2D([0],[0],color=NEW,lw=2.4,label="调坡后")
    fig.legend(handles=[before_line,after_line],loc="upper right",bbox_to_anchor=(.962,.951),
               ncols=2,frameon=False,fontsize=10)
    for (left,right),row in zip(grid,rows,strict=True):
        b,a=(np.array(row[f"profiles_{state}"]) for state in ("before","after"))
        width=row["display_width_m"]
        cross0=np.abs(b[:,6]-b[:,4])*100/(.76*width)
        cross1=np.abs(a[:,6]-a[:,4])*100/(.76*width)
        max_i=int(np.argmax(cross0))
        selected=float(b[max_i,0])
        left.set_title(f"{row['road']}  ·  横坡峰值 {cross0.max():.1f}% → {cross1.max():.1f}%",loc="left",pad=10,fontsize=12,weight="bold")
        left.plot(b[:,0],cross0,color=OLD,lw=1.55,ls=(0,(4,3)))
        left.plot(a[:,0],cross1,color=NEW,lw=2.15)
        left.axvline(selected,color=EDGE,linewidth=1.0)
        left.scatter([selected],[cross1[max_i]],s=22,color=NEW,zorder=4)
        left.set(xlim=(b[0,0],b[-1,0]),ylim=(-.5,33),ylabel="绝对横坡 / %",xlabel="冻结中心线桩距 / m")

        offs=width*np.array([-.5,-.38,0.,.38,.5])
        right.set_title(f"桩 {selected:.1f} m  ·  高横坡处横断面",loc="left",pad=10,fontsize=12,weight="bold")
        right.plot(offs,b[max_i,3:],color=OLD,lw=1.55,ls=(0,(4,3)),marker="o",markersize=3.)
        right.plot(offs,a[max_i,3:],color=NEW,lw=2.15,marker="o",markersize=3.)
        right.axvline(0,color=EDGE,linewidth=.8)
        right.set(xlim=(-width*.54,width*.54),ylabel="显示高程 / m",xlabel="距道路中心线 / m（右负左正）")
        for axis in (left,right):
            format_axis(axis)
    fig.text(.07,.025,"桩距约 0.65 m。横坡取中心两侧各 38% 路幅处，以 V01 坐标和 EGM2008 显示高程回读。",
             fontsize=9,color=SECOND)
    fig.savefig(ROOT/"道路横断面对照.png",dpi=149)


if __name__=="__main__":
    main()

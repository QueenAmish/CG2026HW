"""Draw the archived world mesh intersections as a small publication-ready section plate."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from pathlib import Path

from north_common import HERE, read


PALETTE={"机动车铺面":"#995322","机动车箱涵":"#5a4e48","慢行铺面（地下）":"#397b78","慢行铺面（明段）":"#397b78",
         "北门广场承托":"#8e7955","实体花岗岩铺石":"#695c44","滨江步道":"#41675e","江岸墙体":"#252832",
         "江岸压顶":"#5a4e48","珠江水面":"#456997","上盖公共地表":"#849277","岸边步行铺面":"#476e63"}


def section(ax,record,start,end,title):
    for label,segments in record["section_segments_YZ_m"].items():
        if not any(max(a[0],b[0])>start and min(a[0],b[0])<end for a,b in segments):
            continue
        width=2.8 if label=="珠江水面" else 1.5 if label=="实体花岗岩铺石" else 1.2
        display=label if label in PALETTE else "原 R17 实地支承"
        line=LineCollection(segments,colors=[PALETTE.get(label,"#869883")],linewidths=width,label=display)
        ax.add_collection(line)
    ax.set_xlim(start,end)
    ax.set_ylim(-5.6,4.5)
    ax.set_title(title,loc="left",size=12,pad=8)
    ax.set_xlabel("北坐标 Y (m)")
    ax.set_ylabel("显示高程 Z (m)")
    ax.grid(alpha=.2)
    for s in ("top","right"):
        ax.spines[s].set_visible(False)
    handles,labels=ax.get_legend_handles_labels()
    unique=dict(zip(labels,handles))
    ax.legend(unique.values(),unique.keys(),loc="lower right",ncols=2,fontsize=6.7,framealpha=.88)


def run():
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        plt.rcParams["font.family"]=FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    data=read(HERE/"保存网格滨江实际剖面.json")
    fig,axes=plt.subplots(2,2,figsize=(9.2,5.9),width_ratios=(1.02,.98),height_ratios=(1,1),layout="constrained")
    section(axes[0,0],data["covered"],640,676,"X 181.45 m  北门上盖与下穿")
    section(axes[0,1],data["covered"],707,764,"X 181.45 m  牌坊广场至珠江")
    section(axes[1,0],data["open_east"],640,676,"X 239.75 m  箱涵外明机动车段")
    section(axes[1,1],data["open_east"],707,788,"X 239.75 m  东侧步道及岸墙")
    path=HERE/"复核图"/"北门保存网格剖面.png"
    fig.savefig(path,dpi=108,facecolor="#f8f9f7")


if __name__=="__main__":
    run()

"""Plot exact intersections with the final Blender world meshes."""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties

from song_common import HERE, read


PALETTE={"现地接合承托":"#809276","实体亭台":"#57564c","亭台湿脚":"#714e40","水下原湖床":"#8f806a","原步带":"#715d3b",
         "接回半阶":"#ac523d","临水廊柱":"#944e39","原岸线基座":"#635759","广场实体板":"#574c4b", "西端雨箅":"#686976",
         "标高 8.63832 m":"#49789b"}
WINDOWS={"亭台穿湖":(7.2,11.1),"湖岸半阶":(8.48,9.19),"善思堂临水柱脚":(7.55,14.1),"广场坡向":(8.45,12.0)}


def main():
    source=Path("C:/Windows/Fonts/msyh.ttc")
    if source.is_file():
        plt.rcParams["font.family"]=FontProperties(fname=source).get_name()
    data=read(HERE/"保存版分层剖面.json")
    fig,axis=plt.subplots(2,2,figsize=(9.4,5.8),layout="constrained")
    for ax,(title,record) in zip(axis.flat,data.items(),strict=True):
        for kind,segments in record["segments"].items():
            if not segments:
                continue
            line=LineCollection(segments,colors=[PALETTE[kind]],label=kind,linewidths=1.2)
            if kind.startswith("标高"):
                line.set_linestyle("dashed")
            ax.add_collection(line)
        ax.set_title(f"{title}   {record['axis']} {record['fixed_m']:.3f} m",loc="left",size=11)
        ax.set_xlim(*record["distances_m"])
        ax.set_ylim(*WINDOWS[title])
        ax.set_xlabel(("X" if record["axis"]=="Y" else "Y")+" (m)")
        ax.set_ylabel("显示高程 Z (m)")
        ax.grid(alpha=.20)
        ax.spines[["top","right"]].set_visible(False)
        ax.legend(loc="upper right" if title=="善思堂临水柱脚" else "lower right",ncols=2,fontsize=6.6,framealpha=.84)
    out=HERE/"复核图"
    out.mkdir(exist_ok=True)
    fig.savefig(out/"松园湖与北广场实网格剖面.png",dpi=104,facecolor="#fbfaf5")


if __name__=="__main__":
    main()

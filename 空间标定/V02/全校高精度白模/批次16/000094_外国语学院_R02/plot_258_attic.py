"""Show the measured old and new top-floor axes on same-camera Blender renders."""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager


ROOT=Path(__file__).resolve().parent
FONT=Path("C:/Windows/Fonts/msyh.ttc")
if FONT.is_file():
    fontManager.addfont(FONT)
    plt.rcParams["font.family"]=FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"]=False


def drawing():
    report=json.loads((ROOT/"258顶层柱网回读.json").read_text(encoding="utf8"))
    input_data=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    outline=input_data["frozen_plan"]["coordinates"][0]
    length=math.dist(outline[0],outline[3])
    xmid,zmid=length*.5,34.33
    wide=56.8
    rows=report["pair_and_contact_checks"]
    views=[
        (ROOT/"visual_comparison"/"attic_front.png","R01｜顶层短柱组按独立间距排列",
         report["R01_upper_pair_axes_m"],"#a35640"),
        (ROOT/"visual"/"attic_front.png","R02｜六组短双柱中心逐一对正下方窗间墩",
         [row["upper_axis_m"] for row in rows],"#0f6476"),
    ]
    fig,axes=plt.subplots(2,1,figsize=(14.0,6.4),sharex=True)
    fig.suptitle("258 栋西立面顶层柱轴｜相同模型坐标与相机",ha="left",x=.073,y=.963,fontsize=16)
    for ax,(file,title,upper,color) in zip(axes,views):
        img=plt.imread(file)
        high=wide*img.shape[0]/img.shape[1]
        ax.imshow(img,extent=(xmid-wide*.5,xmid+wide*.5,zmid-high*.5,zmid+high*.5),
                  aspect="auto")
        ax.set(xlim=(-.5,length+.5),ylim=(30.4,38.65),yticks=[])
        ax.set_title(title,loc="left",fontsize=12,pad=9)
        for q in rows:
            x=q["lower_pier_axis_m"]
            ax.vlines(x,30.70,37.0,linestyles=(0,(3.6,2.9)),colors="#116279",
                      linewidth=.77 if file.parent.name=="visual_comparison" else 1.34,alpha=.83)
        for x in upper:
            ax.scatter(x,36.45,s=25,facecolors=color,edgecolors="white",linewidths=.65,zorder=4)
        for side in ax.spines.values():
            side.set_color("#c4c9c8")
    axes[-1].set_xlabel("沿西墙从北向南（m）",fontsize=10)
    fig.text(.072,.04,"蓝色虚线来自下方原有窗间墩轴。圆点为各保存网格的顶层双柱组中心。",fontsize=10)
    fig.subplots_adjust(left=.072,right=.969,bottom=.127,top=.850,hspace=.32)
    fig.savefig(ROOT/"258最高层轴线对照.png",dpi=145)
    plt.close(fig)


if __name__=="__main__":
    drawing()


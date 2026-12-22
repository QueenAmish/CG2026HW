"""Draw frozen/current footprints, adopted six-storey profile and ground sections."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.patches import Polygon, Rectangle

from data_258 import HEIGHTS, INPUT, LOBBY, MAIN_Y, PLAN, ROOT, ROOF, WIDTH, local

FONT=Path("C:/Windows/Fonts/msyh.ttc")
if FONT.is_file():
    fontManager.addfont(FONT)
    plt.rcParams["font.family"]=FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"]=False
blue="#17657a"
muted="#737673"
orange="#a25f36"


def drawing():
    site=json.loads((ROOT/"场地剖面与挖填.json").read_text(encoding="utf8"))
    figure,axes=plt.subplots(2,2,figsize=(12.7,8.25),
                  gridspec_kw={"width_ratios":(1.26,1.),"height_ratios":(1.08,1.)})
    figure.suptitle("258 外国语学院｜冻结平面、显示方案与接地",fontsize=18,x=.07,y=.97,ha="left")
    ground=axes[0,0]
    for entry in INPUT["nearby_buildings"]:
        neighbors=[local(*p) for p in entry["shape"]["coordinates"][0]]
        ground.add_patch(Polygon(neighbors,closed=True,facecolor="#e6e7e3",edgecolor="#afafa9",lw=.8))
        center=[sum(p[i] for p in neighbors[:-1])/(len(neighbors)-1) for i in range(2)]
        ground.text(*center,entry["part_id"][-3:],color=muted,ha="center",va="center",fontsize=8,clip_on=True)
    for road in INPUT["nearby_roads"]:
        line=[local(*p) for p in road["geometry_local"]["coordinates"]]
        ground.plot(*zip(*line),lw=2.2,color="#a8aca6",solid_capstyle="round")
    frozen=[local(*p) for p in INPUT["frozen_plan"]["coordinates"][0]]
    ground.plot(*zip(*[ *PLAN, PLAN[0] ]),color=blue,lw=2.8,label="保存版主体墙线")
    ground.plot(*zip(*frozen),color=orange,lw=1.25,ls="--",label="冻结平面")
    x0,x1,y0,y1=LOBBY
    ground.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fc="#dceaea",ec=blue,lw=.8))
    ground.text((x0+x1)/2,MAIN_Y,"采光顶",ha="center",va="center",color=blue,fontsize=9)
    ground.add_patch(Rectangle((-3.06,MAIN_Y-5.525),3.06,11.05,
                               fc="#f2e4d9",ec=orange,lw=.8))
    ground.annotate("逸仙路至西正门",xy=(-3.2,MAIN_Y),xytext=(-35,39),
                    arrowprops={"arrowstyle":"->","color":orange},color=orange,fontsize=8.5)
    ground.annotate("北",xy=(-35,89),xytext=(-33,80),ha="center",fontsize=8,
                    arrowprops={"arrowstyle":"-|>","color":muted},color=muted)
    ground.set(xlim=(-39,101),ylim=(-31,103),xlabel="楼体局部 X（m）",ylabel="楼体局部 Y（m）",
               title="主体墙线原位叠合与场地")
    ground.set_aspect("equal")
    ground.legend(loc="lower right",frameon=False,fontsize=8)
    deck=axes[0,1]
    prev=INPUT["display_roof_z_m"]
    deck.add_patch(Rectangle((0,HEIGHTS[0]),WIDTH,ROOF-HEIGHTS[0],fc="#f4f9f8",ec=blue,lw=1.5))
    for i,z in enumerate(HEIGHTS):
        deck.hlines(z,0,WIDTH,colors=blue,linewidth=.81)
        deck.text(WIDTH+.68,z,f"{i+1}F　{z:.2f}",color=blue,fontsize=8,va="center")
    deck.plot((0,WIDTH),(prev,prev),ls="--",color=orange,lw=1.8)
    deck.text(1.2,prev-.35,f"冻结显示顶 {prev:.3f} m",color=orange,va="top",fontsize=8)
    deck.text(1.2,ROOF-.27,f"白模平屋面 {ROOF:.2f} m",color=blue,va="top",fontsize=9)
    deck.annotate("西门台阶与门廊",xy=(-1.8,16.2),xytext=(0,12.9),
                  arrowprops={"arrowstyle":"->","color":muted},color=muted,fontsize=8)
    deck.plot((-3.0,0,0),[15.39,15.39,15.66],color=muted,lw=1.2)
    deck.set(xlim=(-5,WIDTH+7.2),ylim=(12,39.4),title="工程显示高程对照",
             xlabel="楼体局部 X（m）",ylabel="EGM2008 显示高程（m）")
    for ax,data,t,column in zip(axes[1],site["sections"],
                                ("逸仙路至门厅轴","东墙南北向场地"),(0,1)):
        stations=data["rows"]
        xs=[row["local_xy_m"][column] for row in stations]
        standard=[row["frozen_z_m"] for row in stations]
        altered=[row["display_z_m"] for row in stations]
        ax.plot(xs,standard,ls="--",marker="o",markersize=3,color=orange,label="冻结地形")
        ax.plot(xs,altered,marker="s",markersize=3,color=blue,label="显示地形")
        ax.set(title=t,xlabel=f"楼体局部 {'X' if column==0 else 'Y'}（m）",
               ylabel="地形显示高程（m）")
        ax.legend(loc="best",frameon=False,fontsize=8)
    for ax in axes.flat:
        ax.grid(alpha=.22)
        ax.spines[["top","right"]].set_visible(False)
        ax.tick_params(labelsize=8)
    figure.tight_layout(rect=(.02,.027,.99,.94),pad=1.6)
    figure.savefig(ROOT/"258同坐标轮廓与场地.png",dpi=150)
    plt.close(figure)


if __name__=="__main__":
    drawing()


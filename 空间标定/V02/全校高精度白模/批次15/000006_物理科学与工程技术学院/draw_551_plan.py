"""Make the coordinate and site overlay from the frozen input and saved-file measurements."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import fontManager, FontProperties
from matplotlib.patches import Polygon

from data_551 import CAMPUS, MAIN_PLAN, PLAN, MAIN_ENTRY, NORTH_ENTRY, ROOT, local


def load(name):
    return json.loads((ROOT/name).read_text(encoding="utf8"))


def main():
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        fontManager.addfont(str(font))
        plt.rcParams["font.family"]=FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    mesh=load("551保存网格专项.json")
    site=load("场地采样与挖填.json")
    colors={"sea":"#196464","ground":"#76694f","navy":"#28465b","shell":"#e8eff1","gold":"#a37139","ink":"#172737"}
    fig,(plan,prof)=plt.subplots(2,1,figsize=(12,9),gridspec_kw={"height_ratios":[1.45,1]})
    fig.patch.set_facecolor("#f7f8f5")
    fig.suptitle("551 栋物理学系楼 · 同坐标轮廓与接地",color=colors["ink"],x=.08,y=.974,ha="left",
                 fontsize=21,fontweight="bold")
    for ax in (plan,prof):
        ax.set_facecolor("#f7f8f5")
        ax.grid(alpha=.16)
        ax.tick_params(colors=colors["ink"],labelsize=9)
        ax.spines[["top","right"]].set_visible(False)
    plan.set_title("首层冻结墙线、五层中段和南北通行",loc="left",fontsize=13,
                   color=colors["ink"],fontweight="bold")
    plan.set_aspect("equal")
    lng=PLAN+(PLAN[0],)
    px,py=zip(*lng)
    plan.fill(px,py,color=colors["shell"],zorder=2)
    plan.add_patch(Polygon(MAIN_PLAN,closed=True,facecolor="#cedcdd",
                           edgecolor=colors["sea"],linewidth=1.1,hatch="//",zorder=3))
    plan.plot(px,py,color="#405365",lw=3.5,zorder=4)
    plan.plot(px,py,color="#f0b874",lw=1.5,ls=(0,(3,4)),zorder=5,
              label="冻结轮廓与白模墙线重合")
    mapping={"way/301016541":"南侧校园道","way/301016538":"北侧校园道"}
    for route in CAMPUS["nearby_roads"]:
        pts=[local(*p) for p in route["geometry_local"]["coordinates"]]
        xx,yy=zip(*pts)
        plan.plot(xx,yy,color="#a1a9ad",zorder=1,linewidth=3)
        if route["osm_id"] in mapping and len(pts)>1:
            x,y=pts[1]
            if route["osm_id"]=="way/301016541":
                plan.annotate(mapping[route["osm_id"]],(28,-7.2),xytext=(1,-11),
                             arrowprops={"lw":1,"color":"#869298"} ,fontsize=9,color=colors["navy"])
    plan.plot([MAIN_ENTRY]*2,[-7.057,5.102],color=colors["sea"],linewidth=2.8,zorder=6)
    plan.plot([NORTH_ENTRY]*2,[26.33,39.20],color=colors["sea"],linewidth=2.8,zorder=6)
    plan.scatter([MAIN_ENTRY,NORTH_ENTRY],[5.10,26.33],color=colors["sea"],s=23,zorder=8)
    plan.text(19,-2.0,"南主入口",color=colors["sea"],fontsize=10)
    plan.text(24,34.8,"北入口",color=colors["sea"],fontsize=10)
    plan.text(2.6,10.7,"西翼 4F",color=colors["navy"],fontsize=10)
    plan.text(55.9,8.8,"东翼 4F",color=colors["navy"],fontsize=10)
    plan.text(27.9,14.3,"中段 5F",color=colors["ink"],fontsize=11,
              bbox={"fc":"#f7f8f5","ec":"none","pad":3})
    plan.plot([38.12,48.48],[-18.02,-18.25],color=colors["gold"],lw=3.3,solid_capstyle="round")
    plan.annotate("博物馆前景对照",xy=(43.4,-18.18),xytext=(53.0,-13.65),
                  arrowprops={"arrowstyle":"-","color":colors["gold"]},
                  fontsize=9,color=colors["gold"])
    plan.annotate("北",xy=(74.25,38.5),xytext=(75.9,31.3),fontsize=12,color=colors["ink"],
                  arrowprops={"arrowstyle":"-|>","color":colors["ink"],"lw":1.45})
    plan.plot([60,70],[-18.7,-18.7],color=colors["ink"],lw=1.9)
    plan.text(63,-17.9,"10 m",fontsize=8,color=colors["ink"])
    plan.axhline(12,color="#647c88",linewidth=.9,ls=":",zorder=7)
    plan.text(-5,12.75,"A",fontsize=9,color=colors["navy"])
    plan.text(68.5,12.75,"A′",fontsize=9,color=colors["navy"])
    plan.set(xlim=(-8.5,79),ylim=(-21.5,43.5),xlabel="沿建筑东西轴  m",ylabel="沿建筑南北轴  m")

    samples=next(line["samples"] for line in site["sections"] if line["id"]=="west-to-east")
    x=[r["xy_local_m"][0] for r in samples]
    prof.set_title("A—A′ 显示地形与体量标高对照",loc="left",fontsize=13,
                   color=colors["ink"],fontweight="bold")
    prof.plot(x,[r["frozen_z_m"] for r in samples],color=colors["ground"],
              ls="--",lw=1.6,label="冻结显示地面")
    prof.plot(x,[r["display_z_m"] for r in samples],color=colors["sea"],
              lw=1.8,label="显示地形采样")
    zw=mesh["upper_roof_surfaces_display_z_m"]["west_deck"]
    roof=mesh["upper_roof_surfaces_display_z_m"]["central_ridge_sample"]
    section=mesh["section_A_roof_xy_local_z_m"]["samples_x_z_m"]
    limits=section[0][0],section[-1][0]
    ground_y=[r["display_z_m"] for r in samples]
    bottom=list(zip(np.array(x),ground_y))
    bottom=[(float(s),float(t)) for s,t in bottom if limits[0]<s<limits[1]]
    bottom.insert(0,(limits[0],float(np.interp(limits[0],x,ground_y))))
    bottom.append((limits[1],float(np.interp(limits[1],x,ground_y))))
    shape=[*bottom,*reversed(section)]
    prof.add_patch(Polygon(shape,closed=True,facecolor=colors["shell"],edgecolor=colors["navy"],
                           linewidth=1.2,label="白模体量示意"))
    prof.hlines([16.44,19.92,23.40,26.88,30.36],
                [0,0,0,0,13.61],[65.68,65.68,65.68,65.68,52.54],color="#8997a2",linewidth=.63)
    old=CAMPUS["display_roof_z_m"]
    prof.hlines(old,0,65.68,color=colors["gold"],linewidth=1.5,ls="--",label="冻结体量顶")
    prof.text(31.5,roof+.66,f"主脊采样 {roof:.2f} m",color=colors["navy"],fontsize=9)
    prof.text(5,zw+.68,f"{zw:.2f} m  翼平顶",color=colors["navy"],fontsize=9)
    prof.text(5,old-1.25,f"{old:.2f} m  冻结体量顶",color=colors["gold"],fontsize=9)
    prof.set(xlim=(-8.5,79),ylim=(12.0,39.8),xlabel="局部东西距离  m",ylabel="项目显示高程  m")
    handles,labels=prof.get_legend_handles_labels()
    prof.legend(handles,labels,ncols=4,frameon=False,loc="upper right",bbox_to_anchor=(1.0,-.22),
                labelcolor=colors["ink"],fontsize=9)
    fig.text(.082,.03,"EPSG:32649 / V01。A—A′ 屋面线来自保存网格，文字另标主脊采样值。",
             color="#596778",fontsize=9)
    fig.subplots_adjust(left=.086,right=.972,top=.915,bottom=.115,hspace=.46)
    fig.savefig(ROOT/"551坐标配准与场地.png",dpi=166,facecolor=fig.get_facecolor())


if __name__=="__main__":
    main()

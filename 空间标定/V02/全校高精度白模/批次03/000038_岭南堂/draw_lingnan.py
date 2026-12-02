"""Draw the adjusted footprint, roof ring and both display-grade approaches."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle
import numpy as np

from lingnan_core import FLOORS, HERE, Hall, load


def draw():
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    hall=Hall()
    report=load(HERE/"平面高程与房间对照.json")
    model=load(HERE/"model.json")
    fig,axes=plt.subplots(1,3,figsize=(15.2,5.8),facecolor="#f7f6ee",
                           gridspec_kw={"width_ratios":[1.1,1,1]})
    ax=axes[0]
    from shapely.geometry import shape
    for road in hall.input["nearby_roads"]:
        path=hall.local(shape(road["geometry_local"]).coords)
        ax.plot(path[:,0],path[:,1],color="#abb0a0",lw=.9)
    for border,name,colour,dash in (
        (report["frozen_plan_xy"],"R001 工作轮廓","#2b4c43","--"),
        (report["model_footprint_xy"],"幕墙现状候选","#a35a43","-"),
    ):
        coordinates=hall.local(border)
        ax.plot(coordinates[:,0],coordinates[:,1],color=colour,linestyle=dash,lw=2,label=name)
    for r,c in ((14.23,"#98a89c"),(8.40,"#5c7880"),(4.85,"#8b7b95")):
        ax.add_patch(Circle((0,0),r,fill=False,edgecolor=c,linewidth=1.26))
    ax.plot([0,0],[-20.90,24.32],":",color="#556560",lw=1.2)
    ax.set_xlim(-29,28);ax.set_ylim(-27,28)
    ax.set_aspect("equal")
    ax.set_title("方形外围与圆形屋面",loc="left")
    ax.set_xlabel("建筑东西向（m）");ax.set_ylabel("建筑南北向（m）")
    ax.legend(loc="lower right",fontsize=8)
    for dest, key, title in zip(axes[1:],("north_ground_to_lobby","south_ground_to_lobby"),
                                ("北门石阶与方形前厅","南口候选台阶与接地"),strict=True):
        p=np.asarray(next(r["points"] for r in model["paths"] if r["id"]==key))
        loca=hall.local(p[:,:2])
        ground=[hall.field.z_mapping(v)[0] for v in loca]
        station=np.insert(np.cumsum(np.linalg.norm(np.diff(loca,axis=0),axis=1)),0,0)
        dest.plot(station,ground,"--",lw=1.55,color="#60786a",label="冻结显示地表")
        dest.plot(station,p[:,2],"o-",lw=1.62,markersize=3.5,color="#a35a43",label="保存模型的候选路线")
        dest.set_xlabel("接近入口的累计距离（m）");dest.set_ylabel("显示高程 Z（m）")
        dest.set_title(title,loc="left")
        dest.legend(loc="lower right",fontsize=8)
    for ax in axes:
        ax.set_facecolor("#f6f5ec")
        ax.grid(color="#d7d8cb",lw=.65)
    fig.subplots_adjust(left=.063,right=.98,top=.791,bottom=.19,wspace=.39)
    fig.text(.064,.93,"岭南堂 577 栋 · 外方内圆与双侧入口",fontsize=22,weight="bold",color="#233b36")
    fig.text(.066,.868,"位置沿用 V01 米制，圆冠、弧形入口和楼层标高根据照片与非测绘资料估算。",fontsize=11,color="#52665d")
    fig.text(.065,.079,"东、西低处及后门尺度有树冠遮挡。所有高程均为白模显示值。",fontsize=10,color="#52665d")
    fig.savefig(HERE/"平面叠合与双入口.png",dpi=147)


if __name__=="__main__":
    draw()

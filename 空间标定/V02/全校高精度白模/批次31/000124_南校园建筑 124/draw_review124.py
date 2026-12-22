"""Plot the saved outline and entrance section in the V01 metre datum."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
import numpy as np


ROOT=Path(__file__).resolve().parent
source=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
model=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
audit=json.loads((ROOT/"保存网格专项回读.json").read_text(encoding="utf8"))
font=Path("C:/Windows/Fonts/msyh.ttc")
if font.exists():
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.family"]=font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams["axes.unicode_minus"]=False

FIG="#f1f1ee"
TEXT="#2c3b37"
OLD="#536c75"
NEW="#a55d49"


def loop(rows):
    a=np.asarray(rows,dtype=float)
    return np.vstack((a,a[0]))


def to_local(xy):
    t=model["local_transform"]
    p=np.asarray(xy)-t["origin_xy_m"]
    return p@np.asarray([t["local_east_xy"],t["local_north_xy"]]).T


def draw():
    fig,(plan,section)=plt.subplots(1,2,figsize=(15.2,7.5),
                                   gridspec_kw={"width_ratios":[1.34,1]},facecolor=FIG)
    for ax in (plan,section):
        ax.set_facecolor(FIG)
        ax.tick_params(labelsize=9,colors=TEXT)
        for side in ("top","right"):
            ax.spines[side].set_visible(False)
        ax.grid(color="#d8ded9",lw=.7,zorder=0)
    bx=loop(audit["saved_slab_outline_world_xy"])
    old=loop(audit["frozen_outline_world_xy"])
    for building in source["nearby_buildings"]:
        p=np.array(building["shape"]["coordinates"][0])
        plan.fill(p[:,0],p[:,1],facecolor="#dcddd7",edgecolor="#c6cbc5",lw=.9,zorder=1)
    for row in source["nearby_roads"]:
        line=np.asarray(row["geometry_local"]["coordinates"])
        plan.plot(line[:,0],line[:,1],c="#849789",lw=1.6,alpha=.7,zorder=2)
    plan.fill(bx[:,0],bx[:,1],color="#e4d3c9",zorder=3)
    plan.plot(bx[:,0],bx[:,1],color=NEW,lw=2.3,label="保存版首层板边",zorder=4)
    plan.plot(old[:,0],old[:,1],color=OLD,lw=1.55,ls="--",label="冻结轮廓",zorder=5)
    for note,info in [("北向主门",model["entries"]["north"]),("东侧门",model["entries"]["east"])]:
        x,y,z=info["xyz"]
        plan.scatter([x],[y],c=NEW,edgecolor="white",s=54,zorder=8)
        plan.annotate(note,(x,y),(x+2.0,y+5.2),arrowprops={"arrowstyle":"-","color":NEW},color=TEXT)
    points=np.array([s["x_y"] for s in audit["site_checks"]])
    plan.scatter(points[:,0],points[:,1],s=5,c=OLD,alpha=.62,label="墙脚成对剖采",zorder=6)
    plan.text(120,-243,"中文堂",color=TEXT,fontsize=11)
    plan.text(132,-151,"279",color=TEXT,fontsize=10)
    plan.annotate("北",xy=(158,-163),xytext=(158,-172),ha="center",
                  arrowprops={"arrowstyle":"-|>","lw":1.5,"color":TEXT},color=TEXT)
    plan.set_xlim(86,164)
    plan.set_ylim(-250,-143)
    plan.set_aspect("equal",adjustable="box")
    plan.set_xlabel("V01 东向 X · m",color=TEXT)
    plan.set_ylabel("V01 北向 Y · m",color=TEXT)
    plan.legend(loc="lower left",frameon=False,labelcolor=TEXT,fontsize=10)
    plan.set_title("首层轮廓、门位与墙脚采样",loc="left",fontsize=15,color=TEXT,pad=14)

    path=next(x for x in model["paths"] if x["id"]=="campus-north-entry-L1")
    p=np.asarray(path["points"])
    base=to_local(p[:,:2])[:,1]
    y_home=to_local(model["entries"]["north"]["xyz"][:2])[1]
    y=base-y_home
    treads=np.array([0,12.88-y_home,13.22-y_home,13.56-y_home])
    heights=[model["levels"][0]["floor_z_m"],19.695,19.55,p[3,2]]
    finish=model["levels"][0]["floor_z_m"]
    section.step(treads,heights,where="post",lw=2.5,color=NEW)
    section.plot([-.86,0],[finish,finish],lw=2.5,color=NEW)
    section.plot(y[:4],p[:4,2],color="#768b77",lw=2.2,label="与 R19.3 道路接续")
    section.scatter(y[:-1],p[:-1,2],s=35,c=OLD,edgecolor=FIG,zorder=5,label="保存网格脚点")
    section.axvline(0,color=TEXT,ls=":",lw=1.)
    section.annotate("首层门槛 19.84 m",(-.04,finish),(-.82,20.025),color=TEXT,
                     arrowprops={"arrowstyle":"-","color":NEW})
    section.annotate(f"支路接点铺地  {p[0,2]:.3f} m",xy=(y[0],p[0,2]),xytext=(1.8,19.76),
                     arrowprops={"arrowstyle":"-","color":OLD},color=TEXT)
    section.set_ylim(19.24,20.18)
    section.set_xlim(-.91,3.95)
    section.set_xlabel("距北门外墙的水平距离 · m",color=TEXT)
    section.set_ylabel("EGM2008 项目显示高程 · m",color=TEXT)
    section.set_title("北入口阶梯纵剖",loc="left",fontsize=15,color=TEXT,pad=14)
    section.legend(loc="lower left",frameon=False,labelcolor=TEXT,fontsize=10)

    box=f"冻结轮廓面积 {audit['frozen_outline_area_m2']:.2f} m²    保存首层轮廓面积 {audit['saved_outline_area_m2']:.2f} m²"
    fig.suptitle("277 号校医院   同坐标叠合与北门接地",x=.105,y=.969,ha="left",fontsize=22,color=TEXT)
    fig.text(.11,.915,box,color=TEXT,fontsize=11)
    fig.subplots_adjust(left=.079,bottom=.105,right=.956,top=.839,wspace=.28)
    fig.savefig(ROOT/"visual"/"outline_and_entry_section.png",dpi=145,facecolor=FIG)
    plt.close(fig)


if __name__=="__main__":
    draw()

"""Plot model-coordinate footprint changes and saved 496/494 lane profiles."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon


ROOT=Path(__file__).resolve().parent
FONT=font_manager.FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"]=FONT.get_name()
plt.rcParams["axes.unicode_minus"]=False
INK="#243538"
WALL="#8e5b4d"
NEIGHBOR="#467180"
GROUND="#4d7857"
DEEP="#815a27"


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def base(ax):
    ax.grid(alpha=.20)
    ax.set_axisbelow(True)
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(colors=INK,labelsize=8)


def plan(campus,design):
    frame=design["local_frame"]
    u,v,o=frame["u_unit"],frame["v_unit"],frame["origin_xy_m"]

    def world(path):
        return [[o[j]+a*u[j]+b*v[j] for j in range(2)] for a,b in path]

    fig,ax=plt.subplots(figsize=(9.4,7.3),constrained_layout=True)
    ax.set_title("496 栋学一食堂 · 一层墙身与冻结轮廓",fontproperties=FONT,
                 fontsize=18,loc="left",color=INK,pad=12)
    ax.set_facecolor("#f5f4ef")
    for item in campus["nearby_buildings"]:
        for ring in item["shape"]["coordinates"]:
            ax.add_patch(Polygon(ring,facecolor="#e2e1db",edgecolor="#afaea6",lw=1.05))
    for row in campus["nearby_roads"]:
        xs,ys=zip(*row["geometry_local"]["coordinates"])
        ax.plot(xs,ys,color=GROUND,alpha=.65,lw=1.37)
    ax.add_patch(Polygon(world(design["projections"]["L1"]),facecolor="#d9b8a9",edgecolor=WALL,lw=2,
                         label="候选模型一层主墙身"))
    ax.add_patch(Polygon(campus["frozen_plan"]["coordinates"][0],facecolor="none",edgecolor=DEEP,
                         lw=2,ls="--",label="冻结 V01 / OSM 轮廓"))
    u0,v0,u1,v1=design["projections"]["west_hip_surround"]
    ax.add_patch(Polygon(world([(u0,v0),(u1,v0),(u1,v1),(u0,v1)]),facecolor="none",
                         edgecolor=NEIGHBOR,lw=1.5,ls=":",label="西四坡出檐"))
    for x,y,n in ((-227,-117,"西四坡段"),(-205,-134,"低平屋段"),(-174,-137,"494"),(-234,-141,"西大球场")):
        ax.text(x,y,n,fontproperties=FONT,color=INK,fontsize=9)
    entry=design["entry"]["main_candidate"]
    point=world([(entry["local_u_center"],entry["wall_v"])])[0]
    ax.annotate("康乐路北门组",xy=point,xytext=(-185,-99),arrowprops={"arrowstyle":"->","color":INK},
                fontproperties=FONT,color=INK,fontsize=9)
    ax.annotate("N",xy=(-238,-92),xytext=(-238,-104),ha="center",color=INK,arrowprops={"arrowstyle":"->","color":INK})
    ax.plot([-239,-229],[-158,-158],lw=1.7,color=INK)
    ax.text(-239,-156.5,"10 m",color=INK,fontsize=8)
    ax.legend(loc="lower right",prop=FONT,labelcolor=INK)
    ax.set_xlim(-243,-154)
    ax.set_ylim(-160,-89)
    ax.set_aspect("equal")
    ax.set_xlabel("V01 X / m",color=INK)
    ax.set_ylabel("V01 Y / m",color=INK)
    base(ax)
    fig.savefig(ROOT/"visual/plan_frozen_overlay.png",dpi=161)
    plt.close(fig)


def sections(data):
    rows=data["shared_roads_496_494"]["sections_metric_uv"]
    outlines=data["structure_sections_from_mesh"]
    fig,axes=plt.subplots(2,1,figsize=(11.0,7.6),height_ratios=[1.35,1.0],constrained_layout=True)
    fig.suptitle("496 与 494 之间的校道 · 由两栋保存网格回读",fontproperties=FONT,fontsize=17,color=INK)
    ax=axes[0]
    for number,color in (("496",WALL),("494",NEIGHBOR)):
        ax.add_collection(LineCollection([(a,b) for a,b,_ in outlines[number]["27.0"]],colors=color,lw=.83,alpha=.72))
    positioned=rows["27.0"]
    for field,color,n in (("496_site_z_m",WALL,"496 场地"),("494_site_z_m",NEIGHBOR,"494 场地")):
        xs=[p["u_m"] for p in positioned if p[field] is not None]
        ys=[p[field] for p in positioned if p[field] is not None]
        ax.plot(xs,ys,color=color,lw=2.15,label=n)
    ax.set_xlim(-14,70)
    ax.set_ylim(10.9,36.1)
    ax.set_ylabel("V01 显示 Z / m",color=INK)
    ax.set_xlabel("沿 496 建筑局部 U / m",color=INK)
    ax.legend(loc="upper left",prop=FONT,labelcolor=INK)
    ax.text(29.3,16.00,"两楼间校道",fontproperties=FONT,color=INK,fontsize=9)
    ax.text(19.7,35.4,"截面 v = 27 m",fontproperties=FONT,color=INK,fontsize=8)
    base(ax)
    ax=axes[1]
    for k,color in zip(rows,["#92663d","#ab6d56","#547864","#527b92","#754968"]):
        selected=[p for p in rows[k] if p["difference_m"] is not None]
        ax.plot([p["u_m"] for p in selected],[p["difference_m"]*1000 for p in selected],
                color=color,lw=1.2,label=f"v = {float(k):g} m")
    ax.set_xlim(23,37)
    ax.set_ylim(0,6.3)
    ax.set_xlabel("校道区间 · U / m",color=INK)
    ax.set_ylabel("两地表绝对差 / mm",color=INK)
    value=data["shared_roads_496_494"]["maximum_overlap_ground_delta_m"]*1000
    count=data["shared_roads_496_494"]["overlapping_ray_samples"]
    ax.text(23.4,5.15,f"{count} 个共同采样点 · 最大差 {value:.2f} mm",fontproperties=FONT,color=INK,fontsize=8.7)
    ax.legend(loc="upper right",ncols=3,fontsize=8,labelcolor=INK)
    base(ax)
    fig.savefig(ROOT/"visual/shared_lane_section.png",dpi=160)
    plt.close(fig)


if __name__=="__main__":
    plan(read("campus_input.json"),read("design_496.json"))
    sections(read("保存网格专项回读.json"))

"""Draw site and level evidence from the delivered V01 frame and deterministic preparation."""

from argparse import ArgumentParser
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt, font_manager
from shapely.geometry import shape

from frame116 import Dorm116Plan
from yard_layout import YardPlan


def draw(folder):
    campus=json.loads((folder/"campus_input.json").read_text(encoding="utf-8"))
    model=json.loads((folder/"model.json").read_text(encoding="utf-8"))
    with gzip.open(folder/"site_display.json.gz","rt",encoding="utf-8") as read:
        site=json.load(read)
    style=model["geometry_design_variant"]
    main=YardPlan if style["tag"]=="D117" else Dorm116Plan
    frame=main(campus["frozen_plan"])
    gate=frame.door(style)
    p=Path("C:/Windows/Fonts/msyh.ttc")
    if p.exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=p).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig,axs=plt.subplots(1,2,figsize=(13.15,5.95),layout="constrained",gridspec_kw={"width_ratios":[1.07,1]})
    ax,px=axs
    fig.suptitle(f'{style["display_name"]} · 冻结基准、脚线与入楼接地',fontweight="bold",fontsize=16)
    for geom,colour,width,ls,label in (
        (site["replacement_outline"],"#a3bab2",1.02,":","显示场地补片"),
        (campus["frozen_plan"],"#ac6339",2.10,"--","冻结 R001"),
        (site["design_ground_outline"],"#1d7464",1.55,"-","新显示墙脚"),
    ):
        polygon=shape(geom)
        for n,part in enumerate(polygon.geoms if hasattr(polygon,"geoms") else (polygon,)):
            xx,yy=zip(*[frame.uv(*point) for point in part.exterior.coords])
            ax.plot(xx,yy,color=colour,linewidth=width,linestyle=ls,label=label if n==0 else None)
    for row in campus["nearby_roads"]:
        rs=[frame.uv(*p) for p in row["geometry_local"]["coordinates"]]
        xx,yy=zip(*rs)
        ax.plot(xx,yy,color="#898985",lw=.64,label="冻结步道" if row["osm_id"]==style["entry_road"] else None)
    road=site["entry"]["road_distance_m"]
    a,b=gate.station(0),gate.station(road)
    ax.plot([a[0],b[0]],[a[1],b[1]],marker="o",ms=5,lw=1.6,color="#2e628d",label="可达路线轴线")
    for row in site["contacts"]:
        x,y=frame.uv(*row["xyz"][:2])
        ax.plot(x,y,marker="+",color="#2742a2",ms=8)
    ax.set(xlabel="建筑长轴（m）",ylabel="建筑短轴（m）",aspect="equal",
           xlim=(-6,max(frame.length,b[0])+5),ylim=(-6,max(frame.depth,b[1])+4))
    ax.legend(loc="upper left",frameon=False,fontsize=8)
    ax.set_title("世界坐标落位",loc="left",fontsize=13)
    xs,frozen,display=zip(*site["entry"]["section"])
    px.plot(xs,frozen,color="#888a65",lw=1.4,label="冻结显示地形")
    px.plot(xs,display,color="#5a8b7b",lw=1.7,label="设计站点显示面")
    e=site["entry"]
    z=site["floor_z_m"]
    high=e["wall_to_top_platform_end_m"]
    if style["tag"]=="D117":
        h=e["ramp_profile"]
        px.plot([-.85,0,1.43,h["end_m"]],[z,z,z,h["center_z_m"]],color="#1f365a",lw=2,
                label="真实门槛、落地和坡脚")
    else:
        xx,y=[-.85,high],[z,z]
        for i in range(e["steps"]):
            x1=high+i*e["stair_tread_m"]
            h=z-(i+1)*e["step_rise_m"]
            xx.extend([x1,x1+e["stair_tread_m"]])
            y.extend([h,h])
        px.plot(xx,y,color="#1f365a",lw=2,label="真实门槛和踏步")
    px.axvline(0,color="#aa9a89",lw=.7)
    px.set(xlabel="从入口墙面向外（m）",ylabel="EGM2008 项目显示高程（m）",
           xlim=(-.85,max(xs)*1.012),ylim=(min(frozen)-.09,max(z,max(frozen))+.22))
    px.set_title("入口纵剖面",loc="left",fontsize=13)
    px.legend(frameon=False,loc="lower left",fontsize=8)
    for axis in axs:
        axis.spines[["top","right"]].set_visible(False)
        axis.grid(color="#e4e8e6",linewidth=.58)
        axis.set_axisbelow(True)
    out=folder/"visual"/"footprint_and_entry_section.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out,dpi=170)
    plt.close(fig)

    fig,ax=plt.subplots(figsize=(8.0,6.1),layout="constrained")
    roof=model["design_display_elevations_m"]
    base=min(campus["display_ground_contact_range_m"])
    old=campus["display_roof_z_m"]
    d=frame.depth
    ax.fill_between([0,d],base,old,color="#c6a086",alpha=.23,label="冻结候选显示体块")
    ax.plot([0,0,d,d],[base,old,old,base],color="#ac6339",ls="--",lw=1.7)
    z0=roof["first_floor"]
    top=roof["main_roof"]
    high=roof["highest_roof"]
    ax.plot([0,0,d,d],[z0,top,top,z0],color="#1d7464",lw=1.9,label="重建楼层及屋面")
    if style["tag"]=="D116":
        ax.plot([-.42,d/2,d+.42],[top,high,top],color="#1d7464",lw=1.95)
    else:
        ax.plot([.70,4.12,4.12,8.14],[top,top,high,high],color="#1d7464",lw=1.1)
    for row in model["levels"]:
        z=row["floor_z_m"]
        ax.hlines(z,0,d,color="#306e60",linewidth=.86)
        ax.text(d+.27,z+.03,row["id"],va="bottom",color="#1d564c",fontsize=9)
    ax.text(.13,old-.15,f"冻结 Z {old:.3f} m",va="top",fontsize=8,color="#97562d")
    ax.set(xlim=(-1,d+2.3),ylim=(base-.85,high+1.2),xlabel="建筑短轴方向（m）",
           ylabel="EGM2008 项目显示高程（m）",title=f'{style["display_name"]} · 楼层与屋面显示高程')
    ax.legend(loc="upper left",frameon=False,fontsize=9)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(color="#e4e8e6",linewidth=.62)
    ax.set_axisbelow(True)
    fig.savefig(folder/"visual"/"levels_and_roof_overlay.png",dpi=180)
    plt.close(fig)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("building",type=Path)
    draw(p.parse_args().building.resolve())


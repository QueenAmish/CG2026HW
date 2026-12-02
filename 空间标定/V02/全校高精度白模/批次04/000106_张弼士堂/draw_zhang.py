"""Draw the traceable plan and terrain comparisons for the accepted 486 display model."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely.geometry import shape

from zhang_base import ChangHall, ENTRY_X, FLOORS, OUTER_ENTRY, HERE, load


def figure():
    current=load(HERE/"平面屋面与接地对照.json")
    building=ChangHall()
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig=plt.figure(figsize=(13.6,7.0),facecolor="#f7f6ef")
    layout=fig.add_gridspec(2,2,left=.075,right=.973,bottom=.11,top=.84,wspace=.32,hspace=.60,width_ratios=[1.06,1])
    plan=fig.add_subplot(layout[:,0])
    outline=np.array(current["frozen_plan_xy"])
    new=np.array(current["candidate_plan_xy"])
    plan.fill(outline[:,0],outline[:,1],color="#e0e1d7",alpha=.73)
    plan.plot(outline[:,0],outline[:,1],"--",color="#657274",label="冻结 R001")
    plan.plot(new[:,0],new[:,1],color="#94634b",lw=2,label="主楼墙脚候选")
    for feature in building.input["nearby_roads"]:
        geom=shape(feature["geometry_local"])
        for line in (geom.geoms if hasattr(geom,"geoms") else (geom,)):
            xs,ys=np.array(line.coords).T
            plan.plot(xs,ys,color="#87938f",lw=1.13)
    for sign,label in ((-1,"西券廊"),(1,"东券廊")):
        xy=building.apply(sign*ENTRY_X,OUTER_ENTRY,0)
        plan.scatter(*xy[:2],s=58,color="#386e76",zorder=5)
        plan.annotate(label,xy=xy[:2],xytext=(xy[0]+sign*.3,xy[1]-5.25),ha="center",
                      arrowprops={"arrowstyle":"-","color":"#386e76"})
    cx,cy=building.origin
    plan.set(xlim=(cx-30,cx+30),ylim=(cy-25,cy+23),aspect="equal",xlabel="V01 东向 X（m）",ylabel="V01 北向 Y（m）")
    plan.set_title("冻结轮廓与场景墙脚",loc="left",weight="bold")
    plan.legend(loc="upper left",frameon=False)
    plan.grid(color="#dfdfd4",lw=.6)
    for i,side,label in ((0,-1,"西券廊"),(1,1,"东券廊")):
        ax=fig.add_subplot(layout[i,1])
        entry=current["site"]["portals"][f"{side:+d}"]
        target=entry["regrade_at_foot_display_m"]
        toe=entry["foot_y_local_m"]
        rise=entry["step_rise_m"]
        x=side*ENTRY_X
        ys=np.linspace(-14.8,-7.8,177)
        source=np.array([building.field.z_mapping((x,y))[0] for y in ys])
        weight=np.clip(np.abs((ys-toe)/2.05),0,1)
        alpha=1-weight**2*(3-2*weight)
        shown=source+alpha*(target-source)
        cut=ys<toe
        ax.plot(ys,source,"--",color="#677778",label="冻结显示地形")
        ax.plot(ys[cut],shown[cut],color="#659687",lw=2,label="入口过渡")
        treads=entry["steps"]
        edges=np.linspace(toe,OUTER_ENTRY-.242,treads+1)
        profile=[(toe,target)]
        for k,(start,end) in enumerate(zip(edges,edges[1:]),1):
            profile.extend(((start,target+rise*k),(end,target+rise*k)))
        profile.append((-7.8,FLOORS["L1"]))
        xwalk,zwalk=np.array(profile).T
        ax.plot(xwalk,zwalk,color="#95634b",lw=2,label="实体阶与门槛")
        ax.set(xlim=(-14.8,-7.7),ylim=(min(min(source),min(shown),target)-.12,16.11),xlabel="楼体局部南北坐标（m）",ylabel="显示 Z（m）")
        ax.set_title(label+" · 踏脚及上槛",loc="left",weight="bold")
        ax.grid(color="#dedfd6",lw=.7)
        if i==0:ax.legend(ncol=2,fontsize=8,loc="lower right",frameon=False)
    fig.text(.077,.93,"张弼士堂 486 栋 · 平面与接地对照",fontsize=24,weight="bold",color="#263536")
    fig.text(.078,.881,"坡面及楼面为 EGM2008 显示口径。图示两端实际踏面按保存后取样核对。",fontsize=11,color="#516064")
    fig.savefig(HERE/"平面与双门足线.png",dpi=166)
    plt.close(fig)


if __name__=="__main__":
    figure()

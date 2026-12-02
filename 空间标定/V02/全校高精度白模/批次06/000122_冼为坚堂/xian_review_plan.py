"""Review the 260 wall trace, native terrain and the rebuilt three steps on one graphic."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely.geometry import box, shape

from xian_base import AcademicHall, ENTRY, FLOORS, HERE, S, load
from xian_site import APRON_END, APRON_START, LEFT_STAIR, RAMP_LINE, RIGHT_STAIR, soil_grade


def run():
    path=Path("C:/Windows/Fonts/msyh.ttc")
    if path.is_file():
        font_manager.fontManager.addfont(str(path))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=path).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    h=AcademicHall()
    m=load(HERE/"平面高程与构件.json")
    values=m["site"]
    fig=plt.figure(figsize=(13.1,7.3),facecolor="#f7f7f0")
    gs=fig.add_gridspec(2,2,left=.081,right=.965,top=.82,bottom=.103,wspace=.265,hspace=.31,width_ratios=(1.12,1))
    a=fig.add_subplot(gs[:,0]);b=fig.add_subplot(gs[0,1]);c=fig.add_subplot(gs[1,1])
    for q in (a,b,c):
        q.set_facecolor("#fcfcf8")
        q.grid(color="#d9ddd1",alpha=.65,linewidth=.59)
        for spine in q.spines.values():spine.set_color("#aeb5aa")
    raw=np.asarray(m["outline_frozen_xy_world"])
    adjusted=np.asarray(m["outline_design_xy_world"])
    rain=np.asarray(m["entry_canopy_world"])
    a.fill(*adjusted.T,facecolor="#d9e7e2",edgecolor="#3a6e65",linewidth=2.0,label="白模墙线")
    a.plot(*raw.T,c="#987b49",ls="--",lw=1.20,label="冻结 R001")
    a.fill(*rain.T,fc="#eadcc1",ec="#9a7456",alpha=.86,lw=1.,label="雨篷")
    stair=h.xy_polygon(box(LEFT_STAIR,APRON_START,RIGHT_STAIR,APRON_END))
    a.fill(*np.asarray(stair.exterior.coords).T,fc="#d4bf9e",ec="#886243",lw=.75,label="三道台阶")
    r=[h.apply(x,y,0)[:2] for x,y in RAMP_LINE.coords]
    a.plot(*np.asarray(r).T,c="#91685b",lw=1.25,marker=".",label="侧向坡道中心")
    toc=np.asarray(values["patch_xy_world"])
    a.plot(*toc.T,c="#9c9d91",ls=":",lw=1,label="显示地形范围")
    visible=box(-13,-457,80,-400)
    for v in h.input["nearby_buildings"]:
        clip=shape(v["shape"]).intersection(visible)
        if not clip.is_empty and clip.geom_type=="Polygon":
            a.fill(*np.asarray(clip.exterior.coords).T,fc="#e7e5db",ec="#bcbdad",lw=.76,zorder=0)
    for road in h.input["nearby_roads"]:
        cut=shape(road["geometry_local"]).intersection(visible)
        for r0 in getattr(cut,"geoms",(cut,)):
            if not r0.is_empty and r0.geom_type=="LineString":
                a.plot(*np.asarray(r0.coords).T,c="#b7bcaa",lw=.76,zorder=0)
    points=np.asarray([h.apply(ENTRY,y,0)[:2] for y in (-24.,S+1.0)])
    a.plot(*points.T,lw=1.18,ls="-.",c="#a85c45")
    a.annotate("A",points[0],xytext=(4,6),textcoords="offset points")
    a.annotate("A",points[-1],xytext=(4,6),textcoords="offset points")
    a.set_xlim(-10,79);a.set_ylim(-451,-403);a.set_aspect("equal")
    a.set_title("冻结轮廓与入口几何",loc="left",fontsize=15,pad=9,weight="bold")
    a.set_xlabel("V01 东向 X（m）");a.set_ylabel("V01 北向 Y（m）")
    a.legend(loc="lower right",ncols=2,fontsize=8.6,frameon=False)
    floor=FLOORS["L1"]
    toe=values["first_tread_toe_display_z_m"]
    soil=soil_grade(h,toe)
    ys=np.arange(-23.7,-5.80,.16)
    b.plot(ys,[h.ground(ENTRY,y) for y in ys],lw=1.3,ls="--",c="#9d8b74",label="冻结显示地表")
    display=[(y,soil(ENTRY,y)) for y in ys if y<=APRON_START]
    b.plot(*np.asarray(display).T,lw=1.7,c="#3d776f",label="入口局部显示面")
    edges=np.linspace(APRON_START,APRON_END,4)
    ht=toe+values["step_rise_m"]*np.arange(1,4)
    b.stairs(ht,edges,baseline=None,color="#594b58",lw=2.,label="石阶")
    b.plot([APRON_END,-5.82],[floor,floor],lw=2.,c="#594b58",label="门槛与楼面")
    b.set_title("A–A　原地形、台阶与门槛",loc="left",fontsize=14,pad=7,weight="bold")
    b.set_ylim(16.24,17.04);b.set_ylabel("显示 Z（m）");b.set_xlabel("建筑局部 Y（m）")
    b.legend(loc="upper left",fontsize=8.1,frameon=False)
    scale=np.linspace(0,RAMP_LINE.length,62)
    approximate=[RAMP_LINE.interpolate(v).coords[0] for v in scale]
    original=[h.ground(x,y) for x,y in approximate]
    display=np.linspace(original[0],floor,len(scale))
    c.plot(scale,original,lw=1.25,ls="--",c="#9d8b74",label="冻结基准")
    c.plot(scale,display,lw=2.,c="#3d776f",label="坡道显示面")
    c.fill_between(scale,original,display,color="#c3aa89",alpha=.42)
    c.set_ylim(16.27,17.03)
    c.set_title("侧坡道　沿中心线的纵剖",loc="left",fontsize=14,pad=7,weight="bold")
    c.set_ylabel("显示 Z（m）");c.set_xlabel("坡道累积距离（m）")
    c.legend(loc="upper left",fontsize=8.1,frameon=False)
    fig.text(.065,.928,"冼为坚堂 260 · 平面及入口高程复核",fontsize=25,weight="bold",color="#223634")
    fig.text(.065,.868,f"墙线 IoU {m['iou_walls_vs_frozen']:.4f}   ·   三阶每级约 {values['step_rise_m']:.3f} m   ·   侧坡平均 {values['ramp_grade_average']*100:.1f}%   ·   EGM2008 显示基准",
             fontsize=12,color="#536059")
    fig.text(.066,.033,"冻结 R001、场地参考和独立白模使用统一的 V01 米制世界坐标。入口和坡道尺寸为显示值。",fontsize=10,color="#536059")
    fig.savefig(HERE/"冼为坚堂_同坐标与接地剖面.png",dpi=151)
    plt.close(fig)


if __name__=="__main__":
    run()

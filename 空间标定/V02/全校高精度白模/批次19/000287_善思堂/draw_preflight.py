
"""从 386 栋预审数据和冻结三角网重绘方案示意。不会生成 Blender 网格。"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon, Rectangle
from matplotlib.tri import LinearTriInterpolator, Triangulation
from shapely.geometry import Point, Polygon as PlanPolygon, box

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PAPER = "#f7f6ef"
INK = "#243b38"
MUTED = "#495e57"
TEAL = "#387875"
WATER = "#6b9ba3"
CLAY = "#a9664c"
GOLD = "#b0823a"
CAMPUS = "#a5a896"
GRAY = "#687274"
INFO = {"S": "#8db1a6", "N": "#a9b9a1", "E": "#789e9e", "W": "#b8b2a1",
        "T": "#c69d72", "P": "#d8b680", "A": "#90b1bf", "X": "#d3a485"}
PROGRAM = {"classroom": "#b9d1c7", "lobby": "#dac194", "meeting": "#b5c5d7",
           "office": "#d4c9aa", "lab": "#c9b7a6", "storage": "#d7ccc4",
           "restroom": "#dcd6cc", "equipment": "#d1bbc5", "studio": "#cbd2b5"}
FONT = Path("C:/Windows/Fonts/msyh.ttc")
if FONT.exists():
    font_manager.fontManager.addfont(str(FONT))
    plt.rcParams["font.sans-serif"] = [font_manager.FontProperties(fname=FONT).get_name()]
plt.rcParams.update({"axes.unicode_minus": False, "font.size": 9,
                     "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def rect(bounds):
    x0, y0, x1, y1 = bounds
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def paint(ax, coords, fill, edge=INK, *, alpha=1, lw=.72, zorder=2, line="-", hatch=None):
    ax.add_patch(Polygon(coords, closed=True, edgecolor=edge, facecolor=fill, alpha=alpha,
                         linewidth=lw, zorder=zorder, linestyle=line, hatch=hatch))


def frame(ax, equal=False):
    ax.set_facecolor(PAPER)
    for spine in ax.spines.values():
        spine.set_color("#c7ccc1")
    ax.grid(color="#a9b4a7", alpha=.19, linewidth=.65)
    if equal:
        ax.set_aspect("equal", "box")


def graph(d, campus, frozen_mesh, root):
    origin = np.array(d["basis"]["origin_xy"])
    uvec, vvec = (np.array(d["basis"][key]) for key in ("u_axis", "v_axis"))

    def to_world(uv):
        arr = np.asarray(uv, dtype=float)
        return origin + arr[..., 0, None] * uvec + arr[..., 1, None] * vvec

    fig = plt.figure(figsize=(17.4, 9.1), dpi=165, facecolor=PAPER)
    fig.text(.047, .936, "386 栋善思堂　|　同坐标显示方案", weight="bold", fontsize=25)
    fig.text(.048, .891, "南向弧阶与二层大堂　·　内院环廊　·　松园湖弧翼　·　冻结体量复核",
             fontsize=12.0, color=MUTED)
    gs = fig.add_gridspec(2, 2, width_ratios=(1.19, 1), height_ratios=(1.56, 1),
                          left=.054, right=.972, bottom=.130, top=.825, wspace=.25, hspace=.52)
    plan, cut, site = fig.add_subplot(gs[:, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, 1])
    frame(plan, equal=True)
    frame(cut)
    frame(site)
    frozen = d["frozen_reference"]
    paint(plan, to_world(frozen["lake_shore_uv"]), WATER, WATER, alpha=.29, zorder=1)
    paint(plan, to_world(frozen["neighbor_north_wing_uv"]), CAMPUS, GRAY, alpha=.52)
    plan.text(174, 374, "387 善衡堂北座", ha="center", fontsize=9.5)
    plan.text(172, 337, "387 善衡堂南座", ha="center", fontsize=9.5)
    plan.text(282, 355, "松园湖", color="#356c75", fontsize=13, ha="center")
    for road in campus["nearby_roads"]:
        if road["name"]:
            xy = np.array(road["geometry_local"]["coordinates"])
            plan.plot(*xy.T, color="#837c69", linewidth=1.2, zorder=2)
    plan.text(201, 318.2, "松园路", color=MUTED, rotation=-9, zorder=3)
    for zone in d["shell_zones"]:
        paint(plan, to_world(zone["uv"]), INFO[zone["id"]], "#3c5350", alpha=.72, zorder=3)
    court = to_world(d["court_uv"])
    paint(plan, court, "#e4e8d7", "#667660", alpha=.88, zorder=4)
    plan.text(*to_world((17.3, 21.6)), "开敞内院", color="#425a44", fontsize=9, ha="center", zorder=6)
    for ring in frozen["plan_rings_uv"]:
        plan.plot(*to_world(ring).T, ls=(0,(5,2)), color=CLAY, lw=1.32, zorder=5)

    stair_xy = [(6.5,-14.6),(11.4,-15.7),(18.0,-15.95),(25.0,-15.2),(29.9,-13.65),
                (29.9,-6.95),(6.5,-6.95)]
    paint(plan, to_world(stair_xy), "#dcc5a2", GOLD, alpha=.91, zorder=4)
    paint(plan, to_world(rect(d["arrival"]["south_landing_uv"])), "#e6d3b1", GOLD, alpha=.89, zorder=4)
    for h in range(6):
        v = -14.7 + 1.23*h
        xy = to_world([(6.9,v+.72),(12,v),(18,v-.31),(24.8,v),(29.6,v+.72)])
        plan.plot(*xy.T, color=GOLD, alpha=.71, lw=.58, zorder=5)
    for (x,y),label in [((19.0,5.55),"南主楼"),((18.8,38.25),"北翼退台"),
                        ((35.1,24.35),"东翼"),((52.2,2.6),"临湖弧翼")]:
        plan.text(*to_world((x,y)), label, ha="center", fontsize=9.1, zorder=7)
    plan.annotate("波浪顶塔", xy=to_world((0.2,5.0)), xytext=(176,350.8), zorder=8,
                  arrowprops={"arrowstyle":"-","color":INK,"lw":.72})
    plan.annotate("外折楼梯", xy=to_world((42,38.4)), xytext=(254.2,408.4), zorder=8,
                  arrowprops={"arrowstyle":"-","color":INK,"lw":.72})
    plan.annotate("二层主门", xy=to_world(tuple(d["arrival"]["south_entry_uv"])),
                  xytext=(230,328.5), zorder=8, arrowprops={"arrowstyle":"->","color":CLAY,"lw":1.15})
    plan.annotate("两栋近点相距 1.55 m", xy=(193.9,378.5), xytext=(155.2,398.5), zorder=8,
                  arrowprops={"arrowstyle":"->","color":GRAY,"lw":.9}, color=MUTED)
    section_uv = [(17.875,-27),(17.875,47.5)]
    plan.plot(*to_world(section_uv).T, color=GRAY, lw=1.0, linestyle=":", zorder=6)
    plan.text(*to_world((17.875,48.6)), "A", weight="bold", zorder=7)
    plan.set_xlim(143, 317)
    plan.set_ylim(306, 417)
    plan.set_xlabel("校园世界东坐标 X（m）")
    plan.set_ylabel("校园世界北坐标 Y（m）")
    plan.set_title("同一世界平面　|　冻结边界、候选屋段与邻栋", loc="left", fontsize=12.1, weight="bold", pad=10)
    plan.annotate("格网北",xy=(305,402.5),xytext=(305,390.5), ha="center", zorder=6,
                  arrowprops={"arrowstyle":"-|>","color":INK,"lw":1.12})
    plan.plot([290,310],[313,313],color=INK,lw=1.35)
    for x in (290,310):
        plan.plot([x,x],[311.9,314.1],color=INK,lw=1.0)
    plan.text(300,314.1,"20 m",ha="center",fontsize=8.5)
    plan.legend(handles=[Line2D([0],[0], color=CLAY, ls="--", label="冻结 R001"),
                         Patch(facecolor=TEAL, alpha=.54, label="独立显示方案"),
                         Patch(facecolor=CAMPUS, alpha=.66, label="387 冻结边界"),
                         Patch(facecolor=WATER, alpha=.36, label="松园湖原图水界")],
                loc="upper center", bbox_to_anchor=(.51,-.19), frameon=False, ncol=4, fontsize=8.1)

    lv = [x["z"] for x in d["levels"]]
    cut.axhline(frozen["roof_z_m"], ls=(0,(5,2)), lw=1.29, color=CLAY)
    cut.text(45, frozen["roof_z_m"]+1, "冻结单一试显屋顶 Z 49.344 m", color=CLAY, fontsize=9, ha="right")
    for bounds,top,n,name,col in [( (0,14.37),33.24,6,"南楼 33.24",INFO["S"]),
          ((32.1,44.57),29.72,5,"北阶翼 29.72",INFO["N"]),((-3.03,0),21.62,2,"",INFO["P"])]:
        cut.fill_between(bounds,10.3,top,color=col, alpha=.42,edgecolor=TEAL,lw=.9,zorder=2)
        cut.hlines(lv[:n],*bounds,colors=TEAL,lw=.57,zorder=3)
        if name:
            cut.text(sum(bounds)/2,top+.65,name,ha="center",fontsize=8.8,weight="bold",zorder=4)
    cut.plot([-.6,1.9],[36.18,36.18],lw=.85,ls=":",color=GOLD)
    cut.text(2.8,36.18,"波浪顶最高 36.18（侧向投示）",color="#7d602e",fontsize=8.35,va="center")
    zz = [10.30 + i*.16 for i in range(24)]
    sy = np.linspace(-15.05,-7.05,len(zz))
    cut.step(sy,zz,where="post",color=GOLD,lw=1.19)
    cut.plot((-7.05,0),(13.98,13.98),color=GOLD,lw=1.20)
    cut.text(22.5,14.95,"内院开口",ha="center",fontsize=9)
    cut.text(-15.3,16.95,"主弧阶",color="#795b2c",fontsize=9)
    cut.set_xlim(-22,46.5)
    cut.set_ylim(7.0,54)
    cut.set_xlabel("A 剖面　|　本栋北轴 v（m）")
    cut.set_ylabel("显示 Z（m）")
    cut.set_title("主入口到北翼的体量剖面对照",loc="left",fontsize=12.1,weight="bold",pad=10)

    coords=np.asarray(frozen_mesh["vertices"])
    surf=LinearTriInterpolator(Triangulation(coords[:,0],coords[:,1],np.array(frozen_mesh["faces"])),
                              coords[:,2])
    loc=np.linspace(-36,9,150)
    xy=to_world(np.c_[np.full_like(loc,17.875),loc])
    site.plot(loc,surf(xy[:,0],xy[:,1]),color=GRAY,lw=1.6,label="冻结场地抽样")
    site.step(sy,zz,where="post",lw=1.75,color=GOLD,label="23 道主弧阶候选")
    site.plot([-7.05,8],[13.98,13.98],color=TEAL,lw=1.6,label="二层门槛与大堂")
    site.annotate("Z 10.30",xy=(-15.05,10.30),xytext=(-23,9.55),arrowprops={"arrowstyle":"-","color":INK})
    site.annotate("Z 13.98",xy=(-2.62,13.98),xytext=(-1.36,14.51),arrowprops={"arrowstyle":"-","color":INK})
    site.set_xlim(-36,9)
    site.set_ylim(9.1,15.15)
    site.set_xlabel("本栋北轴 v（m）")
    site.set_ylabel("显示 Z（m）")
    site.set_title("A 剖面局部　|　南侧校道路面、弧阶和门槛",loc="left",fontsize=12.1,weight="bold",pad=8)
    site.legend(loc="upper left",frameon=False,fontsize=8.1)
    fig.text(.049,.042,"设计显示高程由窗带、楼层数和冻结地形试配。线条与阴影用于表示位置和屋段，尺寸待保存版复验。",
             color=MUTED,fontsize=8.5)
    fig.savefig(root/"同坐标体量与接地图.png", facecolor=PAPER)
    plt.close(fig)



def furnish(ax, room):
    x0,y0,x1,y1=room["bounds_uv"]
    span=(x1-x0,y1-y0)
    c="#657b72"
    def mark(x,y,w,h,fill=c,edge=None):
        ax.add_patch(Rectangle((x0+x,y0+y),w,h,facecolor=fill,edgecolor=edge or fill,
                               linewidth=.35,alpha=.30,zorder=4.8))
    use=room["use"]
    w,h=span
    if use == "classroom":
        if room["id"] == "M201":
            for off in (1.2,2.4,3.6):
                left=np.array([-54,-39,-27,-16,0,16,27,39,54])*np.pi/180.
                radius=off + 2.15
                xx=x0+w*.52+radius*np.sin(left)
                yy=y0+2.28+radius*np.cos(left)
                ax.plot(xx,yy,color=c,linewidth=.66,alpha=.45,zorder=5.0)
            mark(w*.44,.72,w*.14,.54)
        else:
            for i in np.linspace(1.5,w-2.,max(2,round(w/3.2))):
                for j in np.linspace(2.25,h-1.45,max(2,round(h/1.6))):
                    mark(i-.31,j,1.35,.4)
            mark(w*.4,.74,w*.21,.45)
    elif use == "meeting":
        if w>h:
            mark(w*.14,h*.34,w*.72,h*.32,"none",c)
        else:
            mark(w*.25,h*.14,w*.49,h*.72,"none",c)
    elif use in ("office","lab","equipment"):
        for x in (.62,w-1.76):
            for y in (1.05,max(h-1.89,1.05)):
                mark(x,y,1.1,.54)
    elif use in ("storage","restroom","studio"):
        mark(.52,.52,.50,max(h-1.05,.65))
        mark(w-.95,.52,.46,max(h-1.05,.65))
    elif use == "lobby":
        mark(w*.49,h*.52,1.7,.72)
        mark(w*.77,h*.18,2.1,.44)


def room_charts(d, root):
    fig, axes = plt.subplots(2,3,figsize=(17.2,12.35),dpi=160,facecolor=PAPER)
    fig.subplots_adjust(top=.848,bottom=.10,left=.043,right=.975,wspace=.18,hspace=.24)
    fig.text(.048,.942,"善思堂逐层实物与通行草图",fontsize=24,weight="bold")
    fig.text(.049,.902,"六层使用分区随独立屋段调整。房号按公开同栋记录落位，全部墙线、尺度和家具位置为预审候选。",
             color=MUTED,fontsize=11)
    gallery=d["circulation"]
    rooms=d["level_rooms"]
    for i,(ax,level) in enumerate(zip(axes.flat,d["levels"])):
        frame(ax,equal=True)
        ax.set_xlim(-9,64)
        ax.set_ylim(-18,47)
        ax.set_xticks([0,10,20,30,40,50,60])
        ax.set_yticks([-10,0,10,20,30,40])
        ax.tick_params(axis="both",labelsize=6.1,length=2)
        id=level["id"]
        ax.set_title(f'{id}   {level["use"]}\nZ {level["z"]:.2f} m',loc="left",fontsize=11.25,
                     weight="bold",pad=7,linespacing=1.36)
        for ring in d["frozen_reference"]["plan_rings_uv"]:
            xx,yy=np.asarray(ring).T
            ax.plot(xx,yy,color=CLAY,lw=.65,ls=(0,(4,2)))
        for keys in ("south_gallery_uv","east_gallery_uv","west_gallery_uv","north_gallery_lower_uv",
                     "north_gallery_rise_uv","north_gallery_upper_uv","east_stair_link_uv","l1_annex_link_uv"):
            if keys == "l1_annex_link_uv" and i != 0:
                continue
            if i<5 or keys in ("south_gallery_uv","east_gallery_uv","east_stair_link_uv"):
                paint(ax,rect(gallery[keys]),"#f1deae",GOLD,alpha=.75,lw=.45)
        paint(ax,d["court_uv"],"#e4e9d6","#9dab8e",alpha=.62,lw=.60)
        if i==5:
            ax.text(14.1,35.1,"低侧北屋面",color=MUTED,fontsize=7.25,ha="center")
        ax.text(16.5,20.7,"开敞内院",color="#526650",fontsize=7.1,ha="center")
        for key,col,t in [("west_tower_uv","#cfad91","西梯"),("east_stair_uv","#cfad91","东外梯")]:
            b=gallery[key]
            paint(ax,rect(b),col,CLAY,alpha=.92,lw=.55)
            ax.text((b[0]+b[2])/2,(b[1]+b[3])/2,t,ha="center",va="center",fontsize=6.8,zorder=6)
        if i==0:
            paint(ax,d["shell_zones"][6]["uv"],"#dfd9c4",GOLD,alpha=.50, line=(0,(3,2)))
            ax.text(51.1,4.3,"湖侧灰空间\n支柱与退台",ha="center",va="center",fontsize=7.05,zorder=6)
        for r in rooms[id]:
            b=r["bounds_uv"]; state=r["state"]
            paint(ax,rect(b),PROGRAM[r["use"]],TEAL if state=="documented" else "#69766c",lw=.71,
                  line="-" if state=="documented" else (0,(4,2)),alpha=.92)
            furnish(ax, r)
            abbreviate={"报告厅音视频控制":"音视频控制","二楼签到大堂":"二楼签到大堂","楼宇值班":"楼宇值班",
                        "管理教学实验室":"教学实验室","教学支持与设备":"教学设备",
                        "报告厅设备库":"设备库","一楼多功能厅":"一楼多功能厅"}
            name=r["id"] if not r["id"].startswith("L") else abbreviate.get(r["name"],r["name"].replace("盥洗","卫"))
            nr=r.get("program_capacity")
            if nr:
                name+=f"\n{nr}"
            ax.text((b[0]+b[2])/2,(b[1]+b[3])/2,name,ha="center",va="center",fontsize=6.95,
                    zorder=6,linespacing=1.38,
                    bbox={"facecolor":PROGRAM[r["use"]],"edgecolor":"none","pad":.75,"alpha":.83})
        if i==1:
            a=d["arrival"]
            paint(ax,d["auditorium"]["void_uv"],"#b0c7d0",TEAL,alpha=.88,lw=.66)
            ax.text(49.2,2.7,"M203\n410 席",ha="center",va="center",fontsize=9.1,weight="bold",zorder=6)
            ax.annotate("",xy=a["south_entry_uv"],xytext=a["launch_uv"],
                       arrowprops={"arrowstyle":"-|>","color":CLAY,"lw":1.65})
            ax.text(17.9,-13.9,"主弧阶",ha="center",va="top",color=CLAY,fontsize=7.35)
            for x0,y0,x1,y1 in [(17.875,11.65,4.65,11.65),(17.875,11.65,31.55,11.65),
                                (31.55,11.65,39.86,9.55)]:
                ax.annotate("",xy=(x1,y1),xytext=(x0,y0),arrowprops={"arrowstyle":"-|>","color":CLAY,"lw":.99})
        if i==2 or i==3:
            ax.text(49.7,3.35,"M203 挑空上方" if i==2 else "弧翼屋面上方",ha="center",
                    va="center",color=MUTED,fontsize=7.4,zorder=6)
    legend=[Patch(facecolor=PROGRAM["classroom"],edgecolor=TEAL,label="教学与报告"),
            Patch(facecolor=PROGRAM["meeting"],edgecolor=TEAL,label="会议"),
            Patch(facecolor=PROGRAM["office"],edgecolor=TEAL,label="支持用房"),
            Patch(facecolor="#f1deae",edgecolor=GOLD,label="回廊、候场和大堂"),
            Line2D([0],[0],color=TEAL,label="活动或用房表支持房号及用途"),
            Line2D([0],[0],color="#69766c",ls="--",label="补全空间")]
    fig.legend(handles=legend,loc="lower center",bbox_to_anchor=(.5,.053),ncol=6,frameon=False,fontsize=8.6)
    fig.text(.048,.032,"图中横向为本栋东轴 u，纵向为本栋北轴 v，单位 m。容量数字来自用房表或活动通知。",
             color=MUTED,fontsize=8.8)
    fig.savefig(root/"逐层设施与路线草图.png",facecolor=PAPER)
    plt.close(fig)


def seat_centers(a):
    for i,num in enumerate(a["row_counts"]):
        sidelen = round(num/4)
        midlen = num - 2*sidelen
        pitch = a["seat_pitch_m"]
        center, spacing = 3.20, 1.27
        middle = center + (np.arange(midlen) - (midlen-1)/2)*pitch
        south = middle[0] - spacing - pitch*np.arange(sidelen,0,-1)
        north = middle[-1]+ spacing + pitch*np.arange(1,sidelen+1)
        for y in [*south,*middle,*north]:
            x=a["row_start_u"]+.94*i-.0021*(y-center)**2
            yield i+1,x,y


def auditorium(d,root):
    a=d["auditorium"]
    outline=PlanPolygon(a["void_uv"])
    assert outline.is_valid
    assert outline.covers(box(*a["stage_uv"]))
    all_seats = tuple(seat_centers(a))
    assert len(all_seats)==410
    failing=[(i,round(x,2),round(y,2)) for i,x,y in all_seats
             if not outline.covers(box(x-.22,y-.25,x+.22,y+.25))]
    if failing:
        raise ValueError(f'席位穿出预审边界 {failing}')
    fig=plt.figure(figsize=(13.8,6.7),dpi=175,facecolor=PAPER)
    gs=fig.add_gridspec(1,2,left=.060,right=.965,bottom=.142,top=.77,wspace=.26,width_ratios=(1.15,1))
    ax,sec=fig.add_subplot(gs[0]),fig.add_subplot(gs[1])
    fig.text(.058,.922,"M203 国际会议厅　|　席位和剖切草图",fontsize=22,weight="bold")
    fig.text(.059,.867,"公开容量 410 席。活动照可辨弯排固定座椅、两条室内通道、升高舞台、屏幕及连续弧形顶灯。",
             fontsize=10.5,color=MUTED)
    frame(ax,equal=True); frame(sec)
    paint(ax,a["void_uv"],"#dfebeb",TEAL,alpha=.94)
    paint(ax,rect(a["stage_uv"]),"#ccc2ab",GOLD,lw=.86,zorder=4)
    for row,x,y in all_seats:
        ax.add_patch(Rectangle((x-.19,y-.23),.38,.46,facecolor="#466b78",edgecolor="#315761",lw=.18,zorder=5))
    ax.text(37.65,4.75,"舞台",ha="center",va="center",fontsize=9.0,zorder=6)
    ax.text(52.6,-8.1,"弧形座席边缘",fontsize=7.6,color=MUTED,ha="center")
    ax.annotate("大堂方向",xy=(38,10.15),xytext=(35.6,13.5),arrowprops={"arrowstyle":"-|>","color":CLAY})
    ax.set_xlim(33,62)
    ax.set_ylim(-14.1,18.1)
    ax.set_xlabel("本栋东轴 u（m）")
    ax.set_ylabel("本栋北轴 v（m）")
    ax.set_title("18 排 · 3 座席区 · 2 条排间主通道",loc="left",weight="bold",pad=9,fontsize=11)
    x=np.arange(len(a["row_counts"]))*a["row_pitch_m"]+a["row_start_u"]
    z=np.arange(len(a["row_counts"]))*a["rise_per_row_m"]+a["audience_z_start"]
    sec.step(x,z,where="mid",color=TEAL,lw=1.6)
    sec.plot([35.15,40.50],[a["stage_z_m"]]*2,color=GOLD,lw=2.0)
    sec.add_patch(Rectangle((35.22,14.78),.28,3.35,color=CLAY,alpha=.8))
    sec.plot([35.15,39.7,48.0,57.9,59.4],[20.3,20.90,21.01,20.83,20.80],color=TEAL,lw=1.65)
    sec.plot([34.6,59.7],[22.18,22.18],color=GRAY,ls="--",lw=1.05)
    sec.text(44.65,21.19,"曲顶、带状照明及吸声面",fontsize=8.4)
    sec.text(35.3,13.66,"舞台",fontsize=8.6,color=GOLD)
    sec.annotate("后排踏面",xy=(57.35,15.84),xytext=(53.2,17.35),arrowprops={"arrowstyle":"-","color":GRAY})
    sec.set_xlim(33.3,60.65)
    sec.set_ylim(12.8,23.00)
    sec.set_xlabel("本栋东轴 u（m）")
    sec.set_ylabel("显示 Z（m）")
    sec.set_title("从舞台向弧面后排的剖切设想",loc="left",weight="bold",pad=9,fontsize=11)
    fig.text(.06,.054,"席位总数有校方资料。分排、厅内朝向、幕宽、台高和每条通道尺寸为建模候选。",
             fontsize=8.75,color=MUTED)
    fig.savefig(root/"M203席位与剖切草图.png",facecolor=PAPER)
    plt.close(fig)


def main():
    arg=argparse.ArgumentParser()
    arg.add_argument("--project", required=True, type=Path)
    opts=arg.parse_args()
    root=Path(__file__).resolve().parent
    frozen=opts.project/"空间标定/V02/全校高精度白模/批次19/000287_善思堂"
    d=read(root/"预审尺度与程序.json")
    c=read(frozen/"campus_input.json")
    with gzip.open(frozen/"terrain_input.json.gz","rt",encoding="utf8") as f:
        terrain=json.load(f)
    graph(d,c,terrain,root)
    room_charts(d,root)
    auditorium(d,root)


if __name__=="__main__":
    main()

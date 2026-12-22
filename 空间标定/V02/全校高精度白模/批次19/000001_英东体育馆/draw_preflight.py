# 302栋开工预审的二维草图。所有单位为米。
from argparse import ArgumentParser
from pathlib import Path
import gzip
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, Circle, FancyArrowPatch, Patch, Polygon, Rectangle
import numpy as np

parser = ArgumentParser(description="从302预审骨架与冻结输入重画六类预审信息")
parser.add_argument("frozen_input_dir", type=Path)
parser.add_argument("--dossier", type=Path, default=Path(__file__).resolve().parent)
args = parser.parse_args()
directory = args.dossier
images = directory / "预审图"
images.mkdir(exist_ok=True)
campus = json.loads((args.frozen_input_dir / "campus_input.json").read_text(encoding="utf8"))
terrain = json.loads(gzip.decompress((args.frozen_input_dir / "terrain_input.json.gz").read_bytes()))
proposal = json.loads((directory / "预审骨架.json").read_text(encoding="utf8"))

font = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
font_bold = FontProperties(fname="C:/Windows/Fonts/msyhbd.ttc")
plt.rcParams["axes.unicode_minus"] = False
INK = "#142c36"
TEAL = "#227e85"
BLUE = "#145a81"
LIGHT = "#d8e8e5"
GREEN = "#c8d9be"
PALE = "#f6f5ef"
PAPER = "#fdfcf8"
GRAY = "#52636a"
RED = "#a04a36"
BRASS = "#9a6c2f"

anchor = np.asarray(proposal["axis_anchor_xy_m"])
angle = math.radians(proposal["axis_rotation_from_east_deg"])
R = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
outline = np.asarray(proposal["proposal_wall_outline_uv_m"])
overlap = proposal["outline_metrics"]
roofs = proposal["volume_roofs"]
facades = proposal["facades"]
rooms = proposal["rooms"]
levels = {v["id"]: v["floor_z_m"] for v in proposal["levels"]}
contacts = proposal["site"]["points"]
stairs = proposal["stairs"]
routes = {x["id"]: x for x in proposal["routes"]}
tri = np.asarray(terrain["vertices"])[np.asarray(terrain["faces"])]
ta, tb, tc = (tri[:, i] for i in range(3))
jac = (tb[:, 1]-tc[:, 1])*(ta[:, 0]-tc[:, 0])+(tc[:, 0]-tb[:, 0])*(ta[:, 1]-tc[:, 1])
jac[np.abs(jac) < 1e-10] = np.nan


def ground(x, y):
    u = ((tb[:,1]-tc[:,1])*(x-tc[:,0]) + (tc[:,0]-tb[:,0])*(y-tc[:,1]))/jac
    v = ((tc[:,1]-ta[:,1])*(x-tc[:,0]) + (ta[:,0]-tc[:,0])*(y-tc[:,1]))/jac
    w = 1-u-v
    z = u*ta[:,2] + v*tb[:,2] + w*tc[:,2]
    return max(z[(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6)], default=float("nan"))


def world(points):
    return np.asarray(points) @ R.T + anchor


def label(ax, x, y, value, *, size=10, color=INK, align="center", bold=False, top=False, transform=None, **kw):
    return ax.text(x,y,value,fontproperties=font_bold if bold else font,fontsize=size,
                   color=color,ha=align,va="top" if top else "center",transform=transform or ax.transData, **kw)


def board(name, subtitle, size=(15,10)):
    fig = plt.figure(figsize=size, facecolor=PAPER)
    fig.text(0.046,0.939,name,fontproperties=font_bold,fontsize=23,color=INK)
    fig.text(0.047,0.902,subtitle,fontproperties=font,fontsize=10.1,color=GRAY)
    fig.add_artist(Line2D([0.045,0.955],[0.882,0.882],color="#b5c9c3",lw=1.0))
    fig.text(0.046,0.023,"中山大学广州南校园  ·  302 英东体育馆  ·  第19批预审  ·  2026年12月",fontproperties=font,fontsize=8.8,color=GRAY)
    fig.text(0.954,0.023,"302-EGYM-R01   /   单位 m",fontproperties=font,fontsize=8.8,color=GRAY,ha="right")
    return fig


def save(fig, filename):
    fig.savefig(images / filename, dpi=152, facecolor=PAPER)
    plt.close(fig)


def rect(ax, box, *, fill=LIGHT, line=TEAL, lw=0.9, **kw):
    x0,x1,y0,y1 = box
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,facecolor=fill,edgecolor=line,linewidth=lw,**kw))


def poly(ax, points, *, fill=LIGHT, line=TEAL, lw=1.15, **kw):
    ax.add_patch(Polygon(points, closed=True, facecolor=fill,edgecolor=line,linewidth=lw,**kw))


def scale(ax,x,y,length=10):
    ax.plot([x,x+length],[y,y],color=INK,lw=1.2)
    for t in [x,x+length/2,x+length]:
        ax.vlines(t,y-0.25,y+0.25,color=INK,lw=0.85)
    label(ax,x+length/2,y-1.65,f"{length:g} m",size=8,color=GRAY)


def north(ax,x,y):
    ax.annotate("",xy=(x,y+4.4),xytext=(x,y),arrowprops={"arrowstyle":"-|>","color":INK,"lw":1.25})
    label(ax,x,y+6,"北",size=9,bold=True)


def title(ax,name,tag=None):
    label(ax,0.01,1.015,name,align="left",size=12,bold=True,transform=ax.transAxes)
    if tag:
        label(ax,0.99,1.015,tag,align="right",size=8.5,color=GRAY,transform=ax.transAxes)


def panel_text(ax, top, heading, body, *, color=TEAL):
    label(ax,0.00,top,heading,align="left",size=13,bold=True,color=color,transform=ax.transAxes)
    label(ax,0.00,top-0.040,body,align="left",size=10.1,top=True,transform=ax.transAxes,linespacing=1.5)


def legend(ax,handles,**kw):
    opts={"prop":font.copy(),"frameon":False,"labelcolor":INK}
    opts["prop"].set_size(8.6)
    opts.update(kw)
    ax.legend(handles=handles,**opts)


def axes_local(ax, xs, ys):
    ax.set_aspect("equal")
    ax.set(xlim=xs,ylim=ys)
    ax.set_axis_off()


# 同坐标叠合和候选屋平面。
fig=board("同坐标体量与周边道路","总务部施工范围图、北向俯视影像和冻结GIS在同一V01坐标下交叉量读")
ax=fig.add_axes([0.055,0.082,0.625,0.766],facecolor=PALE)
ax.set_aspect("equal")
ax.set(xlim=(267,379),ylim=(-113,-23))
ax.set_xticks(np.arange(270,380,10))
ax.set_yticks(np.arange(-110,-22,10))
ax.grid(lw=0.45,color="#c9d1ce",alpha=0.75)
ax.tick_params(axis="both",colors=GRAY,labelsize=8,length=0)
ax.set_xlabel("V01 东向 X (m)",fontproperties=font,size=9,color=GRAY)
ax.set_ylabel("V01 北向 Y (m)",fontproperties=font,size=9,color=GRAY)
for spine in ax.spines.values():
    spine.set_edgecolor("#d1d9d5")
for b in campus["nearby_buildings"]:
    bxy=np.asarray(b["shape"]["coordinates"][0])
    poly(ax,bxy,fill="#e3e3df",line="#9da5a4",lw=0.7)
    if b["part_id"].endswith("000126"):
        label(ax,279.8,-38,"307 体育部",size=10,bold=True)
for r in campus["nearby_roads"]:
    geom=r["geometry_local"]
    entries=[geom["coordinates"]] if geom["type"]=="LineString" else geom["coordinates"]
    for line in entries:
        q=np.asarray(line)
        ax.plot(q[:,0],q[:,1],color="#a7aaa6",lw=2.3,solid_capstyle="round",zorder=1)
label(ax,311.0,-27.8,"岭南路",size=9,color=GRAY,bold=True)
label(ax,341.0,-109.5,"去康乐路",size=9,color=GRAY,bold=True)
q=np.asarray(campus["frozen_plan"]["coordinates"][0])
poly(ax,q,fill="#eddfd3",line=RED,lw=1.4,linestyle="--",zorder=2)
p=np.asarray(proposal["proposed_wall_outline_xy_m"])
poly(ax,p,fill=LIGHT,line=TEAL,lw=1.5,zorder=3)
for heading,item in roofs.items():
    if "uv_box_m" in item:
        x0,x1,y0,y1=item["uv_box_m"]
        poly(ax,world([(x0,y0),(x1,y0),(x1,y1),(x0,y1)]),
             fill="none" if heading=="principal" else "#e5eeeb",line=BLUE,lw=0.9,
             linestyle="-." if heading=="principal" else ":",zorder=4)
for stair in stairs:
    if "EXT" in stair["id"] or "ENTRY" in stair["id"]:
        x0,x1,y0,y1=stair["uv_box_m"]
        poly(ax,world([(x0,y0),(x1,y0),(x1,y1),(x0,y1)]),fill="#dfd1b7",line=BRASS,lw=0.8,zorder=4)
for name, coord in {
    "A 挑空主馆":(0,-2.7),"A2 西翼":(-23.9,-1.8),"A2 东翼":(23.9,-1.8),"B 北副翼":(0,20.2),"南双入口":(0,-19.0)
}.items():
    label(ax,*world([coord])[0],name,size=8.6,bold=True,zorder=5)
line=world([[-18.87,0.10],[18.87,0.10]])
ax.plot(line[:,0],line[:,1],color=BLUE,lw=1.2,linestyle="--",zorder=5)
cx,cy=world([proposal["site"]["circle_uv_m"]])[0]
ax.add_patch(Circle((cx,cy),radius=6.4535,facecolor=GREEN,edgecolor="#6a8967",lw=0.9,zorder=2))
label(ax,cx,cy,"圆草坪",size=8.4,color="#385544",bold=True)
for k,y0 in enumerate([-105.0,-100.0,-95.0]):
    ax.vlines(363.5,y0,y0+3.3,color=GRAY,lw=1.0,alpha=.6)
ax.vlines(363.5,-106.9,-43.8,color=GRAY,lw=.8,alpha=.65,linestyle=":")
label(ax,368.5,-70.1,"东侧\n室外球场",size=8.3,color=GRAY,bold=True)
samples=np.asarray(proposal["source_dimensions"]["ortho_outer_SW_SE_NE_NW_xy_m"])
ax.scatter(samples[:,0],samples[:,1],s=27,facecolors=PAPER,edgecolors=BLUE,linewidths=1.2,zorder=6)
north(ax,374,-38.5)
scale(ax,270.7,-106,10)
legend(ax,[Patch(facecolor="#eddfd3",edgecolor=RED,label="冻结旧轮廓"),
           Patch(facecolor=LIGHT,edgecolor=TEAL,label="候选墙脚"),
           Line2D([],[],marker="o",markerfacecolor=PAPER,markeredgecolor=BLUE,ls="",label="正射屋缘读点"),
           Patch(facecolor="#dfd1b7",edgecolor=BRASS,label="出入口或外梯")],loc="lower left",bbox_to_anchor=(0.001,0.08))
ann=fig.add_axes([0.714,0.090,0.239,0.746])
ann.set_axis_off()
panel_text(ann,0.98,"60.30 × 30.90 m","A主馆和A2两翼的通长带\n中央高跨宽36.38 m\nB副翼北凸8.11 m")
panel_text(ann,0.775,"2,023.30 m²","候选墙脚投影\n冻结投影 2,272.12 m²\n交集 1,893.76 m²")
panel_text(ann,0.572,"平面控制","施工图绿线沿楼体放样\n12907 mm 尺寸标在圆草坪\n南面草坪、球场及外梯校方向\n屋缘读点不等同于墙脚")
panel_text(ann,0.31,"原点与时期","EPSG:32649，V01固定原点\n向东 X，向北 Y\n高程采用项目显示 EGM2008\n体量采用2024维修后沿用状态")
save(fig,"01 同坐标体量叠图.png")


# 四向肌理与屋顶。
fig=board("四向开间与屋盖","立面按建筑构造轴绘制。实线照片支持，灰蓝件为按本栋条件定尺的候选。")
gs=fig.add_gridspec(3,2,left=.054,right=.947,bottom=.073,top=.836,hspace=.34,wspace=.13,height_ratios=[1,1,1.48])


def baseline_ax(ax,width):
    ax.set_xlim(-width-1.4,width+1.4)
    ax.set_ylim(15.45,30.85)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.hlines(16.0,-width,width,color="#a0ad9e",lw=0.9)
    ax.hlines(levels["L2"],-width,width,color="#b2c8c5",lw=.55,linestyle=":")
    ax.hlines(levels["L1"],-width,width,color="#b2c8c5",lw=.55,linestyle=":")


def strip(ax,span,z,panes=4,*,color="#93babd"):
    x0,x1=span
    z0,z1=z
    rect(ax,(x0,x1,z0,z1),fill=color,line="#517677",lw=.55)
    for i in range(1,panes):
        x=x0+(x1-x0)*i/panes
        ax.vlines(x,z0,z1,color=PAPER,lw=.34)


def long_face(ax,direction):
    unit=facades[direction]
    baseline_ax(ax,31)
    title(ax,"南 · 康乐路与馆名广场" if direction=="south" else "北 · 岭南路与 B 副翼",
          "FAC-S24 / FAC-HIST" if direction=="south" else "CAD-24 / INT-26-V")
    rect(ax,(-30.14,-18.19,16.17,25.94),fill="#e1e6df",line="#647c79")
    rect(ax,(18.19,30.14,16.08,25.88),fill="#e1e6df",line="#647c79")
    rect(ax,(-18.19,18.19,16.24,27.0),fill="#e2dfcf",line="#626758")
    rect(ax,(-18.87,18.87,26.73,28.46),fill="#c0c9c6",line="#536767",lw=.85)
    ax.vlines(np.arange(-18.61,18.8,.55),26.79,28.42,color="#7c9794",lw=.28)
    ax.hlines(29.53,-17.8,17.8,color="#789d9d",lw=.65,linestyle=":")
    if direction=="south":
        for u in unit["piers_m"]:
            poly(ax,[(u-.32,16.60),(u+.34,16.60),(u+.34,25.78),(u+.17,26.72),(u-.14,26.72),(u-.32,25.78)],
                 fill="#c5bba2",line="#8d8062",lw=.55)
        for span in unit["main_window_spans_m"]:
            strip(ax,span,unit["main_window_z_m"],5)
        rect(ax,(-3.38,3.38,21.63,22.65),fill="#f1eee1",line="#8f8b78",lw=.52)
        label(ax,0,22.12,"館育體東英",size=7.3,color="#444f4d",bold=True)
        for span in unit["mid_wing_windows_m"]:
            strip(ax,span,(21.61,22.87),4)
            strip(ax,span,(24.41,24.88),5)
            if min(abs(k) for k in span)>24.0:
                strip(ax,span,(17.90,18.79),4)
        for x0,x1 in unit["canopy_spans_m"]:
            rect(ax,(x0,x1,18.93,19.81),fill="#d5cbb4",line=BRASS,lw=.6,zorder=5)
            x=(x1+x0)/2
            strip(ax,(x-1.26,x+1.26),(16.60,18.87),4)
            rect(ax,(x0+.04,x0+.47,16.11,19.1),fill="#d4cbb3",line=BRASS,lw=.5,zorder=5)
            rect(ax,(x1-.47,x1-.04,16.11,19.1),fill="#d4cbb3",line=BRASS,lw=.5,zorder=5)
    else:
        for span in unit["high_windows_m"]:
            strip(ax,span,unit["high_window_z_m"],4,color="#b3cbcc")
        for span in [(-28.8,-24.0),(-23.7,-18.9),(19.10,24.00),(24.38,29.7)]:
            strip(ax,span,(21.52,22.72),4,color="#b3cbcc")
            strip(ax,span,(24.20,24.79),4,color="#bfcece")
        rect(ax,(-13.30,12.89,16.45,19.90),fill="#bfcac5",line="#7b8d89",lw=.8,zorder=4)
        rect(ax,(-9.25,8.77,16.45,20.60),fill="#c9d3cb",line="#6d837e",lw=.8,zorder=5)
        rect(ax,(-1.04,1.04,16.60,19.11),fill="#92afb0",line=TEAL,lw=.65,zorder=6)
        rect(ax,(-7.25,-4.05,17.93,18.97),fill="#abc0c0",line=TEAL,lw=.60,zorder=6)
        rect(ax,(3.98,6.98,17.99,18.92),fill="#a4b8b6",line=TEAL,lw=.60,zorder=6)
    label(ax,31.3,28.58,"Z28.46",size=7.6,color=GRAY,align="right")


def short_face(ax,direction):
    baseline_ax(ax,23.0)
    unit=facades[direction]
    east=direction=="east"
    title(ax,"东 · 室外场地与侧梯" if east else "西 · 307侧高脚与侧梯","CAD-24 / ORTHO-G")
    order=1 if east else -1
    rect(ax,(-15.45,15.45,16.14,25.89),fill="#e1e6df",line="#647c79")
    poly(ax,[(-15.70,25.88),(-15.70,28.46),(0,29.53),(15.70,28.46),(15.70,25.88)],fill="#c5ceca",line="#647c79",lw=.70)
    extent=np.array([15.45,23.56])*order
    rect(ax,(min(extent),max(extent),16.33,20.60),fill="#c9d3cb",line="#6d837e",lw=.72)
    for j,span in enumerate(unit["main_L2_spans"]):
        s=np.sort(np.asarray(span)*order)
        strip(ax,s,(21.56,22.82),4 if j!=2 else 6,color="#abc7c6")
        strip(ax,s,(24.12,24.70),5,color="#b2c9c6")
        if j in (0,2,4):
            strip(ax,s,(17.83,18.66),4,color="#bdccca")
    u=unit["doors_L2_m"][0]*order
    rect(ax,(u-.84,u+.84,20.2,22.65),fill="#a2bcbc",line="#4e7374",lw=.7)
    step_side=-1 if east else 1
    if east:
        outline_short=[(-9.54,16.09),(-8.15,16.09),(-7.5,17.8),(-4.76,17.8),(-4.76,18.10),(-6.58,18.10),(-8.75,20.18),(-9.6,20.18)]
    else:
        outline_short=[(-9.44,16.12),(-8.03,16.12),(-7.55,17.91),(-4.69,17.91),(-4.69,18.12),(-6.49,18.12),(-8.72,20.21),(-9.58,20.21)]
    poly(ax,[(a*order,b) for a,b in outline_short],fill="#d6c5a4",line=BRASS,lw=.65,zorder=5)
    label(ax,u+3.0*step_side,17.43,"外折梯",size=7.6,color=BRASS,bold=True)
    label(ax,max(extent)-.22,20.70,"B副翼",size=7.3,color=GRAY,align="right")
    label(ax,-21.0,28.83,"主脊 Z29.53",size=7.4,color=GRAY,align="left")


long_face(fig.add_subplot(gs[0,0]),"south")
long_face(fig.add_subplot(gs[0,1]),"north")
short_face(fig.add_subplot(gs[1,0]),"east")
short_face(fig.add_subplot(gs[1,1]),"west")
cap=fig.add_subplot(gs[2,0])
axes_local(cap,(-38,39),(-19,28.5))
title(cap,"俯视屋面分段","单列主脊 / 前后排水")
poly(cap,outline,fill="#ebebe5",line="#6c8181",lw=.95)
for k,name in (("west","西平顶"),("east","东平顶"),("principal","主馆双坡")):
    box=roofs[k]["uv_box_m"]
    rect(cap,box,fill="#e0e7df" if k!="principal" else "#d2e6e2",line=BLUE,lw=.75)
    label(cap,(box[0]+box[1])/2,(box[2]+box[3])/2+4.7,name,size=8.25,bold=True)
poly(cap,roofs["north"]["polygon_uv_m"],fill="#cad7c9",line=TEAL,lw=.80)
label(cap,-.2,20.1,"B 低平顶",size=8.2,bold=True)
cap.hlines(.10,-18.87,18.87,colors=BLUE,linestyles="--",lw=1)
for x in [-13,-7,0,7,13]:
    cap.annotate("",xy=(x,13.9),xytext=(x,7.0),arrowprops={"arrowstyle":"->","color":TEAL,"lw":.85})
    cap.annotate("",xy=(x,-13.9),xytext=(x,-6.3),arrowprops={"arrowstyle":"->","color":TEAL,"lw":.85})
north(cap,34.4,15.6)
scale(cap,23,-14.6,10)
notes=fig.add_subplot(gs[2,1])
notes.set_axis_off()
panel_text(notes,.97,"南面构造","砖壁柱顶上斜收，凹口、窗框和檐下滴水有厚度。\n两侧石门罩延伸至台阶，中央题匾落在整段实墙。")
panel_text(notes,.68,"侧墙与北副楼","东、西开间分别按外梯落位和房间用途设置。\n北侧翼肩、下屋面、收口和换气边分段可查。")
panel_text(notes,.39,"推定边界","南面按同楼照片估计。北低墙及侧梯远端窗洞受遮挡。\n走廊、墙脚与各翼近看方向从同栋结构逐一调整。")
save(fig,"02 四向开间与屋顶.png")


# 逐层房间和行走线。
labels={
    "L1-HALL":"主馆排球与多用厅","L1-E-FOY":"东门厅","L1-E-LINK":"东翼走廊","L1-E-STAIR":"东内梯","L1-E-KIT":"东器材库","L1-E-LOCK":"东更衣","L1-E-WC":"东卫生间",
    "L1-W-FOY":"西门厅","L1-W-LINK":"西翼走廊","L1-W-STAIR":"西内梯","L1-W-KIT":"西器材室","L1-W-AID":"急救准备","L1-W-WC":"西卫生间",
    "L1-B-PASS":"北连廊","L1-B-WORK":"器材整理","L1-B-MEP":"通风设备","L2-E-PP":"乒乓球室","L2-W-FLEX":"击剑与训练","L2-E-STAIR":"东二层前室","L2-W-STAIR":"西二层前室","L2-E-STORE":"器具指导间","L2-W-WARM":"热身教具间"
}


def draw_stair(ax, item, simple=False):
    x0,x1,v0,v1=item["uv_box_m"]
    color=BRASS
    rect(ax,(x0,x1,v0,v1),fill="#e4d4af",line=color,lw=.68,zorder=7)
    if simple:
        for k in range(1,4):
            y=v0+(v1-v0)*k/4
            ax.hlines(y,x0,x1,color=color,lw=.4,zorder=8)
    else:
        ax.hlines((v0+v1)/2,x0+.3,x1-.3,color=color,lw=.6,zorder=8)
        for k in range(1,12):
            x=x0+(x1-x0)*k/12
            ax.vlines(x,v0,v1,color=color,lw=.33,zorder=8)


def draw_route(ax, ident, colour, style="-"):
    path = np.asarray(routes[ident]["uv"])
    ax.plot(path[:,0],path[:,1],color=colour,lw=1.51,linestyle=style,zorder=10,solid_capstyle="round")
    for j in (1,len(path)-2):
        ax.add_patch(FancyArrowPatch(path[j],path[j+1],arrowstyle="-|>",mutation_scale=9,color=colour,lw=1.0,zorder=11))
    ax.scatter(*path[0],marker="o",s=13,facecolor=PAPER,edgecolor=colour,zorder=11)


def draw_room_boxes(ax, level):
    for item in rooms:
        if item["level"]!=level:
            continue
        u0,u1,v0,v1=item["uv_box_m"]
        use=item["use"]
        color="#cbded9" if item["use_state"]!="inferred" else "#e8e9df"
        if use == "circulation":
            color="#f1e7cd"
        rect(ax,[u0,u1,v0,v1],fill=color,line="#7b9291",lw=0.72,zorder=2)
        if item["id"]=="L1-HALL":
            label(ax,.0,12.5,labels[item["id"]],size=9.7,bold=True,zorder=4)
        elif u1-u0<3.05:
            label(ax,(u0+u1)/2,(v0+v1)/2,labels[item["id"]],size=7.3,bold=True,rotation=90,zorder=4)
        elif item["id"]=="L2-E-PP":
            label(ax,(u0+u1)/2,13.9,labels[item["id"]],size=8.2,bold=True,zorder=4)
        elif item["id"]=="L2-W-FLEX":
            label(ax,(u0+u1)/2,13.9,labels[item["id"]],size=8.2,bold=True,zorder=4)
        elif item["id"].endswith("STAIR"):
            label(ax,(u0+u1)/2,v0+.58,labels[item["id"]],size=7.1,bold=True,zorder=9)
        else:
            label(ax,(u0+u1)/2,(v0+v1)/2,labels[item["id"]],size=7.8,bold=True,zorder=4)
        for x,y,w in item.get("doors_uv_m",[]):
            if abs(x-u0)<.3 or abs(x-u1)<.3:
                ax.vlines(x,y-w/2,y+w/2,color=PAPER,lw=2.3,zorder=5)
                ax.vlines(x,y-w/2,y+w/2,color=GREEN,lw=0.9,zorder=6)
            else:
                ax.hlines(y,x-w/2,x+w/2,color=PAPER,lw=2.3,zorder=5)
                ax.hlines(y,x-w/2,x+w/2,color=GREEN,lw=.9,zorder=6)


for level in ("L1","L2"):
    g=level=="L1"
    fig=board("一层独立平面 · 训练比赛与出入口" if g else "二层独立平面 · 两翼和挑空关系",
              "物件与门洞为放样关系，功能依据及落位推定见预审骨架。" if g else "二楼乒乓室有当期证据，暂按东翼放样，西翼综合训练沿用历史功能。",(16.0,10.1))
    ax=fig.add_axes([0.045,0.083,0.67,0.753])
    axes_local(ax,(-42.5,42.5),(-47.5,38.0) if g else (-21.2,26))
    poly(ax,outline,fill="#f1f3ec",line=INK,lw=1.25,zorder=1)
    draw_room_boxes(ax,level)
    if g:
        for court in proposal["hall_program"]["volleyball_rects_uv_m"]:
            rect(ax,court,fill="#d2dfd0",line="#577c67",lw=1.1,zorder=5)
            x0,x1,_,_=court
            ax.hlines([-3,0,3],x0,x1,colors=["#718978",INK,"#718978"],linewidths=[.45,1.12,.45],zorder=5)
            ax.scatter([x0-.5,x1+.5],[0,0],s=14,marker="s",facecolors=TEAL,edgecolors=INK,linewidths=.32,zorder=6)
        ax.vlines(0,-12.35,12.35,color=BLUE,linestyles=(0,(5,2)),lw=1.25,zorder=6)
        label(ax,0,-12.8,"吊帘端部通行",size=7.5,color=BLUE,zorder=6)
        for sign in (-1,1):
            for y in np.arange(-7.0,7.5,.91):
                rect(ax,(sign*15.7-.19,sign*15.7+.19,y-.19,y+.19),fill="#b7c3b3",line="#728976",lw=.38,zorder=6)
        for x in (-9.0,9.0):
            ax.add_patch(Arc((x,13.15),1.9,1.2,theta1=180,theta2=360,lw=.7,color=TEAL,zorder=6))
        u,v=proposal["site"]["circle_uv_m"]
        ax.add_patch(Circle((u,v),6.4535,facecolor=GREEN,edgecolor="#6a8967",lw=.85,zorder=2))
        label(ax,u,v,"前庭圆草坪",size=8,bold=True)
        label(ax,7.5,-45.6,"康乐路支路",size=7.4,color=GRAY,align="left",zorder=8)
        for s in stairs:
            draw_stair(ax,s,simple="ENTRY" in s["id"])
        for ident,c,sty in [("STREET-TO-A",TEAL,"-"),("STREET-N-B",BLUE,"--")]:
            draw_route(ax,ident,c,sty)
    else:
        rect(ax,(-18.16,18.16,-15.40,15.39),fill="#f0f0ed",line="#a6b5ad",lw=.7,zorder=2)
        ax.vlines(0,-12.2,12.2,color="#afbebc",lw=.62,linestyle=":",zorder=3)
        label(ax,0,1.8,"主馆通高",size=16,color=GRAY,bold=True,zorder=5)
        label(ax,0,-1.0,"一层球场在下方",size=9,color=GRAY,zorder=5)
        for u,v in proposal["hall_program"]["night_photo_table_centres_uv_m"]:
            rect(ax,(u-1.37,u+1.37,v-.7625,v+.7625),fill="#a9d2ce",line=BLUE,lw=.75,zorder=5)
            ax.vlines(u,v-.84,v+.84,color=BLUE,lw=.75,zorder=5)
        rect(ax,(-26.1,-24.1,-2.38,11.62),fill="#d7ddd3",line="#779486",lw=.85,zorder=5)
        ax.hlines([1.62,4.62,7.62],-26.1,-24.1,color="#7e9692",lw=.7,zorder=5)
        for s in stairs:
            if "STAIR" in s["id"] or "EXT" in s["id"]:
                draw_stair(ax,s)
        draw_route(ax,"STREET-TO-E2",TEAL)
        draw_route(ax,"STREET-TO-W2",BLUE)
    north(ax,39.5,16)
    scale(ax,24.2,-43.3 if g else -17.8,10)
    notes=fig.add_axes([0.741,0.122,0.215,0.70])
    notes.set_axis_off()
    if g:
        panel_text(notes,.98,"A 主馆","场地通高，排球两片。\n吊帘将横向空间分隔。\n篮架、球网、护墙与活动椅\n分别登记三维部件。")
        panel_text(notes,.746,"双门与外侧通路","南两处进馆，东门主路线。\n北后勤门通器材工作间。\n东西外侧梯到二层前室。")
        panel_text(notes,.522,"A2 与 B","A2内梯分别到两端二楼。\n功能陈设紧靠各室用途。\n北中B为单层与两处短肩。")
    else:
        panel_text(notes,.98,"东西并置","主厅跨中通高。\n两翼各有独立楼梯前室。\n两处外梯分别设真支承。")
        panel_text(notes,.75,"东翼乒乓","同图见六桌成列估计。\n配置长帘、挡板、空调、\n备用器具、计分和坐凳。")
        panel_text(notes,.51,"西翼训练","击剑历史用法有证据。\n更小南间布训练与教具。\n实际用房方向与隔墙待补。")
    save(fig,"03 一层平面与通行.png" if g else "04 二层平面与通行.png")


# 场地的两个独立切向，不调用建模器。
fig=board("双剖面与场地交接","相同V01高程显示参考。西侧冻结采样与施工图相对趋势有冲突，由局部剖面控制挖填和接边。")
for j,(key,xs,pos) in enumerate((("EW",(-47,47),[.072,.474,.866,.367]),("NS",(-46.5,40),[.072,.090,.866,.342]))):
    ax=fig.add_axes(pos,facecolor=PALE)
    ax.set(xlim=xs,ylim=(14.2,36.8))
    ax.grid(color="#d8ded8",lw=.45)
    ax.set_yticks([15,18,20.2,23,26,29.53,34.55])
    ax.set_yticklabels(["15","18","20.20","23","26","29.53","34.55"],fontsize=8,color=GRAY)
    ax.set_xlabel("建筑轴向 (m)",fontproperties=font,size=8,color=GRAY)
    ax.tick_params(axis="x",labelsize=8,labelcolor=GRAY,length=0)
    for spine in ax.spines.values():
        spine.set_edgecolor("#d1d9d5")
    ax.set_ylabel("显示标高 Z",fontproperties=font,size=8,color=GRAY)
    seq=np.linspace(*xs,281)
    if key=="EW":
        locations=world([(a,-7.1) for a in seq])
        axis_fixed=[-42.3,-39.0,-37.8,-36.0,-30.7,-29.8,30.3,35.7,38.8,40.1,43.0]
        target=[None,None,16.28,16.15,16.14,16.16,15.96,15.97,15.85,None,None]
        title(ax,"A–A  西向东 · 外梯与局部挡土", "切线 v = −7.1 m")
        for sx in (-1,1):
            rect(ax,(-30.15,-18.19,16.60,25.56) if sx<0 else (18.19,30.15,16.60,25.49),fill="#dce5dc",line=TEAL,lw=.85,zorder=5)
            ax.hlines(levels["L2"],-30.13 if sx<0 else 18.21,-18.21 if sx<0 else 30.13,color=TEAL,lw=1.25,zorder=6)
            ax.plot([sx*35.9,sx*35.0,sx*32.1,sx*32.1,sx*30.2],[16.15 if sx<0 else 15.97,16.43,18.2,18.6,20.20],color=BRASS,lw=2.0,zorder=6)
            label(ax,sx*24.0,23.32,"西A2二层" if sx<0 else "东A2二层",size=8.4,bold=True,zorder=6)
        rect(ax,(-18.18,18.18,16.60,28.93),fill="#e7eeea",line=TEAL,lw=.9,zorder=3)
        ax.hlines(25.93,-18.19,18.19,color=BLUE,lw=.9,linestyle="--",zorder=4)
        ax.hlines(28.96,-18.75,18.75,color=BLUE,lw=2.0,zorder=6)
        ax.hlines(16.60,-30.15,30.15,color=TEAL,lw=1.65,zorder=6)
        ax.vlines(-39.0,16.24,18.52,color=BRASS,lw=1.9,zorder=7)
        label(ax,-41.5,19.0,"西挡土交接",size=7.8,color=BRASS,zorder=9)
        label(ax,0,22.15,"场馆通高 · 侧翼夹层",size=10,bold=True,zorder=7)
        ax.hlines(campus["display_roof_z_m"],-31.5,31.3,color=RED,lw=1.05,linestyle="--",zorder=7)
    else:
        locations=world([(0,a) for a in seq])
        axis_fixed=[-45.0,-37.0,-29.0,-20.0,-15.6,15.40,23.58,27.9,33.0,37.0]
        target=[None,15.47,15.57,15.91,16.06,16.17,16.36,16.74,None,None]
        title(ax,"B–B  南向北 · 主屋脊和北副翼", "切线 u = 0.0 m")
        poly(ax,[(-15.45,16.60),(15.45,16.60),(15.45,28.46),(0.1,29.53),(-15.45,28.46)],fill="#e7eeea",line=TEAL,lw=1.0,zorder=3)
        ax.plot([-15.7,0.1,15.7],[28.46,29.53,28.46],color=BLUE,lw=1.86,zorder=5)
        for n in np.arange(-14,14,2.0):
            ax.plot([n,n+1,n+2],[25.93,27.38,25.93],color=BLUE,lw=.59,zorder=5)
        ax.hlines(25.93,-15.3,15.4,color=BLUE,lw=.70, zorder=5)
        rect(ax,(15.45,23.56,16.60,20.60),fill="#dbe5db",line=TEAL,lw=.88,zorder=5)
        label(ax,19.5,18.61,"B副翼",size=8.3,bold=True,zorder=6)
        label(ax,0,21.88,"A主馆",size=9.8,bold=True,zorder=5)
        label(ax,-33.1,16.65,"南圆草坪",size=7.8,color=GRAY,zorder=7)
        label(ax,34.2,18.62,"北校道",size=7.7,color=GRAY,zorder=7)
        ax.hlines(campus["display_roof_z_m"],-18.8,18.5,color=RED,lw=1.05,linestyle="--",zorder=7)
    samples=[ground(*p) for p in locations]
    vfixed=[ground(*world([uv])[0]) if z is None else z for uv,z in zip([(a,-7.1) if key=="EW" else (0,a) for a in axis_fixed],target)]
    proposed=np.interp(seq,axis_fixed,vfixed)
    sb=np.asarray(samples)
    keep=(seq>=axis_fixed[0])&(seq<=axis_fixed[-1])
    proposed=np.where(keep,proposed,sb)
    ax.fill_between(seq,sb,proposed,where=sb>proposed,color="#cfac9b",alpha=.73,zorder=1.7)
    ax.fill_between(seq,sb,proposed,where=sb<proposed,color="#a3c7b7",alpha=.76,zorder=1.7)
    ax.plot(seq,sb,color=RED,lw=1.1,linestyle="--",zorder=2.3)
    ax.plot(seq,proposed,color="#3e766c",lw=1.3,zorder=2.4)
    if j==0:
        legend(ax,[Line2D([],[],color=RED,ls="--",label="冻结地表 / 旧平屋面"),
                   Line2D([],[],color="#3e766c",label="候选显示地表"),
                   Patch(facecolor="#cfac9b",label="挖"),
                   Patch(facecolor="#a3c7b7",label="填")],loc="upper right",ncol=2)
save(fig,"05 双剖面与场地.png")
print("已写入",len(list(images.glob("*.png"))),"幅预审图")



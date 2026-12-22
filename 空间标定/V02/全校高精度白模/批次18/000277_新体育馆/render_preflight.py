from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
import numpy as np

OUT = Path(__file__).resolve().parent
V02 = OUT.parents[2]
LIBRARY = V02 / "全校高精度白模"
ASSIGN = LIBRARY / "批次18" / "000277_新体育馆"
FOOD = LIBRARY / "批次17" / "000278_松涛园"
D = json.loads((OUT / "预审骨架.json").read_text(encoding="utf-8-sig"))
C = json.loads((ASSIGN / "campus_input.json").read_text(encoding="utf-8-sig"))
S = json.loads((FOOD / "campus_input.json").read_text(encoding="utf-8-sig"))
with gzip.open(ASSIGN / "terrain_input.json.gz","rt",encoding="utf-8") as fh:
    T = json.load(fh)
FROZEN = np.asarray(C["frozen_plan"]["coordinates"][0])
CENTER = np.asarray(D["coordinates"]["center_xy"])
AXES = np.asarray([D["coordinates"]["u_east"], D["coordinates"]["v_north"]])
R, Z = D["extents_uv"], D["z"]
INK, MUTED, GRID = "#20343b", "#53696f", "#d8e3e5"
FZ, WALL, BLUE, GREEN, OCHRE = "#8d6672", "#905835", "#377c98", "#1c6d57", "#b48221"
ROOM, TRAIN, SPECTATOR, MORE = "#e7f2ef", "#d6eaf1", "#dceae0", "#eee8db"
ROUTES = {"B1":"#944f68", "L1":"#2b657e", "L2":"#0c735b", "L3":"#835a2b"}

font_file = "C:/Windows/Fonts/msyh.ttc"
fontManager.addfont(font_file)
mpl.rcParams["font.family"] = FontProperties(fname=font_file).get_name()
mpl.rcParams.update({"axes.unicode_minus":False, "text.color":INK, "axes.labelcolor":MUTED,
                     "xtick.color":MUTED,"ytick.color":MUTED, "axes.spines.top": False,
                     "axes.spines.right":False, "axes.edgecolor":"#aebfc1", "font.size":9})

def world(points):
    return np.asarray(points) @ AXES + CENTER

def rect_points(rect):
    x0,y0,x1,y1 = rect
    return np.asarray([(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)])

def outline(ax, rect, color, *, transform=False, ls="-", lw=1.5, fill=None, alpha=1):
    points=rect_points(rect)
    if transform:
        points = world(points)
    if fill is not None:
        ax.add_patch(Polygon(points,closed=True,facecolor=fill,edgecolor="none",zorder=2,alpha=alpha))
    ax.plot(*points.T,ls=ls,color=color,lw=lw,zorder=4,alpha=alpha)

def title(fig, text, desc):
    fig.text(.06,.953,text,fontsize=24,weight="bold",ha="left",va="top")
    fig.text(.061,.915,desc,fontsize=10,color=MUTED,ha="left",va="top")

def save(fig, name):
    fig.savefig(OUT / name, dpi=170, facecolor="white")
    plt.close(fig)

def route(ax, coords, color, *, dashed=False, thick=2.05):
    nodes=np.asarray(coords)
    ax.plot(*nodes.T,color=color,lw=thick,ls="--" if dashed else "-",zorder=11,
            solid_capstyle="round",dash_capstyle="round")
    ax.scatter(*nodes[[0]].T,s=21,facecolor="white",edgecolor=color,zorder=12,linewidth=1.15)
    if len(nodes)>1:
        ax.annotate("",xy=nodes[-1],xytext=nodes[-2],
                    arrowprops={"arrowstyle":"-|>","color":color,"lw":thick},zorder=12)

def grid(ax):
    ax.grid(color=GRID,lw=.55,alpha=.65,zorder=0)
    ax.set_axisbelow(True)

def arrow(ax,point,text,at, color=INK):
    ax.annotate(text,xy=point,xytext=at,ha="center",va="center",color=color,
                fontsize=8, linespacing=1.2, zorder=20,
                arrowprops={"arrowstyle":"-","color":color,"lw":.85},
                bbox={"facecolor":"white","edgecolor":"none","alpha":.91,"pad":2.1})

tri=np.asarray(T["vertices"])[np.asarray(T["faces"])]
ab=tri[:,1,:2]-tri[:,0,:2]
ac=tri[:,2,:2]-tri[:,0,:2]
det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
available=np.abs(det)>1e-12
clean=np.where(available,det,1)

def frozen_z(p):
    q=world(p)-tri[:,0,:2]
    m=(q[:,0]*ac[:,1]-q[:,1]*ac[:,0])/clean
    n=(ab[:,0]*q[:,1]-ab[:,1]*q[:,0])/clean
    hits=np.flatnonzero(available & (m>=-1.e-8) & (n>=-1.e-8) & (m+n<=1+1.e-8))
    if not hits.size:
        return np.nan
    i=hits[0]
    z=tri[i,:,2]
    return z[0]+m[i]*(z[1]-z[0])+n[i]*(z[2]-z[0])

def torso_section(ax, axis):
    i=0 if axis=="u" else 1
    ax.set_xlim(-67,67)
    ax.set_ylim(0,46)
    grid(ax)
    directions="西 ← u → 东" if i==0 else "南 ← v → 北"
    ax.set_xlabel(f"{directions}（m）",labelpad=2)
    ax.set_ylabel("显示 Z（m）",labelpad=4)
    lines=np.linspace(-65,65,200)
    zz=np.array([frozen_z((s,0) if i==0 else (0,s)) for s in lines])
    ax.plot(lines,zz,color="#667a50",lw=1.3,ls=":",zorder=1)
    old_half=(45.72,48.79)[i]
    ax.plot([-old_half,-old_half,old_half,old_half],[7.5,Z["frozen_old_roof"],Z["frozen_old_roof"],8.4],
            color=FZ,lw=1.2,ls="--")
    for key,level,width,fill in [("b1","B1",39.5,"#e7e0e6"),("l1","L1",40,"#dce9eb"),
                                ("l2","L2",44.8,"#dceae0"),("l3","L3",37.5,"#efe8d9")]:
        half=width if i==0 else {"b1":39.25,"l1":43.75,"l2":47.3,"l3":42.4}[key]
        z=Z[key]
        if key in ("l2","l3"):
            set_back=(22,30.1)[i]
            for s in (-1,1):
                ax.plot([s*half,s*set_back],[z,z],color=GREEN if key=="l2" else OCHRE,lw=1.6,zorder=5)
        else:
            ax.add_patch(Rectangle((-half,z-.19),2*half,.38,facecolor=fill,edgecolor=BLUE,lw=.75,zorder=5))
        ax.text(49.9,z+.72,f"{level}  {z:.2f}",fontsize=7.6,va="center",color=INK)
    wall=(40,43.75)[i]
    for s in (-1,1):
        ax.plot([s*wall,s*wall],[Z["l1"],Z["lower_eave"]-.6],color=WALL,lw=2.0)
        ax.plot([s*(44.8,47.3)[i],s*(44.8,47.3)[i]],[Z["l1"]-.4,Z["l2"]],color=WALL,lw=1.2)
        x_outer=R["lower_eave"][2+i]
        x_inner=R["lower_inner"][2+i]
        upper=R["upper_eave"][2+i]
        shoulder=R["roof_shoulder"][2+i]
        ridge=0 if i==0 else 4.85
        ax.plot([s*x_outer,s*x_inner],[Z["lower_eave"],Z["lower_inner"]],color=BLUE,lw=2.15)
        ax.plot([s*x_inner,s*x_inner],[Z["lower_inner"],Z["upper_clerestory_top"]],color=GREEN,lw=1.5)
        ax.plot([s*upper,s*shoulder,s*ridge],[Z["upper_eave"],Z["shoulder"],Z["ridge"]],color=BLUE,lw=1.97)
    if i==1:
        ax.plot([-4.85,4.85],[Z["ridge"]]*2,color=BLUE,lw=1.9)
        ax.plot([-59.4,-56.4,-53.0,-52.0,-47.1],[9.35,11.95,11.95,12.65,14.7],color=GREEN,lw=2.0)
        ax.plot([47.3,49.1,51.1],[8.70,8.70,7.93],color=GREEN,lw=1.4)
        arrow(ax,(-53.0,11.95),"南广场双段台阶",(-56,19),GREEN)
    else:
        ax.plot([44.8,48,54],[8.70,8.70,8.436],color=GREEN,lw=1.6)
        ax.plot([-44.8,-48,-50],[8.70,8.10,7.52],color=GREEN,lw=1.6)
        arrow(ax,(54,8.43),"东路", (62,3),GREEN)
    ax.text(-61,43.0,"Z42.70 候选主脊",color=BLUE,fontsize=7.5)
    ax.text(-60,30.8,"冻结平顶",color=FZ,fontsize=7.2)

def massing():
    fig=plt.figure(figsize=(15.8,9.4))
    title(fig,"369 栋新体育馆  |  同坐标体量叠图",
          "EPSG:32649 V01 原点平移 · X 东 Y 北 Z 上 · 米 · 预审候选 2026-12-04")
    gs=fig.add_gridspec(2,2,left=.065,right=.966,bottom=.12,top=.864,
                         width_ratios=[1.06,1],wspace=.245,hspace=.355)
    pa=fig.add_subplot(gs[:,0])
    pa.set_aspect("equal")
    for road in C["nearby_roads"]:
        xy=np.asarray(road["geometry_local"]["coordinates"])
        pa.plot(*xy.T,color="#b3c2c6",lw=1.45,zorder=1)
    food=np.asarray(S["frozen_plan"]["coordinates"][0])
    pa.add_patch(Polygon(food,facecolor="#eef0e7",edgecolor="#b2bc9d",lw=1.2))
    pa.plot(*FROZEN.T,color=FZ,ls=(0,(4,3)),lw=1.7,label="冻结 OSM 投影",zorder=6)
    for rect,c,l,w in [("plinth","#a37f53","-.",1.2),("wall",WALL,"-",1.45),
                       ("lower_eave",BLUE,"-",1.7),("upper_eave",GREEN,"-",1.45),
                       ("roof_shoulder",GREEN,":",1.3),("south_outer_stair",OCHRE,"-",1.45)]:
        outline(pa, R[rect],c,transform=True,ls=l,lw=w,fill="#e6f0ed" if rect=="roof_shoulder" else None)
    pa.plot(*world(R["ridge"]).T,color=GREEN,lw=2.0)
    for local,label,at in [((0,-57),"南大阶\n广场至 +6.00",(411,379)),
                           ((45,0),"东临路首层门",(510,414)),
                           ((-45,0),"西首层运动员门",(333,467)),
                           ((0,47),"北后勤门一带",(427,522))]:
        arrow(pa,world(local),label,at,GREEN)
    pa.text(406,352,"359 松涛园",color="#6c7854",ha="center",va="center",fontsize=10)
    pa.text(456,517,"园北路",color=MUTED,fontsize=8)
    pa.annotate("北",xy=(508,512),xytext=(508,488),ha="center",color=INK,weight="bold",
                arrowprops={"arrowstyle":"-|>","lw":1.2,"color":INK})
    pa.plot([369,389],[374,374],color=INK,lw=2.2)
    pa.text(379,370,"20 m",ha="center",color=INK,fontsize=7.4)
    pa.set(xlim=(319,525),ylim=(340,535),xlabel="V01 X（m）",ylabel="V01 Y（m）",
           title="冻结位置、入口与屋面轮廓")
    grid(pa)
    legend=[("冻结投影",FZ,"--"),("台基","#a37f53","-."),("砖墙棱",WALL,"-"),
            ("下檐",BLUE,"-"),("上檐／折坡",GREEN,"-"),("南台阶",OCHRE,"-")]
    pa.legend(handles=[Line2D([0],[0],color=c,lw=1.6,ls=l,label=t) for t,c,l in legend],
              loc="upper center",bbox_to_anchor=(.5,-.1),ncol=3,frameon=False,fontsize=7.7)
    top=fig.add_subplot(gs[0,1])
    top.set_title("东西剖视 · 东西门、环廊、看台侧")
    torso_section(top,"u")
    bottom=fig.add_subplot(gs[1,1])
    bottom.set_title("南北剖视 · 南正阶、北后勤与主场挑空")
    torso_section(bottom,"v")
    fig.text(.065,.039,"南正对 359 松涛园。现状轮廓、设计 +6.000 层差和冻结算法展示高程，分别保留来源。草图中的 EGM2008 最终面高均属建模推定。",fontsize=9,color=MUTED)
    save(fig,"同坐标体量叠图.png")

def courts(ax):
    outline(ax,(-7.5,-14,7.5,14),BLUE,lw=1.0)
    ax.plot([-7.5,7.5],[0,0],color=BLUE,lw=.65,zorder=5)
    ax.add_patch(mpl.patches.Circle((0,0),1.8,fill=False,edgecolor=BLUE,lw=.6,zorder=5))
    for n in (-1,1):
        ax.add_patch(Rectangle((-2.45,min(n*14,n*8.2)),4.9,5.8,fill=False,edgecolor=BLUE,lw=.65,zorder=5))
        ax.plot([-2.0,2.0],[n*12.8,n*12.8],color=GREEN,lw=1.05,zorder=6)
    for x in [-15.6,-5.2,5.2,15.6]:
        for y in [-22.2,-7.4,7.4,22.2]:
            outline(ax,(x-3.05,y-6.7,x+3.05,y+6.7),"#85b39f",ls=":",lw=.5)

def floors():
    fig=plt.figure(figsize=(13.9,13.4))
    title(fig,"369 栋新体育馆  |  逐层结构与通行",
          "主场挑空贯穿首层、观众夹层和局部上层。圆点为路线起点，箭头为寻路终点。")
    gs=fig.add_gridspec(2,2,left=.07,right=.965,bottom=.088,top=.882,hspace=.29,wspace=.21)
    section_labels=[
       ("B1","武术、教学用房与设备","层位证据限于武术室及负一层周转，其他房间的位置为推定"),
       ("L1","主运动场、东接待、西备赛","东路可到场边，西侧独立进场，北门接场务"),
       ("L2","+6.00 观众入口与环形平台","由南广场上主阶，经门厅到看台入口"),
       ("L3","局部后排看台、视听和计时","L2 南门经东南角楼梯进入局部上层")]
    for j,(level,caption,note) in enumerate(section_labels):
        ax=fig.add_subplot(gs[j//2,j%2])
        ax.set_aspect("equal")
        grid(ax)
        ax.set(xlim=(-57,57),ylim=(-65,56),xticks=(-40,-20,0,20,40),yticks=(-60,-40,-20,0,20,40))
        ax.set_title(f"{level} · {caption} · Z{Z[level.lower()]:.2f} m",fontsize=12.5,weight="bold",pad=8)
        ax.plot([-54,-50],[-58,-58],color="#afbfc1",lw=1.2)
        ax.annotate("",xy=(-52,50),xytext=(-52,42),arrowprops={"arrowstyle":"-|>","color":MUTED,"lw":1.1})
        ax.text(-52,52,"北",color=MUTED,fontsize=7.5,ha="center")
        outline(ax,R["wall"],"#98a5a3",ls=":")
        if level=="L2":
            outline(ax,R["plinth"],GREEN,ls="-.",fill="#f0f5ef",lw=1.0)
            outline(ax,R["south_outer_stair"],OCHRE,lw=1.2)
            for y in np.linspace(-59,-47.7,9):
                ax.plot([-17,17],[y,y],color="#c8b188",lw=.55,zorder=4)
        if level=="B1":
            outline(ax,R["b1_slab"],FZ,ls="--",lw=1.15)
        if level in ("L2","L3"):
            outline(ax,R["arena"],BLUE,ls="--",lw=.9,fill="white")
            ax.text(0,3,"主馆挑空",ha="center",va="center",fontsize=12,color="#71909e")
            ax.text(0,-6,"中央活动区投影 60 × 43 m",ha="center",va="center",fontsize=8,color=MUTED)
            ax.add_patch(Rectangle((-38,-41),5.5,9.4,fill=False,edgecolor=ROUTES[level],ls=":",lw=1.0))
            ax.add_patch(Rectangle((33,-41),5.5,9.4,fill=False,edgecolor=ROUTES[level],ls=":",lw=1.0))
        for data in (r for r in D["rooms"] if r["level"]==level):
            rr=data["rect"]
            state=data["state"]
            fill=TRAIN if data["id"]=="L1-ARENA" else SPECTATOR if "STANDS" in data["id"] else MORE if state=="inferred" else ROOM
            outline(ax,rr,INK,ls="--" if state=="inferred" else "-",lw=.65,fill=fill)
            x0,y0,x1,y1=rr
            if data["id"]=="L1-ARENA":
                courts(ax)
                ax.text(0,22,"主馆运动场",ha="center",va="center",fontsize=9,weight="bold",
                        bbox={"facecolor":"#edf6f8","edgecolor":"none","pad":3},zorder=19)
                continue
            name=data["name"]
            if x1-x0<14 and len(name)>4:
                name=name[:4]+"\n"+name[4:]
            ax.text((x0+x1)/2,(y0+y1)/2,name,ha="center",va="center",fontsize=7.05,zorder=10)
        r=D["routes_uv"][level]
        if "approach" in r:
            route(ax,r["approach"],"#abbabb",dashed=True,thick=1.25)
            ax.text(48,3 if level=="B1" else -48,"上一层投影",ha="center",va="center",fontsize=7.25,color=MUTED)
        route(ax,r["points"],ROUTES[level])
        if "secondary" in r:
            route(ax,r["secondary"],ROUTES[level],dashed=True,thick=1.5)
        if "shaft" in r:
            x,y=r["shaft"]
            ax.scatter([x],[y],marker="s",s=36,facecolor="white",edgecolor=ROUTES[level],linewidths=1.4,zorder=15)
        if level=="L2":
            ax.text(0,-62,"南广场",va="center",ha="right",fontsize=7.2,color=GREEN)
        ax.set_xlabel(note,labelpad=8,fontsize=8.6,color=MUTED)
        ax.set_ylabel("楼栋相对轴 v（m）",labelpad=3,fontsize=7.8)
    fig.text(.073,.045,"实线分室标示功能已见文献或照片，其边界均为草图；虚线分室为用途推定。路线最终以保存版落脚、净空和实际门洞验收。",fontsize=9,color=MUTED)
    save(fig,"逐层结构与通行草图.png")

def arch(ax,x,b,h,w,color,alpha=1):
    angle=np.linspace(0,np.pi,20)
    left,right=x-w/2,x+w/2
    shoulders=h-w*.47
    coords=[(left,b),(right,b),(right,shoulders)]
    coords.extend(zip(x+w/2*np.cos(angle),shoulders+w*.47*np.sin(angle)))
    coords.append((left,b))
    ax.add_patch(Polygon(coords,facecolor="#e6efef",edgecolor=color,lw=.85,alpha=alpha,zorder=5))
    ax.plot([x,x],[b,h-.3],color=color,alpha=.54,lw=.41,zorder=6)
    for z in np.linspace(b+1.15,shoulders-.2,3):
        ax.plot([left,right],[z,z],color=color,alpha=.48,lw=.4,zorder=6)

def front(ax,direction):
    south=direction=="south"
    side=direction in ("east","west")
    north=direction=="north"
    half=43.75 if side else 40
    ext=47.25 if side else 43.75
    upper=36.1 if side else 33.1
    shoulder=22.25 if side else 17.7
    ridge=4.85 if side else 0
    z0=7.8 if not south else 9.35
    ax.set_aspect("equal")
    ax.set_xlim(-57,57);ax.set_ylim(6,44.3)
    ax.set_xticks([-40,-20,0,20,40]);ax.set_yticks([10,20,30,40])
    grid(ax)
    base=47.3 if side else 44.8
    ax.add_patch(Rectangle((-base,z0),2*base,Z["l2"]-z0,facecolor="#e9edeb",edgecolor="#7b8b85",lw=.75))
    ax.add_patch(Rectangle((-half,Z["l2"]),2*half,Z["lower_eave"]-Z["l2"]-.39,
                           facecolor="#f0e9df",edgecolor=WALL,lw=.8))
    alpha=.59 if north else 1
    for x in D["elevations"][direction]["arc_centers"]:
        arch(ax,x,Z["l2"]+.23,25.56,2.45,WALL,alpha)
        ax.add_patch(Rectangle((x-1.48,Z["l2"]+.05),.21,10.8,facecolor="#aa7953",edgecolor="none",alpha=.63))
    for x in np.arange(-half+.9,half-1.0,2.04):
        if abs(x)<(12.5 if south else 7.2):
            continue
        ax.add_patch(Rectangle((x,26.51),.91,1.00,facecolor="#dce7ea",edgecolor=BLUE,lw=.36,zorder=4))
    if south:
        ax.add_patch(Rectangle((-12.4,Z["l2"]),24.8,12.76,facecolor="#eee3d3",edgecolor=WALL,lw=.95,zorder=5))
        for x in [-3,0,3]:
            ax.add_patch(Rectangle((x-1.22,Z["l2"]),2.44,6.75,facecolor="#d9e8e9",edgecolor=WALL,lw=1.2,zorder=6))
            ax.add_patch(Rectangle((x-.86,23.01),1.72,1.1,facecolor="#d9b97b",edgecolor=WALL,lw=.6,zorder=6))
        for x in [-10.4,10.4]:
            ax.add_patch(Rectangle((x-1.65,19.2),3.3,5.55,facecolor="#e7d7c1",edgecolor=WALL,lw=.65,zorder=6))
            for mm in np.arange(x-1.35,x+1.5,.42):
                ax.plot([mm,mm],[19.6,24.3],color=WALL,lw=.35,zorder=7)
        ax.add_patch(Rectangle((-17.4,z0),34.8,Z["l2"]-z0,facecolor="#f2eee3",edgecolor=OCHRE,lw=.85,zorder=5))
        for z in np.linspace(z0+.3,Z["l2"]-.3,12):
            ax.plot([-17.4,17.4],[z,z],color="#af9b73",lw=.45,zorder=6)
        for x in [-13.2,13.2]:
            ax.add_patch(Rectangle((x-1.4,z0),2.8,Z["l2"]-z0,facecolor="#dee7d8",edgecolor="#82906a",lw=.65,zorder=7))
    elif side:
        ax.add_patch(Rectangle((-7.2,Z["l2"]),14.4,12.75,facecolor="#f5eee4",edgecolor=WALL,lw=.9,zorder=6))
        ax.add_patch(mpl.patches.Circle((0,24.3),1.54,fill=False,edgecolor=WALL,lw=.9,zorder=8))
        ax.add_patch(Rectangle((-6.35,20.39),12.7,.75,facecolor="#d3e4dd",edgecolor=GREEN,lw=.75,zorder=8))
        for x in [-4.10,-1.38,1.38,4.10]:
            ax.add_patch(Rectangle((x-.84,Z["l2"]),1.68,4.95,facecolor="#dce9e9",edgecolor=WALL,lw=.52,zorder=8))
        ax.add_patch(Rectangle((-3.45,Z["l1"]),6.9,2.7,facecolor="#dbe7e8",edgecolor=BLUE,lw=.69,zorder=5))
        # In elevation, this line records the two flights outside the wall and plinth.
        if direction=="west":
            ax.plot([-26,-18,-10,-7,7,10,18,26],[14.65,13.75,10.1,9.2,9.2,10.1,13.75,14.65],color=OCHRE,lw=1.17,zorder=7)
    else:
        ax.add_patch(Rectangle((-6.2,z0),12.4,4.15,facecolor="#e1eaec",edgecolor=BLUE,lw=.7,ls="--",zorder=6))
        for x in [-29,-26,-23,23,26,29]:
            ax.add_patch(Rectangle((x-.46,z0+1.16),.92,2.56,facecolor="white",edgecolor=BLUE,lw=.35,zorder=5))
    ax.add_patch(Polygon([(-ext,Z["lower_eave"]),(-upper+.9,30.60),(upper-.9,30.60),(ext,Z["lower_eave"])],
                         facecolor="#dce9e7",edgecolor=BLUE,lw=1.0,zorder=8))
    ax.add_patch(Rectangle((-upper+.9,30.60),2*upper-1.8,2.04,
                           facecolor="#c8dcde",edgecolor=BLUE,lw=.65,zorder=7))
    ax.add_patch(Polygon([(-upper,Z["upper_eave"]),(-shoulder,Z["shoulder"]),(-ridge,Z["ridge"]),
                           (ridge,Z["ridge"]),(shoulder,Z["shoulder"]),(upper,Z["upper_eave"])],
                          facecolor="#d4e4de",edgecolor=GREEN,lw=1.0,zorder=8))
    ax.plot([-shoulder,shoulder],[Z["shoulder"],Z["shoulder"]],color=GREEN,lw=.48,ls=":",zorder=9)

def elevations():
    fig=plt.figure(figsize=(14.4,8.75))
    title(fig,"369 栋新体育馆  |  四向开间与双重檐",
          "预审正面投影草图 · 四向采用同一单位 m · 北中段和东侧北半以推定范围表示")
    gs=fig.add_gridspec(2,2,left=.068,right=.97,bottom=.075,top=.885,hspace=.34,wspace=.16)
    order=[
      ("south","南 · 体育馆三门、12 窄拱、南广场双段大阶（右为东）"),
      ("east","东 · 校徽门、首层贵宾及无障碍（右为北）"),
      ("north","北 · 北路林带、可见西北返角、中央后勤推定（右为西）"),
      ("west","西 · 西侧校道、中央四樘门和外双折梯（右为南）"),
    ]
    for i,(direction,caption) in enumerate(order):
        ax=fig.add_subplot(gs[i//2,i%2])
        front(ax,direction)
        ax.set_title(caption,fontsize=10.1,color=INK,pad=8,weight="bold")
        if direction in ("north","west"):
            ax.invert_xaxis()
        ax.set_ylabel("显示 Z（m）",fontsize=8)
    fig.text(.07,.028,"方位与双重檐由建成图片、原航拍、校图和论文复核。砖墙开洞、柱墩、深窗线脚及台基细部按对应角度放大建模。",fontsize=8.6,color=MUTED)
    save(fig,"四向开间与屋面草图.png")

def update_hashes():
    efile=OUT / "evidence.json"
    data=json.loads(efile.read_text(encoding="utf-8-sig"))
    data["verified_frozen_sha256"]={name:hashlib.sha256((ASSIGN/name).read_bytes()).hexdigest()
                                   for name in ("campus_input.json","terrain_input.json.gz")}
    for e in data["records"]:
        originals=e.get("private_references",[])
        e["private_references"]=[
            {"path":name.replace("../../../../第17","../../../第17"),
             "sha256":hashlib.sha256((OUT / name.replace("../../../../第17","../../../第17")).read_bytes()).hexdigest()}
            for name in originals
        ]
    efile.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    massing()
    floors()
    elevations()
    current=json.loads((OUT/"evidence.json").read_text(encoding="utf-8-sig"))
    if "verified_frozen_sha256" not in current:
        update_hashes()


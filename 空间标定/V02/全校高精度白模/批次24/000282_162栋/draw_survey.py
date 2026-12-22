"""从独立白模定位参数编制 162 栋的开工审查图。"""
import gzip
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import matplotlib.tri as tri
import numpy as np

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "设计定位.json").read_text(encoding="utf-8"))
CAMPUS = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
FONT = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
plt.rcParams.update({"font.family": FONT.get_name(), "axes.unicode_minus": False, "font.size": 10,
                     "axes.edgecolor": "#829190", "axes.labelcolor": "#1c2a30"})
INK, TEAL, BLUE, ORANGE, BRICK = "#183033", "#287675", "#3a668a", "#ad601c", "#8e5b49"
LIGHT, GRAY = "#e3eeec", "#7e8e90"

angle = math.radians(SPEC["u_azimuth_ccw_from_world_east_deg"])
rotation = np.array([[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]])
origin = np.array(SPEC["origin_xy_m"])
levels = SPEC["levels_z_m"]
u0, v0, u1, v1 = SPEC["body_uv_m"]

def world(coords):
    return np.array(coords) @ rotation.T + origin

def boxline(bounds):
    x, y, X, Y = bounds
    return [(x, y), (X, y), (X, Y), (x, Y), (x, y)]

def rect(ax, bounds, fc="none", ec=INK, **kwargs):
    x, y, X, Y = bounds
    ax.add_patch(Rectangle((x, y), X-x, Y-y, facecolor=fc, edgecolor=ec, **kwargs))

def label(ax, text, xy, **kwargs):
    ax.text(*xy, text, fontproperties=FONT, **kwargs)

def header(fig, title, subtitle):
    fig.text(.045, .965, title, fontsize=23, color=INK, fontproperties=FONT, weight="bold", va="top")
    fig.text(.046, .910, subtitle, fontsize=10, color=GRAY, fontproperties=FONT, va="top")

def save(fig, name):
    fig.savefig(ROOT / name, dpi=155, bbox_inches="tight", pad_inches=.24, facecolor="white")
    plt.close(fig)

def overview():
    fig, (map_ax, sec) = plt.subplots(1, 2, figsize=(15.4, 7.5), gridspec_kw={"width_ratios":[1.46,1]})
    fig.subplots_adjust(top=.825,bottom=.115,wspace=.29)
    header(fig, "162栋同坐标体量与接地", "V01 世界米制  |  候选是墙脚和上部外墙投影  |  留存冻结地表")
    trace = np.array(CAMPUS["frozen_plan"]["coordinates"][0])
    map_ax.plot(trace[:,0],trace[:,1],ls="--",color=ORANGE,lw=2,label="162 冻结边界")
    near = CAMPUS["nearby_buildings"]
    if (ROOT/"private/context_references.json").is_file():
        near = json.loads((ROOT/"private/context_references.json").read_text(encoding="utf8"))["outlines"]
    for item in near:
        pts = np.array(item["shape"]["coordinates"][0])
        if item["part_id"].endswith("000282"):
            continue
        map_ax.fill(pts[:,0],pts[:,1],fc="#f1f3f2",ec=GRAY,lw=1)
        if item["part_id"].endswith(("000283","000065")):
            label(map_ax, item["name"]+" 冻结",pts[:-1].mean(axis=0),color=GRAY,ha="center",va="center",fontsize=8)
    for road in CAMPUS["nearby_roads"]:
        pts = np.array(road["geometry_local"]["coordinates"])
        if pts.ndim == 2:
            map_ax.plot(pts[:,0],pts[:,1],color="#bab188",lw=1.45,zorder=0)
    footprint=world(boxline(SPEC["body_uv_m"]))
    map_ax.fill(*footprint.T,fc=LIGHT,ec=TEAL,lw=2.0,alpha=.91,label="162 候选地上")
    bx=world(boxline(SPEC["b1_envelope_uv_m"]))
    map_ax.plot(*bx.T,color=BLUE,ls=(0,(4,4)),lw=1.4,label="B1 外边推定")
    canopy=world(boxline(SPEC["l1_front_canopy_uv_m"]))
    map_ax.fill(*canopy.T,fc="#b1d6cd",ec=TEAL,lw=.9)
    south = world([(u0,-8.55),(u1,-8.55)])
    map_ax.plot(*south.T,color=BRICK,lw=1.1,ls=":")
    for x in SPEC["north_ramp_u_m"]:
        a,b=world([(x,19.3),(x,12.7)])
        map_ax.annotate("",xy=b,xytext=a,arrowprops={"arrowstyle":"-|>","color":BLUE,"lw":1.35})
    a,b=world([(0,23.0),(0,13.8)])
    map_ax.annotate("北主门",xy=b,xytext=a,ha="center",va="bottom",
                    fontproperties=FONT,color=TEAL,arrowprops={"arrowstyle":"-|>","color":TEAL})
    label(map_ax,"南骑楼",world([(7,-11.0)])[0],color=BRICK,fontsize=9)
    label(map_ax,"园东路",(581,387),color="#80734b",fontsize=9,rotation=80)
    map_ax.annotate("北",xy=(718,423),xytext=(718,408),ha="center",fontproperties=FONT,
                    arrowprops={"arrowstyle":"-|>","color":INK},color=INK)
    map_ax.set(xlim=(570,727),ylim=(316,438),aspect="equal",xlabel="世界 X（m）",ylabel="世界 Y（m）")
    map_ax.grid(alpha=.20)
    map_ax.legend(loc="lower left",prop=FONT,frameon=True)
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        terrain=json.load(stream)
    verts=np.array(terrain["vertices"])
    z_at=tri.LinearTriInterpolator(tri.Triangulation(verts[:,0],verts[:,1],terrain["faces"]),verts[:,2])
    xrange=np.linspace(-64,64,160)
    ground_xy=world([(u,-12.15) for u in xrange])
    ground=z_at(*ground_xy.T)
    sec.plot(xrange,ground,color=GRAY,lw=2,label="南墙脚冻结高程")
    sec.fill_between(xrange,min(levels.values())-1,ground,alpha=.11,color=GRAY)
    sec.hlines(levels["L1"],u0,u1,color=TEAL,lw=2,label="L1 完成面")
    sec.hlines(SPEC["b1_top_z_m"],-54.2,54.8,color=BLUE,ls="--",lw=1,label="B1 顶板推定")
    sec.hlines(levels["B1"],-54.2,54.8,color=BLUE,lw=1.4,label="B1 完成面")
    sec.vlines([u0,u1],[10.60,8.50],levels["L1"],color=BRICK,lw=3)
    sec.annotate("低侧勒脚",xy=(55.3,8.5),xytext=(20,11.8),fontproperties=FONT,ha="center",
                 arrowprops={"arrowstyle":"->","color":BRICK},color=BRICK)
    sec.set(xlim=(-64,64),ylim=(3,13),xlabel="沿建筑长轴 u（m）",ylabel="项目显示高程 Z（m）")
    sec.grid(alpha=.20)
    sec.legend(loc="lower left",prop=FONT,frameon=True)
    save(fig,"同坐标体量与接地.png")

def mass_elevation(ax, direction):
    long = direction in ("北","南")
    xmin,xmax = (u0,u1) if long else (v0,v1)
    rect(ax,(xmin,levels["L1"],xmax,SPEC["roof_z_m"]),fc=LIGHT,ec=INK,lw=1.0)
    for row in range(2,14):
        z=levels[f"L{row}"]
        ax.hlines(z,xmin,xmax,color=TEAL,lw=.35)
        if long:
            group = SPEC["north_facade" if direction=="北" else "south_facade"]
            for start,end,count in group["west_bay_groups"]+group["east_bay_groups"]:
                bounds=np.linspace(start,end,count+1)
                ax.hlines(z+.49,start+.18,end-.18,lw=1.0,color=TEAL)
                for left,right in zip(bounds,bounds[1:]):
                    rect(ax,(left+.52,z+.56,right-.52,z+2.55),fc="white",ec=TEAL,lw=.34)
            for start,end in group["service_bays_u_m"]:
                center=(start+end)/2
                rect(ax,(center-.53,z+1.03,center+.53,z+2.44),fc="white",ec=TEAL,lw=.55)
            if direction=="北":
                s0,s1=group["central_screen_u_m"]
                rect(ax,(s0,z+.37,s1,z+2.67),"#dbe4e4",TEAL,lw=.38)
                ax.vlines(np.linspace(s0,s1,group["central_screen_fins"]),z+.37,z+2.67,color=BRICK,lw=.6)
        else:
            rect(ax,(-.82,z+.87,1.19,z+2.39),fc="white",ec=TEAL,lw=.55)
    ax.hlines(SPEC["parapet_z_m"],xmin,xmax,color=INK,lw=1)
    if long:
        rect(ax,(-6.55,SPEC["roof_z_m"],6.55,SPEC["central_head_top_z_m"]),fc=LIGHT,ec=INK,lw=.85)
        for x in (-42.0,33.0):
            rect(ax,(x-3.15,SPEC["roof_z_m"],x+3.15,56.33),fc=LIGHT,ec=INK,lw=.8)
        if direction=="北":
            rect(ax,(-10.60,levels["L1"],10.60,15.36),fc="white",ec=TEAL,lw=1.2)
            label(ax,"北门廊",(0,13.22),ha="center",color=TEAL,fontsize=7)
        else:
            for x in SPEC["l1_arcade_columns_u_m"]:
                rect(ax,(x-.29,levels["L1"],x+.29,15.47),fc="#d4beb4",ec=BRICK,lw=.25)
    else:
        ax.vlines([-1.45,1.69],levels["L2"],SPEC["roof_z_m"],color=BRICK,lw=1)
    ax.set(xlim=(xmin-2,xmax+2),ylim=(8,58.8),aspect="equal",title=f"{direction}立面",ylabel="Z（m）")
    ax.grid(axis="y",alpha=.12)
    label(ax,"估读开间" if long else ("端窗照片可见" if direction=="西" else "端窗与勒脚推定"),
          (xmin+1,9.1),fontsize=7,color=GRAY)

def facades():
    fig=plt.figure(figsize=(15,11))
    grid=fig.add_gridspec(3,3,width_ratios=[2.25,1,1],height_ratios=[1,1,.55],
                         left=.07,right=.97,bottom=.065,top=.80,wspace=.36,hspace=.42)
    header(fig,"162栋四向开间与分段屋面","北中入口与南骑楼单独构造    场地和高程推定均留在证据记录")
    for ax,direction in zip([fig.add_subplot(grid[0,:2]),fig.add_subplot(grid[1,:2]),fig.add_subplot(grid[0,2]),fig.add_subplot(grid[1,2])],
                             ["北","南","西","东"]):
        mass_elevation(ax,direction)
    roof=fig.add_subplot(grid[2,:])
    rect(roof,SPEC["body_uv_m"],LIGHT,INK,lw=1)
    for key,title in (("west_head_uv_m","西机房"),("center_head_uv_m","中部"),("east_head_uv_m","东机房")):
        r=SPEC["roofs"][key]; rect(roof,r,"#b1cecb",INK,lw=.8)
        label(roof,title,((r[0]+r[2])/2,(r[1]+r[3])/2),ha="center",va="center",fontsize=8)
    for i,(s,e) in enumerate(SPEC["roofs"]["north_solar_u_m"]+SPEC["roofs"]["south_arrays_u_m"]):
        for x in np.linspace(s,e,9):
            enc=9.1 if i<2 else -5.7
            rect(roof,(x-.63,enc-1.2,x+.63,enc+1.2),"#7ba6a5",TEAL,lw=.45)
    roof.set(xlim=(-57,57),ylim=(-13,13),aspect="equal",title="屋面俯视 · 上北下南",xlabel="沿建筑长轴 u（m）")
    save(fig,"四向及屋面.png")

def floors():
    fig,(l1,typ,b1)=plt.subplots(3,1,figsize=(15,10.4))
    fig.subplots_adjust(top=.825,bottom=.06,hspace=.55)
    header(fig,"162栋楼层骨架与通行","一层对照改造附图，大堂双向贯通    标准层以 341 室逐步实拍和本栋楼梯为依据")
    rect(l1,SPEC["body_uv_m"],LIGHT,INK,lw=.9)
    rect(l1,(-10.6,12,10.6,15.5),"#c9dddb",TEAL,lw=.7)
    rect(l1,(-6.2,-8.55,6.2,12),fc="white",ec=TEAL,lw=.7)
    for interp in ((-39,-32.5,"多功能室"),(-31.4,-24.1,"展示／活动"),(-23.7,-15.7,"自习"),(-15.2,-7.4,"厨房／服务"),
                   (12.6,20.2,"阳光活动"),(20.6,29.8,"卫生与交流"),(36.9,46.4,"设备／美育")):
        s,e,txt=interp
        rect(l1,(s,1.93,e,11.5),"white",TEAL,lw=.6)
        label(l1,txt,((s+e)/2,7),ha="center",va="center",fontsize=7,color=INK)
    for s,e,h in ((-39,-32.5,"低台"),(-31.4,-24.1,"运动"),(-23.7,-15.7,"安全体验"),(-15.2,-7.4,"党团"),(13.5,30,"活动跨"),(30.5,46.4,"活动跨")):
        rect(l1,(s,-8.55,e,-.72),"white",TEAL,lw=.6)
        label(l1,h,((s+e)/2,-4.5),ha="center",va="center",fontsize=7)
    for x in SPEC["l1_arcade_columns_u_m"]:
        rect(l1,(x-.26,-12.08,x+.26,-11.57),BRICK,BRICK,lw=.35)
    for side in (-1,1):
        for v in (-7.3,-5.05,-2.8):
            x=side*5.25
            rect(l1,(x-.86,v-.78,x+.86,v+.78),BLUE,BLUE,lw=.4)
    l1.plot([0,0,0],[15,1,-11],color=ORANGE,lw=2.1)
    l1.plot([-52,52],[.64,.64],color=ORANGE,lw=.9,ls=":")
    label(l1,"架空骑楼",(0,-10.58),ha="center",fontsize=7,color=INK)
    for ax in (l1,typ):
        for name,xy in SPEC["stair_zones_uv_m"].items():
            rect(ax,xy,"#e1ae79",BRICK,lw=.65,zorder=5)
    rect(typ,SPEC["body_uv_m"],"none",INK,lw=.9)
    rect(typ,(u0,-.72,u1,1.93),"#efd3ad",BRICK,lw=.65)
    for s,e in ((u0,-6.7),(6.7,u1)):
        for x in np.linspace(s,e,13):
            typ.vlines(x,-12.15,-.72,color=TEAL,lw=.55)
            typ.vlines(x,1.93,12.15,color=TEAL,lw=.55)
    typ.hlines([-9.53,9.53],u0,u1,color=TEAL,lw=.7)
    label(typ,"双排四人寝室，短前室分浴厕，阳台及双侧组合家具",(0,5.8),
          ha="center",va="center",fontsize=8,color=INK,bbox=dict(facecolor="white",edgecolor="none",pad=2))
    label(typ,"L5—L13 随立面开间逐层对应",(0,-5.2),ha="center",fontsize=8,
          bbox=dict(facecolor="white",edgecolor="none",pad=2))
    rect(b1,(-54.2,-51.5,54.8,18.3),LIGHT,INK,lw=.9)
    for bottom in (-40,-23,-6):
        rect(b1,(-52,bottom,52,bottom+10),"white",TEAL,lw=.6)
        b1.hlines(bottom+5,-52,52,color=BLUE,lw=1.1,ls="--")
    for x in SPEC["north_ramp_u_m"]:
        b1.annotate("",xy=(x,-7),xytext=(x,19),arrowprops={"arrowstyle":"-|>","color":ORANGE,"lw":1.7})
    label(b1,"两栋之间的地下位置及车位排布按用途推定",(0,-47),ha="center",fontsize=8,color=BLUE)
    for ax,title in ((l1,"L1  ·  北门厅、知行空间与南骑楼"),(typ,"L2–L13  ·  两翼中廊、三支梯、两列宿舍"),
                     (b1,"B1  ·  两端车库口、停车和设备区")):
        ax.set(xlim=(-57,57),ylim=(-55,21) if ax is b1 else (-13.7,17.1),title=title,
               xlabel="沿建筑长轴 u（m）",ylabel="v（m）")
        ax.grid(alpha=.13)
    save(fig,"逐层构造.png")

if __name__ == "__main__":
    overview()
    facades()
    floors()

from pathlib import Path
from math import cos, sin, radians
import gzip
import json
import numpy as np
from shapely.geometry import Polygon
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon as PlotPolygon, Rectangle
from matplotlib.tri import Triangulation, LinearTriInterpolator

here = Path(__file__).resolve().parent
source_dir = here
campus = json.loads((source_dir / "campus_input.json").read_text(encoding="utf-8-sig"))
s = json.loads((here / "腔体与通行草图.json").read_text(encoding="utf-8-sig"))
with gzip.open(source_dir / "terrain_input.json.gz", "rt", encoding="utf-8") as handle:
    terrain = json.load(handle)

font = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"] = font.get_name()
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10
ink, blue, purple, amber, green = "#233646", "#1d6f83", "#796789", "#b9762b", "#597760"
w, d = s["wall_length_east_m"], s["wall_width_north_m"]
corner = s["support_parts"]["south_porch_start_x"]
p_d = s["support_parts"]["south_porch_back_y"]
z = s["elevations_z_m"]
theta = radians(s["grid_azimuth_east_ccw_deg"])
rotation = np.array([[cos(theta), -sin(theta)], [sin(theta), cos(theta)]])
center = np.array(s["centroid_v01_xy"])
origin = center - rotation @ np.array([w / 2, d / 2])
baseline = np.array(campus["frozen_plan"]["coordinates"][0])
vertices = np.array(terrain["vertices"])
raw_z = LinearTriInterpolator(Triangulation(vertices[:,0], vertices[:,1], terrain["faces"]), vertices[:,2])
outline = [(0,0),(w,0),(w,d),(0,d),(0,0)]
walls = [(0,0),(corner,0),(corner,p_d),(w,p_d),(w,d),(0,d),(0,0)]
offset = s["support_parts"]["roof_eave_projection_m"]
eaves = [(-offset,-offset),(w+offset,-offset),(w+offset,d+offset),(-offset,d+offset),(-offset,-offset)]

def site(points):
    return np.asarray(points) @ rotation.T + origin

def design_z(site_x, site_y):
    ref = raw_z(site_x, site_y)
    local = rotation.T @ (np.array([site_x, site_y]) - origin[:,None])
    dx = np.maximum(np.maximum(0, -local[0]), local[0] - w)
    dy = np.maximum(np.maximum(0, -local[1]), local[1] - d)
    distance = np.hypot(dx,dy)
    coefficient = np.clip((distance - 1.1) / 7.3, 0, 1)
    coefficient = coefficient**2 * (3-2*coefficient)
    grade = 9.35 + 0.020 * (0.5 - np.clip(local[1], 0, d) / d)
    return (1-coefficient)*grade+coefficient*ref

def label_axes(ax, limits=None):
    ax.set_aspect("equal")
    ax.tick_params(length=3, color="#8c9aab", labelsize=8)
    for side in ax.spines:
        ax.spines[side].set_color("#d4dde0")
    if limits:
        ax.set_xlim(*limits[0])
        ax.set_ylim(*limits[1])

def frame(fig, title, small):
    fig.patch.set_facecolor("#fafbf8")
    fig.text(.065,.965,title,color=ink,ha="left",va="top",fontsize=22,weight="bold")
    fig.text(.065,.92,small,color="#536976",ha="left",va="top",fontsize=10)

def draw_site(ax, close=False):
    x,y=vertices[:,0],vertices[:,1]
    ax.tricontourf(x,y,terrain["faces"],vertices[:,2],levels=np.arange(7,14.01,.25),cmap="Greys",alpha=.18)
    ax.tricontour(x,y,terrain["faces"],vertices[:,2],levels=np.arange(7,14.01,.5),colors="#a6aba9",linewidths=.55,alpha=.65)
    for neighbor in campus["nearby_buildings"]:
        shape=neighbor["shape"]["coordinates"][0]
        ax.add_patch(PlotPolygon(shape,facecolor="#e2ddcf",edgecolor="#8c8269",linewidth=1.0))
    for road in campus["nearby_roads"]:
        geometry=np.array(road["geometry_local"]["coordinates"])
        ax.plot(*geometry.T,color="#a39578",lw=1.8,ls=(0,(7,4)))
    if close:
        ax.add_patch(PlotPolygon(site([(0,0),(corner,0),(corner,p_d),(w,p_d),(w,d),(0,d)]),color="#eef6f4"))
        ax.plot(*site(walls).T,color=blue,lw=2)
        ax.plot(*site(outline).T,color=blue,lw=1.05,alpha=.72)
        ax.plot(*site(eaves).T,color=green,lw=1.0,ls=(0,(2,2)))
        ax.plot(*site(s["planned_paths_uv"]["west_to_hall"][:6]).T,color=amber,lw=2.4)
        for u in s["support_parts"]["porch_posts_x"]:
            ax.plot(*site([[u,.24]]).T,marker="s",color=blue,ms=4)
    else:
        ax.add_patch(PlotPolygon(site(outline)[:-1],color="#b6d6d7"))
    ax.plot(*baseline.T,color=purple,lw=1.5,ls=(0,(5,3)))
    if not close:
        ax.annotate("松涛园",xy=(382,339),xytext=(374,329),fontsize=9,color=ink)
        ax.annotate("371 栋",xy=center,xytext=(317,386),arrowprops={"arrowstyle":"-","color":ink},fontsize=10,color=ink)
        ax.text(373,384,"小北门方向",color=ink,fontsize=8,va="bottom")
    else:
        for i, point in enumerate(site(outline)[:4]):
            ax.plot(point[0],point[1],".",color=blue)
            ax.annotate(("SW","SE","NE","NW")[i],point,xytext=(3,4),textcoords="offset points",fontsize=8,color=blue)
        for pos, txt in [((-6.6,8.9),"西正门与步道"),((11.2,-2.1),"南砖栏柱廊"),((15.9,10.9),"北侧门")]:
            px,py=site([pos])[0]
            ax.text(px,py,txt,color=ink,fontsize=8)
    rx,ry = (371,394) if close else (388,403)
    ax.annotate("N",xy=(rx,ry),xytext=(rx,ry-4),ha="center",fontsize=9,color=ink,
                arrowprops={"arrowstyle":"-|>","color":ink})
    ax.set_xlabel("V01 X / m",color=ink)
    ax.set_ylabel("V01 Y / m",color=ink)

fig,(a,b)=plt.subplots(1,2,figsize=(14.6,7.2),gridspec_kw={"width_ratios":[.93,1.07]})
fig.subplots_adjust(left=.068,right=.965,bottom=.15,top=.86,wspace=.22)
frame(fig,"371 栋｜校友之家同坐标叠合","EPSG:32649 · V01 原点 · 核心保护图则量读与 R001 冻结建筑轮廓")
draw_site(a); label_axes(a,((307,393),(327,410)))
draw_site(b,True); label_axes(b,((327,379),(353,397)))
handles=[Line2D([],[],color=purple,ls="--",label="冻结 R001 轮廓"),
         Line2D([],[],color=blue,lw=2,label="墙脚与南廊柱列"),
         Line2D([],[],color=green,ls=":",label="估算檐口投影"),
         Line2D([],[],color=amber,lw=2,label="西向入口步道"),
         Line2D([],[],color="#a39578",ls="--",label="冻结道路中心线")]
fig.legend(handles=handles,loc="lower center",ncol=5,frameon=False,bbox_to_anchor=(.5,.025),fontsize=9)
fig.savefig(here/"同坐标轮廓叠合.png",dpi=170)
plt.close(fig)

fig,axes=plt.subplots(3,2,figsize=(14.4,11.2),gridspec_kw={"height_ratios":[1,1,1.48]})
fig.subplots_adjust(left=.075,right=.965,bottom=.09,top=.875,wspace=.22,hspace=.50)
frame(fig,"371 栋｜四向识别特征及接地剖面","方向依海珠区图则标注 · 约 20° 旋转依上图 · 标高用于模型展示")
rules={
 "西面":(["WEST"],d,True,[("西正门",4.15),("木平台",9.3)]),
 "南面":(["SOUTH-W","SOUTH-RECESSED"],w,False,[("两窗墙体",2.8),("南廊方柱、砖栏及踏步",11.6)]),
 "东面":(["EAST"],d,False,[("南廊端",1.3),("两窗、墙墩及墙脚风口",7.1)]),
 "北面":(["NORTH"],w,True,[("北侧门",1.65),("五窗、含一窄窗",9.0)]),
}
for ax,(name,(wall_ids,length,reversed_view,notes)) in zip(axes.ravel()[:4],rules.items()):
    for wall in s["walls"]:
        if wall["id"] not in wall_ids:
            continue
        start,end=np.asarray(wall["line_uv"])
        edge=abs(end-start).argmax()
        a,b=float(start[edge]),float(end[edge])
        to_x=lambda loc: length-loc if reversed_view else loc
        coords=sorted([to_x(a),to_x(b)])
        ax.add_patch(Rectangle((coords[0],z["lawn_north"]-z["floor"]),coords[1]-coords[0],z["wall_top"]-z["lawn_north"],
                               facecolor="#ede4d5" if wall["id"]!="SOUTH-RECESSED" else "#d8ccba",
                               edgecolor=ink,lw=1))
        for opening in wall["openings"]:
            xpos=to_x(a+opening["at"])
            h=opening["top"]-opening["bottom"]
            ax.add_patch(Rectangle((xpos-opening["width"]/2,opening["bottom"]),opening["width"],h,
                                   color="#515a5e",alpha=.75 if opening.get("state")!="inferred" else .45))
            if opening["kind"]=="window":
                ax.plot([xpos-opening["width"]*.63,xpos+opening["width"]*.63],[opening["bottom"]]*2,c=ink,lw=.6)
    if name=="南面":
        for col in s["support_parts"]["porch_posts_x"]:
            ax.add_patch(Rectangle((col-.17,-.1),.34,3.4,facecolor="#b5a48c",edgecolor=ink,lw=.68))
        for l,r in [(6.04,8.72),(10.32,16.25)]:
            ax.add_patch(Rectangle((l,-.07),r-l,.83,facecolor="#b5a48c",edgecolor=ink,lw=.6))
            for pos in np.arange(l+.19,r-.1,.42): ax.add_patch(Rectangle((pos,.13),.20,.45,color="#fcfdfe"))
        ax.plot([8.67,10.35],[0,0],color=ink,lw=1.8)
    if name=="东面":
        ax.add_patch(Rectangle((.09,-.1),.32,3.4,facecolor="#b5a48c",edgecolor=ink,lw=.7))
        ax.add_patch(Rectangle((.37,-.07),2.17,.83,facecolor="#b5a48c",edgecolor=ink,lw=.6))
        for pos in np.arange(.44,2.28,.37): ax.add_patch(Rectangle((pos,.13),.18,.45,color="#fcfdfe"))
        for pos in (4.6,11.5): ax.add_patch(Rectangle((pos,-.22),.65,.47,facecolor="#b1aa9a",edgecolor=ink,lw=.7))
    pitch_top=z["ridge"]-z["floor"]
    eave_top=z["eave_cover"]-z["floor"]
    ridge_x=[length/2,length/2] if length==d else [5.82,10.66]
    ax.add_patch(PlotPolygon([(-.5,eave_top),(length+.5,eave_top),(ridge_x[1],pitch_top),(ridge_x[0],pitch_top)],
                             facecolor="#b5b9b7",edgecolor=ink,lw=1))
    if name in ("北面","南面"):
        for i,((u,v),key) in enumerate(zip([s["roof"]["riser_1_uv"],s["roof"]["riser_2_uv"]],("tall_vent","short_vent"))):
            xpos=length-u if reversed_view else u
            base=pitch_top-.68 if i==0 else pitch_top-.12
            vent=z[key]-z["floor"]
            ax.add_patch(Rectangle((xpos-.16,base),.32,vent-base-.17,color="#a99a88",ec=ink,lw=.7))
            ax.add_patch(PlotPolygon([(xpos-.24,vent-.19),(xpos+.24,vent-.19),(xpos,vent)],color="#66737b",ec=ink,lw=.7))
    ax.axhline(-.24,linewidth=.8,color=green)
    for txt,xpos in notes:
        ax.text(xpos,-1.15,txt,ha="center",color=ink,fontsize=8)
    ax.set_title(name,color=ink,loc="left",fontsize=11,pad=5)
    ax.set_aspect("equal"); ax.set_xlim(-.8,length+.8); ax.set_ylim(-1.4,7.4)
    ax.axis("off")

def cut(ax,direction):
    u=np.linspace(-10, (d if direction=="NS" else w)+9,370)
    yy=8.19 if direction=="WE" else 9.5
    points=site(np.column_stack((u,np.full(len(u),yy))) if direction=="WE" else np.column_stack((np.full(len(u),yy),u)))
    raw=raw_z(*points.T)
    desired=design_z(*points.T)
    width=w if direction=="WE" else d
    a=0 if direction=="WE" else p_d
    loft_indices=np.array([-offset,5.82,10.66,width+offset]) if direction=="WE" else np.array([-offset,d/2,d/2,width+offset])
    ax.plot(u,raw,color=purple,lw=1.05,ls="--")
    ax.plot(u,desired,color=green,lw=1.45)
    ax.add_patch(Rectangle((a,z["floor"]-.18),width-a,.18,color="#aca495"))
    ax.add_patch(Rectangle((a,z["floor"]),.24,z["wall_top"]-z["floor"],color="#c4b6a0"))
    ax.add_patch(Rectangle((width-.24,z["floor"]),.24,z["wall_top"]-z["floor"],color="#c4b6a0"))
    ax.plot(loft_indices,[z["eave_cover"],z["ridge"],z["ridge"],z["eave_cover"]],color=ink,lw=2.1)
    ax.plot([a,width],[z["wall_top"],z["wall_top"]],color=ink,lw=.92,ls=(0,(2,2)))
    ax.axhline(campus["display_roof_z_m"],color=purple,lw=1,ls="--")
    ax.text(-7.0,23.4,"冻结平屋面 Z 23.135",color=purple,fontsize=8)
    ax.text(-7.0,16.15,"新版主脊 Z 15.37",color=ink,fontsize=8)
    ax.text(width-3.6,9.85,"L1 Z 9.58",color=ink,fontsize=8)
    if direction=="WE":
        ax.plot([-4.4,-3.45,-3.45,-3.15,-3.15,-.1,-.1,0],[9.24,9.24,9.37,9.37,9.5,9.5,9.58,9.58],color=amber,lw=1.7)
        ax.annotate("校道至西门",xy=(-3.3,9.45),xytext=(-8,12.0),arrowprops={"color":amber,"arrowstyle":"->"},color=amber,fontsize=8)
    else:
        ax.plot([-1.1,-.6,-.6,.1,.1,p_d-.10,p_d-.10,p_d],[9.36,9.36,9.43,9.43,9.51,9.51,9.58,9.58],color=amber,lw=1.6)
        ax.annotate("南廊与退进内墙",xy=(1.2,9.55),xytext=(-7,11),arrowprops={"color":amber,"arrowstyle":"->"},color=amber,fontsize=8)
    ax.set_xlim(-9,width+7);ax.set_ylim(7.6,24.8);ax.set_xlabel("建筑轴 / m",fontsize=8)
    ax.set_ylabel("V01 显示 Z / m",fontsize=8)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y",linestyle=":",alpha=.36)
    ax.set_title("A–A 西门东西剖面" if direction=="WE" else "B–B 南廊至北墙剖面",loc="left",color=ink,fontsize=11)

cut(axes[2,0],"WE"); cut(axes[2,1],"NS")
fig.text(.075,.029,"虚线为冻结基准，绿线为局部显示接合草案。檐口、屋脊、烟道、室内外地坪标高来自照片比例估计和场地推定。",fontsize=9,color="#536976")
fig.savefig(here/"四向立面与接地剖面.png",dpi=160)
plt.close(fig)

fig,ax=plt.subplots(figsize=(13.8,8))
fig.subplots_adjust(left=.07,right=.95,bottom=.13,top=.86)
frame(fig,"371 栋｜首层房间与通行草图","西正门与南柱廊按取证落位；室内隔墙、家具和门位用于可走通的建模推定")
room_colors=["#e5eced","#eadfc8","#e3ebe6","#ece7d8","#e0e8e1","#e8e1dd","#f0e5d4"]
for room,color in zip(s["rooms"],room_colors):
    ax.add_patch(PlotPolygon(room["polygon_uv"],facecolor=color,edgecolor="none"))
    ax.text(*room["label_uv"],room["name"],color=ink,ha="center",va="center",fontsize=9,weight="bold")
ax.add_patch(Rectangle((-3.17,.03),3.17,d-.04,facecolor="#efe9df",edgecolor="#ab997c",lw=1.05))
ax.text(-1.6,4.5,"西木平台",color=ink,ha="center")
ax.plot(*np.asarray(eaves).T,linestyle=(0,(2,2)),color=green,lw=1)
for wall in s["walls"]:
    a,b=np.asarray(wall["line_uv"]); axis=(b-a)/np.linalg.norm(b-a); length=np.linalg.norm(b-a)
    end=0
    external=not wall["id"].startswith("INT")
    for opening in [*wall["openings"],{"at":length,"width":0,"kind":None}]:
        middle=opening["at"]; lo=middle-opening["width"]/2; hi=middle+opening["width"]/2
        ax.plot(*np.array([a+axis*end,a+axis*lo]).T,lw=2.1 if external else 1,c=ink,solid_capstyle="butt")
        if opening["kind"]=="window":
            ax.plot(*np.array([a+axis*lo,a+axis*hi]).T,lw=1.5,c=blue,alpha=.7)
        if opening["kind"]=="door":
            ax.plot(*np.array([a+axis*lo,a+axis*hi]).T,lw=1,c=amber,linestyle="--")
        end=hi
for path_id,path in s["planned_paths_uv"].items():
    xy=np.array(path)
    ax.plot(*xy.T,color=amber,lw=2 if path_id=="west_to_hall" else 1.13,
            alpha=.85,ls="-" if path_id=="west_to_hall" else "--")
    ax.annotate("",xy=xy[-1],xytext=xy[-2],arrowprops={"color":amber,"arrowstyle":"->","lw":1.1})
for u in s["support_parts"]["porch_posts_x"]:
    ax.add_patch(Rectangle((u-.15,.04),.30,.32,facecolor=ink))
for l,r in [(6.05,8.75),(10.33,16.22)]:
    ax.plot([l,r],[.08,.08],c=blue,lw=1.75)
ax.annotate("西侧校道接入",(-9.95,8.19),xytext=(-10,9.15),fontsize=8,color=amber)
ax.text(15.06,13.38,"北侧门",ha="center",fontsize=8,color=amber)
ax.text(9.47,-1.57,"南廊台阶",ha="center",fontsize=8,color=amber)
ax.plot(list([-9.3,-4.3]),[-.75,-.75],color=ink,lw=2.2)
ax.text(-6.8,-1.45,"5 m",ha="center",fontsize=8,color=ink)
ax.annotate("真北",xy=(18.53,12.89),xytext=(17.50,10.22),fontsize=8,color=ink,arrowprops={"color":ink,"arrowstyle":"-|>"})
ax.set_xlim(-10.3,18.9);ax.set_ylim(-1.9,14.0);ax.set_aspect("equal");ax.axis("off")
fig.text(.075,.037,"西正门进深由照片束缚，北次门可据实照辨识。南廊阶梯与栏杆为可见事实，廊后内门推定。",fontsize=9,color="#536976")
fig.savefig(here/"首层房间与通行草图.png",dpi=170)
plt.close(fig)

box=Polygon(outline)
base=Polygon(baseline)
preview=Polygon(site(outline))
summary={
    "world_origin_xy":origin.tolist(),
    "world_outer_shell_and_porch":site(outline).tolist(),
    "world_enclosed_footprint":site(walls).tolist(),
    "world_eave_projection":site(eaves).tolist(),
    "plan_covered_at_columns_m2":box.area,
    "plan_enclosed_m2":Polygon(walls).area,
    "plan_eave_projection_m2":Polygon(eaves).area,
    "plan_frozen_m2":base.area,
    "frozen_candidate_intersection_m2":preview.intersection(base).area,
    "frozen_candidate_iou":preview.intersection(base).area/preview.union(base).area,
    "direction_grid_deg":s["grid_azimuth_east_ccw_deg"],
}
(here/"同坐标轮廓量读.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


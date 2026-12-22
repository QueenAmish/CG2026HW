"""Draw the 408-1 evidence review on a frozen world-coordinate origin."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
from matplotlib.collections import PolyCollection
import numpy as np
from shapely import Polygon as Shape, box
from shapely.geometry import LineString
from shapely.ops import unary_union

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.facecolor": "#fbfcfd",
    "axes.facecolor": "#fbfcfd",
    "font.size": 10,
    "axes.edgecolor": "#acb8bd",
})

parser = argparse.ArgumentParser()
parser.add_argument("--campus-input", type=Path, required=True)
parser.add_argument("--output", type=Path, default=Path(__file__).parent)
args = parser.parse_args()
result_dir = args.output
result_dir.mkdir(parents=True, exist_ok=True)

campus = json.loads(args.campus_input.read_text(encoding="utf-8"))
terrain = json.loads(gzip.decompress((args.campus_input.parent / campus["context_terrain"]).read_bytes()))
vertices = np.asarray(terrain["vertices"])
triangles = vertices[np.asarray(terrain["faces"])]
frozen = np.asarray(campus["frozen_plan"]["coordinates"][0][:-1])
ne, nw, sw, se = frozen
east = (se - sw) / np.linalg.norm(se - sw)
north = np.array([-east[1], east[0]])
basis = np.column_stack((east, north))

def xy(local):
    return sw + np.asarray(local, dtype=float) @ basis.T

def uv(world):
    return (np.asarray(world, dtype=float) - sw) @ basis

def pixel_local(pixels):
    """Rectified 2023 crop, with the north line and the main left/south wall as baselines."""
    pos = np.asarray(pixels, dtype=float)
    return np.column_stack(((pos[:, 0] - 465.) * .1, (1160. - pos[:, 1]) * .1))

def surface_z(local):
    point = xy(local)
    candidate = np.all(triangles[:,:,:2].min(axis=1) <= point + 1.e-8, axis=1)
    candidate &= np.all(triangles[:,:,:2].max(axis=1) >= point - 1.e-8, axis=1)
    found = []
    for tri in triangles[candidate]:
        t = np.asarray([tri[1, :2]-tri[0, :2], tri[2, :2]-tri[0, :2]]).T
        if abs(np.linalg.det(t)) < 1.e-12:
            continue
        a, b = np.linalg.solve(t, point-tri[0,:2])
        if min(a, b, 1-a-b) >= -1.e-7:
            found.append(float(tri[0,2]+a*(tri[1,2]-tri[0,2])+b*(tri[2,2]-tri[0,2])))
    return min(found) if found else None

trace = {
    "outer_wall": [[465,278],[1147,278],[1147,357],[1174,357],
                   [1174,1079],[1147,1079],[1147,1160],[491,1160],
                   [491,1077],[465,1077]],
    "depressed_center": [[704,556],[727,556],[727,570],[739,570],[739,559],
                         [907,559],[907,570],[916,570],[916,560],[937,560],
                         [937,879],[908,879],[908,867],[901,867],[901,878],
                         [734,878],[734,865],[726,865],[726,881],[703,881]],
    "inside_low_north": [[738,559],[906,559],[906,605],[737,605]],
    "inside_low_south": [[741,648],[902,648],[902,754],[914,754],[914,768],
                         [908,768],[908,876],[735,876],[735,832],[741,832]],
    "west_context_north": [[350,676],[465,676],[465,830],[350,830]],
    "west_context_court": [[350,833],[465,833],[465,985],[350,985]],
    "west_context_south": [[350,986],[465,986],[465,1080],[350,1080]],
}

polygons = {key: pixel_local(value) for key,value in trace.items()}
wall = Shape(polygons["outer_wall"])
center = Shape(polygons["depressed_center"])
north_low = Shape(polygons["inside_low_north"])
south_low = Shape(polygons["inside_low_south"])
roof_ring = wall.difference(center)
z_floor = 15.9
level_z = {1:0.,2:4.45,3:8.90,4:13.25}
z_roof = 19.95
z_low = 8.90
z_lower = 6.45

east_porch = [69.65, 37.5, 75.0, 49.7]
north_porch = [31.0, 87.5, 43.5, 93.7]
site_stations = {
    "east_entry_outer": [82.0,43.7],"east_entry_step_toe":[76.5,43.7],
    "north_entry_outer": [37.2,98.5],"north_entry_step_toe":[37.2,94.3],
    "wall_south": [29,-1.5],"wall_east": [73,18],"wall_north": [65,90.3],
    "wall_west": [-1.5,70], "west_joint": [0,41.0]
}
site_snapshot = {name: {"uv": pt, "xy": xy(pt).round(4).tolist(), "frozen_z": surface_z(pt)} for name, pt in site_stations.items()}

program = {
    1: [
        ("东报告厅门厅", [50,38,70.8,49], "#fff0d4"),
        ("文化陈列与等候", [52,52,64,64], "#eeebff"),
        ("124 国际会议厅", [27.4,28.8,44.7,51.3], "#fbe2c1"),
        ("后勤与卫生间", [13,8,24,25], "#ebedf0"),
        ("接待与教学活动", [47,9,65,29], "#dbeee9"),
        ("北门厅", [31,70,45,88], "#fff0d4"),
        ("教学支持", [9,66,25,83], "#dbeee9"),
        ("接待会议与等候", [8,31,19,58], "#dbeee9"),
    ],
    2: [
        ("203 会议室", [55,72,66,83], "#dce9f5"),
        ("教学讨论", [17,70,39,85], "#dbeee9"),
        ("准备与储藏", [13,8,23,23], "#ebedf0"),
        ("学生研讨 / 辅导", [27,5,63,23], "#dbeee9"),
        ("普通观察教学", [49,30,66,62], "#dbeee9"),
        ("工作间与卫生设施", [4,29,19,60], "#ebedf0"),
    ],
    3: [
        ("301 会议室", [28,71,46,84], "#dce9f5"),
        ("开放讨论与教学", [9,71,25,83], "#dbeee9"),
        ("教学工作室", [27,7,51,24], "#dbeee9"),
        ("公共会议与准备", [53,13,65,25], "#dbeee9"),
        ("教学实习", [50,31,66,56], "#dbeee9"),
        ("教学整理与储藏", [5,28,20,61], "#ebedf0"),
    ],
    4: [
        ("A 教学", [4,74,12,85], "#dbeee9"), ("B 教学", [13,74,21,85], "#dbeee9"),
        ("C 教学", [22,74,30,85], "#dbeee9"), ("D 教学", [31,74,39,85], "#dbeee9"),
        ("E 教学", [54,74,64,85], "#dbeee9"), ("F 教学", [52,51,66,63], "#dbeee9"),
        ("G 教学", [52,30,65,44], "#dbeee9"), ("H 教学", [4,38,18,54], "#dbeee9"),
        ("I 教学", [14,7,27,23], "#dbeee9"), ("J 教学", [29,7,43,23], "#dbeee9"),
        ("425\n小会议", [44,11,51,22], "#dce9f5"), ("427\n小会议", [52,11,59,22], "#dce9f5"),
        ("429\n小会议", [60,11,66,22], "#dce9f5")
    ],
}
stairs = {"北楼梯": [47, 75,54,84], "西南楼梯": [5.5,14,12.5,24]}
station_entry_e = [(78.5,43.7),(70.9,43.7),(48,43.7),(48,62.5),(40,65.5),(52,65.5),(52,77.5)]
station_entry_n = [(37.2,96.0),(37.2,87),(37.2,67.5),(52,67.5),(52,77.5)]
rooms_range = {level: [{"name": name, "rect_uv": rect} for name,rect,_ in rooms] for level,rooms in program.items()}

def plotted_polygon(ax, points, **kwargs):
    ax.add_patch(Polygon(points, closed=True, **kwargs))

def outline(shape):
    return np.asarray(shape.exterior.coords)

def save(fig, filename):
    fig.savefig(result_dir/filename,dpi=180,bbox_inches="tight",pad_inches=.2)
    plt.close(fig)

fig, (map_ax, plan_ax) = plt.subplots(1,2,figsize=(15,7),gridspec_kw={"width_ratios":[1.22,1]})
fig.suptitle("408 栋生命科学楼 1 号楼｜冻结轮廓、核实图释读与场地", fontsize=17, weight="bold", x=.47)
tri_region = triangles[np.all(triangles[:,:,:2].min(axis=1) > [-226,-619],axis=1) &
                       np.all(triangles[:,:,:2].max(axis=1) < [-82,-471],axis=1)]
grounds = PolyCollection(tri_region[:,:,:2], cmap="Greens", alpha=.17, edgecolors="white", linewidths=.17)
grounds.set_array(tri_region[:,:,2].mean(axis=1))
map_ax.add_collection(grounds)
for road in campus["nearby_roads"]:
    coords = np.asarray(road["geometry_local"]["coordinates"])
    map_ax.plot(*coords.T,color="#6e7580",lw=1.4,alpha=.55)
for b in campus["nearby_buildings"]:
    coords = np.asarray(b["shape"]["coordinates"][0])
    plotted_polygon(map_ax,coords,facecolor="#b5a9a8",alpha=.36,edgecolor="#7c6467")
    anchor = np.mean(coords[:-1],axis=0)
    map_ax.text(*anchor,b["name"],ha="center",va="center",fontsize=8)
plotted_polygon(map_ax,xy(outline(wall)),facecolor="#b6cfd9",edgecolor="#355872",lw=1.7,alpha=.7)
plotted_polygon(map_ax,frozen,facecolor="none",edgecolor="#008b9f",lw=2,linestyle="--")
plotted_polygon(map_ax,xy(outline(center)),facecolor="#f5d4a5",edgecolor="#994d20",lw=1.5)
for key in ("west_context_north","west_context_court","west_context_south"):
    plotted_polygon(map_ax,xy(polygons[key]),facecolor="#d8d2cf",edgecolor="#857776",lw=.8,hatch="///",alpha=.7)
for porch in (east_porch, north_porch):
    plotted_polygon(map_ax,xy(outline(box(*porch))),facecolor="#f4dfad",edgecolor="#915c34",lw=1)
for name, station in site_snapshot.items():
    if name == "west_joint":
        continue
    if station["frozen_z"] is not None:
        map_ax.scatter(*station["xy"],c="#3a5d24",s=11,zorder=4)
map_ax.text(-146,-539,"东端 408 栋 1 号楼",ha="center",va="center",fontsize=11,weight="bold")
map_ax.text(-214,-562,"西邻 2 号楼\n空间位置",ha="center",va="center",color="#6f5653",fontsize=9)
map_ax.text(-168,-610,"新港西路",ha="center",va="center",fontsize=9,color="#48565b",rotation=-15)
map_ax.annotate("南门方向",xy=(-101,-607),xytext=(-86,-594),fontsize=9,arrowprops={"arrowstyle":"->","color":"#635d57"})
map_ax.annotate("N",xy=(-86,-478),xytext=(-86,-489),ha="center",arrowprops={"arrowstyle":"->","lw":1.6})
map_ax.set(xlim=(-225,-80),ylim=(-616,-468),xlabel="V01 X 东向  /  m",ylabel="V01 Y 北向  /  m",title="同坐标外墙投影与冻结地形采样点")
map_ax.set_aspect("equal")
map_ax.grid(alpha=.18)
map_ax.legend(handles=[
    Line2D([0],[0],color="#008b9f",ls="--",label="V01 四顶点来源轮廓"),
    Line2D([0],[0],color="#355872",label="2023 核实图示意外墙"),
    Line2D([0],[0],color="#994d20",label="1–2 层中部区域"),
    ],loc="lower left",fontsize=8,framealpha=.95)

plotted_polygon(plan_ax,outline(wall),facecolor="#dbeaf0",edgecolor="#355872",lw=2)
plotted_polygon(plan_ax,outline(center),facecolor="#f5da99",edgecolor="#ac752c",lw=1.3)
for shape in (north_low,south_low):
    plotted_polygon(plan_ax,outline(shape),facecolor="#fee9c7",edgecolor="#ac752c",lw=.9)
for name,key in [("北段 3层","west_context_north"),("中庭","west_context_court"),("南段 2层","west_context_south")]:
    plotted_polygon(plan_ax,polygons[key],facecolor="#dedad5",edgecolor="#887e76",hatch="//",lw=.7)
    plan_ax.text(-5,polygons[key][:,1].mean(),name,ha="center",va="center",fontsize=8)
for rect in [north_porch,east_porch]:
    plotted_polygon(plan_ax,outline(box(*rect)),facecolor="#f7edda",edgecolor="#945630",lw=1)
plan_ax.text(35,77,"A1 北部四层",ha="center",weight="bold")
plan_ax.text(35,13,"A2 南部四层",ha="center",weight="bold")
plan_ax.text(35,40,"局部 1 层",ha="center")
plan_ax.text(35,53.4,"2 层屋面",ha="center",fontsize=9)
plan_ax.text(35,57.8,"局部 1 层",ha="center",fontsize=8)
plan_ax.annotate("北 A 栋主入口",xy=(37.2,91),xytext=(40.5,98),fontsize=9,arrowprops={"arrowstyle":"->"})
plan_ax.annotate("东报告厅入口\n通往南门方向",xy=(74,43.7),xytext=(81,58),fontsize=9,arrowprops={"arrowstyle":"->"})
plan_ax.plot([-13,80],[41,41],color="#a52f39",ls=":",lw=1.35)
plan_ax.text(-8,42.5,"A",color="#a52f39",weight="bold")
plan_ax.text(81,41,"A",color="#a52f39",weight="bold")
plan_ax.set(xlim=(-14,100),ylim=(-7,103),xlabel="建筑横轴 u / m",ylabel="建筑纵轴 v / m",title="核实图平面局部轴与 A–A 剖位")
plan_ax.set_aspect("equal")
plan_ax.grid(alpha=.22)
fig.text(.095,.025,"平面以 V01 西南角与南边定向，按 2023 图比例 0.10 m/像素取典型外墙和内圈。图示绝对定位属白模设计。",fontsize=9,color="#49595d")
save(fig,"01_同坐标轮廓与屋面分区.png")

def ray_intervals(shape, level):
    segment = shape.intersection(LineString([[-30,level],[100,level]]))
    if segment.is_empty:
        return []
    if segment.geom_type == "LineString":
        segment = [segment]
    else:
        segment = list(segment.geoms)
    return [(float(geom.bounds[0]),float(geom.bounds[2])) for geom in segment if geom.length > .3]

fig, ax = plt.subplots(figsize=(13.5,5.2))
fig.suptitle("408 栋 1 号楼｜A–A 典型剖面",fontsize=17,weight="bold")
for xs,xe in ray_intervals(roof_ring,41):
    ax.add_patch(Rectangle((xs,0),xe-xs,z_roof,fc="#dfebf0",ec="#648499",lw=1.5))
    for floor,rel in level_z.items():
        ax.plot([xs,xe],[rel,rel],color="#648499",lw=1.2)
for xs,xe in ray_intervals(center.difference(south_low),41):
    ax.add_patch(Rectangle((xs,0),xe-xs,z_low,fc="#f7e2b0",ec="#a46831",lw=1.4))
    ax.plot([xs,xe],[level_z[2],level_z[2]],color="#a46831",lw=1)
for xs,xe in ray_intervals(south_low,41):
    ax.add_patch(Rectangle((xs,0),xe-xs,z_lower,fc="#fae6d1",ec="#a46831",lw=1.4))
for key, height in [("west_context_north",15.85),("west_context_court",0.),("west_context_south",8.9)]:
    for xs,xe in ray_intervals(Shape(polygons[key]),41):
        ax.add_patch(Rectangle((xs,0),xe-xs,height,fc="#e6e0dc",ec="#8e8075",hatch="///"))
stations = np.linspace(-15,85,401)
vals = [surface_z((s,41.)) for s in stations]
ax.plot(stations,[np.nan if z is None else z-z_floor for z in vals],color="#537f45", lw=2.35,label="冻结场地剖线")
ax.plot([-11,0],[-.05,-.05],color="#956e4d",lw=2,ls="--")
for x, z, content in [(17,17.0,"四层西翼"),(55,17.0,"四层东翼"),(35,3.2,"中央首层候选空间"),(35,10.2,"上方露天凹区")]:
    ax.text(x,z,content,ha="center",va="center",fontsize=10)
ax.annotate("19.95  规划四层主体",xy=(69,19.95),xytext=(69.3,22),arrowprops={"arrowstyle":"-"},fontsize=9)
ax.annotate("8.90  规划中部二层屋面",xy=(46,8.90),xytext=(34,12.3),arrowprops={"arrowstyle":"->"},fontsize=9)
ax.annotate("东入口平台与台阶",xy=(73,0),xytext=(73,5),fontsize=9,arrowprops={"arrowstyle":"->"})
ax.set(xlim=(-15,90),ylim=(-5.7,24),xlabel="沿建筑横轴 u / m（v = 41 m）",ylabel="相对候选首层 Z / m")
ax.axhline(27.0671622301-z_floor,color="#525f72",linestyle="--",lw=1.15,label="冻结单顶旧体块 27.067 m")
ax.legend(loc="lower left",ncol=2,fontsize=8)
ax.grid(axis="y",alpha=.2)
fig.text(.11,.028,"标注 19.95、8.90 m 引自 2022 批后图。候选首层 15.90 m 是 EGM2008 项目显示值，室内层间标高等需复核。",fontsize=9,color="#49595d")
fig.subplots_adjust(bottom=.17,left=.1,right=.98,top=.89)
save(fig,"02_低屋面与冻结地形剖面.png")

def rect_patch(ax, rect, **opts):
    ax.add_patch(Rectangle((rect[0],rect[1]),rect[2]-rect[0],rect[3]-rect[1],**opts))

def label_room(ax, label, rect, color):
    rect_patch(ax,rect,facecolor=color,edgecolor="#879fa5",linewidth=.75)
    ax.text((rect[0]+rect[2])/2,(rect[1]+rect[3])/2,label,ha="center",va="center",fontsize=7.3)

def arrows(ax, path, color):
    for a,b in zip(path,path[1:]):
        ax.add_patch(FancyArrowPatch(a,b,arrowstyle="-|>",mutation_scale=10,lw=1.45,color=color))

fig, axs = plt.subplots(2,2,figsize=(12.3,11.2),sharex=True,sharey=True)
fig.suptitle("408 栋 1 号楼｜逐层使用和可走关系",fontsize=17,weight="bold")
for level, ax in enumerate(axs.ravel(),1):
    ax.set_title(f"L{level}  /  首层以上 +{level_z[level]:.2f} m（推定）",fontsize=11,weight="bold")
    plotted_polygon(ax,outline(wall),facecolor="#f2f5f7",edgecolor="#355872",lw=1.4)
    if level > 1:
        plotted_polygon(ax,outline(center),facecolor="#fcf7ed",edgecolor="#c9a56b",lw=.7,hatch="//")
    for label, rect, color in program[level]:
        label_room(ax,label,rect,color)
    for stair, rect in stairs.items():
        label_room(ax,stair,rect,"#d2e6fb")
    if level == 1:
        arrow_links = station_entry_e[:4] + [(48,65.5),(52,65.5),(52,77.5)]
        arrows(ax,arrow_links,"#994931")
        arrows(ax,[(48,43.7),(44.7,43.7)],"#994931")
        arrows(ax,station_entry_n,"#2a726d")
        label_room(ax,"前台",[57,34,65,37],"#f8ddc5")
        label_room(ax,"电梯",[47,36,51,39],"#d2e6fb")
    else:
        arrows(ax,[(50.5,74.5),(50.5,67.5),(48,67.5),(48,26),(21,26),(21,67.5),(50.5,67.5)],"#2a726d")
    ax.set_aspect("equal")
    ax.set(xlim=(-1.5,80),ylim=(-3,98))
    ax.set_xticks([0,20,40,60,80])
    ax.set_yticks([0,20,40,60,80])
    ax.grid(alpha=.12)
fig.subplots_adjust(hspace=.12,wspace=.1,top=.93,bottom=.08)
fig.text(.126,.025,"房号与用途来自校方公开资料，房间落位、尺寸与楼梯位置是展示设计。现场未公开区域按普通教学、会议及后勤陈设表达。",fontsize=9,color="#49595d")
save(fig,"03_逐层平面与通行草图.png")

facades = {
    "南｜新港西路": {
        "length": 68.2,"array": [7.0,13.2,19.1,25.3,31.3,37.3,43.3,49.5,55.6,61.8],
        "doors":[15.8],"arches":[19.1,25.3,31.3,37.3,43.3,49.5],"portals":[],"riser":[0.6,66.6],
        "subtitle":"2024 航拍 00:57，路前红砖墩和竖长洞口，南段浅坡屋面分三段。"},
    "东｜报告厅与南门通路": {
        "length":88.2,"array":[5.5,11.8,18.1,24.5,30.4,36.0,51.9,57.3,63.0,68.9,75.1,81.5],
        "doors":[21.0,67.0],"arches":[18.1,24.5,36.0,51.9,63.0,68.9],"portals":[43.7],"riser":[7.9,80.3],
        "subtitle":"2024 航拍 00:53、03:15，长面中段门楼独立前伸，端部两段退让。"},
    "北｜A1 主入口": {
        "length":68.2,"array":[5.6,11.7,17.8,23.6,29.4,45.9,51.8,57.7,63.5],
        "doors":[18.0,51.0],"arches":[23.6,45.9,57.7],"portals":[37.2],"riser":[1.5,67.3],
        "subtitle":"2024 航拍 03:15–03:16 与核实图，入口前接旧生物楼前场，窄墙墩窗相间。"},
    "西｜中庭与 2 号楼方向": {
        "length":88.2,"array":[6.0,12.2,18.1,24.3,30.4,36.5,42.6,48.6,54.7,60.5,66.5,72.6,78.7,84.2],
        "doors":[13.1,41.0,59.2],"arches":[],"portals":[],"riser":[1.6,86.4],
        "subtitle":"2023 核实图和 2024 航拍看见上部与接缝。中庭西面窗列和底层收口待核。"},
}

fig, axs = plt.subplots(2,2,figsize=(15,6.8))
fig.suptitle("408 栋 1 号楼｜四向开间与出入口设计草图",fontsize=17,weight="bold")
for ax,(title,item) in zip(axs.ravel(),facades.items()):
    length=item["length"]
    ax.set_title(title,fontsize=11,weight="bold",loc="left",pad=10)
    rect_patch(ax,[0,0,length,17.65],facecolor="#f2ded9",edgecolor="#725a59")
    for z in (0.45,8.7,12.85,17.32):
        rect_patch(ax,[0,z,length,z+.22],facecolor="#e9dfd2",edgecolor="#a2877f",lw=.55)
    for u in item["array"]:
        if title.startswith("东") and 37.5 < u < 49.7:
            continue
        if u in item["arches"]:
            ax.add_patch(matplotlib.patches.Wedge((u,5.4),1.68,0,180,fc="#9aafb9",ec="#6e838c",lw=.6))
            rect_patch(ax,[u-1.68,1.08,u+1.68,5.45],facecolor="#9aafb9",edgecolor="#6e838c",lw=.6)
            ax.hlines(4.13,u-1.68,u+1.68,color="#6e838c",linewidth=.55)
        else:
            rect_patch(ax,[u-1.05,1.08,u+1.05,7.10],facecolor="#9aafb9",edgecolor="#6e838c",lw=.6)
            ax.hlines(4.13,u-1.05,u+1.05,color="#6e838c",linewidth=.55)
        rect_patch(ax,[u-1.05,9.36,u+1.05,12.02],facecolor="#aabcc4",edgecolor="#6e838c",lw=.6)
    for u in np.arange(2,length-1.,3.07):
        rect_patch(ax,[u-.98,13.4,u+.98,16.3],facecolor="#abbec8",edgecolor="#6f8490",lw=.52)
    for u in item["doors"]:
        rect_patch(ax,[u-1.7,0,u+1.7,3.0],facecolor="#728e9d",edgecolor="#596b72",lw=.7)
    if title.startswith("东"):
        rect_patch(ax,[60.4,3.5,72.5,3.7],facecolor="#63747d",edgecolor="#596b72",lw=.65)
    for u in item["portals"]:
        rect_patch(ax,[u-5.6,0,u+5.6,7.1],facecolor="#dec9ac",edgecolor="#aa8c72",lw=1.0)
        ax.add_patch(matplotlib.patches.Wedge((u,4.0),3.3,0,180,fc="#67818d",ec="#667985",lw=.6))
        rect_patch(ax,[u-3.3,0,u+3.3,4.02],facecolor="#67818d",edgecolor="#667985",lw=.6)
    roof_stations = [0, 1.5, length*.25, length*.27, length*.29, length*.73, length*.75, length*.78, length-1.3, length]
    roof_levels = [17.6,19.1,19.1,17.6,19.65,19.65,17.6,19.1,19.1,17.6]
    ax.plot(roof_stations,roof_levels,color="#6b807b",lw=1.8)
    ax.axhline(19.95,color="#ac8d6e",ls=":",lw=.8)
    ax.text(.0,-.28,item["subtitle"],transform=ax.transAxes,fontsize=9,color="#49595d")
    ax.set(xlim=(-2,length+2),ylim=(0,21.4))
    ax.grid(axis="y",alpha=.2)
    ax.set_ylabel("相对首层 / m",fontsize=8)
fig.subplots_adjust(hspace=.61,wspace=.22,bottom=.12,top=.88)
save(fig,"04_四向开间与门楼草图.png")

areas = {
    "frozen_footprint_m2": Shape(frozen).area,
    "candidate_main_wall_m2": wall.area,
    "wall_iou_against_frozen": Shape(xy(outline(wall))).intersection(Shape(frozen)).area / Shape(xy(outline(wall))).union(Shape(frozen)).area,
    "candidate_depressed_center_m2": center.area,
    "candidate_southern_1f_m2": south_low.area,
    "candidate_northern_1f_m2": north_low.area,
}
data = {
    "part_id":campus["part_id"],
    "entity_id":campus["entity_id"],
    "geometry_revision":campus["geometry_revision"],
    "display_candidate": "408-1/2023核实图+2024航拍",
    "origin_xy_m":sw.tolist(),
    "u_axis":east.tolist(),
    "v_axis":north.tolist(),
    "meters_per_rectified_plan_px": .1,
    "plan_source":"2023核实图，局部图旋转15.75°，图尺约0.101m/px，取0.100m/px；定位参考V01西南角和南边，工程估读无测量担保",
    "candidate_floor_z_m":z_floor,
    "levels_from_L1":level_z,
    "planned_4f_relative_m":z_roof,
    "planned_center_2f_relative_m":z_low,
    "inferred_center_1f_relative_m":z_lower,
    "estimated_areas":areas,
    "polygons_local_uv_m":{k:v.round(3).tolist() for k,v in polygons.items()},
    "polygons_world_xy_m":{k:xy(v).round(4).tolist() for k,v in polygons.items()},
    "entrance_porches_uv": {"public_east":east_porch,"main_north":north_porch},
    "stairs_uv_provisional": stairs,
    "program_by_floor": rooms_range,
    "facade_stations":facades,
    "site_checks":site_snapshot,
    "frozen_sha256": {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [
        args.campus_input,args.campus_input.parent/campus["context_terrain"]
    ]}
}
(result_dir/"开工图坐标.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"areas":areas,"site":site_snapshot},ensure_ascii=False,indent=2))


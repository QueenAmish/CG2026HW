"""Draw traceable preflight diagrams; the school map and photographs are not embedded."""
import argparse
import gzip
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt

from matplotlib.patches import Rectangle
import numpy as np
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.strtree import STRtree


HERE = Path(__file__).resolve().parent
read = lambda p: json.loads(p.read_text(encoding="utf-8"))
D = read(HERE / "design_357.json")
ORIGIN = np.asarray(D["axes"]["origin_xy_m"])
CW = math.radians(D["axes"]["u_clockwise_from_east_deg"])
C, S = math.cos(CW), math.sin(CW)
COLORS = {"paper":"#f7f4ef", "text":"#172a36", "ink":"#20445b", "blue":"#36778f",
          "gold":"#bc6743", "pink":"#a05260", "gray":"#66727a", "green":"#407a68"}
cn_font = Path("C:/Windows/Fonts/msyh.ttc")
if cn_font.exists():
    fm.fontManager.addfont(str(cn_font))
    plt.rcParams["font.sans-serif"] = [fm.FontProperties(fname=cn_font).get_name()]
plt.rcParams.update({"axes.unicode_minus":False, "font.size":10, "savefig.facecolor":COLORS["paper"]})


def world(u, v, z=None):
    return ORIGIN[0] + C * np.asarray(u) - S * np.asarray(v), ORIGIN[1] - S * np.asarray(u) - C * np.asarray(v)


def xy(uv):
    return [list(map(float, world(u, v))) for u, v in uv]


def paint(ax, geometry, color, label=None, fill=None, width=1.4, ls="-", alpha=1):
    children = geometry.geoms if hasattr(geometry, "geoms") else [geometry]
    for i, geom in enumerate(children):
        if geom.geom_type == "Polygon":
            x, y = geom.exterior.xy
            if fill:
                ax.fill(x, y, color=fill, alpha=alpha, edgecolor="none", zorder=1)
            ax.plot(x, y, color=color, lw=width, ls=ls, label=label if i == 0 else None)
            for ring in geom.interiors:
                x, y = ring.xy
                if fill:
                    ax.fill(x, y, color=COLORS["paper"], edgecolor="none")
                ax.plot(x, y, color=color, lw=width, ls=ls)
        elif geom.geom_type == "LineString":
            ax.plot(*geom.xy, color=color, lw=width, ls=ls, label=label if i == 0 else None)


def base_ax(ax):
    ax.set_facecolor(COLORS["paper"])
    ax.grid(alpha=.17, color=COLORS["gray"])
    for spine in ax.spines.values():
        spine.set_color("#bbbdb8")


def save(fig, filename):
    fig.savefig(HERE / filename, dpi=156, bbox_inches="tight", pad_inches=.24)
    plt.close(fig)


def plot_overlay(p, accepted):
    candidate = Polygon(xy(D["shell_uv"]))
    courtyard = Polygon(xy(D["void_uv"]))
    high = Polygon(xy(D["high_roof_uv"]))
    frozen = shape(p["frozen_plan"])
    fig, ax = plt.subplots(figsize=(11.8, 8.4))
    base_ax(ax)
    ax.set_aspect("equal")
    ax.set(xlim=(407, 562), ylim=(252, 369), xlabel="V01 X 东向  /  m", ylabel="V01 Y 北向  /  m")
    ax.set_title("357 园中园    ·    冻结部件与校方围蔽图量读", loc="left", fontsize=20, fontweight="bold")
    for road in p["nearby_roads"]:
        paint(ax, shape(road["geometry_local"]), "#acaaa3", width=2.0)
    name_356 = next(n for n in p["nearby_buildings"] if n["part_id"].endswith("000134"))
    paint(ax, shape(name_356["shape"]), "#77796f", "356 冻结宿舍", "#dfdfd2", width=.8)
    paint(ax, shape(accepted["projected_sets"]["359_saved"]), "#737781", "359 已验收外壳", "#dedfe3", width=.9)
    paint(ax, shape(accepted["projected_sets"]["353_saved"]), "#82786f", "353 已验收外壳", "#e8dfd3", width=.9)
    paint(ax, candidate.difference(courtyard), COLORS["ink"], "357 墙脚候选／天井", "#dce8eb", width=2.4)
    paint(ax, high, COLORS["blue"], "三层上屋面", "#c8dce3", width=1.4)
    paint(ax, frozen, COLORS["gold"], "000072 冻结", width=2.2, ls="--")
    paint(ax, Polygon(xy(D["canopy_north_uv"])), COLORS["blue"], "北口雨篷", "#c2d6db")
    paint(ax, LineString(xy(D["entrance_north"]["path_uv"])), COLORS["green"], "可走北线", width=2, ls="-.")
    paint(ax, LineString(xy(D["approach_353"]["south_path_uv"])), COLORS["green"], "南线至 353 室外接点", width=1.6, ls=":")
    e = D["approach_353"]["endpoint_xy_m"]
    ax.scatter([e[0]], [e[1]], color=COLORS["gold"], s=36, zorder=11)
    for x,y,t in [(425,324,"359 松涛园"),(457,270,"353 春晖园"),(535,309,"356 宿舍"),(510,355,"北部球场"),(488,328,"357 三层区"),(500,308,"357 南东两层")]:
        ax.text(x,y,t,ha="center",va="center", color=COLORS["text"],fontsize=10)
    ax.annotate("北", xy=(551,360), xytext=(551,348), ha="center",
                arrowprops={"arrowstyle":"-|>", "color":COLORS["ink"]}, color=COLORS["ink"])
    ax.legend(frameon=False, bbox_to_anchor=(1.02, 1), loc="upper left", labelspacing=1.1)
    for tag in ("353_saved","359_saved"):
        g = shape(accepted["projected_sets"][tag])
        print(tag, "distance", round(candidate.distance(g),4), "overlap",round(candidate.intersection(g).area,4))
    print("frozen area", round(frozen.area,4), "footprint gross", round(candidate.area,4),
          "well", round(courtyard.area,4), "net walls", round(candidate.difference(courtyard).area,4),
          "roof high", round(high.area,4), "new / old intersection", round(candidate.intersection(frozen).area,4))
    save(fig,"01_冻结与现状叠合.png")


def plan_boundary(ax, level):
    base_ax(ax)
    ax.set_aspect("equal")
    ax.set(xlim=(-1.7,49),ylim=(41,-8),xlabel="u / m", ylabel="v / m")
    wall = Polygon(D["high_uv"] if level=="L3" else D["shell_uv"])
    well=Polygon(D["void_uv"])
    paint(ax, wall.difference(well), COLORS["ink"], fill="#e8eef0", width=1.55)
    if level!="L3":
        paint(ax, Polygon(D["canopy_north_uv"]), COLORS["gray"], width=.8, ls="--")
        ax.text(28.0,12.15,"天井",ha="center",va="center", color=COLORS["blue"], fontsize=8)


def plot_floors():
    fig, axs=plt.subplots(1,3,figsize=(17.5,7.1),constrained_layout=True)
    fig.suptitle("357    ·    分层功能与主要通行草图",x=.02,ha="left",fontsize=21,fontweight="bold")
    colors={"dining":"#c7ddd9","food_service":"#e9cdb9","circulation":"#ebeadf","stair":"#d2e0e8",
            "wash":"#dcdaed","storage":"#e5d8bf","toilet":"#d9d9e2","kitchen":"#ebd6cb",
            "office":"#e7dfd1","staff":"#e3e1cd","mechanical":"#e7d5cf"}
    routes={
      "L1":[(7.72,-7.4),(7.72,2.7),(13,2.7),(13,18.77),(32,18.77),(32,24.70),(35.03,24.70)],
      "L2":[(7.72,4.77),(13,5.05),(13,19.0),(36.6,19.0),(36.6,8.7)],
      "L3":[(7.72,4.77),(12.4,5.3),(19.5,6.5),(24.5,6.17)]}
    descriptions={"L1":"12.26 m  /  一楼特色供餐","L2":"16.03 m  /  西北风味","L3":"19.70 m  /  局部后勤与检修（推定）"}
    for ax,lv in zip(axs,["L1","L2","L3"]):
        plan_boundary(ax,lv)
        ax.set_title(lv+"   "+descriptions[lv],loc="left",fontsize=12,fontweight="bold")
        for i, room in enumerate(D["partition_rooms"][lv],start=1):
            x0,y0,x1,y1 = room["box"]
            ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fc=colors[room["use"]],ec="#879899",lw=.8))
            ax.text((x0+x1)/2,(y0+y1)/2,str(i),ha="center",va="center",fontsize=10,color=COLORS["text"])
            du,dv,_=room["door"]
            ax.scatter([du],[dv],marker="|",color=COLORS["gold"],s=65,zorder=8)
        paint(ax,LineString(routes[lv]),COLORS["green"],width=2,ls="--")
        if lv=="L1":
            paint(ax,LineString(D["approach_353"]["south_path_uv"]),COLORS["green"],width=1.5,ls=":")
        for i,r in enumerate(D["partition_rooms"][lv],start=1):
            # Complete room names remain readable at publication size.
            col=(i-1)//4
            ax.text(col*.51, -.13-((i-1)%4)*.052, f"{i}  {r['name']}", transform=ax.transAxes,fontsize=9.2)
    save(fig,"02_分层与通行.png")


def plot_facades():
    fig, axes=plt.subplots(3,2,figsize=(13.4,10.4), gridspec_kw={"height_ratios":[1,1,1.65]}, constrained_layout=True)
    fig.suptitle("357    ·    四向层带、雨篷与双段屋盖",x=.025,ha="left",fontsize=20,fontweight="bold")
    levels=D["elevations"]
    specs=[
      ("北面／球场侧",0,[0,2],[0],"北西挑雨篷，东体前伸并有短阶"),
      ("西面／松涛园侧",1,[17],[5],"两道浅横带、窗间墩、三层退檐"),
      ("南面／353 庭院侧",0,[8,10,12,14,15,16],[4],"低翼转折，庭院出口候选"),
      ("东面／356 侧",1,[1,3,5,7],[1,3],"北阶与装卸门候选，后勤高窗与低翼")
    ]
    for ax,(title,axis,main_edges,high_edges,note) in zip(axes.flat,specs):
        base_ax(ax)
        ring=D["shell_uv"]
        station=[p[axis] for p in ring]
        a,b=min(station),max(station)
        ax.set(xlim=(a-1,b+1),ylim=(10,25.7),ylabel="Z / m",xlabel=["u / m","v / m"][axis])
        ax.set_title(title,loc="left",fontweight="bold")
        ax.add_patch(Rectangle((a,12.0),b-a,7.7,fc="#dce6e9",ec=COLORS["ink"]))
        if title.startswith("北"):
            ax.add_patch(Rectangle((31.03,12),15.69,7.7,fc="#d2dfe4",ec=COLORS["ink"],lw=.75))
        high=D["high_uv"]
        upper=[p[axis] for p in high]
        ax.add_patch(Rectangle((min(upper),19.7),max(upper)-min(upper),4.03,
                               fc="#c8d9df",ec=COLORS["ink"],ls="--"))
        for z in [12.26,16.03,19.70]:
            ax.hlines(z,a,b,color=COLORS["gray"],lw=.75)
        for lvl in ["L1","L2","L3"]:
            ring=D["high_uv"] if lvl=="L3" else D["shell_uv"]
            edges=high_edges if lvl=="L3" else main_edges
            for edge in edges:
                start,end=ring[edge],ring[(edge+1)%len(ring)]
                run=math.dist(start,end)
                for x0,x1,sill,head,kind in D["facade_bays"][lvl].get(str(edge),[]):
                    x_a=start[axis]+(end[axis]-start[axis])*x0/run
                    x_b=start[axis]+(end[axis]-start[axis])*x1/run
                    if abs(x_b-x_a)<.05:
                        continue
                    fill="#9eb8c3" if kind in {"window","clerestory","ribbon"} else "#b7cdd3"
                    ax.add_patch(Rectangle((min(x_a,x_b),levels[lvl]+sill),abs(x_b-x_a),head-sill,
                                           fc=fill,ec=COLORS["blue"],lw=.68))
        if title.startswith("北"):
            ax.hlines(levels["north_canopy_underside"],2.96,12.13,color=COLORS["gold"],lw=2.8)
        ax.text(a,24.9,note,fontsize=9,color=COLORS["text"])
    ax=axes[2,0]
    plan_boundary(ax,"L1")
    paint(ax,Polygon(D["high_roof_uv"]),COLORS["blue"],fill="#bad4dd",width=2)
    ax.text(13,12,"上屋面  +22.93",ha="center",color=COLORS["ink"])
    ax.text(36,24,"低屋面  +19.70",ha="center",color=COLORS["ink"])
    ax.set_title("屋面俯视与天井",loc="left",fontweight="bold")
    ax=axes[2,1];ax.axis("off")
    notes=[
       "北西局部实三层，南、东两层开敞平屋面。",
       "图中深色矩形为可通入维护的天井，净空贯穿两层。",
       "虚线是高体投影，几何材质采用中性白模。",
       "开间图为预审候选。东、南方向待获得可定位近照。",
       "四向视图沿本楼轴线，校园正射另沿东 X 与北 Y。"]
    for i,n in enumerate(notes):
        ax.text(.04,.85-i*.14,n,transform=ax.transAxes,color=COLORS["text"], fontsize=12)
    save(fig,"03_四向与屋面草图.png")


def terrain_section(p, a, b):
    data=np.array(p["vertices"],float)
    coords=data[np.asarray(p["faces"],int)]
    triangles=[Polygon(span[:, :2]) for span in coords]
    tree=STRtree(triangles)
    def height(x, y):
        hits=tree.query(Point(x,y),predicate="dwithin",distance=1e-8)
        if not len(hits):
            return float("nan")
        span=coords[int(min(hits))]
        points=np.column_stack((span[:,0],span[:,1],np.ones(3)))
        return np.dot(np.linalg.solve(points,span[:,2]),[x,y,1])
    t=np.linspace(0,1,185)
    pts=np.asarray(a)+(np.asarray(b)-np.asarray(a))*t[:,None]
    X,Y=world(pts[:,0],pts[:,1])
    distance=np.linalg.norm(np.asarray(b)-np.asarray(a))*t
    return distance,np.asarray([height(x,y) for x,y in zip(X,Y)])


def plot_ground(terrain):
    fig, axes=plt.subplots(2,1,figsize=(11.7,7.7),constrained_layout=True)
    fig.suptitle("357    ·    北口踏面与南院接边剖面",x=.02,ha="left",fontsize=20,fontweight="bold")
    for ax in axes:
        base_ax(ax); ax.set(ylabel="Z / m",xlabel="沿剖面 / m",ylim=(9.3,15.55))
    ax=axes[0]
    distance,z=terrain_section(terrain,(7.72,-12),(7.72,8))
    ax.plot(distance,z,color=COLORS["gray"],ls="--",label="冻结地形")
    px=[0,2.2,4.4,6.7,8.7,8.84,9.23,9.60,10.0,10.25,12.79,20]
    pz=[z[0],10.50,10.94,11.24,11.58,11.75,11.75,11.92,12.09,12.26,12.26,12.26]
    ax.step(px[4:],pz[4:],where="post",color=COLORS["blue"],lw=2)
    ax.plot(px[:5],pz[:5],color=COLORS["blue"],lw=2,label="主路、台地与踏面候选")
    ax.plot([8.85,12.9],[D["elevations"]["north_canopy_underside"]]*2,color=COLORS["gold"],lw=2,ls=":")
    ax.text(11.4,13.03,"雨篷位于四级踏面与门前平台上",color=COLORS["text"])
    ax.legend(frameon=False,loc="lower right")
    ax.set_title("北向剖面   球场道路 → 北西台地 → 门厅（u=7.72）",loc="left",fontweight="bold")
    ax=axes[1]
    distance,z=terrain_section(terrain,(27.1,43),(27.1,25))
    ax.plot(distance,z,color=COLORS["gray"],ls="--",label="冻结地形")
    ax.plot([0,3,6,7.65,8.56,8.9,9.24,9.58,10,18],[z[0],10.96,11.15,11.58,11.58,11.75,11.92,12.09,12.26,12.26],color=COLORS["blue"],lw=2,label="庭院支线候选")
    ax.annotate("同 353 室外接点控制",xy=(3,10.96),xytext=(3.8,12.78),arrowprops={"arrowstyle":"->","color":COLORS["gray"]})
    ax.legend(frameon=False,loc="lower right")
    ax.set_title("南向剖面   353 接点近旁 → 357 庭院 → 东厅",loc="left",fontweight="bold")
    save(fig,"04_入口与接地.png")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accepted_batch19_projection",type=Path)
    args=parser.parse_args()
    campus=read(HERE/"campus_input.json")
    accepted=read(args.accepted_batch19_projection)
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        terrain=json.load(stream)
    plot_overlay(campus,accepted)
    plot_floors()
    plot_facades()
    plot_ground(terrain)


if __name__=="__main__":
    main()



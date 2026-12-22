"""Draw the interpreted site figure without embedding the source photographs."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path
from matplotlib.ticker import MultipleLocator
import numpy as np
from shapely.geometry import shape

from compile_survey import FROZEN, HERE, PARTS, SCOPE, polygons, read


FONT = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
CANOPY = "#779268"
LAWN = "#c5d89b"
HEDGE = "#486a43"
HARD = "#bf9976"
ROAD = "#476e87"
VERIFY = "#a96b49"
TRUNK = "#234b3f"
MASS = "#e1dbce"


def patch(ax, geometry, face, edge, alpha, lw=.8, zorder=1, **kwargs):
    for p in polygons(geometry):
        points = []
        codes = []
        for ring in [p.exterior,*p.interiors]:
            block = np.asarray(ring.coords)
            points.extend(block)
            codes.extend([Path.MOVETO, *([Path.LINETO]*(len(block)-2)), Path.CLOSEPOLY])
        ax.add_patch(PathPatch(Path(points,codes),facecolor=face,edgecolor=edge,alpha=alpha,
                               linewidth=lw,zorder=zorder,**kwargs))


def annotation(ax, text, point, xytext, *, align="left"):
    ax.annotate(text, xy=point, xytext=xytext, ha=align, va="center", fontproperties=FONT,
                color="#253430", fontsize=8,
                bbox={"boxstyle":"round,pad=0.25", "facecolor":"#fffdf7", "edgecolor":"none", "alpha":.94},
                arrowprops={"arrowstyle":"-", "color":"#68716a","lw":.65}, zorder=10)


def draw(ax, limits, records, building, title):
    ax.set_facecolor("#f8f7f1")
    ax.plot(*SCOPE.exterior.xy,color="#7a847a",ls=(0,(5,3)),lw=.9,zorder=2)
    for key, label, geometry in building:
        patch(ax, geometry, MASS, "#857c6f", 1, zorder=3)
        center = geometry.representative_point()
        if limits[0] <= center.x <= limits[1] and limits[2] <= center.y <= limits[3]:
            ax.text(center.x,center.y, label, ha="center",va="center",fontsize=9,fontproperties=FONT,
                    color="#474137",zorder=8,clip_on=True)
    for g,p in records:
        role, action = p["role"], p["action"]
        label = p["component_id"].split("/")[-1]
        if role == "path_centerline":
            verify = action!="protect_corridor"
            new = p.get("new_link",False)
            ax.plot(*g.xy,color=VERIFY if verify or new else ROAD,ls=(0,(3,2)) if verify or new else "-",
                    lw=1.8 if new else 1.25,alpha=.9,zorder=5)
        elif role == "tree_anchor_candidate":
            verify = action!="place_candidate"
            ax.scatter([g.x],[g.y],s=21 if verify else 17,marker="D" if verify else "o",
                       fc="none" if verify else TRUNK,ec=VERIFY if verify else "white",lw=.7,zorder=7)
        elif role == "hardscape_or_open" and action=="preserve_open":
            patch(ax,g,HARD,"#956941",.77,zorder=4)
        elif role == "hardscape_or_open" and action!="preserve_open":
            patch(ax,g,"none",VERIFY,.75,zorder=4,hatch="..",linestyle="--")
        elif role in ("canopy_group","shrub_bed","open_lawn","handoff_zone"):
            tone = {"canopy_group":CANOPY,"shrub_bed":HEDGE,"open_lawn":LAWN,"handoff_zone":"#aeb8a0"}[role]
            color = tone if action in ("planting_domain","preserve_external") else "none"
            if label == "LN-FOUNTAIN-LOW":
                continue
            patch(ax,g,color,tone,.82,lw=.8,zorder=2 if role!="shrub_bed" else 6,
                  linestyle="--" if action!="planting_domain" else "-")
    ax.set(xlim=limits[:2],ylim=limits[2:],xlabel="V01 X (m)",ylabel="V01 Y (m)",aspect="equal")
    ax.set_title(title,fontproperties=FONT,fontsize=12,pad=9)
    ax.xaxis.set_major_locator(MultipleLocator(20 if limits[1]-limits[0]>150 else 10))
    ax.yaxis.set_major_locator(MultipleLocator(20 if limits[3]-limits[2]>140 else 10))
    ax.grid(color="#858a82",alpha=.2,linewidth=.48,zorder=0)
    ax.tick_params(labelsize=8,color="#858e86")
    for spine in ax.spines.values():
        spine.set_color("#929a8a")


def main():
    features = read(HERE / "R16园林实景参考分区.geojson")["features"]
    rows = [(shape(f["geometry"]),f["properties"]) for f in features]
    building = [(row["part_id"],row["name"],shape(row["shape"])) for row in read(FROZEN)["mass_outlines"]
                if row["part_id"][-6:] in PARTS.values()]
    fig,axes = plt.subplots(1,2,figsize=(14.2,8.6),gridspec_kw={"width_ratios":[1.25,1.0]},facecolor="#fcfbf7")
    fig.subplots_adjust(left=.072,right=.975,top=.84,bottom=.17,wspace=.24)
    fig.text(.072,.938,"北湖西岸与岭南学院园林取证",fontproperties=FONT,fontsize=23,color="#24332c")
    fig.text(.074,.899,"中山大学广州校区南校园  ·  R16  ·  V01 格网北向上",fontproperties=FONT,
             fontsize=11,color="#535b53")
    left,right=axes
    draw(left,(-48,163,329,518),rows,building,"片区冠群、草地与入口保护")
    draw(right,(37,157,354,478),rows,building,"院间通廊及岭南堂南北门庭")
    annotation(left,"丰盛堂北坡冠带",(-9,486),(-38,498))
    annotation(left,"院间林下园岛",(72,411),(-17,414))
    annotation(left,"西南坡疏冠与斜径",(14,372),(-26,370))
    annotation(left,"南轴超泉及花坛待核",(115,344),(51,342))
    annotation(left,"北湖南岸接 R15.2",(126,496),(153,505),align="right")
    annotation(right,"伍沾德堂南西主冠",(68.4,434.6),(42,448))
    annotation(right,"院间两条横路",(74,422),(63,396))
    annotation(right,"北侧疏林草地",(133,460),(118,470))
    annotation(right,"北阶前硬庭",(133,427),(154,436),align="right")
    annotation(right,"南门前硬地",(127,381),(142,385))
    annotation(right,"补核南轴步径",(122,364),(145,367),align="right")
    left.annotate("北",xy=(151,499),xytext=(151,479),ha="center",fontproperties=FONT,
                  arrowprops={"arrowstyle":"-|>","linewidth":1.1,"facecolor":"#344a3f","edgecolor":"#344a3f"},zorder=10)
    left.plot([52,72],[504,504],color="#334d40",lw=1.35,zorder=7)
    left.plot([52,72],[504,504],color="#334d40",lw=0,marker="|",ms=6,zorder=7)
    left.text(62,507,"20 m",ha="center",fontsize=8,color="#334d40",zorder=7)
    handles = [
        Patch(facecolor=CANOPY,label="冠群根域"), Patch(facecolor=LAWN,label="开敞草地"),
        Patch(facecolor=HEDGE,label="低灌床"), Patch(facecolor=HARD,label="开敞硬地"),
        Line2D([0],[0],color=ROAD,label="保留路中线"),
        Line2D([0],[0],color=TRUNK,marker="o",ls="none",label="单株候选"),
        Line2D([0],[0],color=VERIFY,marker="D",markerfacecolor="none",ls="--",label="补核区域、路径或株位"),
    ]
    fig.legend(handles=handles,loc="lower center",bbox_to_anchor=(.51,.072),ncol=7,frameon=False,
               prop=FONT,labelcolor="#3b453c",columnspacing=1.35)
    fig.text(.075,.043,"几何据航片与校务道路图综合判读。树根与视线控制以保存版现场几何复验为准。",
             fontproperties=FONT,fontsize=9,color="#535b53")
    fig.savefig(HERE/"园林实景参考分区图.png",dpi=185,facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    main()

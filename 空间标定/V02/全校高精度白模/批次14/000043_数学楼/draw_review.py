"""Plot saved mesh measurements and the frozen site without source imagery."""

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Polygon
from matplotlib import font_manager
import numpy as np


ROOT=Path(__file__).resolve().parent
CN=Path("C:/Windows/Fonts/msyh.ttc")
if CN.is_file():
    font_manager.fontManager.addfont(CN)
    plt.rcParams["font.family"]=font_manager.FontProperties(fname=CN).get_name()
plt.rcParams["axes.unicode_minus"]=False
plt.rcParams.update({
    "figure.facecolor":"#f9f8f4","axes.facecolor":"#f9f8f4","axes.edgecolor":"#b4b3ac",
    "axes.labelcolor":"#464b4c","xtick.color":"#464b4c","ytick.color":"#464b4c",
    "text.color":"#2a3133","axes.titleweight":"bold","axes.titlesize":12,
})
ACCENT="#136c69"
ACCENT_DARK="#174644"
ORIGINAL="#767775"
BLUE="#426d9a"
RED="#ad6142"


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def draw_site(campus,meta,saved):
    fig,ax=plt.subplots(figsize=(11,7.7),layout="constrained")
    ax.set_title("336 栋旧数学楼　冻结轮廓与四坡屋面同坐标叠合",loc="left",pad=15,fontsize=16)
    o=np.array(meta["local_origin_xy_m"])
    u,v=np.array(meta["local_x_axis_world"]),np.array(meta["local_y_axis_world"])
    def XY(seq):
        return [o+u*xx+v*yy for xx,yy,*_ in seq]
    for row in campus["nearby_buildings"]:
        p=np.array(row["shape"]["coordinates"][0])
        ax.add_patch(Polygon(p,closed=True,facecolor="#ddddd6",edgecolor="#8d8f8d",linewidth=.9,zorder=11))
        if row["part_id"].endswith("050"):
            ax.text(130.8,144.5,"000050 冻结邻近体块",color="#5f6362",fontsize=9)
        else:
            ax.text(180.5,122.5,"335 图书馆",color="#5f6362",fontsize=9)
    p=campus["frozen_plan"]["coordinates"][0]
    ax.plot(*np.array(p).T,linestyle=(0,(4,2)),color=ORIGINAL,lw=2.6,zorder=21,
            label=f"R001 冻结轮廓　{campus['frozen_plan_area_m2']:.1f} m²")
    for row in campus["nearby_roads"]:
        points=np.array(row["geometry_local"]["coordinates"])
        ax.plot(*points.T,color="#bdc1bc",linewidth=3.8,alpha=.74,zorder=7)
    deck=saved["roof_deck_upper_vertices_local_m"]
    for key,pts in deck.items():
        ax.add_patch(Polygon(XY(pts),closed=True,facecolor="#e0eeea",edgecolor=ACCENT,linewidth=1.5,zorder=15))
    a,b,c,d=saved["wall_bounds_saved_m"]
    walls=np.array(XY([(a,c),(b,c),(b,d),(a,d),(a,c)]))
    ax.plot(*walls.T,color=ACCENT_DARK,lw=1.35,linestyle=(0,(3,2,1,2)),zorder=24,
            label=f"保存版墙线　{meta['wall_footprint_area_m2']:.1f} m²")
    x=(a+b)/2
    road=meta["entry"]["approach_road_y_local"]
    entry=np.array(XY([(x,road),(x,c)]))
    ax.annotate("",xy=entry[1],xytext=entry[0],
                arrowprops=dict(arrowstyle="->",color=RED,linewidth=1.9),zorder=31)
    ax.text(entry[0,0]-2,entry[0,1]-3,"南入口推定",ha="center",va="top",color=RED,zorder=31)
    xmin,xmax,ymin,ymax=meta["site_display"]["patch_bounds_local_m"]
    g=np.array(XY([(xmin,ymin),(xmax,ymin),(xmax,ymax),(xmin,ymax),(xmin,ymin)]))
    ax.plot(*g.T,color=BLUE,lw=1.3,linestyle=":",zorder=12,label="近场显示补片")
    # Representative transverse section positions are recorded in local building meters.
    for name,idx in [("A",0),("B",1),("C",2)]:
        if idx==0:
            points=[(x-7,-2.48),(x+7,-2.48)]
        elif idx==1:
            points=[(x-7,-1.42),(x+7,-1.42)]
        else:
            points=[(x,-7.1),(x,4.6)]
        q=np.array(XY(points))
        ax.plot(*q.T,color=RED,linewidth=.65,linestyle=":",alpha=.72,zorder=25)
    ax.set_xlim(86,203)
    ax.set_ylim(82,156)
    ax.set_aspect("equal")
    ax.set_xlabel("V01 相对东向坐标（m）")
    ax.set_ylabel("V01 相对北向坐标（m）")
    ax.annotate("北",xy=(191,151.7),xytext=(191,143.0),ha="center",va="top",weight="bold",
                arrowprops=dict(arrowstyle="-|>",lw=1.3,color=ACCENT_DARK))
    ax.grid(color="#e9e5dc",linewidth=.6,zorder=3)
    entries,labels=ax.get_legend_handles_labels()
    entries.append(Patch(facecolor="#e0eeea",edgecolor=ACCENT))
    labels.append("保存版四面坡投影和斜脊")
    ax.legend(entries,labels,loc="lower left",frameon=True,framealpha=.93,ncols=2)
    fig.savefig(ROOT/"visual"/"frozen_overlay.png",dpi=150,bbox_inches="tight")
    plt.close(fig)


def show_values(ax,row,title,x_range=None,roof_levels=None):
    data=np.array([[np.nan if v is None else v for v in a] for a in row["data"]])
    x,raw,site,entry,roof=data.T
    if roof_levels:
        lo,hi,cap=roof_levels
        floor=np.isfinite(roof)
        ax.fill_between(x,site,roof,where=floor,color="#dcece8",alpha=.58,label="保存版切面包络")
        ax.plot(x,roof,color=ACCENT_DARK,lw=1.9,label="保存屋面板")
        ax.plot([lo,hi],[cap,cap],color=ORIGINAL,linestyle="--",lw=1.25,label="冻结平顶")
    ax.plot(x,raw,color=ORIGINAL,lw=1.4,linestyle="--",label="冻结地形")
    ax.plot(x,site,color=ACCENT,lw=1.7,label="保存显示地面")
    has_entry=np.isfinite(entry)
    if any(has_entry):
        ax.plot(x,entry,color=RED,linewidth=1.95,label="保存台阶和平台")
    ax.set_title(title,loc="left",pad=7)
    ax.set_xlabel("建筑局部横向（m）" if row["axis"]=="x" else "建筑局部纵向（m）")
    ax.set_ylabel("显示标高（m）")
    ax.grid(color="#e9e5dc",linewidth=.6)
    if x_range:
        ax.set_xlim(*x_range)


def draw_sections(meta,saved):
    sections=saved["sections"]
    fig,axs=plt.subplots(2,2,figsize=(14,8.2),layout="constrained")
    fig.suptitle("336 栋旧数学楼　保存网格的入口、墙脚和屋面剖线",
                 x=.066,y=1,ha="left",fontsize=17,weight="bold")
    show_values(axs[0,0],sections["entry_cross_lower"],"A　外阶下段横切（两个接坡）")
    show_values(axs[0,1],sections["entry_cross_upper"],"B　外阶上段横切（两个接坡）")
    show_values(axs[1,0],sections["entry_from_road"],"C　校道至南入口的连续踏步")
    lo,hi=meta["frozen_perimeter_local_m"][:2]
    show_values(axs[1,1],sections["terrain_and_roof"],"D　长轴屋面和西低东高墙脚",
                roof_levels=(lo,hi,meta["frozen_roof_z_m"]))
    for ax in axs.ravel():
        ax.legend(loc="upper left",fontsize=8,frameon=True,ncols=1 if ax==axs[1,1] else 2)
    fig.savefig(ROOT/"visual"/"site_sections.png",dpi=145,bbox_inches="tight")
    plt.close(fig)


def main():
    campus,meta,sections=[read(x) for x in ("campus_input.json","model.json","地形与屋面保存版剖线.json")]
    draw_site(campus,meta,sections)
    draw_sections(meta,sections)


if __name__=="__main__":
    main()


"""Draw the before-and-after orthographic road and apron inventory."""

from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
from shapely.geometry import shape

from audit_ground import HARD, HERE, INDEX, R10, WORK, load, lineparts


PAPER="#f4f5ef"
TEXT="#243638"
SOFT="#d4ddd0"
PAVED="#aeb6b1"
APRON="#c3b9a4"
WATER="#b2c9ca"
ROUTE="#4e5f5e"
PATCH="#c78956"
PATCH_DARK="#753e24"
GAP="#985f49"
MARK="#2f6565"
BASE=(163.,274.,485.,434.)
LABELS={
    "R11-01":(193.,322.5),"R11-02":(407.,287.3),"R11-03":(195.,282.1),
    "R11-04":(354.0,289.0),"R11-05":(480.2,351.5),"R11-06":(408.,295.8),
    "R11-07":(174.3,319.6),"R11-08":(368.5,409.0),"R11-09":(482.8,408.5),
}


def parts(g):
    if g.geom_type=="Polygon":
        yield g
    else:
        for p in getattr(g,"geoms",()):
            yield from parts(p)


def terrain_data(file):
    with np.load(file) as data:
        return data["vertices"][data["faces"],:2],data["codes"]


def setup_font():
    candidate=Path("C:/Windows/Fonts/msyh.ttc")
    family="sans-serif"
    if candidate.exists():
        fontManager.addfont(candidate)
        family=FontProperties(fname=candidate).get_name()
    mpl.rcParams.update({"font.family":family,"axes.unicode_minus":False,"figure.facecolor":PAPER,
                         "axes.facecolor":PAPER,"text.color":TEXT,"axes.labelcolor":ROUTE})


def polygon(axis,poly,fill,outline="none",width=.65,**kwargs):
    pts=np.asarray(poly.exterior.coords)
    axis.fill(*pts.T,facecolor=fill,edgecolor=outline,linewidth=width,**kwargs)


def extent_test(extent,xy):
    a,b,c,d=extent
    low,high=np.min(xy,axis=1),np.max(xy,axis=1)
    return (high[:,0]>=a)&(high[:,1]>=b)&(low[:,0]<=c)&(low[:,1]<=d)


def begin_map(axis,data,buildings,water,extent):
    xy, codes=data
    near=extent_test(extent,xy)
    field=np.full(len(codes),SOFT,dtype="U10")
    field[np.isin(codes,list(HARD))]=PAVED
    field[np.isin(codes,[14,203,204])]=APRON
    field[codes>=211]=PATCH
    field[np.isin(codes,[142,143])]=WATER
    axis.add_collection(PolyCollection(xy[near],facecolors=field[near],edgecolors="none",antialiased=False))
    for poly in water:
        for p in parts(poly):
            polygon(axis,p,WATER,"#839ea1",.48)
    for row,poly in buildings:
        inside=row["part_id"][-6:] in {"000287","000274","000278"}
        for p in parts(poly):
            polygon(axis,p,"#e7e6df" if inside else "none","#78807b" if inside else "#9ba39b",
                    .7,linestyle="-" if inside else "--")
    a,b,c,d=extent
    axis.set(xlim=(a,c),ylim=(b,d),aspect="equal")
    axis.set_xticks(np.arange(np.ceil(a/20)*20,c,20.))
    axis.set_yticks(np.arange(np.ceil(b/20)*20,d,20.))
    axis.grid(alpha=.46,color="white",linewidth=.4)
    axis.tick_params(length=2,width=.6,labelsize=8,colors=ROUTE)
    for side in axis.spines.values():
        side.set_color("#aab5a8")


def town_features():
    frozen=load(INDEX)
    b=[(r,shape(r["shape"])) for r in frozen["mass_outlines"]]
    model=load(R10/"场地/地表与波场计算.json")
    w=[shape(model["lake"]["domain"])]
    return b,w


def frozen_routes(axis,report,show_gaps):
    xlo,xhi=axis.get_xlim()
    ylo,yhi=axis.get_ylim()
    for row in report["inventory"]:
        g=shape(row["geometry"])
        for l in lineparts(g):
            axis.plot(*l.xy,color=ROUTE if row["source"]=="frozen_osm" else MARK,
                      linewidth=.8,alpha=.8,linestyle="-" if row["source"]=="frozen_osm" else (0,(2,2)))
        for p in row["endpoints"]:
            x,y=p["xy_m"]
            if p["mode"]=="样板截边" and xlo-.0001<=x<=xhi+.0001 and ylo-.0001<=y<=yhi+.0001:
                axis.scatter(x,y,s=19,marker="s",facecolor=PAPER,edgecolors=ROUTE,linewidths=.7,clip_on=False,zorder=7)
        if show_gaps:
            for r in row["possible_missing_hard_intervals"]:
                axis.plot([r["at_start_xy_m"][0],r["at_end_xy_m"][0]],[r["at_start_xy_m"][1],r["at_end_xy_m"][1]],
                          lw=3.0,color=GAP,alpha=.95)


def points_of_interest(axis,after=False):
    items={"386 善思堂":(213.0,389.),"387 善衡堂":(178.2,373.),"371 同舟轩":(340.8,371.),
           "359 松涛园":(403.8,339.0),"369 新体育馆":(418.3,420.0),"松园湖":(280.,351.0)}
    for label,xy in items.items():
        axis.text(*xy,label,color=TEXT,fontsize=8,ha="center",va="center")
    axis.text(174.3,348.6,"邻院硬地",fontsize=7,color=ROUTE,ha="center")
    axis.scatter(248.25,377.74,marker="o",s=27,facecolor=PAPER,edgecolor=MARK,linewidth=.8,zorder=5)
    axis.annotate("双级踏步",xy=(248.25,377.74),xytext=(266,401),color=MARK,fontsize=7,
                  arrowprops={"color":MARK,"lw":.7,"arrowstyle":"->"},ha="center")
    axis.annotate("林径转角",xy=(297.49,370.21),xytext=(318,384),color=MARK,fontsize=7,
                  arrowprops={"color":MARK,"lw":.7,"arrowstyle":"->"},ha="center")
    axis.text(417,389,"北广场复核范围",color=MARK,fontsize=7,ha="center")
    if after:
        for i,(key,xy) in enumerate(LABELS.items(),1):
            axis.annotate(str(i),xy=xy,xytext=(0,0),textcoords="offset points",fontsize=7,weight="bold",
                          color="white",ha="center",va="center",zorder=8,
                          bbox={"boxstyle":"circle,pad=0.26","facecolor":PATCH_DARK,"edgecolor":"none"})
    axis.annotate("北",xy=(.974,.976),xytext=(.974,.88),xycoords="axes fraction",
                  color=TEXT,fontsize=8,ha="center",va="center",arrowprops={"color":TEXT,"lw":.7,"arrowstyle":"-|>"})


def main():
    setup_font()
    before=load(HERE/"道路端点量测.json")
    after=load(HERE/"道路端点复量.json")
    buildings,water=town_features()
    surfaces=[terrain_data(WORK/"R10保存地表.npz"),terrain_data(WORK/"R11保存地表.npz")]
    fig,axes=plt.subplots(2,1,figsize=(14.4,10.35))
    fig.subplots_adjust(left=.065,right=.97,bottom=.11,top=.88,hspace=.17)
    fig.text(.06,.949,"松园湖道路端点与铺地复核",fontsize=26,weight="bold")
    fig.text(.061,.917,"R10 与 R11 保存地表同坐标俯视  ·  场景截边、路口和漏铺面",fontsize=11,color=ROUTE)
    for i,(axis,data,report) in enumerate(zip(axes,surfaces,(before,after),strict=True)):
        begin_map(axis,data,buildings,water,BASE)
        frozen_routes(axis,report,not i)
        points_of_interest(axis,bool(i))
        axis.set_title("R10 保存件" if not i else "R11 道路独立重开件",loc="left",fontsize=11,weight="bold",pad=6)
    handles=[Line2D([0],[0],color=GAP,lw=2.4,label="R10 草盖断带"),Patch(facecolor=PATCH,label="R11 新接硬地"),
             Line2D([0],[0],marker="s",color="none",markerfacecolor=PAPER,markeredgecolor=ROUTE,label="场景裁切端"),
             Line2D([0],[0],color=MARK,lw=1,linestyle="--",label="园路中心线")]
    fig.legend(handles=handles,loc="lower left",bbox_to_anchor=(.07,.064),ncol=4,fontsize=9,frameon=False)
    fig.text(.078,.048,"1 松园路西段　2 松园路东段　3 西南人行道　4 松园路南岔　5 松涛园东支路　6 南弧宽铺地",
             fontsize=9,color=ROUTE)
    fig.text(.078,.025,"7 善衡堂南停车带　8 体育馆西外缘停车带　9 球场侧停车带   ·   轴线单位为 V01 米制坐标",
             fontsize=9,color=ROUTE)
    fig.savefig(HERE/"道路端点俯视标注.png",dpi=146)
    plt.close(fig)

    focus=(340.,284.,464.,326.)
    fig,axes=plt.subplots(2,1,figsize=(12.8,7.2))
    fig.subplots_adjust(left=.06,right=.96,bottom=.09,top=.84,hspace=.36)
    fig.text(.075,.936,"松涛园南弧外沿铺地",fontsize=24,weight="bold")
    fig.text(.076,.888,"同一坐标  ·  宽铺地接到原阶脚外  ·  松园路沿外缘通过",fontsize=11,color=ROUTE)
    overlay=load(WORK/"R10地面与构件索引.json")
    with np.load(WORK/"R10可见铺面与草脚.npz") as evidence:
        work=[evidence[r["key"]] for r in overlay["hard_objects"] if r["id"] in {"south-steps","south-entrance-platform"}
              and r["part"].endswith("000278")]
    for i,(axis,data,report) in enumerate(zip(axes,surfaces,(before,after),strict=True)):
        begin_map(axis,data,buildings,water,focus)
        frozen_routes(axis,report,not i)
        for block in work:
            axis.add_collection(PolyCollection(block[:,:,:2],facecolors="#737e78",edgecolors="none",zorder=4))
        axis.text(403.,314.4,"南弧原三级阶台",fontsize=8,color=TEXT,ha="center")
        axis.set_title("R10 保存件" if not i else "R11 道路独立重开件",loc="left",fontsize=11,weight="bold")
    fig.savefig(HERE/"松涛园南弧同坐标覆面对照.png",dpi=153)


if __name__=="__main__":
    main()

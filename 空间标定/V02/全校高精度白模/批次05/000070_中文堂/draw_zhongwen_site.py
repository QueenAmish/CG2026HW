"""Make a coordinate-aligned footprint and reversible site-grade sheet from saved design values."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely.geometry import box, shape

from zhongwen_base import ChineseHall, HERE, UPPER_PLAN, load
from zhongwen_site import FOOT_Y, STAIR_TOP_Y, WIDTH, grade_function


def draw():
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    metrics=load(HERE/"平面高程与功能.json")
    site=metrics["site"]
    context=ChineseHall()
    grade=grade_function(context,site["entrance_toe_display_z_m"])
    n_east=14.5
    profiles=[site["cross_sections_display_m"][0],
              {"id":"north","points":[[n_east,y,context.native_z(n_east,y),grade(n_east,y)]
                                      for y in np.arange(20.61,26.27,.18)]}]
    fig=plt.figure(figsize=(14.2,8.1),facecolor="#f7f6f0")
    grid=fig.add_gridspec(2,2,left=.073,right=.957,bottom=.11,top=.815,width_ratios=(1.04,1.0),wspace=.26,hspace=.38)
    plan=fig.add_subplot(grid[:,0])
    frozen=np.asarray(metrics["frozen_outline_xy"])
    wall=np.asarray(metrics["candidate_outline_xy"])
    patch=np.asarray(site["patch_xy_world"])
    high=np.asarray(context.xy_polygon(UPPER_PLAN).exterior.coords)
    stair=np.asarray(context.xy_polygon(box(-WIDTH*.5,FOOT_Y,WIDTH*.5,-19.77)).exterior.coords)
    plan.plot(*patch.T,c="#92948a",lw=1.,ls="--",label="显示场地处理范围")
    plan.fill(*wall.T,fc="#dce7e4",edgecolor="#337573",linewidth=2.5,label="白模墙脚")
    plan.plot(*frozen.T,c="#976f4d",lw=1.3,ls="--",label="冻结 OSM R001")
    plan.plot(*high.T,c="#28605c",lw=1.0,ls=":",label="高翼外边")
    plan.fill(*stair.T,fc="#e2d1b8",ec="#9a7a5d",lw=1.2,label="南阶与门槛")
    for r in context.input["nearby_roads"]:
        g=shape(r["geometry_local"]).intersection(box(95,-301,180,-204))
        for line in getattr(g,"geoms",(g,)):
            if not line.is_empty and line.geom_type=="LineString":
                plan.plot(*np.asarray(line.coords).T,c="#afb0a3",lw=1.7,zorder=-1)
    outline=box(*context.terrain_bounds)
    for r in context.input["nearby_buildings"]:
        for p in [shape(r["shape"]).intersection(outline)]:
            if not p.is_empty and p.geom_type=="Polygon":
                plan.fill(*np.asarray(p.exterior.coords).T,fc="#e1dfd6",ec="#b6b8af",lw=.7,zorder=-1)
    statue=metrics["interior_inventory"]["luxun_bust"]["approximate_setting_xy_m"]
    plan.scatter(*statue,marker="D",c="#856550",s=29,zorder=8)
    plan.annotate("鲁迅像暂定落位",statue,xytext=(-2,11),textcoords="offset points",ha="right",
                  color="#625a51",fontsize=10)
    for path,c in zip(profiles,("#9b5539","#38596b")):
        traces=[context.apply(x,y,0)[:2] for x,y,_,_ in path["points"]]
        plan.plot(*np.asarray(traces).T,c=c,lw=1.5,ls="-.")
        txt="A" if path["id"]=="entry" else "B"
        for p in (traces[0],traces[-1]):
            plan.annotate(txt,p,xytext=(5,5),textcoords="offset points",color=c,fontsize=11)
    plan.set_aspect("equal")
    plan.set_xlim(97.,173.);plan.set_ylim(-302.,-219.0)
    plan.set_xlabel("V01 东向 X（m）",color="#53615b")
    plan.set_ylabel("V01 北向 Y（m）",color="#53615b")
    plan.set_title("同坐标平面对照",loc="left",fontsize=15,pad=11,weight="bold")
    plan.legend(loc="lower right",fontsize=8.5,frameon=False)
    plan.grid(alpha=.20,color="#bfc0b3")
    for i,item in enumerate(profiles):
        ax=fig.add_subplot(grid[i,1])
        x,y,h0,h1=np.asarray(item["points"]).T
        ax.plot(y,h0,c="#a29480",lw=1.5,ls="--",label="冻结显示地表")
        ax.plot(y,h1,c="#397673",lw=2.2,label="局部显示调整")
        ax.fill_between(y,h0,h1,where=h1>=h0,alpha=.29,color="#b67c46")
        ax.fill_between(y,h0,h1,where=h1<=h0,alpha=.23,color="#468486")
        if i==0:
            step_n=site["entrance_steps"]
            edges=np.linspace(FOOT_Y,STAIR_TOP_Y,step_n+1)
            elevations=site["entrance_toe_display_z_m"]+site["entrance_rise_m"]*np.arange(1,step_n+1)
            ax.stairs(elevations,edges,baseline=None,color="#535c65",lw=2.,label="显示踏步")
            ax.plot([STAIR_TOP_Y,-21.98],[18.02,18.02],c="#535c65",lw=2.)
            ax.set_ylim(16.34,18.24)
        else:
            ax.axhline(18.02,c="#6f706a",lw=1.1,ls=":",label="首层完成面 Z")
        ax.grid(alpha=.23,color="#bfc0b3")
        ax.set_xlabel("建筑局部 Y（m）",color="#53615b")
        ax.set_ylabel("显示 Z（m）",color="#53615b")
        ax.set_title(("A–A  南入口至阶梯" if i==0 else "B–B  北墙脚向外过渡"),loc="left",fontsize=14,pad=8,weight="bold")
        ax.legend(loc="best",fontsize=8.7,frameon=False)
    for ax in fig.axes:
        ax.set_facecolor("#fcfbf6")
        for spine in ax.spines.values():
            spine.set_color("#b8b9af")
    fig.text(.062,.929,"中文堂 274 · 平面与场地剖面",fontsize=27,weight="bold",color="#233634")
    fig.text(.064,.874,
             f"设计墙脚与冻结轮廓 IoU {metrics['iou_with_frozen_raw']:.4f}   "
             f"局部最大削减 {site['terrain_max_cut_m']:.2f} m · 最大填高 {site['terrain_max_fill_m']:.2f} m   "
             "EGM2008 显示资料",fontsize=12,color="#52615a")
    fig.text(.064,.042,"灰色道路来自冻结校园地图。剖面与楼层量值用于白模接合，待现场实测。",fontsize=10,color="#52615a")
    fig.savefig(HERE/"中文堂_同坐标与接地剖面.png",dpi=155)
    plt.close(fig)


if __name__=="__main__":
    draw()

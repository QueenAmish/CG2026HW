"""Plot the alternative footprint and ground sections using saved mesh measurements."""

import argparse
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fonts
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
import numpy as np


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def configure():
    for family in ("Microsoft YaHei","SimHei","Noto Sans CJK SC"):
        if any(font.name==family for font in fonts.fontManager.ttflist):
            plt.rcParams["font.family"]=family
            break
    plt.rcParams.update({"axes.unicode_minus":False,"axes.edgecolor":"#57605b",
                         "text.color":"#172822","axes.labelcolor":"#172822",
                         "font.size":10,"figure.facecolor":"#f6f4ed"})


def coords(data):
    return np.array(data["coordinates"][0])


def wall_plot(folder,model,neighbor):
    frozen=coords(model["frozen_outline"])
    design=coords(model["selected_wall_outline"])
    roof_xy=np.array(model["roof"]["projection_local_m"])
    frame=np.array(model["building_local_frame"])
    roof=roof_xy@frame[:2,:2].T+frame[:2,3]
    neighbor=coords(neighbor["design_outline_348"])
    fig,ax=plt.subplots(figsize=(10.8,8.1))
    fig.subplots_adjust(left=.12,right=.97,top=.862,bottom=.145)
    ax.set_facecolor("#fcfaf5")
    ax.add_patch(Polygon(neighbor,facecolor="#e4e9e9",edgecolor="#6b8186",lw=1.3,zorder=2))
    ax.add_patch(Polygon(design,facecolor="#d6dcca",edgecolor="#334e3c",lw=2.2,zorder=4))
    ax.plot(frozen[:,0],frozen[:,1],color="#7d533c",lw=1.5,ls="--",zorder=5)
    ax.plot(roof[:,0],roof[:,1],color="#5c6685",lw=1.35,ls=":",zorder=5)
    route=next(row for row in model["paths"] if row["id"]=="west_campus_path_to_L1")
    ps=np.asarray(route["points"])
    ax.plot(ps[:,0],ps[:,1],color="#087f81",lw=2.2,zorder=6)
    ax.scatter(ps[[0,-4],0],ps[[0,-4],1],s=27,color="#087f81",zorder=7)
    ax.annotate("校道接点",xy=ps[0,:2],xytext=(121.,240.5),ha="left",
                color="#275652",arrowprops={"arrowstyle":"-","color":"#275652"})
    threshold=next(row["xyz"] for row in model["site_contacts"] if row["id"]=="main_threshold")
    ax.annotate("庭院主门",xy=threshold[:2],xytext=(131.5,218.0),ha="left",
                color="#275652",arrowprops={"arrowstyle":"-","color":"#275652"})
    notch=(frame@np.array((-14.2,21.7,0.,1.)))[:2]
    ax.annotate("北界工程收口",xy=notch,xytext=(133.5,251.9),ha="left",
                color="#5a3226",arrowprops={"arrowstyle":"-","color":"#5a3226"})
    ax.text(150.5,227.8,"347 南草坪餐厅",color="#334e3c",fontweight="bold",ha="center")
    ax.text(157.2,254.4,"348 第一教学楼",color="#536f78",ha="center")
    ax.annotate("北",xy=(169.9,255.0),xytext=(169.9,251.1),ha="center",
                arrowprops={"arrowstyle":"->","color":"#334e3c"})
    ax.plot([121.2,126.2],[215.7,215.7],lw=2.0,color="#334e3c")
    ax.text(123.7,215.93,"5 m",ha="center",va="bottom",color="#334e3c",fontsize=9)
    ax.set_aspect("equal")
    ax.set_xlim(120.,171.6)
    ax.set_ylim(211.5,257.0)
    ax.set_xlabel("V01 东向 X（m）")
    ax.set_ylabel("V01 北向 Y（m）")
    ax.grid(color="#d7d9cd",lw=.6,zorder=1)
    ax.legend(handles=[
        Line2D([0],[0],color="#334e3c",lw=2.2,label="347 白模墙脚"),
        Line2D([0],[0],color="#7d533c",lw=1.5,ls="--",label="347 冻结轮廓"),
        Line2D([0],[0],color="#5c6685",lw=1.4,ls=":",label="347 白模屋檐"),
        Line2D([0],[0],color="#6b8186",lw=1.4,label="348 发布版平面"),
        Line2D([0],[0],color="#087f81",lw=2,label="校道至餐厅")
    ],loc="lower center",bbox_to_anchor=(.5,-.157),ncol=5,frameon=False,fontsize=9)
    fig.suptitle("347 南草坪餐厅  |  同坐标轮廓与入口",x=.117,y=.956,ha="left",fontsize=19,fontweight="bold")
    fig.text(.119,.901,"西侧步行线接前序校道终点，东北相邻墙线按发布的 348 白模作工程校对。",fontsize=10)
    fig.savefig(folder/"visual"/"footprint_overlay.png",dpi=180)
    plt.close(fig)


def section_plot(folder,model,report):
    with gzip.open(folder/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        terrain=json.load(stream)
    pts=np.array(terrain["vertices"])
    triangles=pts[np.array(terrain["faces"])]
    a=triangles[:,0]
    u=triangles[:,1]-a
    v=triangles[:,2]-a
    cross=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    keep=np.abs(cross)>1e-9
    a,u,v,cross=(arr[keep] for arr in (a,u,v,cross))

    def grade(xy):
        delta=xy-a[:,:2]
        s=(delta[:,0]*v[:,1]-delta[:,1]*v[:,0])/cross
        t=(u[:,0]*delta[:,1]-u[:,1]*delta[:,0])/cross
        inside=(s> -1e-7)&(t> -1e-7)&(s+t<1.0000001)
        values=a[:,2]+s*u[:,2]+t*v[:,2]
        return np.max(values[inside]) if np.any(inside) else np.nan
    frame=np.array(model["building_local_frame"])
    names=["西翼庭院和餐区","中段楼梯","东翼餐区"]
    fig,axes=plt.subplots(3,1,figsize=(11.,8.9),sharex=True)
    fig.subplots_adjust(left=.105,right=.96,top=.857,bottom=.095,hspace=.37)
    for title,ax,(_,rows) in zip(names,axes,report["sections"].items()):
        y=np.array([p["y_m"] for p in rows])
        x=np.array([p["x_m"] for p in rows])
        global_xy=np.column_stack((x,y))@frame[:2,:2].T+frame[:2,3]
        source=np.array([grade(xy) for xy in global_xy])
        terrain_read=[]
        datum_cloud=[]
        for row in rows:
            hits=row["hits"]
            terrain_read.append(next((p["z_m"] for p in hits if p["component"]=="347-SITE-SURFACE"),np.nan))
            for pick in hits:
                if pick["component"] in {"347-FND-01","347-ROOF-HIPPED-SHELL","347-SLAB-L1","347-SLAB-L2","347-SLAB-L3"}:
                    datum_cloud.append((row["y_m"],pick["z_m"],pick["component"]))
        display=np.array(terrain_read)
        ax.set_title(title+"   U "+f"{x[0]:.2f} m",loc="left",fontsize=12,fontweight="bold")
        ax.plot(y,source,color="#9f7663",lw=1.55,ls="--",label="冻结地表")
        ax.plot(y,display,color="#067c79",lw=2.1,label="保存版地表")
        ax.fill_between(y,source,display,color="#d5b79e",alpha=.48)
        for row in datum_cloud:
            if row[2] in {"347-FND-01","347-SLAB-L1"}:
                ax.plot(row[0],row[1],color="#465456",marker=".",markersize=2)
        ax.set_ylim(min(np.nanmin(source),17.20)-.06,18.21)
        ax.set_yticks([17.25,17.50,17.75,18.00])
        ax.set_ylabel("显示 Z（m）")
        ax.set_facecolor("#fcfaf5")
        ax.grid(color="#dcddd3",lw=.6)
    axes[-1].set_xlabel("建筑局部北向 V（m）")
    axes[0].legend(handles=[
        Line2D([0],[0],color="#9f7663",lw=1.55,ls="--",label="冻结地表"),
        Line2D([0],[0],color="#067c79",lw=2.1,label="保存版地表"),
        Line2D([0],[0],color="#465456",marker=".",ls="none",label="基础／一层楼板切点")
    ],loc="upper left",ncol=3,frameon=False,fontsize=9)
    fig.suptitle("347 南草坪餐厅  |  代表性地表和基础剖面",x=.105,y=.955,ha="left",fontsize=19,fontweight="bold")
    fig.text(.107,.903,"三条剖面取自冻结网格及白模保存件的同坐标垂向射线。",fontsize=10)
    fig.savefig(folder/"visual"/"terrain_profiles.png",dpi=180)
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("neighbor_outline",type=Path)
    a=p.parse_args()
    configure()
    model=read(a.folder/"model.json")
    report=read(a.folder/"保存网格回读.json")
    wall_plot(a.folder,model,read(a.neighbor_outline))
    section_plot(a.folder,model,report)


if __name__=="__main__":
    main()

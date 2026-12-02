"""Plot the original and revised footprints and the checked entry profiles."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely.geometry import Polygon, shape

from build_yongfang import HERE, Hall


def render():
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    geo=json.loads((HERE/"几何对照与接地.json").read_text(encoding="utf-8"))
    model=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
    hall=Hall()
    fig, axes=plt.subplots(1,3,figsize=(15.2,5.9),facecolor="#f7f6ef",
                           gridspec_kw={"width_ratios":[1.20,1.,1.]})
    group=[(Polygon(geo["frozen_outline_world_xy"]),"R001 冻结投影","#364946","--"),
           (Polygon(geo["preview_outline_world_xy"]),"修缮后候选墙身","#a85544","-")]
    ax=axes[0]
    for poly, text,color,style in group:
        coords=np.asarray(poly.exterior.coords)
        ax.plot(coords[:,0],coords[:,1],color=color,linestyle=style,lw=2.05,label=text)
        if style=="-":
            ax.fill(coords[:,0],coords[:,1],color=color,alpha=.12)
    for r in hall.input["nearby_roads"]:
        q=np.array(shape(r["geometry_local"]).coords)
        ax.plot(q[:,0],q[:,1],color="#aaa997",lw=.6)
    for row in hall.input["nearby_buildings"]:
        g=shape(row["shape"])
        for p in getattr(g,"geoms",(g,)):
            q=np.array(p.exterior.coords);ax.fill(q[:,0],q[:,1],color="#b6bcaf",alpha=.21)
    ax.set_xlim(-186,-66); ax.set_ylim(-108,-13);ax.set_aspect("equal")
    ax.set_title("同一世界坐标的平面叠合",loc="left")
    ax.set_xlabel("V01 东向 X（m）");ax.set_ylabel("V01 北向 Y（m）")
    ax.legend(loc="lower right",fontsize=8)
    for plot,key,label in zip(axes[1:],("plaza_to_east_lobby","south_lane_to_entrance"),
                             ("沿东广场进馆","沿南路进入主门"),strict=True):
        route=next(r for r in model["paths"] if r["id"]==key)
        points=np.asarray(route["points"])
        local=hall.local(points[:,:2])
        field=[hall.field.z_mapping(xy)[0] for xy in local]
        station=np.insert(np.cumsum(np.linalg.norm(np.diff(local,axis=0),axis=1)),0,0)
        plot.plot(station,field,color="#60756c",lw=1.5,linestyle="--",label="冻结地形显示面")
        plot.plot(station,points[:,2],"o-",color="#a85544",markersize=3.5,lw=1.75,label="实际接地路线")
        plot.set_xlabel("进门方向累计距离（m）");plot.set_ylabel("显示 Z（m）")
        plot.set_title(label,loc="left")
        plot.legend(loc="lower right",fontsize=8)
    for ax in axes:
        ax.set_facecolor("#f5f5ec")
        ax.grid(color="#d3d5c8",linewidth=.65)
    fig.subplots_adjust(left=.065,right=.975,top=.79,bottom=.18,wspace=.43)
    fig.text(.066,.925,"永芳堂 503 栋 · 修缮后白模对照",fontsize=23,weight="bold",color="#223a37")
    fig.text(.067,.863,"冻结遥感体量 11.51 m，四面图与现状支持的角楼显示脊顶约 20.40 m。",fontsize=11,color="#53665f")
    fig.text(.068,.075,"标注的高度、土方和墙脚口径均用于白模显示。施工图和现状绝对标高有待核尺。",fontsize=10,color="#53665f")
    fig.savefig(HERE/"几何与双入口剖面.png",dpi=145)


if __name__=="__main__":
    render()

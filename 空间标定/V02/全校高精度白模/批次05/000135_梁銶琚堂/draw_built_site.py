"""Draw surveyed-data and actual saved-model contact lines without modifying either."""

import argparse
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from shapely.affinity import affine_transform
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

sys.dont_write_bytecode=True
from lq_common import HERE, Hall, write
from lq_site import source_field


FONT=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
BG,FG,BEFORE,AFTER="#f7f7ef","#243c3a","#858b55","#2f7873"


def subplot(ax,rows,field,name,axis,ylabel):
    primary=[]
    raw=[]
    built=[]
    for i in rows:
        u,v=i["uv_m"]
        old=field.z_mapping((u,v))[0]
        primary.append(u if axis=="u" else v)
        raw.append(old)
        built.append(i["z"] if i["z"] is not None else np.nan)
    ax.set_facecolor(BG)
    ax.set_title(name,loc="left",fontproperties=FONT,color=FG,fontsize=14.7,pad=12)
    ax.plot(primary,raw,color=BEFORE,ls="--",linewidth=1.55,label="冻结校园显示地形")
    ax.plot(primary,built,color=AFTER,linewidth=1.8,label="保存模型回读")
    ax.scatter(primary[::20],raw[::20],s=10,color=BEFORE,zorder=4)
    ax.set_xlabel(axis.upper()+" / m",color=FG)
    if ylabel:
        ax.set_ylabel("Z_display / m",color=FG)
    for item in ax.get_xticklabels()+ax.get_yticklabels():
        item.set_fontproperties(FONT)
    ax.grid(lw=.56,color="#d7dfd5")
    for s in ax.spines.values():
        s.set_color("#c4cfca")
    ax.tick_params(colors=FG,labelsize=9)


def main():
    opt=argparse.ArgumentParser()
    opt.add_argument("--audit",default="几何与通行专项回读.json")
    args=opt.parse_args()
    h=Hall()
    field=source_field(h)
    p=json.loads((HERE/args.audit).read_text("utf-8"))
    r=p["actual_site_readback"]
    profiles=r["profiles"]
    hulls={k:Polygon(v).buffer(0) for k,v in r["component_envelopes_uv"].items() if len(v)>=3}
    structure=unary_union(list(hulls.values()))
    e,n=h.east,h.north
    mat=[*e,*n,-float(h.center@e),-float(h.center@n)]
    neighbour={}
    for item in h.campus["nearby_buildings"]:
        if item["part_id"].endswith(("000106","000137")):
            g=affine_transform(shape(item["shape"]),mat)
            neighbour[item["part_id"]]={"saved_model_conservative_projection_min_distance_m":structure.distance(g),
                                        "saved_model_conservative_projection_overlap_m2":structure.intersection(g).area}
    for stats in neighbour.values():
        assert stats["saved_model_conservative_projection_min_distance_m"]>0.
        assert stats["saved_model_conservative_projection_overlap_m2"]==0.
    stats=dict(part_id=p["site"].get("part_id",h.campus["part_id"]),site_plan_and_cover=p["site"],
               actual_blend_projection_neighbours=neighbour,certified_blend_sha256=p["blend_sha256"],
               bounding_note="Per-component convex envelopes from saved Blender geometry, conservative verification")
    write("场地接合检查.json",stats)
    panel=(('east_centre','东主轴 · 门槛、双跑台阶、前庭','u'),('west','西后勤门 · 短坡与道路方向','u'),
           ('north','北侧柱廊与台阶','u'),('south','南侧平台及边坡','v'))
    fig,axes=plt.subplots(2,2,figsize=(15.3,10.1),facecolor=BG)
    fig.subplots_adjust(left=.081,right=.963,bottom=.151,top=.807,hspace=.48,wspace=.23)
    fig.text(.082,.932,"梁銶琚堂 · 墙脚与场地接合",fontproperties=FONT,fontsize=23.,color=FG,fontweight="bold")
    fig.text(.083,.871,"保存后的白模射线回读与冻结校园显示地形对照",fontproperties=FONT,fontsize=13.,color=FG)
    for i,(ax,(key,title,axis)) in enumerate(zip(axes.ravel(),panel,strict=True)):
        subplot(ax,profiles[key],field,title,axis,i%2==0)
    hl,lb=axes[0,0].get_legend_handles_labels()
    fig.legend(hl,lb,loc="lower center",bbox_to_anchor=(.49,.074),prop=FONT,ncol=2,frameon=False)
    fig.text(.083,.043,"查看模型接合和局部土方。Z 为 EGM2008 项目显示坐标，台阶、门槛和真实场地高程尚待现场测量。",
             fontproperties=FONT,fontsize=10.2,color=FG)
    fig.savefig(HERE/"场地接合剖面.png",dpi=147,facecolor=BG)
    plt.close(fig)
    print(json.dumps(neighbour,ensure_ascii=False))


if __name__=="__main__":
    main()

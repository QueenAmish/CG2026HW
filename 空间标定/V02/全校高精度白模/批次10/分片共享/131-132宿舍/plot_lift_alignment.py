"""Plot drawing dimensions and independently read saved Blender projections."""

import argparse
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"批八构件基准"))
from courtyard_variant import CourtyardFrame


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build(folder):
    source=read(folder/"campus_input.json")
    model=read(folder/"model.json")
    audit=read(folder/"加梯保存网格专项回读.json")
    lift=model["elevator_attachment"]
    actual=audit["saved_l1_world_xy_projection_m"]
    frame=CourtyardFrame(source["frozen_plan"])
    plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei","DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"]=False
    fig,axes=plt.subplots(1,2,figsize=(13.2,7),gridspec_kw={"width_ratios":[1.29,1]})
    fig.subplots_adjust(left=.072,right=.96,bottom=.15,top=.88,wspace=.25)
    fig.suptitle("132 栋加梯的同坐标核对",fontsize=19,fontweight="semibold",x=.071,ha="left",y=.955)
    a,b=axes
    original=source["frozen_plan"]["coordinates"][0]
    a.add_patch(Polygon(original,closed=True,facecolor="#e1e3e5",edgecolor="#4b535a",linewidth=1.45,
                        label="冻结原脚线 R001"))
    part_colors={"gallery":"#6ac5af","shaft":"#38a6ce"}
    for name,desc in (("gallery","连廊"),("shaft","井道")):
        alignment=lift[name+"_world_projection"]["coordinates"][0]
        a.add_patch(Polygon(alignment,closed=True,facecolor=part_colors[name],edgecolor="#206074",alpha=.57,
                            linewidth=1.6,label=f"核实图配准 · {desc}"))
        a.plot(*zip(*actual[name]),color="#aa3f24",linestyle=(0,(3,2)),linewidth=1.6,
               label="保存 Blender 网格" if name=="gallery" else None)
    samples=next(r for r in model["paths"] if r["id"]=="public-road-to-entry")["points"]
    a.plot([p[0] for p in samples],[p[1] for p in samples],color="#5d6194",linewidth=1.3,label="独立入楼路线")
    a.set_xlabel("场景 X 东 [m]")
    a.set_ylabel("场景 Y 北 [m]")
    a.set_title("相同 V01 坐标下的主体和加建",loc="left",fontsize=13)
    a.autoscale()
    a.set_aspect("equal",adjustable="datalim")
    a.grid(color="#dde0e4",linewidth=.5)
    a.set_axisbelow(True)
    a.legend(loc="lower right",fontsize=8.7)
    for name in ("gallery","shaft"):
        ideal=lift[name+"_world_projection"]["coordinates"][0]
        box=[frame.uv(*p) for p in ideal]
        b.add_patch(Polygon(box,closed=True,facecolor=part_colors[name],edgecolor="#206074",
                            alpha=.60,linewidth=1.5))
        b.plot(*zip(*[frame.uv(*p) for p in actual[name]]),color="#aa3f24",linestyle=(0,(3,2)),linewidth=1.5)
    l,s,r,d=lift["local_uv_bounds_m"]
    split=lift["shaft_local_uv_bounds_m"][1]
    b.axhline(s,color="#4e5458",linewidth=1,linestyle=":")
    x=(l+r)/2
    b.annotate("",xy=(l,d+.41),xytext=(r,d+.41),arrowprops={"arrowstyle":"<->","color":"#464a4f"})
    b.text(x,d+.52,"3.62 m",ha="center",va="bottom",color="#33373a")
    for label,lo,hi in (("连廊 2.84 m",s,split),("井道 2.86 m",split,d)):
        b.text(x,(hi+lo)/2,label,ha="center",va="center",fontsize=10)
        b.annotate("",xy=(r+.37,lo),xytext=(r+.37,hi),arrowprops={"arrowstyle":"<->","color":"#464a4f"})
    b.text(l-.25,s-.34,"冻结凹院边",fontsize=9,va="top")
    b.set_title("局部轴线和双段尺寸",loc="left",fontsize=13)
    b.set(xlabel="长轴 u [m]",ylabel="向院进深 v [m]",xlim=(l-1.15,r+1.28),ylim=(s-1.1,d+1.2))
    b.set_aspect("equal",adjustable="box")
    b.grid(color="#dde0e4",linewidth=.5)
    b.set_axisbelow(True)
    for panel in (a,b):
        for side in ("top","right"):
            panel.spines[side].set_visible(False)
    fig.text(.072,.070,"穗规划资源核实〔2024〕3793号 · 原宿舍及加建各六层 · 加建核实总建筑面积 92.94 m²",
             color="#3b444b",fontsize=10)
    fig.text(.072,.037,"加建平面按附图的外虚线与冻结凹院对接。连廊楼板的少量搭接用于表现实体连接。",
             color="#515b64",fontsize=9)
    (folder/"visual").mkdir(exist_ok=True)
    fig.savefig(folder/"visual/132加梯同坐标叠图.png",dpi=155,facecolor="#ffffff")
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("building",type=Path)
    build(p.parse_args().building.resolve())

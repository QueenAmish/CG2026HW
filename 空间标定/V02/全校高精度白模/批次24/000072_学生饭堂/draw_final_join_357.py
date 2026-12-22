"""Diagram the actual saved shell spacing and the separately owned site supports."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import shape

from draw_preflight_357 import COLORS, base_ax, paint

HERE=Path(__file__).resolve().parent
FONT=Path("C:/Windows/Fonts/msyh.ttc")
if FONT.exists():
    fm.fontManager.addfont(str(FONT))
    plt.rcParams["font.sans-serif"]=[fm.FontProperties(fname=FONT).get_name()]


def main():
    result=json.loads((HERE/"357保存网格与邻栋专项回读.json").read_text(encoding="utf8"))
    model=json.loads((HERE/"model.json").read_text(encoding="utf8"))
    shapes={k:shape(v) for k,v in result["outlines"].items()}
    fig,axes=plt.subplots(1,3,figsize=(16.5,6.4),gridspec_kw={"width_ratios":[1.35,1,1]},constrained_layout=True)
    fig.suptitle("357 园中园    ·    保存后外壳与场地接口",x=.02,ha="left",fontsize=21,fontweight="bold")
    for ax in axes:
        base_ax(ax)
    ax=axes[0]
    ax.set(aspect="equal",xlim=(434,531),ylim=(280,353),xlabel="V01 X / m",ylabel="V01 Y / m")
    ax.set_title("三栋世界坐标实读",loc="left",fontweight="bold")
    for k,c,fill in [("353","#a58874","#e8d9c9"),("359","#717987","#dfe3e8"),("357",COLORS["ink"],"#c6dfe3")]:
        paint(ax,shapes[k],c,fill=fill,width=1.4)
    for x,y,name in [(455,319,"359 松涛园"),(455,287,"353 春晖园"),(488,327,"357 园中园")]:
        ax.text(x,y,name,fontsize=10,ha="center")
    step=next(p for p in model["paths"] if p["id"]=="353_shared_court_south_to_L1")
    xy=np.asarray(step["points"])
    ax.plot(xy[:,0],xy[:,1],color=COLORS["green"],ls="--",lw=1.9)
    sx,sy=result["joint_353"]["control_xy"]
    ax.scatter([sx],[sy],s=31,c=COLORS["gold"])
    west=result["west_ground_junction_359_samples"]
    ax.scatter([s["xy_357"][0] for s in west],[s["xy_357"][1] for s in west],
               s=9,c=COLORS["blue"],label="359 地面接缝实读",zorder=4)
    ax.legend(frameon=False,loc="upper right")
    ax=axes[1]
    points=result["envelope_contacts"]["353"]["nearest_xy"]
    mx,my=np.asarray(points).mean(axis=0)
    ax.set(aspect="equal",xlim=(mx-1.75,mx+1.75),ylim=(my-1.35,my+1.35),xlabel="V01 X / m",ylabel="V01 Y / m")
    ax.set_title("353 与 357 最近外壳",loc="left",fontweight="bold")
    paint(ax,shapes["353"],"#a58874",fill="#e8d9c9",width=1.55)
    paint(ax,shapes["357"],COLORS["ink"],fill="#c6dfe3",width=1.55)
    p,q=np.asarray(points)
    ax.scatter([p[0],q[0]],[p[1],q[1]],s=25,c=COLORS["gold"],zorder=4)
    dist=result["envelope_contacts"]["353"]["min_xy_m"]
    ax.annotate(f"最小网格投影间距 {dist:.3f} m",xy=(mx,my),xytext=(mx-1.42,my+.84),
                arrowprops={"arrowstyle":"->","color":COLORS["gold"]},
                bbox={"fc":"#fbf8f3","ec":"none","pad":4},fontsize=9)
    ax=axes[2]
    vals=[1000*abs(s["delta_m"]) for s in west]
    ax.bar(np.arange(len(vals)),vals,color=COLORS["blue"],width=.8)
    ax.set(ylim=(0,1.13),xlabel="共同地边取样序号",ylabel="高差绝对值 / mm")
    ax.set_title("357 与 359 地边回读",loc="left",fontweight="bold")
    maxd=max(vals)
    ax.text(.02,.96,f"{len(vals)} 个点对   ·   最大高差 {maxd:.3f} mm",transform=ax.transAxes,
            color=COLORS["text"],va="top",fontsize=9)
    ax.text(.02,.86,f"353 南侧路径接点高差 {result['joint_353']['absolute_delta_m']*1000:.1f} mm",
            transform=ax.transAxes,color=COLORS["text"],va="top",fontsize=9)
    fig.savefig(HERE/"05_三栋保存网格接边.png",dpi=150)


if __name__=="__main__":
    main()


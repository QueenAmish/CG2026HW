"""Draw the final display-grade transitions at the main stair and both end porches."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties

HERE=Path(__file__).resolve().parent
FONT=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
BG="#f7f6ee"
INK="#294443"
LABEL="#356d6a"
GROUND="#79884d"
PRIOR="#aa7453"


def load(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def title(ax,string):
    ax.grid(lw=.59,color="#dfdfd1")
    ax.set_axisbelow(True)
    ax.set_title(string,fontproperties=FONT,pad=11,loc="left",color=INK,fontsize=14.8)
    ax.set_facecolor(BG)
    ax.tick_params(labelsize=10,color=INK)
    for s in ax.spines.values():
        s.set_color("#a0aba4")


def traces(axis,record,key):
    x=np.asarray([q[key] for q in record["samples"]])
    old=np.asarray([q["frozen_z_m"] for q in record["samples"]])
    new=np.asarray([q["adjusted_z_m"] if q["adjusted_z_m"] is not None else np.nan for q in record["samples"]])
    axis.plot(x,old,ls=(0,(4,3)),lw=1.6,color=PRIOR,label="冻结地表")
    axis.plot(x,new,lw=2.33,color=GROUND,label="实际试显地表")
    axis.fill_between(x,old,new,color=GROUND,alpha=.21)
    axis.set_ylabel("EGM2008 显示高程（m）",fontproperties=FONT)


def stair(axis,start,stop,high,low,count,label=None,extend=None):
    coord=np.linspace(start,stop,count+1)
    z=np.linspace(high,low,count+1)
    if extend is not None:
        coord=[extend,*coord]
        z=[high,*z]
    axis.step(coord,z,where="post",lw=2.31,color=LABEL,label=label)


def main():
    site=load("接地计算.json")
    scheme=load("空间方案.json")
    spec=scheme["horizontal_candidate_m"]
    height=scheme["vertical_candidate_m"]["L1"]
    fig,(a,b)=plt.subplots(1,2,figsize=(16.1,6.125),facecolor=BG)
    fig.text(.054,.923,"广寒宫 210 栋 · 北主阶和东西门楼接地",fontproperties=FONT,fontsize=24,color=INK,fontweight="bold")
    msg=(f"外露试显地面挖方 {site['cut_preview_m3']:.2f} m³，填方 {site['fill_preview_m3']:.2f} m³。"
        f"最大下调 {site['max_cut_m']:.3f} m、上调 {site['max_fill_m']:.3f} m。")
    fig.text(.055,.848,msg,fontproperties=FONT,fontsize=11.5,color=INK)
    for ax in (a,b):
        ax.set_ylim(15.92,19.12)
    title(a,"北平台、主石阶和前庭")
    traces(a,site["profiles"][0],"v_m")
    xs=spec["north_stair_bounds"]
    stair(a,xs[1],xs[3],height,site["stair_toes"]["north"][2],spec["north_main_stair_risers_candidate"],
          "平台及石阶试显",6.57)
    a.set_xlim(6.4,27.3)
    a.set_xlabel("局部 v（m；向北）",fontproperties=FONT)
    a.legend(loc="upper right",prop=FONT,frameon=False)
    a.text(6.80,height+.109,"首层门槛 18.68 m",fontproperties=FONT,color=INK,fontsize=10)
    a.text(14.7,16.64,"趾外逐步接回原坡",fontproperties=FONT,color=INK,fontsize=9.5)

    title(b,"按各侧地表分开落实门楼石阶")
    traces(b,site["profiles"][1],"u_m")
    toe=spec["side_stair_outer_u_abs_m"]
    stair(b,-22.53,-toe,height,site["stair_toes"]["west"][2],16,"西侧石阶", -20.31)
    stair(b,22.53,toe,height,site["stair_toes"]["east"][2],15,"东侧石阶", 20.31)
    b.set_xlim(-34.2,34.5)
    b.set_xlabel("局部 u（m；向东）",fontproperties=FONT)
    b.text(-28.4,18.69,"西门楼",fontproperties=FONT,color=INK,fontsize=10)
    b.text(21.08,18.82,"东门楼",fontproperties=FONT,color=INK,fontsize=10)
    b.text(-13.75,16.89,"中段为基座和建筑实体范围",fontproperties=FONT,color=INK,fontsize=9.7)
    fig.text(.054,.079,"土方仅包含外露局部显示地面。基座、石阶和接地承托属于独立几何，现场高程待实测核准。",
             fontproperties=FONT,color=INK,fontsize=10.5)
    fig.subplots_adjust(left=.067,right=.970,top=.739,bottom=.213,wspace=.19)
    fig.savefig(HERE/"场地接地剖面.png",dpi=156,facecolor=BG)


if __name__=="__main__":
    main()

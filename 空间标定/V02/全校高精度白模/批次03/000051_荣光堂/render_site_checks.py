"""Create the site tie-in sections from the stage's own display geometry data."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import MultipleLocator

from rong_common import ANNEX, ENTRY_Z, FLOORS, HERE, OUTSIDE_TOE_Z, STEP_BEGIN, STEP_END, YN
from rong_site import OUTER_NOP, SILL_SEAM, TREADS

FONT=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
BG="#f7f6ef"
INK="#304942"
CLAY="#a66f49"
LAND="#688552"
STONE="#3b8490"


def label(ax,x,y,words,**kw):
    ax.text(x,y,words,fontproperties=FONT,**kw)


def traces(ax,record):
    q=record["stations"]
    plan=np.array([r["v_m" if record["id"]=="north_entrance" else "u_m"] for r in q])
    outside=np.array([r["inside_building"] is False for r in q])
    z0=np.array([r["old_z_m"] for r in q])
    z1=np.array([r["adjusted_z_m"] for r in q])
    if record["id"]=="north_entrance":
        outside&=plan>OUTER_NOP
    ax.plot(plan,z0,color=CLAY,lw=1.7,ls=(0,(4,3)),label="冻结原地形")
    ax.plot(plan,np.where(outside,z1,np.nan),color=LAND,lw=2.9,label="场地设计地面")
    ax.fill_between(plan,z0,z1,where=outside,color=LAND,alpha=.21)


def main():
    records=json.loads((HERE/"场地接地.json").read_text(encoding="utf-8"))
    fig,(entry,west)=plt.subplots(ncols=2,figsize=(16,6.),facecolor=BG)
    for ax in (entry,west):
        ax.set_facecolor(BG)
        ax.grid(color="#dce0d2",lw=.6)
        ax.set_axisbelow(True)
        for key in ax.spines:
            ax.spines[key].set_color("#a8b4a4")
        ax.tick_params(colors=INK,labelsize=10)
        for item in ax.get_xticklabels()+ax.get_yticklabels():
            item.set_fontproperties(FONT)
    fig.text(.045,.911,"荣光堂北入口和西附体挖填展示剖面",fontproperties=FONT,fontsize=25,fontweight="bold",color=INK)
    description=(f"外露显示地面挖方 {records['cut_display_m3']:.2f} m³，填方 {records['fill_display_m3']:.2f} m³。"
                 f"最大局部下调 {records['max_cut_m']:.2f} m，上调 {records['max_fill_m']:.2f} m。")
    fig.text(.048,.845,description,fontproperties=FONT,fontsize=12.4,color=INK)
    traces(entry,records["profiles"][0])
    traces(west,records["profiles"][1])
    stops=np.linspace(STEP_BEGIN,STEP_END,TREADS+1)
    steps=np.linspace(ENTRY_Z,FLOORS["L1"],TREADS+1)
    path=[(1.7,OUTSIDE_TOE_Z),(OUTER_NOP,OUTSIDE_TOE_Z),(OUTER_NOP,ENTRY_Z),
          (SILL_SEAM,ENTRY_Z),(STEP_BEGIN,ENTRY_Z)]
    for i,z in enumerate(steps[1:]):
        path.extend(((stops[i],z),(stops[i+1],z)))
    path.append((-6.41,FLOORS["L1"]))
    entry.plot(*zip(*path),color=STONE,lw=2.7,label="槛、缓台及室内阶")
    entry.axvline(YN,color=INK,lw=.95,ls=":",label="外墙边线")
    entry.set_xlim(-6.5,14.6)
    entry.set_ylim(12.19,13.43)
    entry.yaxis.set_major_locator(MultipleLocator(.2))
    entry.set_xlabel("建筑北轴 v（m，右为室外）",fontproperties=FONT)
    entry.set_ylabel("校园显示高程（m）",fontproperties=FONT)
    entry.set_title("北拱口中轴，沿松园路进入首层",fontproperties=FONT,loc="left",fontsize=15,color=INK,pad=11)
    for x,y,t in ((-5.7,13.18,"首层 13.12"),(-5.90,12.826,"内侧三阶"),(.28,12.61,"外槛高差 0.14 m")):
        label(entry,x,y,t,color=INK,fontsize=10)
    entry.annotate("向松园路过渡",xy=(11.2,12.334),xytext=(8.55,12.512),
                   fontproperties=FONT,color=INK,fontsize=10,arrowprops={"arrowstyle":"-","color":INK,"lw":.7})
    handles,names=entry.get_legend_handles_labels()
    entry.legend(handles,names,prop=FONT,loc="upper right",frameon=False,ncol=1)
    wall=ANNEX[0]
    west.plot((wall,-16.82),(FLOORS["L1"],FLOORS["L1"]),color=STONE,lw=2.7)
    west.fill_between((wall,-17.65),(11.66,11.66),(FLOORS["L1"]-.218,FLOORS["L1"]-.218),
                      color="#bba78a",alpha=.32)
    west.axvline(wall,color=INK,lw=.95,ls=":")
    west.set_xlim(-25.,-16.8)
    west.set_ylim(11.39,13.58)
    west.yaxis.set_major_locator(MultipleLocator(.4))
    west.set_xlabel("建筑东轴 u（m，右为室内）",fontproperties=FONT)
    west.set_title("西低附体，沿拱窗墙和地面接合",fontproperties=FONT,loc="left",fontsize=15,color=INK,pad=11)
    for x,y,t in ((-23.67,12.719,"逸仙路侧外缘"),(-19.91,13.20,"一层完成面"),(-19.91,12.47,"独立附体接地支持")):
        label(west,x,y,t,color=INK,fontsize=10)
    fig.text(.05,.08,
             "标高来自既有 EGM2008 显示口径、局部插值与白模级差设计。挖填数值覆盖外露地面，附体基础和室内地下层另计。",
             fontproperties=FONT,fontsize=11,color=INK)
    fig.subplots_adjust(left=.065,right=.966,top=.735,bottom=.205,wspace=.18)
    fig.savefig(HERE/"场地接地剖面.png",dpi=154,facecolor=BG)


if __name__=="__main__":
    main()

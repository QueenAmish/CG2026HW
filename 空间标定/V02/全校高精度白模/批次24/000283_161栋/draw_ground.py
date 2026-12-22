"""Draw three sections from the published frozen and displayed grade samples."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

R=Path(__file__).resolve().parent

def draw():
    data=json.loads((R/"site_readback_profiles.json").read_text(encoding="utf-8"))
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        font_manager.fontManager.addfont(font)
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig,axs=plt.subplots(1,3,figsize=(13.5,4.25),sharey=True)
    fig.patch.set_facecolor("#f2f5f2")
    fig.subplots_adjust(left=.069,bottom=.19,right=.974,top=.775,wspace=.115)
    for key,caption,ax in zip(("west","entry","east"),("西翼近端","南入口","东翼低侧"),axs):
        p=data["profiles"][key]
        ax.set_title(caption,loc="left",fontsize=13,pad=12)
        ax.set_facecolor("#fcfdfc")
        ax.axvspan(0,19.15,color="#dfe7dd",alpha=.75)
        ax.axvline(19.15,color="#698176",linestyle=":",linewidth=.8)
        ax.axvline(23,color="#698176",linestyle=":",linewidth=.8)
        ax.grid(axis="y",alpha=.2)
        if key=="entry":
            ax.plot([-3.9,19.15],[10.62,10.62],color="#465d66",linewidth=1.5,linestyle="--",
                    label="首层完成面")
        else:
            ax.plot([0,19.15],[10.62,10.62],color="#465d66",linewidth=1.5,linestyle="--")
        ax.plot([q["v_m"] for q in p if q["frozen_z_m"] is not None],
                [q["frozen_z_m"] for q in p if q["frozen_z_m"] is not None],
                color="#b36c29",linewidth=1.65,label="冻结地形")
        ax.plot([q["v_m"] for q in p if q["display_ground_z_m"] is not None],
                [q["display_ground_z_m"] for q in p if q["display_ground_z_m"] is not None],
                color="#34715c",marker=".",linewidth=1.45,label="补片显示地面")
        ax.set_ylim(7.25,12.51)
        ax.set_xlim(-9.5,23.5)
        ax.set_xticks([-9,0,8.5,15.55,19.15,23])
        ax.set_xticklabels(["−9.0","0","8.5","15.55","19.15","23"],fontsize=9)
        ax.set_xlabel("建筑局部 v (m)")
    axs[0].set_ylabel("项目显示高程 (m)")
    fig.legend(*axs[1].get_legend_handles_labels(),ncol=3,loc="upper right",
               bbox_to_anchor=(.971,.923),frameon=False)
    fig.text(.069,.913,"161 栋｜三处接地剖面",fontsize=20,weight="bold",color="#213a40")
    fig.text(.069,.059,f"补片取样积分　挖 {data['cut_grid_m3']:.1f} m³　填 {data['fill_grid_m3']:.1f} m³　"
             f"最大挖深 {data['max_cut_m']:.2f} m　北外缘 v = 23 m　灰绿为主体进深，勒脚和门廊台基另作为结构。",
             color="#374d50",fontsize=10.5)
    fig.savefig(R/"场地剖面.png",dpi=150,facecolor=fig.get_facecolor())
    plt.close(fig)

if __name__=="__main__":
    draw()


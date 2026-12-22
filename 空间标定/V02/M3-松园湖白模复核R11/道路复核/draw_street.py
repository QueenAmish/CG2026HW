"""Visible R11 surface before/after with the photographed street detail trace."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Patch
import numpy as np


HERE=Path(__file__).resolve().parent
WORK=HERE/"取证暂存"
FONT=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
STREET={1,2,8,9,201,211,212,213,215,216}
PAVED={7,14,15,47,72,100,119,123,202,203,204,214}


def labels(code):
    yes=np.ones(code.shape,dtype=np.int16)
    yes[code<0]=0
    yes[np.isin(code,list(PAVED))]=2
    yes[np.isin(code,list(STREET))]=3
    return yes


def paint(ax,groups,key):
    if key=="south":
        return
    for g in groups:
        if (key=="west")!=("west" in g["id"]):
            continue
        for p in g["stripes"]:
            if p["fit_status"]=="unplaced_due_to_surface":
                continue
            v=np.asarray(p["endpoints_xy_m"])
            ax.plot(v[:,0],v[:,1],color="#fff7e7",linewidth=1.65 if g["type"]=="crosswalk" else 1.0,
                    solid_capstyle="butt")


def main():
    before=np.load(WORK/"道路底面前.npz")
    after=np.load(WORK/"道路底面后.npz")
    approved=json.loads((HERE/"道路细部保存件复验.json").read_text(encoding="utf-8"))
    entries=approved["assembly"]["mark_groups"]
    stone=np.asarray([item[0] for item in approved["assembly"]["curb"]["recorded_ground_bedding"]])
    corners=approved["assembly"].get("west_T_curve",{}).get("round_turns",[])
    palette=["#eee9dc","#a7b67d","#cec5b5","#68767a"]
    cmap=ListedColormap(palette);norm=BoundaryNorm(np.arange(-.5,4.5,1),4)
    fig,axes=plt.subplots(3,2,figsize=(12.8,13.3),layout="constrained")
    keytitles={"west":"369 西夹道 T 口","east":"369 东夹道球场口","south":"松涛园南弧铺面外缘"}
    for key,pair in zip(("west","east","south"),axes,strict=True):
        for i,(ax,data) in enumerate(zip(pair,(before,after),strict=True)):
            x,y,c=[data[key+q] for q in ("_x","_y","_codes")]
            ax.pcolormesh(x,y,labels(c),shading="nearest",cmap=cmap,norm=norm,rasterized=True)
            if i:
                paint(ax,entries,key)
                if key=="west":
                    for corner in corners:
                        v=np.asarray(corner["source_curve_plan_m"])
                        ax.plot(v[:,0],v[:,1],color="#f4c386",linewidth=1.25,solid_capstyle="round")
                if key=="south" and len(stone):
                    ax.scatter(stone[:,0],stone[:,1],c="#f4c386",s=2.0,edgecolors="none")
            if key=="west":
                ax.plot([369.,369.],[434.,463.],color="#dbc082",linewidth=.8,linestyle="--")
                ax.plot([350.7,379.7],[434.,434.],color="#dbc082",linewidth=.8,linestyle="--")
            if key=="east":
                ax.plot([482.,482.],[y[0],y[-1]],color="#dbc082",linewidth=.8,linestyle="--")
            ax.set(xlim=(x[0],x[-1]),ylim=(y[0],y[-1]),aspect="equal",xlabel="V01 X / m",ylabel="V01 Y / m")
            ax.set_title(keytitles[key]+(" · 复核前" if not i else " · 保存件回读"),fontproperties=FONT,fontsize=12)
            ax.grid(color="#837966",alpha=.23,linewidth=.55)
    hints=[Patch(color=palette[0],label="原局部裁边外"),Patch(color=palette[1],label="草土边"),Patch(color=palette[2],label="浅硬铺"),
           Patch(color=palette[3],label="车行铺地"),Patch(color="#f4c386",label="缘石复验点"),Patch(facecolor="#fff7e7",edgecolor="#697373",label="贴面白线")]
    axes[0,0].legend(handles=hints,prop=FONT,loc="upper left",ncol=2,framealpha=.91)
    fig.suptitle("道路实景复核 · 原场与保存网格叠照",fontproperties=FONT,fontsize=15)
    fig.savefig(HERE/"道路细部实际地表对照.png",dpi=165)
    plt.close(fig)


if __name__=="__main__":
    main()

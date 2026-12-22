"""Produce the 501 roof alignment and the R19.3 entrance section diagram."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon
import numpy as np

root=Path(__file__).resolve().parent
campus=json.loads((root/"campus_input.json").read_text(encoding="utf-8"))
built=json.loads((root/"model.json").read_text(encoding="utf-8"))
origin=np.array(built["local_frame"]["origin"])
rotation=np.array((built["local_frame"]["east_long_axis"],built["local_frame"]["north_short_axis"]))
font=Path("C:/Windows/Fonts/msyh.ttc")
if font.exists():
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.family"]=font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams["axes.unicode_minus"]=False
color={"frozen":"#626970","wall":"#9c4935","roof":"#398079","path":"#395f84","road":"#8c8d87"}


def local(points):
    array=np.array(points)
    return (array[...,:2]-origin)@rotation.T


def polygon(axis, points, **style):
    p=Polygon(local(points),closed=True,fill=False,**style)
    axis.add_patch(p)
    return p


def plot():
    fig,(ax,level)=plt.subplots(2,1,figsize=(11.2,8.25),gridspec_kw={"height_ratios":[1.55,1]})
    fig.patch.set_facecolor("#f7f7f3")
    for state in (ax,level):
        state.set_facecolor("#f7f7f3")
        state.spines[["right","top"]].set_visible(False)
    for neighbor in campus["nearby_buildings"]:
        ring=neighbor["shape"]["coordinates"][0]
        polygon(ax,ring,edgecolor="#bac0bb",linewidth=1,facecolor="none")
        xy=local(ring[:-1]).mean(axis=0)
        if not (-22<xy[0]<60 and -15<xy[1]<25):
            continue
        ax.text(*xy,neighbor["name"],ha="center",va="center",color="#606965",fontsize=9)
    for road in campus["nearby_roads"]:
        xx=local(road["geometry_local"]["coordinates"])
        ax.plot(xx[:,0],xx[:,1],color="#bfc0b7",linewidth=1,zorder=1)
    polygon(ax,campus["frozen_plan"]["coordinates"][0],edgecolor=color["frozen"],
            label="冻结平面投影",linewidth=1.65,linestyle="--")
    polygon(ax,built["envelope"]["walls_plan_world"],edgecolor=color["wall"],
            label="501 主体墙身",linewidth=1.8)
    polygon(ax,built["envelope"]["roof_plan_world"],edgecolor=color["roof"],
            label="501 四坡檐边",linewidth=1.35)
    path=next(row["points"] for row in built["paths"] if row["id"]=="north-path-to-L1")
    xy=local(path)
    ax.plot(xy[:,0],xy[:,1],color=color["path"],linewidth=2,label="北侧入楼路线")
    ax.text(20.2,6.3,"西北区 501 · 原中学第四寄宿舍",ha="center",color="#374841",fontsize=13)
    ax.annotate("地理北",xy=(47,16),xytext=(47.9,12),arrowprops={"arrowstyle":"-|>","color":"#414746"},
                ha="center",fontsize=9,color="#414746")
    ax.plot([37,47],[-4,-4],color="#414746",linewidth=2)
    ax.text(42,-5,"10 m",ha="center",va="top",fontsize=9)
    ax.set(xlim=(-11,51),ylim=(-6,20),aspect="equal",xlabel="楼体长轴 / m",ylabel="楼体短轴 / m")
    ax.legend(loc="lower left",frameon=False,ncol=2,fontsize=9)
    ax.set_title("501 栋同坐标轮廓与北门入楼路线",loc="left",fontsize=17,pad=12)

    raw=np.load(root/"site_R193.npz")
    tri=raw["tri"].astype(float)
    tile=local(tri)
    v0=tile[:,0,:]
    v1=tile[:,1,:]-v0
    v2=tile[:,2,:]-v0
    det=v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0]
    z=tri[:,:,2]
    xx=xy[0,0]
    def terrain(y):
        q=np.array([xx,y])-v0
        with np.errstate(divide="ignore",invalid="ignore"):
            w1=(q[:,0]*v2[:,1]-q[:,1]*v2[:,0])/det
            w2=(v1[:,0]*q[:,1]-v1[:,1]*q[:,0])/det
        allowed=(w1>=-1e-7)&(w2>=-1e-7)&(w1+w2<1.0000001)
        vals=(z[:,0]+w1*(z[:,1]-z[:,0])+w2*(z[:,2]-z[:,0]))[allowed]
        return max(vals) if len(vals) else float("nan")
    ys=np.linspace(8.6,17.25,160)
    level.plot(ys,[terrain(t) for t in ys],color=color["road"],label="R19.3 保存表面",linewidth=1.5)
    toe=local([built["entrance"]["lowest_riser_toe"]])[0,1]
    upper=local([built["entrance"]["upper_landing"]])[0,1]
    entry_level=built["levels"][0]["floor_z_m"]
    yvals=[toe+(upper-toe)*j/5 for j in range(6)]
    g0=terrain(toe)+.013
    vals=[g0+(entry_level-g0)*j/5 for j in range(1,6)]
    px=[yvals[0]]
    pz=[g0]
    for i,val in enumerate(vals):
        px.extend((yvals[i],yvals[i+1]))
        pz.extend((val,val))
    px.append(8.7)
    pz.append(entry_level)
    level.plot(px,pz,color=color["wall"],linewidth=2.5,label="实心踏步及北廊平台")
    level.scatter(xy[:,1],[r[2] for r in path],s=19,color=color["path"],label="共享复验走行站",zorder=5)
    labelx=local([built["entrance"]["threshold"]])[0,1]
    level.annotate("北门槛 16.14 m",xy=(labelx,entry_level),xytext=(labelx-.94,16.44),
                   arrowprops={"arrowstyle":"->","color":"#414746"},color="#374841",fontsize=9)
    level.set(xlim=(8.65,17.15),ylim=(15.02,16.64),xlabel="楼体短轴 / m　北向 →",ylabel="项目显示高程 / m")
    level.set_title("北门中心线　地面、踏步和室内完成面",loc="left",fontsize=13,pad=8)
    level.legend(loc="lower left",frameon=False,ncol=3,fontsize=9)
    fig.subplots_adjust(hspace=.46,left=.105,right=.94,top=.94,bottom=.09)
    fig.savefig(root/"同坐标轮廓与门阶剖面.png",dpi=170,facecolor=fig.get_facecolor())


if __name__=="__main__":
    plot()

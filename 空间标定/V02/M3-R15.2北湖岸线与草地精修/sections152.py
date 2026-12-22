"""Plot source, revised shoreline and saved cross-sections as reviewable vector-derived figures."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
import numpy as np
from shapely.geometry import Point, shape

from site152 import CHECK, DATA, PREVIEW, R09, R15, read


def run():
    font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
    matplotlib.rcParams.update({"font.family":font_manager.FontProperties(fname="C:/Windows/Fonts/msyh.ttc").get_name(),
                                "axes.unicode_minus":False,"axes.edgecolor":"#c3cbbf","text.color":"#203d34"})
    layers=read(DATA/"北湖岸线版本.geojson")["features"]
    old=read(CHECK/"修前保存网格剖面.json")
    new=read(CHECK/"修后保存网格剖面.json")
    indoor=next(shape(r["geometry"]) for r in read(R15/"北门/室内地表保护域.geojson")["features"]
                if r["properties"]["part_id"].endswith("049"))
    fig=plt.figure(figsize=(14.3,8.35),dpi=165,layout="constrained",facecolor="#f3f2eb")
    grid=fig.add_gridspec(2,2,width_ratios=[1.,1.65])
    plan=fig.add_subplot(grid[:,0])
    for ax in (plan,): ax.set_facecolor("#e7eadf")
    for obj in read(R09/"冻结空间索引.json")["mass_outlines"]:
        g=shape(obj["shape"])
        for q in ([g] if g.geom_type=="Polygon" else g.geoms):
            x,y=q.exterior.xy;plan.fill(x,y,color="#c6c3b5",zorder=1)
    w=shape(layers[2]["geometry"]);x,y=w.exterior.xy;plan.fill(x,y,color="#a2c8bf",zorder=2)
    for i,color,style in ((0,"#233f34",":"),(1,"#bc7353","--"),(2,"#267971","-")):
        x,y=shape(layers[i]["geometry"]).exterior.xy;plan.plot(x,y,color=color,ls=style,lw=1.5)
    for q in read(CHECK/"最终装配记录.json")["palms"]:
        xy=q["root_xyz"]
        plan.plot(*xy[:2],marker="o",ms=3.7 if q["layer"]=="tall" else 2.2,color="#33734d",alpha=.81)
    for k,data in new.items():
        x,y=np.asarray([p["xy"] for p in data]).T
        plan.plot(x,y,ls="-.",lw=.9,color="#6b6253")
    plan.annotate("学人馆",xy=(113,583),xytext=(79,582),fontsize=12,arrowprops={"arrowstyle":"-","color":"#63685a"})
    plan.text(154,550,"北湖",fontsize=12,color="#204f4a")
    plan.text(89,630,"↑ 北",fontsize=11)
    plan.set(xlim=(75,212),ylim=(466,647),aspect="equal",xlabel="V01 东向坐标（米）",ylabel="V01 北向坐标（米）")
    plan.set_title("水面、两岸棕榈与剖面位置",fontsize=15,pad=11)
    plan.grid(color="#fafaf4",alpha=.52,lw=.65)
    plan.legend(handles=[Line2D([0],[0],color="#233f34",ls=":",label="冻结水面轮廓"),
                         Line2D([0],[0],color="#bc7353",ls="--",label="旧版显示边线"),
                         Line2D([0],[0],color="#267971",label="修订后水线")],loc="lower right",fontsize=9,framealpha=.9)
    for i,name in enumerate(new):
        ax=fig.add_subplot(grid[i,1]);ax.set_facecolor("#faf9f2")
        for rows,label,color,style in ((old[name],"R15.1 场地","#b27354","--"),(new[name],"R15.2 场地","#38644b","-")):
            xx=np.array([p["station_m"] for p in rows])
            h=np.array([np.nan if p["ground_z"] is None else p["ground_z"] for p in rows])
            interior=np.array([indoor.covers(Point(p["xy"])) for p in rows])
            if interior.any():
                h[interior]=np.nan
                if rows is new[name]:
                    ax.axvspan(xx[interior].min(),xx[interior].max(),color="#c2c0b5",alpha=.42)
                    ax.text((xx[interior].min()+xx[interior].max())/2,.065,"楼内投影",rotation=90,
                            fontsize=9,ha="center",transform=ax.get_xaxis_transform(),color="#746e5d")
            ax.plot(xx,h,color=color,ls=style,lw=1.65,label=label)
        rows=new[name]
        water=np.array([np.nan if p["water_z"] is None else p["water_z"] for p in rows])
        rim=np.array([np.nan if p["stone_z"] is None else p["stone_z"] for p in rows])
        ax.plot(xx,water,color="#247877",lw=2,label="显示水位")
        ax.scatter(xx[np.isfinite(rim)],rim[np.isfinite(rim)],s=10,c="#605950",label="石岸接头",zorder=5)
        ax.set(xlabel="沿剖面距离（米）",ylabel="显示高程（米）",xlim=(xx[0],xx[-1]))
        ax.set_title(name,fontsize=15,pad=11)
        ax.grid(color="#d3d7ca",alpha=.65,lw=.68)
        ax.legend(ncol=2,fontsize=9,loc="lower right" if i==0 else "upper right")
    fig.suptitle("北湖水线与保存网格剖面",fontsize=25,fontweight="bold")
    fig.supxlabel("剖面取自保存场景的实际支承面。水位和场地高程调整为显示参数。",fontsize=12,color="#59675f")
    fig.savefig(PREVIEW/"03_北湖岸线平面与剖面.png")
    plt.close(fig)


if __name__=="__main__":
    run()

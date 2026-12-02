"""Render dimensioned evidence and saved-mesh inspection results without media embeds."""

import json
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.font_manager import FontProperties, fontManager
matplotlib.use("Agg")
from matplotlib import pyplot as plt

HERE=Path(__file__).resolve().parent
VIS=HERE/"visual"
PAPER="#f6f6ed"
INK="#194340"
LIGHT="#637873"
ORANGE="#9e6141"
GREEN="#3c8375"


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def style(title,subtitle,axes=1,size=(11.9,6.3)):
    fig,line=plt.subplots(1,axes,figsize=size,facecolor=PAPER,dpi=155)
    fig.text(.075,.935,title,fontsize=21,weight="bold",color=INK)
    fig.text(.075,.880,subtitle,fontsize=10.5,color=LIGHT)
    fig.subplots_adjust(left=.095,right=.94,top=.805,bottom=.168,wspace=.254)
    for ax in np.atleast_1d(line):
        ax.set_facecolor(PAPER)
        ax.grid(alpha=.20,color="#becdc1")
        for spine in ax.spines.values():
            spine.set_color("#bac7b5")
    return fig,line


def plan_figure(model):
    data=model["selected_geometry"]
    basis=model["basis"]
    a=np.array(basis["origin_xy"])
    u=np.array(basis["local_east"])
    v=np.array(basis["local_north"])
    def project(ring):
        r=np.array(ring)-a
        return np.stack([r@u,r@v])
    figure,ax=style("善衡堂　|　冻结轮廓、双翼和门厅",
                    "EPSG:32649 平移世界坐标 · 场地和建筑轴向可复算")
    for item,c in (("N","#98b9ad"),("S","#b6c9b2"),("SW","#dac6a1"),("F","#d4b893")):
        p=np.array(data["wing_outlines_local"][item]["coordinates"][0])
        ax.fill(*p.T,color=c,alpha=.53)
    ax.plot(*project(data["wall_plan_world"]["coordinates"][0]),color=INK,lw=2,label="白模墙身")
    ax.plot(*project(data["frozen_plan_world"]["coordinates"][0]),color=ORANGE,lw=1.63,ls="--",label="冻结 R001")
    ax.annotate("西向入口",xy=(-37.16,18.5),xytext=(-54,16.8),
                arrowprops={"arrowstyle":"->","color":ORANGE},color=INK,ha="left")
    for x,y,t in ((-22.4,35.2,"北座候选六层"),(-14.0,.03,"南座候选五层"),
                  (-36.0,18.5,"双层门厅"),(-14.01,18.90,"东向内院"),(-36.8,3.06,"西南双层段")):
        ax.text(x,y,t,ha="center",va="center",color=INK,fontsize=9.4,
                rotation=90 if t=="双层门厅" else 0.)
    ax.set_aspect("equal","box")
    ax.set_xlim(-58.,12.)
    ax.set_ylim(-11.7,46.8)
    ax.set_xlabel("建筑东轴 u（m）");ax.set_ylabel("建筑北轴 v（m）")
    ax.legend(loc="lower right",frameon=False,fontsize=9)
    compare=data["comparison"]
    figure.text(.075,.063,f"整体轴向格网东偏约 9.95°。投影 IoU {compare['intersection_over_union']:.5f}，"
                          f"对称差 {compare['symmetric_difference_area_m2']:.2f} m²。",color=LIGHT,fontsize=9.6)
    figure.savefig(VIS/"plan_alignment.png",facecolor=PAPER)
    plt.close(figure)


def ground_figure():
    src=read("场地接地.json")
    fig,axes=style("善衡堂　|　门前与院落的显示剖面",
                   "冻结三角显示地形、局部接地和门厅楼面分别记录。",2,(14.5,6.25))
    for ax,index in zip(axes,(0,1),strict=True):
        item=src["contact_profile"][index]
        x=[row["x_m"] if index==0 else row["y_m"] for row in item["samples"]]
        old=[row["old_z_m"] for row in item["samples"]]
        design=[row["study_z_m"] for row in item["samples"]]
        ax.plot(x,old,ls="--",lw=1.55,color=ORANGE,label="冻结显示地表")
        ax.plot(x,design,lw=1.95,color=GREEN,label="有限调坡")
        ax.set_ylabel("场景显示高程（m）")
        if index==0:
            for key,ch in (("west","西门 3 级石阶"),("east","东院短阶")):
                rows=src["entrance_stations_m"][key]
                stations=[(a,z) for a,b,z in rows]
                ax.plot(*np.array(stations).T,marker=".",ms=3.5,lw=1.45,color=INK,label=ch)
            ax.plot((-34.44,-27.50),(12.13,12.13),color=INK,lw=2.2)
            ax.set_xlabel("西 → 东建筑轴（m）")
            ax.set_title("相同楼面连接较低的内院",loc="left",color=INK,weight="bold")
            ax.legend(frameon=False,loc="upper right",ncol=2,fontsize=8.4)
        else:
            for lo,hi,label in ((-8.53,8.54,"南翼"),(27.55,43.55,"北翼")):
                ax.axvspan(lo,hi,facecolor="#c7d4bf",alpha=.32)
                ax.plot((lo,hi),(12.13,12.13),lw=2.,color=INK)
                ax.text((lo+hi)/2,12.26,label,color=INK,ha="center")
            ax.set_xlabel("南 → 北建筑轴（m）")
            ax.set_title("主体水平楼面与南北坡脚",loc="left",color=INK,weight="bold")
        ax.set_ylim(9.7,12.91)
    fig.text(.075,.062,f"显示挖方 {src['cut_m3']:.2f} m³，填方 {src['fill_m3']:.2f} m³。"
                       "石阶和台基为单独实体，剖面高程属于白模设计。",fontsize=9.6,color=LIGHT)
    fig.savefig(VIS/"site_sections.png",facecolor=PAPER)
    plt.close(fig)


def checks_figure():
    data=read("模型专项复核.json")
    fig,axes=style("善衡堂　|　门槛和平面承托复核",
                   "以保存后的三个实体面单独投射 BVH，门槛前后均检查重复顶面。",2,(13.8,5.8))
    colors={"before":"#8aab90","within":"#ad834d","after":"#6f9d99"}
    labels={"before":"门前","within":"门槛","after":"门后"}
    for ax,entry in zip(axes,data["threshold_tests"],strict=True):
        for side,color in colors.items():
            p=np.array([row["local_xy_m"] for row in entry["samples"] if row["side"]==side])
            ax.scatter(*p.T,color=color,s=11,label=labels[side])
        ax.set_xlabel("建筑东轴 u（m）")
        ax.set_ylabel("建筑北轴 v（m）")
        ax.set_title(("西" if entry["id"]=="west" else "东")+f"门  {entry['sample_count']} 点",
                     color=INK,weight="bold",loc="left")
        ax.legend(ncol=3,loc="upper center",fontsize=8,frameon=False)
    frames=[a for g in data["guardians"] for a in g["support_contact_points"]]
    n=sum(a["touches"] for a in frames)
    fig.text(.075,.049,f"另检查两尊石狮脚底、后躯、石球和承球爪的 {len(frames)} 个接触点，"
                       f"其中 {n} 点通过允许间隙。",fontsize=9.5,color=LIGHT)
    fig.savefig(VIS/"threshold_contact_checks.png",facecolor=PAPER)
    plt.close(fig)


def main():
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        fontManager.addfont(str(font))
        plt.rcParams["font.sans-serif"]=[FontProperties(fname=font).get_name()]
    plt.rcParams.update({"axes.unicode_minus":False,"font.size":9})
    VIS.mkdir(exist_ok=True)
    plan_figure(read("model.json"))
    ground_figure()
    checks_figure()


if __name__=="__main__":
    main()

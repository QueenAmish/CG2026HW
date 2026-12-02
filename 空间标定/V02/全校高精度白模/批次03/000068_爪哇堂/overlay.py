"""Saved mesh and campus geometry in a common overlay and paired door profiles."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely.geometry import LineString,Polygon,box


ROOT=Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def style():
    for p in (Path("C:/Windows/Fonts/msyh.ttc"),Path("C:/Windows/Fonts/simhei.ttf")):
        if p.exists():
            font_manager.fontManager.addfont(str(p))
            plt.rcParams["font.family"]=font_manager.FontProperties(fname=str(p)).get_name()
            break
    plt.rcParams["axes.unicode_minus"]=False


def plot():
    original=read("campus_input.json")
    model=read("model.json")
    audit=read("专项回读.json")
    s=model["design_representation"]
    B=s["basis"]
    C=np.array(B["origin"])
    U,V=np.array(B["x_hat"]),np.array(B["y_hat"])
    level=next(p["floor_z_m"] for p in model["levels"] if p["id"]=="L1")
    directory=ROOT/"visual"
    directory.mkdir(exist_ok=True)
    style()

    def local(p):
        a=np.array(p)-C
        return np.c_[a@U,a@V]

    def extent(rect):
        (a,b),(c,d)=rect
        return box(a,b,c,d)

    ref=Polygon(local(original["frozen_plan"]["coordinates"][0]))
    wall=extent(audit["wall_envelope_readback_m"])
    cap=extent(audit["roof"]["plan_limits_local_m"])
    summary={}
    for key,meas in (("wall",wall),("roof",cap)):
        summary[key]={"area_m2":meas.area,"iou":meas.intersection(ref).area/meas.union(ref).area,
                      "symmetric_difference_m2":meas.symmetric_difference(ref).area,
                      "hausdorff_m":meas.hausdorff_distance(ref)}
    fig,ax=plt.subplots(figsize=(10.7,8.5),facecolor="#f2f2e9")
    ax.set_facecolor("#fbf9f2")
    for row in original["nearby_roads"]:
        line=LineString(local(row["geometry_local"]["coordinates"])).intersection(box(-27,-15,30,20))
        for p in line.geoms if hasattr(line,"geoms") else [line]:
            if p.geom_type=="LineString" and not p.is_empty:
                ax.plot(*p.xy,color="#9ca9a1",linewidth=1.24)
    ax.fill(*wall.exterior.xy,color="#ebd5b0",alpha=.55)
    for p,label,color,linestyle in ((ref,"R001 冻结面","#213f33","-"),(wall,"Blender 回读下部外墙","#b7753f","-"),
                                    (cap,"Blender 复合瓦坡外檐","#247491",(0,(3,2)))):
        ax.plot(*p.exterior.xy,color=color,label=label,linewidth=2.0,linestyle=linestyle)
    for k in s["portal_approach_display"]:
        x=k["x"]
        road=k["road_y"]
        ax.plot([x,x],[7.65,road],color="#89414d",lw=1.58,ls=(0,(3,3)))
        ax.scatter([x],[7.646],s=42,c="#a2424c",zorder=7)
        ax.annotate("西门" if k["name"]=="west" else "东门",(x,7.646),(x-1.49,8.52),fontsize=10.2,color="#88394b")
    ax.text(-1.19,8.53,"匾墙",fontsize=10,color="#335443")
    ax.annotate("北向",(27.,18.3),(27,14.),ha="center",fontsize=10,arrowprops={"arrowstyle":"-|>","color":"#345547"})
    ax.set(xlim=(-27,30),ylim=(-15,20),xlabel="建筑长轴 / 米",ylabel="建筑北向 / 米",aspect="equal")
    ax.grid(alpha=.15)
    ax.legend(frameon=False,ncol=2,loc="lower left",fontsize=10.4)
    fig.subplots_adjust(left=.10,right=.97,bottom=.172,top=.857)
    fig.text(.106,.942,"爪哇堂 · 保存网格与冻结面叠合",fontsize=23,color="#315443",weight="bold")
    fig.text(.107,.897,"屋面和墙脚分开回读，双券用同一 L1，从原北路分别接入。",fontsize=11.7,color="#5f6c5f")
    fig.text(.11,.079,f"R001 {ref.area:.2f} m²    墙脚 {wall.area:.2f} m²  ·  IoU {summary['wall']['iou']:.4f}   "
             f"檐口 {cap.area:.2f} m²  ·  IoU {summary['roof']['iou']:.4f}",fontsize=11.3,color="#355a4a")
    fig.text(.11,.052,"屋脊瓦饰的局部挑出另属构造，实测位置尚无独立高程和墙脚测绘。",fontsize=9.6,color="#5b6f62")
    fig.savefig(directory/"footprint_overlay.png",dpi=142)
    plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(12.8,5.8),facecolor="#f2f2e9",sharey=True)
    fig.subplots_adjust(left=.085,right=.955,top=.75,bottom=.222,wspace=.19)
    for k,trace,ax in zip(s["portal_approach_display"],audit["ground"],axes):
        name,step=k["name"],k["treads"]
        deep=k["landing"]
        is_west=name=="west"
        col="#9b6a4a" if is_west else "#247491"
        near=np.asarray(trace["approach_profile"])
        stamps=[row["world_xyz_m"] for row in audit["thresholds"]["threshold_samples"] if row["side"]==name]
        ax.set_facecolor("#fbf9f2")
        ax.plot(near[:,0],near[:,1],color=col,lw=1.86)
        y=[7.027,*[deep+i*k["run_m"] for i in range(step+1)]]
        actual={a["step"]:a["xyz"][2] for a in audit["thresholds"]["tread_samples"] if a["side"]==name}
        measured=[level,*[actual[step-i] for i in range(step)],k["toe_z"]]
        ax.step(y,measured,where="post",lw=2.05,color="#2f503e")
        raw_rows=next(e for e in s["candidate"]["north_portals"] if e["id"]==name)["approach_cross_section"]
        ax.plot([r["local_xy_m"][1]-B["shift_from_north_reference_m"] for r in raw_rows],
                [r["frozen_display_z_m"] for r in raw_rows],color=col,ls=(0,(3,3)),lw=1.0,alpha=.63)
        xyz=local([p[:2] for p in stamps])
        ax.scatter(xyz[:,1],[p[2] for p in stamps],s=6,color="#2f503e",zorder=6)
        ax.scatter([near[-1,0]],[near[-1,1]],s=28,color=col)
        ax.set(xlim=(6.95,16.25),ylim=(15.35,17.18),xlabel="沿建筑北向 / 米")
        ax.set_title(("西券｜三阶" if is_west else "东券｜一阶"),loc="left",fontsize=13,color="#2f503e")
        ax.grid(alpha=.17)
    axes[0].set_ylabel("显示高程 Z / 米")
    fig.text(.084,.922,"爪哇堂 · 同阈面双入口实网格剖面",fontsize=22,color="#2f503e",weight="bold")
    fig.text(.084,.863,"粗实线为保存工程的台阶和铺地，虚线为冻结地形。点列代表实际阈面采样。",fontsize=11.1,color="#5c7166")
    fig.text(.085,.088,"共用 16.42 m 显示楼面，两路各自接回同一既有道路。高程读数为已建显示几何。",fontsize=10.5,color="#5c7166")
    fig.savefig(directory/"portal_profiles.png",dpi=142)
    result={"part_id":model["part_id"],"model_sha256":audit["model_sha256"],
            "source_revision":model["geometry_revision"],"baseline_area_m2":ref.area,**summary}
    (ROOT/"轮廓复核.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(summary)


if __name__=="__main__":
    plot()

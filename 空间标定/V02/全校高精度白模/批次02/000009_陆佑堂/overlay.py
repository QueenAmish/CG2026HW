"""Compare the campus R001 outline to the bounds recovered from the saved meshes."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely.geometry import LineString, Polygon, box


ROOT=Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def compute():
    campus=read("campus_input.json")
    model=read("model.json")
    audit=read("专项回读.json")
    D=model["design_representation"]["basis"]
    origin=np.array(D["origin"])
    x,y=np.array(D["x_hat"]),np.array(D["y_hat"])

    def local(p):
        a=np.array(p)-origin
        return np.c_[a@x,a@y]

    def projected(p):
        (a,b),(c,d)=p
        return box(a,b,c,d)

    frozen=Polygon(local(campus["frozen_plan"]["coordinates"][0]))
    wall=projected(audit["actual_lower_mortar_box_m"])
    eaves=projected(audit["roof"]["actual_plan_box_m"])
    for p in (Path("C:/Windows/Fonts/msyh.ttc"),Path("C:/Windows/Fonts/simhei.ttf")):
        if p.exists():
            font_manager.fontManager.addfont(str(p))
            plt.rcParams["font.family"]=font_manager.FontProperties(fname=str(p)).get_name()
            break
    plt.rcParams["axes.unicode_minus"]=False
    fig,ax=plt.subplots(figsize=(11.4,8.5),facecolor="#f1f0e9")
    ax.set_facecolor("#fbfaf4")
    for road in campus["nearby_roads"]:
        line=LineString(local(road["geometry_local"]["coordinates"])).intersection(box(-27,-18,33,20))
        for item in line.geoms if hasattr(line,"geoms") else [line]:
            if item.geom_type=="LineString" and not item.is_empty:
                ax.plot(*item.xy,color="#9ca69e",linewidth=1.2)
    for s,label,mat in ((wall,"Blender 回读墙体", "#b96b45"),(frozen,"V01 / R001", "#2f443a"),
                        (eaves,"Blender 回读屋面", "#257888")):
        ax.plot(*s.exterior.xy,linestyle=(0,(4,3)) if s is eaves else "-",label=label,color=mat,
                linewidth=1.85 if s is eaves else 2.45)
        if s is wall:
            ax.fill(*s.exterior.xy,color="#e8d5b1",alpha=.65)
    p=local(np.array(model["paths"][0]["points"])[:,:2])
    ax.plot(p[:10,0],p[:10,1],color="#a43f50",linewidth=1.6,linestyle=(0,(2,3)))
    ax.scatter([19.6],[0],color="#9a4146",s=38,zorder=6)
    ax.annotate("东券门",(19.6,0),(13.6,-3.0),fontsize=11.4,color="#934152",
                arrowprops={"arrowstyle":"-","color":"#934152"})
    for c in model["site_contacts"]:
        h=local([c["xyz"][:2]])[0]
        ax.scatter([h[0]],[h[1]],color="#2f443a",s=18,zorder=7)
    ax.annotate("建筑北向",(29.,16),(29.,11),ha="center",fontsize=10.5,
                arrowprops={"arrowstyle":"-|>","color":"#263f34"},color="#263f34")
    ax.set(xlim=(-27,32),ylim=(-19,20),aspect="equal",xlabel="沿建筑长轴 / 米",ylabel="沿建筑北向 / 米")
    ax.grid(alpha=.18)
    ax.legend(loc="upper left",bbox_to_anchor=(.014,.991),frameon=False,fontsize=10.7)
    fig.subplots_adjust(left=.10,right=.96,bottom=.155,top=.86)
    fig.text(.10,.941,"陆祐堂 · 实际白模与冻结轮廓",fontsize=23,color="#2f4d3d",weight="bold")
    fig.text(.10,.897,"屋檐投影与墙体外包络从保存的 Blender 网格读回，均在原 V01 米制位置。",fontsize=11.4,color="#52685b")
    fields={}
    for k,g in (("wall_body",wall),("roof_eave",eaves)):
        fields[k]={
            "actual_area_m2":g.area,"intersection_over_union":g.intersection(frozen).area/g.union(frozen).area,
            "symmetric_difference_m2":g.symmetric_difference(frozen).area,"hausdorff_m":g.hausdorff_distance(frozen),
            "actual_local_ring_m":list(g.exterior.coords),
        }
    fig.text(.10,.076,f"R001 {frozen.area:.2f} m²    外墙 {wall.area:.2f} m²  ·  IoU {fields['wall_body']['intersection_over_union']:.4f}"
             f"    屋面 {eaves.area:.2f} m²  ·  IoU {fields['roof_eave']['intersection_over_union']:.4f}",
             fontsize=11.7,color="#2f4d3d")
    fig.text(.10,.048,"瓦口端饰的局部挑出另属构件细节。面积差反映屋面参考与墙脚的不同口径。",fontsize=10.2,color="#52685b")
    fig.savefig(ROOT/"visual"/"footprint_overlay.png",dpi=150)
    out={"part_id":model["part_id"],"source_geometry_revision":model["geometry_revision"],
         "frozen_area_m2":frozen.area,"read_back_blender_sha256":audit["model_sha256"],
         "reference_method":"area from the complete projected roof top and mortar-wall envelope in actual saved meshes",
         **fields}
    (ROOT/"轮廓复核.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Wall IoU {fields['wall_body']['intersection_over_union']:.6f}, roof IoU {fields['roof_eave']['intersection_over_union']:.6f}")


if __name__=="__main__":
    compute()

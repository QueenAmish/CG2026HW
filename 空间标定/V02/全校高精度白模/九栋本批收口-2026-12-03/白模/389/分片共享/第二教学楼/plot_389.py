"""Draw source-to-display alignment and a metric site profile."""
import argparse
import gzip
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from shapely.geometry import LineString,Point,shape

from survey_389 import Frame, GROUND
from plan_389 import WEST_ENTRY_V, WEST_WALL, u as px_u
from site_389 import Surface


def draw(root):
    inp=json.loads((root/"campus_input.json").read_text(encoding="utf-8"))
    manifest=json.loads((root/"model.json").read_text(encoding="utf-8"))
    with gzip.open(root/"site_display.json.gz","rt",encoding="utf-8") as fp:
        site=json.load(fp)
    with gzip.open(root/inp["context_terrain"],"rt",encoding="utf-8") as fp:
        frozen_surface=Surface(json.load(fp))
    frame=Frame()
    path=Path("C:/Windows/Fonts/msyh.ttc")
    if path.exists():
        font_manager.fontManager.addfont(str(path))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=path).get_name()
    f,ax=plt.subplots(figsize=(10.9,9.7),layout="constrained")
    for row in inp["nearby_roads"]:
        road=shape(row["geometry_local"])
        ax.plot(*road.xy,color="#879298",lw=1.05,alpha=.72)
    for row in inp["nearby_buildings"]:
        obj=shape(row["shape"])
        boundaries=getattr(obj,"geoms",[obj])
        for poly in boundaries:
            ax.plot(*poly.exterior.xy,color="#b2b8bc",lw=1.1)
    for label,symbol,color,style in [
        ("冻结 OSM 轮廓",inp["frozen_plan"],"#9d4735","--"),
        ("采购图配准墙脚与中庭",site["design_ground_outline"],"#2b6356","-"),
    ]:
        poly=shape(symbol)
        ax.plot(*poly.exterior.xy,color=color,ls=style,label=label,lw=1.8)
        for hole in poly.interiors:
            ax.plot(*hole.xy,color=color,ls=style,lw=1.8)
    outline=shape(site["replacement_outline"])
    for pol in getattr(outline,"geoms",[outline]):
        ax.plot(*pol.exterior.xy,color="#5e7d91",lw=1,ls=":",label="局部替换地形边界")
    path=[frame.xy(*uvw[:2]) for uvw in site["approach_local"]]
    approach=LineString(path)
    ax.plot(*approach.xy,color="#273444",lw=2.0,label="西广场入口接驳")
    ax.set(xlim=(152,264),ylim=(404,501),xlabel="V01 X／m",ylabel="V01 Y／m",
           title="第二教学楼 389 栋　冻结平面与显示墙脚叠合",aspect="equal")
    ax.grid(alpha=.18)
    ax.legend(loc="upper left")
    f.savefig(root/"冻结与显示脚线叠合.png",dpi=140)
    plt.close(f)

    fig,ax=plt.subplots(figsize=(12,5.1),layout="constrained")
    local_u,native,display=zip(*site["section_uvz"])
    ax.plot(local_u,native,color="#916152",ls="--",label="冻结参考地表")
    ax.plot(local_u,display,color="#285a4d",label="替换及接续地表")
    walking=[(*frame.uv(x,y),z) for x,y,z in manifest["entry_approach"]["route_world_xyz"]]
    crossing=[(u,z) for u,v,z in walking if abs(v-WEST_ENTRY_V)<.002]
    if crossing:
        s,h=zip(*crossing)
        ax.scatter(s,h,s=10,color="#9e583b",zorder=5,label="保存版复验的入口脚点")
    for a,b,label in [(WEST_WALL,px_u(789),"西门厅"),(px_u(1233),px_u(1482),"东翼")]:
        ax.axvspan(a,b,color="#b2c6ca",alpha=.28)
        ax.hlines(GROUND,a,b,lw=2,color="#5e7081")
        ax.text((a+b)/2,GROUND+.09,label,ha="center",color="#384f61")
    ax.text(px_u(1000),7.48,"开敞中庭",color="#285a4d",ha="center",va="bottom")
    ax.set(xlabel=f"389 东西测线 u／m，v = {WEST_ENTRY_V:.2f} m",ylabel="项目显示 Z／m",
           title="西入口、门厅与中庭东西向接地剖面")
    ax.grid(alpha=.18)
    ax.legend(loc="lower left")
    fig.savefig(root/"西入口与中庭地形剖面.png",dpi=150)
    plt.close(fig)

    patch_surf=Surface(site["site"])
    edges=[]
    for pol in getattr(outline,"geoms",[outline]):
        for ring in [pol.exterior,*pol.interiors]:
            coords=list(ring.coords)
            for a,b in zip(coords,coords[1:]):
                n=max(1,math.ceil(math.dist(a,b)/.65))
                for i in range(n):
                    t=i/n
                    x,y=a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
                    edges.append(abs(patch_surf.z(x,y)-frozen_surface.z(x,y)))
    assert max(edges)<.003
    values={key:site[key] for key in ("area_m2","design_area_m2","frozen_overlap_m2",
              "estimated_cut_m3","estimated_fill_m3","height_change_range_m")}
    values.update({"boundary_samples":len(edges),"maximum_patch_edge_join_m":max(edges),
                   "section_y_local_m":WEST_ENTRY_V,"source_frozen_plan_area_m2":inp["frozen_plan_area_m2"]})
    (root/"显示场地复核.json").write_text(json.dumps(values,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    draw(p.parse_args().root)


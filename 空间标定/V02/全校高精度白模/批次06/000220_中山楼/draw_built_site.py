"""Report the three saved entry sections and overlap against both adjacent saved buildings."""

from __future__ import annotations

import hashlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union

from research_spatial import FONT
from zs_common import HERE, read, write


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def union_envelopes(records):
    parts=[Polygon(q["conservative_projected_hull"]) for q in records if len(q["conservative_projected_hull"])>=3]
    return unary_union([p for p in parts if p.is_valid and p.area>1e-8])


def compare(audit):
    neighbours=read("邻楼保存版回读.json")
    frozen=shape(read("campus_input.json")["frozen_plan"])
    envelopes=audit["coordination_envelopes"]
    facade=union_envelopes([p for p in envelopes if p["tag"]=="shell"])
    approach=union_envelopes([p for p in envelopes if p["tag"]=="site"])
    geometry={}
    for name,neighbour in neighbours.items():
        footprint=shape(neighbour["frozen_plan"])
        surrounding=union_envelopes(neighbour["component_envelopes"])
        geometry[name]={
            "model_file_sha256":neighbour["source_model_sha256"],
            "frozen_footprint_distance_m":frozen.distance(footprint),
            "reopened_474_shell_to_reopened_neighbour_m":facade.distance(surrounding),
            "reopened_474_approach_to_reopened_neighbour_m":approach.distance(surrounding),
            "conservative_shell_overlap_m2":facade.intersection(surrounding).area,
            "conservative_approach_overlap_m2":approach.intersection(surrounding).area,
        }
    return geometry


def plot_sections(data,dest):
    figure,axis=plt.subplots(3,1,figsize=(13.2,10.6),facecolor="#fbfcfd")
    figure.subplots_adjust(left=.105,right=.955,top=.853,bottom=.095,hspace=.52)
    figure.text(.105,.924,"中山楼 474 · 公共入口实际支承剖面",fontproperties=FONT,fontsize=22,color="#152939")
    figure.text(.107,.886,"保存版 Blender BVH 回读 · 沿典型路线 · 显示高程 EGM2008，H0 = 0 m",
                fontproperties=FONT,fontsize=11.5,color="#465c6c")
    labels={"east":"东侧主路、三拱门廊至中央门厅","north":"北侧道路、独立宽阶至北翼首层",
            "south":"南侧室外停车及人行平台、小阶至办公翼首层"}
    for ax,(tag,bundle) in zip(axis,data.items()):
        p=bundle["points"]
        s=np.asarray([t["distance_m"] for t in p]);d=np.asarray([t["display_z_m"] for t in p])
        h=np.asarray([t["source_z_m"] for t in p])
        ax.set_facecolor("#fbfcfd")
        ax.plot(s,h,"--",linewidth=1.45,color="#6b767c",label="冻结显示地形原剖面")
        ax.plot(s,d,linewidth=2.42,color="#125a5b",label="已保存实体的步行支承面")
        ax.fill_between(s,h,d,where=d>=h,color="#248e81",alpha=.12,interpolate=True)
        starts=[s[i] for i in range(1,len(s)) if p[i-1]["surface_component"]!=p[i]["surface_component"]]
        for x in starts:
            ax.axvline(x,color="#bdc8ce",linewidth=.49,alpha=.62)
        ax.set_xlim(0.,float(s[-1]))
        ax.set_ylim(min(float(h.min()),float(d.min()))-.16,17.85)
        ax.set_xlabel("从室外沿进楼路径的距离 / m",fontproperties=FONT,color="#344b59")
        ax.set_ylabel("显示 Z / m",fontproperties=FONT,color="#344b59")
        ax.set_title(labels[tag],loc="left",fontproperties=FONT,color="#152939",fontsize=13.1,pad=7.)
        ax.grid(axis="y",color="#d6e0e4",alpha=.7,linewidth=.64)
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["left","bottom"]].set_color("#a2b0ba")
        ax.legend(prop=FONT,loc="lower right",facecolor="#fbfcfd",framealpha=.96,edgecolor="#dfe7eb")
    figure.text(.105,.039,"踏步、石质平台和门槛独立建模。绿带表示场地结构顶面与旧显示地形的差值。它不代表实测挖填量。",
                fontproperties=FONT,fontsize=10.4,color="#465c6c")
    figure.savefig(dest,dpi=171)
    plt.close(figure)


def main():
    audit=read("几何与通行专项回读.json")
    if not audit["passed"] or sha(HERE/"model.blend")!=audit["model_sha256"]:
        raise ValueError("The recorded independent Blender audit must pass and match the saved .blend")
    geometry=compare(audit)
    for key,item in geometry.items():
        if any(item[k]>1e-5 for k in ("conservative_shell_overlap_m2","conservative_approach_overlap_m2")):
            raise ValueError(f"Conservative projected structures conflict with neighbour {key}")
    plot_sections(audit["entrance_support_profiles"],HERE/"三向入口接地剖面.png")
    write("场地接合检查.json",{
        "reopened_model_sha256":audit["model_sha256"],
        "coordinate_note":"EPSG:32649 local V01 world XY. Conservative owner mesh hulls from reopened files.",
        "comparisons":geometry,
        "entrances":{k:{a:b for a,b in v.items() if a!="points"} for k,v in audit["entrance_support_profiles"].items()},
        "comparison_excludes":["display-terrain context","shared campus road display bands","unmodeled underground parking"],
        "site_geodesic_note":"Exterior hardscape and road surfaces follow the frozen terrain planes. Local stairs and understructure use independent solids.",
    })


if __name__=="__main__":
    main()

"""Compare the Blender-recovered stone base to R001 and the campus vector input."""

import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np
from shapely.geometry import Polygon, box, shape
from shapely.ops import nearest_points
from 取证几何核验 import mesh_sampler


HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
PART_ID="SYSU-SC-DRAFT-PART-000091"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def distance_row(wall, row, geometry_key, id_key):
    g=shape(row[geometry_key])
    pa,pb=nearest_points(wall,g)
    return {"id":row[id_key],"name":row.get("name"),
            "minimum_distance_m":wall.distance(g),"intersects":wall.intersects(g),
            "nearest_points":[list(pa.coords[0]),list(pb.coords[0])]}


def main():
    polygon=read(HERE/"模型实读墙脚.json")
    solid=Polygon(polygon["base_ring"])
    study=read(HERE/"候选轮廓与地势核验.json")
    prior=shape(study["frozen_xy_outline"])
    plan=read(V02/"M2-全校园体量"/"校内空间数据.json")
    limit=shape(next(row["limit"] for row in plan["site_platforms"] if row["part_id"]==PART_ID))
    roads=sorted((distance_row(solid,row,"geometry_local","osm_id") for row in plan["roads"]),
                 key=lambda r:r["minimum_distance_m"])
    neighbors=sorted((distance_row(solid,row,"shape","part_id") for row in plan["mass_outlines"] if row["part_id"]!=PART_ID),
                      key=lambda r:r["minimum_distance_m"])
    assert solid.is_valid and polygon["max_closure_error_m"] < .010
    assert not any(row["intersects"] for row in roads+neighbors)
    with gzip.open(HERE/"site_model_input.json.gz","rt",encoding="utf-8") as source:
        site=json.load(source)
    summary={
        "state":"measured_virtual_geometry_not_a_survey",
        "ground_mesh":"frozen preview campus context clipped by the proposed structure",
        "readback_area_m2":solid.area,"frozen_reference_m2":prior.area,
        "sym_difference_m2":solid.symmetric_difference(prior).area,
        "intersection_m2":solid.intersection(prior).area,
        "iou":solid.intersection(prior).area/solid.union(prior).area,
        "max_edge_delta_m":solid.hausdorff_distance(prior),
        "exceeds_prior_platform_boundary_m2":solid.difference(limit).area,
        "nearest_buildings":neighbors[:4],
        "nearest_centerlines":roads[:4],
        "base_ring_world_closure_m":polygon["max_closure_error_m"],
        "model_design_vs_reads_back_m":polygon["max_per_edge_vs_design_m"],
        "cached_reference_heights_at_access_foot_m":{
            "west":site["west_stair_foot_z"],"north":site["north_stair_foot_z"]},
        "earthworks":{"continuous_terrain_change_m":0,"site_strategy":
            "Reference heights retained on the trimmed display triangles. Kept outdoor levels, thin access paving and continuous stone contact. Ground inside the candidate is omitted so the basement is readable.",
            "measured_real_ground":False},
    }
    (HERE/"实际占地与道路接合.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    cn=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    fig,ax=plt.subplots(figsize=(11.6,8.6),layout="constrained")
    bounds=box(116,-138,199,-71)
    for row in plan["roads"]:
        geo=shape(row["geometry_local"]).intersection(bounds)
        if geo.geom_type=="LineString" and not geo.is_empty:
            ax.plot(*geo.xy,color="#394f60" if row["osm_id"]==roads[0]["id"] else "#81939b",
                    linewidth=1.65,alpha=.85,zorder=2)
    for row in plan["mass_outlines"]:
        if row["part_id"]==PART_ID:
            continue
        original=shape(row["shape"])
        if bounds.intersects(original) and original.geom_type=="Polygon":
            ax.fill(*original.exterior.xy,color="#d5dbdf",linewidth=.25)
    ax.plot(*limit.exterior.xy,color="#4c809a",linestyle=":",linewidth=2,label="旧显示台基地形调整边")
    ax.plot(*prior.exterior.xy,color="#284869",linestyle="--",linewidth=2,label="冻结 R001")
    ax.fill(*solid.exterior.xy,color="#84c6aa",edgecolor="#234e3a",linewidth=2,alpha=.72,label="实读白模墙脚")
    for row in roads[:2]:
        a,b=np.asarray(row["nearest_points"])
        ax.plot([a[0],b[0]],[a[1],b[1]],color="#ba602f",linewidth=1.3,linestyle="-.",zorder=3)
        pt=(a+b)*.5
        ax.annotate(f'{row["minimum_distance_m"]:.2f} m',pt,xytext=(pt[0]+.79,pt[1]-.61),fontsize=10)
    xyz=site["transformation"]
    for row in site["site_targets"]:
        t=np.asarray(xyz["translation"])+row["xyz"][0]*np.asarray(xyz["u"])+row["xyz"][1]*np.asarray(xyz["v"])
        ax.scatter(t[0],t[1],s=22,color="#823d23",zorder=9)
    ax.annotate("北",xy=(194.5,-76.9),xytext=(194.5,-90.6),fontproperties=cn,ha="center",
                arrowprops={"arrowstyle":"-|>","color":"#233e55","linewidth":1.65})
    ax.set_aspect("equal")
    ax.set_xlim(116,199)
    ax.set_ylim(-138,-71)
    ax.grid(alpha=.17)
    ax.tick_params(labelsize=10)
    ax.set_xlabel("V01 东向 X（m）",fontproperties=cn)
    ax.set_ylabel("V01 北向 Y（m）",fontproperties=cn)
    ax.set_title("黑石屋 306 · 保存的 Blender 墙脚与冻结校园参考",fontproperties=cn,fontsize=16,pad=14)
    ax.legend(prop=FontProperties(fname="C:/Windows/Fonts/msyh.ttc",size=10),loc="lower right",facecolor="white")
    (HERE/"visual").mkdir(exist_ok=True)
    fig.savefig(HERE/"visual"/"position_overlay.png",dpi=170)
    plt.close(fig)
    profiles(site)
    print(json.dumps(summary,ensure_ascii=False))


def profiles(site):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        mesh=json.load(stream)
    tra=site["transformation"]
    u,v,t=(np.asarray(tra[k]) for k in ("u","v","translation"))
    sampler=mesh_sampler(mesh,t-36,t+36)
    west=site["west_stair_foot_z"]
    north=site["north_stair_foot_z"]
    comparisons=[
        ("西门 · 从庭院上八级石阶",
         lambda p: t+(-16.12+p)*u+(-1.)*v,
         8,(0,4.12,6.81,8.09),west,21.868036571),
        ("北门 · 短石阶到北侧前室",
         lambda p: t+(-5.88)*u+(16.69-p)*v,
         4,(0,4.34,5.496,6.85),north,21.344),
    ]
    cn=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    fig,axes=plt.subplots(2,1,figsize=(11.5,7.1),layout="constrained")
    for ax,(label,xy,count,ranges,lower,upper) in zip(axes,comparisons):
        a,b,c,d=ranges
        ticks=np.linspace(a,d,135)
        q=[sampler(xy(x)) for x in ticks]
        ax.plot(ticks,q,color="#47745d",linewidth=1.65,label="冻结校园显示面")
        chain=[(b,lower)]
        for i in range(count):
            s=b+(c-b)*i/count
            e=b+(c-b)*(i+1)/count
            z=lower+(upper-lower)*(i+1)/count
            chain.extend(((s,z),(e,z)))
        chain.append((d,upper))
        X,Z=zip(*chain)
        ax.plot(X,Z,color="#8e322d",linewidth=2.1,label="独立白模石阶与落台")
        ax.set_ylabel("本地显示 Z（m）",fontproperties=cn)
        ax.set_xlabel("从铺地外缘向门内的距离（m）",fontproperties=cn)
        ax.set_title(label,fontproperties=cn,fontsize=14)
        ax.set_ylim(lower-.32,upper+.37)
        ax.grid(alpha=.2)
        ax.legend(prop=FontProperties(fname="C:/Windows/Fonts/msyh.ttc",size=10),loc="upper left")
    fig.suptitle("黑石屋 306 · 西北两条外门阶接地剖面",fontproperties=cn,fontsize=16)
    fig.savefig(HERE/"visual"/"stairs_site_profiles.png",dpi=155)
    plt.close(fig)


if __name__=="__main__":
    main()

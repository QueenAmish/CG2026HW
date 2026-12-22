"""Draw the coordinated footprint and east portal access grade profile."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from shapely.geometry import LineString,Polygon
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf8"))


def main():
    chinese=Path("C:/Windows/Fonts/msyh.ttc")
    if chinese.exists():
        font_manager.fontManager.addfont(str(chinese))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=chinese).get_name()
    plt.rcParams.update({"axes.unicode_minus":False,"axes.spines.top":False,"axes.spines.right":False,"font.size":10})
    m=read("model.json")
    c=read("campus_input.json")
    a=read("专项保存回读.json")
    g=read("接地剖面.json")
    f=Polygon(c["frozen_plan"]["coordinates"][0])
    s=Polygon(a["saved_foundation_outline_xy"])
    t=m["transform"]
    def world(x,y):
        return tuple(t["translation"][i]+x*t["u"][i]+y*t["v"][i] for i in (0,1))
    gate=Polygon([world(x,y) for x,y in ((17.60,-19.12),(20.38,-19.12),(20.38,-9.25),(19.61,-9.25),
                                       (19.61,-12.95),(17.60,-12.95))])
    fig,(plan,profile)=plt.subplots(1,2,figsize=(13.1,6.6),dpi=162)
    distances={}
    for row in c["nearby_buildings"]:
        polygon=Polygon(row["shape"]["coordinates"][0])
        key=row["part_id"][-6:]
        distances[key]={"from_body_m":polygon.distance(s),"from_body_plus_portal_m":polygon.distance(unary_union([s,gate]))}
        plan.fill(*polygon.exterior.xy,facecolor="#e0e7e0",edgecolor="#a5afa4",linewidth=1.0)
        q=polygon.centroid
        plan.text(q.x,q.y,key,ha="center",va="center",color="#45554a")
    for line in c["nearby_roads"]:
        road=LineString(line["geometry_local"]["coordinates"])
        plan.plot(*road.xy,color="#d8d3c5",linewidth=3.6,solid_capstyle="round")
    plan.fill(*s.exterior.xy,color="#cfe0db",edgecolor="#21574f",linewidth=1.4,label="保存的主楼基础")
    plan.plot(*f.exterior.xy,color="#aa7339",dashes=(1.8,1.5),linewidth=1.3,label="冻结主楼轮廓")
    plan.fill(*gate.exterior.xy,facecolor="#ddd6eb",edgecolor="#76558d",linewidth=1.2,label="低入口附构造")
    path=next(p for p in m["paths"] if p["id"]=="L1-road-to-three-stone-steps")
    plan.plot([p[0] for p in path["points"]],[p[1] for p in path["points"]],linewidth=1.6,color="#3f6194",label="校道入户动线")
    prot=Polygon([world(x,y) for x,y in ((5.52,-10.79),(13.75,-10.79),(13.75,-6.41),(5.52,-6.41))])
    plan.plot(*prot.exterior.xy,color="#21574f",linestyle=":",linewidth=1.25,label="开敞内院投影")
    plan.set_xlim(-555,-458)
    plan.set_ylim(-173,-102)
    plan.set_aspect("equal")
    plan.set_xlabel("V01 东 X（m）")
    plan.set_ylabel("V01 北 Y（m）")
    plan.set_title("665 与邻栋同坐标关系",loc="left",weight="bold")
    plan.legend(loc="upper left",frameon=False,fontsize=9)
    p=g["profiles"][0]["samples"]
    profile.plot([r["x_m"] for r in p],[r["frozen_z_m"] for r in p],color="#aa7339",linestyle="--",label="冻结地形")
    profile.plot([r["x_m"] for r in p],[r["saved_z_m"] for r in p],color="#21574f",label="保存场地")
    toe=21.629
    widths=[25.0,toe]
    zs=[m["floor_first_display_m"]-.51]*2
    for i,high in enumerate(a["entrance_tread_tops_m"]):
        start=toe-i*.344
        widths.extend((start,start-.344))
        zs.extend((high,high))
    widths.append(15.0)
    zs.append(m["floor_first_display_m"])
    profile.plot(widths,zs,color="#3f6194",linewidth=2.0,label="三级踏面和入门平台")
    profile.set_ylim(14.13,15.25)
    profile.set_xlabel("建筑局部东向 X（m）")
    profile.set_ylabel("项目显示高程（m）")
    profile.set_title("东侧主入口轴剖面",loc="left",weight="bold")
    profile.legend(loc="upper right",frameon=False)
    for axes in (plan,profile):
        axes.grid(alpha=.21,linewidth=.61)
    fig.tight_layout(pad=2.1)
    fig.savefig(ROOT/"同坐标与入口剖面.png",facecolor="white")
    metrics={"part_id":m["part_id"],"frozen_projection_area_m2":f.area,"body_saved_projection_area_m2":s.area,
             "projection_hausdorff_m":f.hausdorff_distance(s),"base_symmetrical_difference_m2":f.symmetric_difference(s).area,
             "minimum_lateral_distances_by_frozen_neighbor_m":distances,"nominal_original_roof_display_z_m":c["display_roof_z_m"],
             "saved_model_eave_display_z_m":m["roof_eave_display_m"]}
    (ROOT/"平面与接边量化.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(metrics,ensure_ascii=False))


if __name__=="__main__":
    main()

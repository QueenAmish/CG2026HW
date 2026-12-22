"""Draw the frozen and saved footprints and the representative grade profile."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from shapely.geometry import Polygon, LineString

ROOT=Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def main():
    fonts=Path("C:/Windows/Fonts")
    if (fonts/"msyh.ttc").exists():
        font_manager.fontManager.addfont(str(fonts/"msyh.ttc"))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=fonts/"msyh.ttc").get_name()
    plt.rcParams.update({"axes.unicode_minus":False,"font.size":10.5,"figure.dpi":165,
                         "axes.spines.right":False,"axes.spines.top":False})
    campus=read("campus_input.json")
    data=read("model.json")
    details=read("实洞与场地独立回读.json")
    grade=read("显示场地与剖面.json")
    frozen=Polygon(campus["frozen_plan"]["coordinates"][0])
    shown=Polygon(details["saved_footprint_boundary_xy"])
    if not shown.is_valid:
        raise ValueError("The saved outline is not a simple polygon")

    fig,(plan,section)=plt.subplots(1,2,figsize=(13.1,6.1),gridspec_kw={"width_ratios":[1.26,1]})
    for item in campus["nearby_buildings"]:
        shape=Polygon(item["shape"]["coordinates"][0])
        plan.fill(*shape.exterior.xy,facecolor="#e5e9e7",edgecolor="#aab5b1",linewidth=1.1)
        label=shape.centroid
        plan.text(label.x,label.y,item["name"],ha="center",va="center",color="#51605a")
    for road in campus["nearby_roads"]:
        line=LineString(road["geometry_local"]["coordinates"])
        plan.plot(*line.xy,color="#d6d6cb",linewidth=4,zorder=0,solid_capstyle="round")
        plan.plot(*line.xy,color="#9a9b8a",linewidth=.75,zorder=1)
    plan.set_xlim(-39,94)
    plan.set_ylim(291,377)
    plan.set_aspect("equal")
    plan.grid(True,alpha=.18,linewidth=.55)
    plan.fill(*shown.exterior.xy,facecolor="#d9e5e1",edgecolor="#22584e",linewidth=1.55,
              label="白模保存网格")
    plan.plot(*frozen.exterior.xy,color="#ab7132",linewidth=1.1,dashes=(2.5,2.1),label="冻结 R001")
    route=next(row for row in data["paths"] if row["id"]=="campus-south-road-to-L1-porch-door-1")
    plan.plot([p[0] for p in route["points"]],[p[1] for p in route["points"]],
              color="#456c9b",linewidth=1.75,label="校道至南院入口")
    plan.legend(loc="upper left",frameon=False)
    plan.set_title("572 与邻栋、校道同坐标叠合",loc="left",weight="bold")
    plan.set_xlabel("V01 东向坐标（m）")
    plan.set_ylabel("V01 北向坐标（m）")

    entry=grade["entry"]
    native_trace=grade["profiles"][0]["samples"]
    yy=[r["station_y_m"] for r in native_trace]
    section.plot(yy,[r["frozen_z_m"] for r in native_trace],color="#ab7132",linestyle="--",
                 linewidth=1.55,label="冻结地形")
    section.plot(yy,[r["display_z_m"] for r in native_trace],color="#22584e",
                 linewidth=1.75,label="保存场地设计面")
    transform=data["transform"]
    uv=transform["v"]
    oo=transform["translation"]
    stations=[((x-oo[0])*uv[0]+(y-oo[1])*uv[1],z) for x,y,z in route["points"]]
    tread=[(y,z) for y,z in stations if entry["local_xy"][1]-1.40<y<entry["local_xy"][1]]
    if len(tread)!=4:
        raise ValueError("Expected four exterior steps")
    y0=entry["local_xy"][1]-1.404
    walk_x=[y0-1.22,y0]
    walk_z=[entry["toe_target_z_m"],entry["toe_target_z_m"]]
    for i,(_,z) in enumerate(tread):
        walk_x.extend((y0+i*entry["tread_run_m"],y0+(i+1)*entry["tread_run_m"]))
        walk_z.extend((z,z))
    walk_x.append(20.40)
    walk_z.append(entry["display_ffl_m"])
    section.plot(walk_x,walk_z,color="#456c9b",linewidth=2,label="踏面及首层地坪")
    section.axvline(entry["local_xy"][1],color="#84928d",linewidth=.75)
    section.annotate("南院四级踏步",xy=(9.18,13.72),xytext=(1.3,14.12),
                     arrowprops={"arrowstyle":"-","color":"#517895"})
    section.text(14.2,14.015,"L1  13.970 m",color="#456c9b")
    section.set_title("南院入口轴线接地",loc="left",weight="bold")
    section.set_xlabel("建筑局部南北向（m）")
    section.set_ylabel("项目显示高程（m）")
    section.grid(True,alpha=.22,linewidth=.55)
    section.set_ylim(13.03,14.26)
    section.legend(loc="lower right",frameon=False)
    fig.tight_layout(pad=2.1)
    fig.savefig(ROOT/"坐标叠合与入户剖面.png",facecolor="white")
    metrics={"frozen_plan_area_m2":frozen.area,"saved_body_area_m2":shown.area,
             "symmetrical_difference_m2":frozen.symmetric_difference(shown).area,
             "plan_hausdorff_m":frozen.hausdorff_distance(shown),
             "frozen_roof_display_z_m":campus["display_roof_z_m"],
             "saved_roof_deck_display_z_m":data["roof_deck_display_z_m"],
             "saved_roof_parapet_z_m":data["roof_parapet_display_z_m"],
             "neighbor_clearances_m":{item["name"]:shown.distance(Polygon(item["shape"]["coordinates"][0]))
                                    for item in campus["nearby_buildings"]}}
    (ROOT/"坐标叠合量化.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(metrics,ensure_ascii=False))


if __name__=="__main__":
    main()

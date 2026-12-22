"""Draw first-floor registration and entrance provenance without publishing evidence imagery."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from shapely.geometry import LineString, Point, Polygon, shape

ROOT=Path(__file__).resolve().parent


def read(file):
    return json.loads((ROOT/file).read_text(encoding="utf-8-sig"))


def main():
    model=read("model.json")
    a=read("campus_input.json")
    f=shape(a["frozen_plan"])
    wing=shape(model["display_annex_polygon"])
    display=Polygon([o for o in f.exterior.coords])
    route=next(x for x in model["paths"] if x["id"]=="campus-path-to-main-hall")
    road=next(x for x in a["nearby_roads"] if x["osm_id"]==model["south_source_road"])
    r=shape(road["geometry_local"])
    pts=[p[:2] for p in route["points"]]
    offset=r.distance(Point(pts[0]))
    assert offset < .1
    data=[]
    for other in a["nearby_buildings"]:
        p=shape(other["shape"])
        overlap=p.intersection(wing).area
        assert overlap<.02
        data.append({"name":other["name"],"part_id":other["part_id"],"annex_plan_gap_m":p.distance(wing),"overlap_m2":overlap})
    with (ROOT/"model.blend").open("rb") as fobj:
        digest=file_digest(fobj,"sha256").hexdigest()
    (ROOT/"坐标与首层配准.json").write_text(json.dumps({
        "model_sha256":digest,"source_ground_path":"campus-path-to-main-hall",
        "source_road":model["south_source_road"],"offset_to_frozen_road_at_start_m":offset,
        "original_main_plan_area_m2":f.area,"modelled_annex_area_m2":wing.area,
        "annex_status":"首层图示北西侧低翼的推定显示边界",
        "nearby_plan_distances":data},ensure_ascii=False,indent=2)+"\n",encoding="utf8")

    font=Path("C:/Windows/Fonts/msyh.ttc")
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.family"]=font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig,ax=plt.subplots(figsize=(9.4,6.9))
    fig.subplots_adjust(top=.84,bottom=.18,left=.108,right=.95)
    ax.set_facecolor("#f9faf7")
    for source in a["nearby_buildings"]:
        g=shape(source["shape"])
        pieces=(g,) if g.geom_type=="Polygon" else g.geoms
        for p in pieces:
            ax.fill(*p.exterior.xy,color="#e0e1db",edgecolor="#a9aeab",lw=.9)
    ax.fill(*display.exterior.xy,fc="#dbe6ee",ec="#244d63",lw=2,label="冻结主体轮廓")
    ax.fill(*wing.exterior.xy,fc="#edddc7",ec="#926031",ls="--",lw=1.6,label="首层图推定低翼")
    ax.plot(*r.xy,color="#969e96",lw=1.3,label="冻结校道中心线")
    ax.plot(*LineString(pts).xy,color="#1e766b",lw=2.0,label="保存版通往首层路线")
    ax.scatter([pts[0][0],pts[-1][0]],[pts[0][1],pts[-1][1]],color="#1e766b",s=22,zorder=6)
    a0,b0,c0,d0=f.union(wing).bounds
    ax.set(xlim=(a0-20,c0+15),ylim=(b0-20,d0+20),aspect="equal",xlabel="V01 东向 X（m）",ylabel="V01 北向 Y（m）")
    ax.grid(color="#e0e5e1",lw=.65)
    ax.legend(loc="upper right",fontsize=8.8,frameon=True)
    c=f.centroid
    ax.text(c.x,c.y,"558",color="#244d63",ha="center",va="center",fontsize=11)
    fig.text(.105,.932,"激光光学大楼 558 · 首层配准与南向校道",fontsize=19,weight="bold",color="#244d63")
    fig.text(.105,.887,"主体沿用冻结定位，单层低翼由公开首层图读出并按显示口径绘制。",fontsize=9.5,color="#54696d")
    fig.text(.105,.055,"南向路线从校道中心线起，连至 L1 主通廊。北侧低翼范围仍待现场复核。",fontsize=9.5,color="#54696d")
    fig.savefig(ROOT/"558首层配准与场地.png",dpi=161)
    plt.close(fig)


if __name__=="__main__":
    main()


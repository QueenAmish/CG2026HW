"""Read the reported saved vertices and quantify the candidate's actual campus fit."""

from pathlib import Path
import json
import gzip
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from shapely.geometry import Polygon, shape, mapping
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parent


def read(file):
    return json.loads((ROOT/file).read_text(encoding="utf-8"))


def metrics(a,b):
    meet=a.intersection(b)
    return {"reference_area_m2":a.area,"actual_area_m2":b.area,"shared_area_m2":meet.area,
            "iou":meet.area/a.union(b).area,"area_symmetric_difference_m2":a.symmetric_difference(b).area,
            "boundary_hausdorff_m":a.boundary.hausdorff_distance(b.boundary)}


def run():
    a=read("保存实读与空间检验.json")
    b=read("新旧平面与近场证据.json")
    context=read("campus_input.json")
    with gzip.open(ROOT/"site_input.json.gz","rt",encoding="utf-8") as f:
        site=json.load(f)
    s=a["saved_floor_geometry"]
    projection={k:unary_union([Polygon(p) for p in s[k]["panels_xy"]]) for k in ("L1","L2","L3","L4","L5")}
    ground=projection["L1"]
    old=shape(b["frozen_outline"])
    drawing=shape(b["candidate_outline"])
    layout=shape(site["scene_shell_projection"])
    rows={
        "part_id":a["part_id"],"geometry_revision":b["geometry_revision"],"crs":"EPSG:32649 local V01",
        "outline_scope":"Top support faces of PLATE-L1, before arc rain shelter and approach",
        "frozen_vs_saved":metrics(old,ground),"survey_sheet_located_vs_saved":metrics(drawing,ground),
        "smoothed_showcase_candidate_vs_saved":metrics(layout,ground),
        "nearest_buildings":[{"part_id":r["part_id"],"name":r["name"],"gap_m":ground.distance(shape(r["shape"])),
                              "shared_m2":ground.intersection(shape(r["shape"])).area} for r in context["nearby_buildings"]],
        "saved_floor_plan_areas_m2":{k:p.area for k,p in projection.items()},
        "saved_floor_plan_sum_m2":sum(p.area for p in projection.values()),
        "highest_vision_pod_z_m":s["highest_visible_Z_m"],
        "visible_height_above_threshold_m":s["relative_above_entry_m"],
        "saved_first_floor_geometry":mapping(ground),
    }
    render=ROOT/"visual"
    render.mkdir(exist_ok=True)
    (ROOT/"施工图候选与实读轮廓.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        fontManager.addfont(str(font))
        plt.rcParams["font.family"]=FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig,ax=plt.subplots(figsize=(8.68,7.26))
    for r in context["nearby_buildings"]:
        q=shape(r["shape"])
        ax.fill(*q.exterior.xy,color="#8b9299",alpha=.15)
        ax.plot(*q.exterior.xy,color="#7a8292",lw=1.)
        ax.text(q.centroid.x,q.centroid.y,r["name"],ha="center",color="#626b73")
    for label,g,col,style in (("冻结 R001",old,"#283949","--"),("2022 工程图定位候选",drawing,"#b2672c",":"),
                               ("保存版楼板",ground,"#3d7f8b","-")):
        for i,p in enumerate([g] if g.geom_type=="Polygon" else g.geoms):
            ax.plot(*p.exterior.xy,c=col,ls=style,lw=1.8,label=label if i==0 else None)
    ax.set(title="马文辉堂 475 栋 · 保存几何投影",xlabel="V01 局部 X（m）",ylabel="V01 局部 Y（m）")
    ax.set_aspect("equal")
    ax.grid(alpha=.2)
    ax.legend(loc="lower right",fontsize=9)
    fig.tight_layout()
    fig.savefig(render/"footprint_readback.png",dpi=176)
    print(json.dumps({k:v for k,v in rows.items() if k not in {"saved_first_floor_geometry"}},ensure_ascii=False))


if __name__=="__main__":
    run()

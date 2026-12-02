"""Compute the saved mesh's plan overlay in the fixed campus coordinate system."""

from pathlib import Path
import json

from shapely.geometry import shape, Polygon, mapping
from shapely.ops import unary_union
import matplotlib.pyplot as plt
from matplotlib import font_manager


ROOT=Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def compare(a,b):
    return {"reference_area_m2":a.area,"other_area_m2":b.area,"intersection_m2":a.intersection(b).area,
            "iou":a.intersection(b).area/a.union(b).area,"symmetric_difference_m2":a.symmetric_difference(b).area,
            "boundary_hausdorff_m":a.boundary.hausdorff_distance(b.boundary)}


def main():
    latest=read("展室通行与接地实读.json")
    basis=read("拟定平面与体量.json")
    footprints=latest["saved_mesh_floor_footprints"]
    sampled_floor=unary_union([Polygon(x) for x in footprints["FLOOR-L1"]])
    deck=unary_union([Polygon(x) for x in footprints["NORTH-PORCH-DECK"]])
    sampled_roofed=sampled_floor.union(deck)
    r001=shape(basis["frozen_plan"])
    shell=shape(basis["candidate_1F_shell"])
    candidate=shape(basis["candidate_ground_outline"])
    data={"part_id":basis["part_id"],"geometry_revision":basis["geometry_revision"],
          "crs":"EPSG:32649 translated to frozen V01 origin", "source":"top faces of saved FLOOR-L1 and NORTH-PORCH-DECK",
          "saved_actual_floor":mapping(sampled_floor),"saved_actual_floor_plus_north_deck":mapping(sampled_roofed),
          "r001_vs_saved_ground_shell":compare(r001,sampled_floor),"r001_vs_saved_roofed_entry_projection":compare(r001,sampled_roofed),
          "working_shell_vs_saved_mesh":compare(shell,sampled_floor),"working_roofed_projection_vs_saved_mesh":compare(candidate,sampled_roofed)}
    (ROOT/"实读轮廓统计.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    path=Path("C:/Windows/Fonts/msyh.ttc")
    if path.exists():
        font_manager.fontManager.addfont(str(path))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=path).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    f,ax=plt.subplots(figsize=(9.3,6.1))
    for poly, col, dash, name in [(r001,"#263747","--","冻结 R001"),(candidate,"#c37130",":","导览定位候选"),
                                  (sampled_floor,"#3b7392","-","保存网格·一层楼板"),
                                  (deck,"#a34876","-.","保存网格·二层北阳台投影")]:
        ps=[poly] if poly.geom_type=="Polygon" else poly.geoms
        for j,p in enumerate(ps):
            ax.plot(*p.exterior.xy,color=col,linestyle=dash,lw=2 if j==0 else 1.3,label=name if j==0 else None)
    ax.set_title("陈寅恪故居 · 实际保存几何投影与原始轮廓")
    ax.legend(loc="upper right",fontsize=9)
    ax.set_xlabel("V01 局部 X（m）")
    ax.set_ylabel("V01 局部 Y（m）")
    ax.set_aspect("equal")
    ax.grid(alpha=.27)
    f.tight_layout()
    f.savefig(ROOT/"visual"/"footprint_readback.png",dpi=188)
    print(json.dumps({k:v for k,v in data.items() if "_vs_" in k},ensure_ascii=False))


if __name__=="__main__":
    main()

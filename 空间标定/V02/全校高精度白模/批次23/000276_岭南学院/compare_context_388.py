"""Summarize saved mesh plan revisions and create a clean same-coordinate diagnostic."""
import json,sys
from pathlib import Path
from shapely.geometry import Polygon,box,shape
from shapely.ops import unary_union
from matplotlib import pyplot as plt
from matplotlib import font_manager

p,sample=map(Path,sys.argv[1:])
x=json.loads(sample.read_text(encoding="utf8"))
m=json.loads((p/"model.json").read_text(encoding="utf8"))
campus=json.loads((p/"campus_input.json").read_text(encoding="utf8"))
baseline=shape(m["frozen_outline"])

def polygon(rows):
    return unary_union([g for tris in rows for g in [Polygon([r[:2] for r in tris])] if g.area>1e-8])

final=polygon(x["own"]["footprint"])
if final.is_empty:
    raise ValueError("Missing 388 L1 slab readback")
local=polygon(x["own"]["site"])
neighbors=[]
reference=[]
for n in x["neighbors"]:
    num=n["folder"][:6]
    adjacent=next(item for item in campus["nearby_buildings"] if item["part_id"].endswith(num))
    other=polygon(n["floor"])
    if other.is_empty:
        other=shape(adjacent["shape"])
        basis="frozen_outline"
    else:
        basis="saved_l1_geometry"
    reference.append((adjacent["name"],other))
    other_site=polygon(n["site"])
    neighbors.append({"part_id":adjacent["part_id"],"name":adjacent["name"],"sha256":n["sha256"],"plan_basis":basis,
        "building_gap_m":final.distance(other),"site_to_building_gap_m":local.distance(other),
        "site_patch_clearance_m":local.distance(other_site) if not other_site.is_empty else None,
        "site_patches_xy_overlap_m2":local.intersection(other_site).area})

font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"]="Microsoft YaHei"
fig,ax=plt.subplots(figsize=(8.5,7.5),layout="constrained")
def outlines(g,**kw):
    geoms=g.geoms if g.geom_type=="MultiPolygon" else [g]
    for v in geoms:
        if v.geom_type!="Polygon": continue
        xx,yy=v.exterior.xy
        ax.plot(xx,yy,**kw)
for title,r in reference:
    outlines(r,color="#7b8581",lw=1.1)
    visible=r.intersection(box(139,367,199,439))
    if not visible.is_empty:
        q=visible.representative_point()
        ax.text(q.x,q.y,title,color="#4b504e",ha="center",clip_on=True)
outlines(local,color="#77a7a4",lw=.8,label="地形显示补片")
outlines(baseline,color="#292e31",lw=2.4,label="冻结建筑面")
outlines(final,color="#b5533a",lw=1.7,linestyle="--",label="保存版首层投影")
ax.set(title="388 栋马应彪招待所 · V01 同坐标投影",xlabel="V01 X（m）",ylabel="V01 Y（m）",aspect="equal",xlim=(138,200),ylim=(366,440))
ax.legend(loc="upper left")
ax.grid(alpha=.16)
fig.savefig(p/"388冻结与白模投影.png",dpi=142)
result={"model_sha256":x["model_sha256"],"saved_L1_area_m2":final.area,"frozen_L1_area_m2":baseline.area,
      "L1_iou":final.intersection(baseline).area/final.union(baseline).area,
      "L1_hausdorff_distance_m":final.hausdorff_distance(baseline),"saved_detail":x["details"],"adjacent":neighbors,
      "pass":all(row.get("real_void",True) and row.get("recess_open",True) and row.get("recess_has_solid_backing",True) for row in x["details"]) and
             all(n["site_to_building_gap_m"]>0 for n in neighbors)}
(p/"388保存版专项复核.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps(result,ensure_ascii=False))
if not result["pass"]:
    raise SystemExit(1)

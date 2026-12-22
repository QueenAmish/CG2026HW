"""Summarize saved 550 geometry and neighboring 551 patches."""
from pathlib import Path
import json,sys
from shapely.geometry import Polygon,box,shape
from shapely.ops import unary_union
from matplotlib import pyplot as plt
from matplotlib import font_manager

R,sample=map(Path,sys.argv[1:])
d=json.loads(sample.read_text(encoding="utf8"))
m=json.loads((R/"campus_input.json").read_text(encoding="utf8"))
base=shape(m["frozen_plan"])

def projected(tri):
    return unary_union([g for t in tri for g in [Polygon([p[:2] for p in t])] if g.area>1e-8])

obj,terrain,nsite=(projected(d[key]) for key in ("own_floor","own_grade","neighbor_site"))
readback=projected(d["neighbor_floor"])
other=readback if not readback.is_empty else shape(m["nearby_buildings"][0]["shape"])
metrics=dict(saved_model_sha256=d["sha256"],neighbor551_sha256=d["neighbor_sha256"],
             floor_area_m2=obj.area,frozen_area_m2=base.area,iou=obj.intersection(base).area/obj.union(base).area,
             hausdorff_m=obj.hausdorff_distance(base),neighbor_wall_basis="frozen_outline" if readback.is_empty else "saved_l1_floor",
             neighbor_gap_m=obj.distance(other),neighbor_site_gap_m=terrain.distance(nsite) if not nsite.is_empty else None,
             neighbor_site_overlap_m2=terrain.intersection(nsite).area,unsurveyed_display=True,**d["proof"])
metrics["passed"]=all(v["clear_wall_aperture"] for v in metrics["entrance_clear_openings"]) and all(
    p["open_wall_recess"] and p["recess_insert_and_backing"] for p in metrics["ceramic_recesses"]) and all(
    p["roof_hit"] for p in metrics["eaves"]) and all(p["saved_ramp_z"] is not None for p in metrics["central_approach"])
(R/"550保存网格专项复核.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"]="Microsoft YaHei"
fig,ax=plt.subplots(figsize=(10.1,5.9),layout="constrained")
def line(o,**kw):
    for p in getattr(o,"geoms",[o]):
        if p.geom_type=="Polygon": ax.plot(*p.exterior.xy,**kw)
line(terrain,color="#58918c",lw=1.1,label="550 显示地面补片")
line(other,color="#606f72",lw=1.1,label="551 参照平面")
line(base,color="#25333b",lw=2.0,label="550 冻结平面")
line(obj,color="#c24b3b",ls="--",lw=1.25,label="550 保存版首层")
ax.set(xlabel="V01 东向 X（m）",ylabel="V01 北向 Y（m）",title="550 栋首层世界坐标投影及 551 相邻校验",
       xlim=(-108,60),ylim=(105,184),aspect="equal")
ax.legend(loc="lower left",ncol=2)
ax.grid(alpha=.17)
fig.savefig(R/"550同坐标首层与邻栋.png",dpi=145)
print(json.dumps(metrics,ensure_ascii=False))
if not metrics["passed"]: raise SystemExit(1)

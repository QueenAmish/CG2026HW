"""Recompute the archival area checks, site samples and the proposed roof section."""

import gzip
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.font_manager import FontProperties, fontManager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from pyproj import Transformer
from shapely.affinity import affine_transform
from shapely.geometry import box, shape

matplotlib.use("Agg")
from matplotlib import pyplot as plt

HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
REGISTRY=V02/"M2-B1/building_registry_b1_1_draft.sqlite"
BASELINE=V02/"M2审查/osm_gba_matches_v01.json"
sys.path.insert(0,str(V02/"M2-B3-B1"))
from terrain_surface import HeightField

# All proposal geometry stays in the research representation.
WALL=box(-17.65,-15.82,17.75,-1.02)
WEST=box(-20.15,-15.78,-17.65,-1.03)
ROOF=box(-18.66,-16.84,18.66,0.)
PORCH=box(-1.85,-1.02,1.85,5.92)
LEVELS={"B1":10.43,"L1":13.12,"L2":16.83,"L3":20.20,"L4":23.54}
ENTRY=12.57
EAVE=26.73
RIDGE=31.43
PAPER="#f8f7ef"
INK="#184543"
LIGHT="#5d726b"
RUST="#a46544"
GREEN="#4a8571"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def site_layer():
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        payload=json.load(stream)
    return HeightField(np.array(payload["vertices"]),[],payload["faces"],{})


def figure(report,polygon,context,roads):
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        fontManager.addfont(str(font))
        plt.rcParams["font.sans-serif"]=[FontProperties(fname=font).get_name()]
    plt.rcParams.update({"axes.unicode_minus":False,"font.size":9,
                         "text.color":INK,"axes.labelcolor":LIGHT,"xtick.color":LIGHT,"ytick.color":LIGHT})
    fig=plt.figure(figsize=(14.9,7.05),dpi=155,facecolor=PAPER)
    gridspec=fig.add_gridspec(2,2,width_ratios=(.94,1.08),hspace=.60,wspace=.226,
                            left=.07,right=.962,top=.818,bottom=.163)
    fig.text(.068,.928,"荣光堂 350 栋　|　建筑平面与门厅接地候选",fontsize=23,weight="bold")
    fig.text(.07,.873,"冻结 EGM2008 显示地表、屋檐平面与建议结构分段",fontsize=11.2,color=LIGHT)
    plan=fig.add_subplot(gridspec[:,0])
    section=fig.add_subplot(gridspec[0,1])
    ground=fig.add_subplot(gridspec[1,1])
    for ax in (plan,section,ground):
        ax.set_facecolor(PAPER)
        ax.grid(alpha=.17,color="#bfcec1")
        for e in ax.spines.values():
            e.set_color("#abbdab")
    for label,n in context:
        plan.fill(*n.exterior.xy,color="#bac3b3",alpha=.49)
        if label=="善衡堂":
            plan.text(6,25.32,label,fontsize=9.4,color=LIGHT,ha="center")
        if label=="第一教学楼":
            plan.text(6,-31.56,label,fontsize=9.4,color=LIGHT,ha="center")
    for line in roads:
        plan.plot(*line.xy,color="#8c8b75",lw=1.55)
    plan.text(-23.,-4.5,"逸仙路",rotation=87,va="center",color=LIGHT)
    plan.text(5.89,13.95,"松园路",ha="left",color=LIGHT,fontsize=9.)
    for face,text,xy,c in ((WALL,"高墙主身",(6.83,-9.33),"#8eb1a2"),(WEST,"西拱窗附体",(-18.50,-8.74),"#d5bd86"),
                           (PORCH,"北门拱棚",(3.6,4.72),"#d5bd86")):
        plan.fill(*face.exterior.xy,color=c,alpha=.70)
        plan.plot(*face.exterior.xy,color=INK,lw=1.0)
        plan.text(*xy,text,rotation=90 if text=="西拱窗附体" else 0.,ha="center",va="center",fontsize=9.2)
    plan.plot(*polygon.exterior.xy,color=RUST,lw=1.9,ls="--")
    plan.plot(*ROOF.exterior.xy,color=GREEN,lw=1.3,ls=":",alpha=.88)
    u,v=report["reference_camera"]["local_xy_m"]
    plan.scatter([u],[v],s=42,c=INK)
    plan.annotate("",xy=(-17.64,-1.02),xytext=(u,v),
                  arrowprops={"arrowstyle":"->","lw":1.1,"color":INK,"linestyle":"--"})
    plan.text(-30.2,15.36,"2026 西北照片",color=INK,fontsize=9)
    plan.plot((0.,0.),(-23.47,12.82),ls=":",lw=1.05,color=RUST)
    plan.set_xlim(-35,26)
    plan.set_ylim(-34,28)
    plan.set_aspect("equal","box")
    plan.set_title("主体、低附体与出挑",fontsize=12.1,loc="left",weight="bold")
    plan.set_xlabel("建筑东轴 u（m）")
    plan.set_ylabel("建筑北轴 v（m）")
    fig.legend(handles=[Line2D([0],[0],color=RUST,ls="--",label="冻结 R001"),
                         Patch(facecolor="#8eb1a2",alpha=.70,label="墙身候选"),
                         Patch(facecolor="#d5bd86",alpha=.70,label="西附体及北拱棚")],
                fontsize=8.1,ncol=3,frameon=False,loc="center",bbox_to_anchor=(.266,.076))
    x0,x1=WALL.bounds[1],WALL.bounds[3]
    section.fill_between((x0,x1),LEVELS["L1"],EAVE,color="#b8cdbb",alpha=.59,edgecolor=INK)
    section.fill_between((x0+.62,x1-1.78),LEVELS["B1"],LEVELS["L1"],color="#d2c9ae",alpha=.57,edgecolor=INK)
    section.fill((-16.84,-8.42,0.),(EAVE,RIDGE,EAVE),color="#8eaf9f",alpha=.63,edgecolor=INK)
    for name,z in LEVELS.items():
        if name!="B1":
            section.hlines(z,x0,x1,color=INK,lw=.75,alpha=.9)
        section.text(-15.05,z+.17,name+"  "+f"{z:.2f} m",fontsize=8.1,va="bottom")
    section.axhline(report["frozen_reference"]["flat_roof_display_z_m"],lw=1.3,color=RUST,ls="--")
    section.text(1.12,report["frozen_reference"]["flat_roof_display_z_m"]+.27,"旧试显平顶约 26.84 m",color=RUST,fontsize=8.7)
    section.text(-8.42,RIDGE+.42,f"屋脊候选 {RIDGE:.2f} m",ha="center",fontsize=8.5)
    section.set_xlim(-20.4,9.0)
    section.set_ylim(9.2,32.9)
    section.set_title("室内层位与有坡屋面候选",fontsize=12.1,loc="left",weight="bold")
    section.set_ylabel("显示高程（m）")
    section.set_xlabel("建筑北轴 v（m）")
    sample=report["display_ground_samples"]["north_and_south"]
    v=[r["local_xy_m"][1] for r in sample]
    ref=[r["display_z_m"] for r in sample]
    ground.plot(v,ref,color="#97764c",lw=1.7,label="冻结显示地表")
    ground.plot((-3.3,-1.04),(ENTRY,ENTRY),color=GREEN,lw=2.15,label="拱口门槛候选")
    ground.plot((-8.36,-4.3),(LEVELS["L1"],LEVELS["L1"]),color=INK,lw=2.12,label="室内首层")
    ground.axvline(WALL.bounds[3],color=INK,lw=.88,ls=":")
    ground.text(1.1,12.48,"北门外铺地",ha="left",fontsize=8.4,color=LIGHT)
    ground.text(-19.8,13.12,"南侧路接近段",ha="left",fontsize=8.4,color=LIGHT)
    ground.set_ylim(12.1,13.39)
    ground.set_xlim(-23.4,15.1)
    ground.set_title("北门保留单个外槛，台阶收在内侧",fontsize=12.1,loc="left",weight="bold")
    ground.set_ylabel("显示高程（m）")
    ground.set_xlabel("沿中轴 v（m）")
    ground.legend(fontsize=8.2,frameon=False,loc="lower left",ncol=3)
    fig.text(.068,.027,"墙脚及屋顶尺寸是结合官方面积、轮廓和实景形态的候选。地下室实铺范围、门内高差、屋顶标高待现场核尺。",
             fontsize=9.5,color=LIGHT)
    fig.savefig(HERE/"取证平面与高程剖面.png",facecolor=PAPER)
    plt.close(fig)


def main():
    src=read(HERE/"campus_input.json")
    original=shape(src["frozen_plan"])
    ring=np.array(original.exterior.coords)
    origin=(ring[0]+ring[2])/2.
    east=ring[2]-ring[0]
    east/=np.linalg.norm(east)
    north=np.array([-east[1],east[0]])
    transform=[*east,*north,float(-origin@east),float(-origin@north)]
    def local(geometry):
        return affine_transform(geometry,transform)
    plan=local(original)
    field=site_layer()
    ground={}
    for name,pts in (
        ("north_and_south",[(0.,float(v)) for v in np.linspace(-23.37,15.0,137)]),
        ("west_attachment",[(float(x),-8.5) for x in np.linspace(-25.,-16.80,42)]),
        ("east_side",[(float(x),-9.) for x in np.linspace(18.32,23.,27)]),
        ("four_edges",[(x,y) for x in (-18.75,18.71) for y in (.09,-16.92)])):
        ground[name]=[{"local_xy_m":[a,b],"display_z_m":field.z_mapping(origin+a*east+b*north)[0]} for a,b in pts]
    v01=src["coordinates"]["origin_v01"]
    utm=np.array([v01["easting_m"],v01["northing_m"]])
    camera=Transformer.from_crs(4326,32649,always_xy=True).transform(113.293853,23.102522)
    relative=np.array(camera)-utm-origin
    with sqlite3.connect(REGISTRY.as_uri()+"?mode=ro",uri=True) as c:
        official=c.execute("SELECT height_value_m, geometry_match_iou FROM height_evidence WHERE evidence_id=?",
                         ("SYSU-SC-DRAFT-HEIGHT-000055",)).fetchone()
        gba=json.loads(c.execute("SELECT properties_json FROM source_records WHERE source_record_id=?",
                        ("SRC/gba_v01/osm/301102121",)).fetchone()[0])
    footprint=WALL.union(WEST)
    db={
      "state":"research_candidate","part_id":src["part_id"],"geometry_revision":src["geometry_revision"],
      "basis":{"origin_xy":origin.tolist(),"local_east":east.tolist(),"local_north":north.tolist(),
               "local_north_grid_azimuth_degrees":float(np.degrees(np.arctan2(north[0],north[1])))},
      "reference_camera":{"source":"RG-NW26","local_xy_m":[float(relative@east),float(relative@north)],
                            "true_heading_deg":146.18823623688,"timestamp_local":"2026-05-12 13:29:27"},
      "frozen_reference":{"footprint_bounds_local_m":list(plan.bounds),"area_m2":plan.area,
                          "floor_inference_relative_height_m":src["nominal_relative_display_height_m"],
                          "flat_roof_display_z_m":src["display_roof_z_m"],
                          "separate_gba_estimate_m":official[0],"gba_iou":official[1],
                          "gba_raw_model_variance":gba["model_variance"]},
      "candidate":{"wall_outline_bounds_m":list(WALL.bounds),"roof_outline_bounds_m":list(ROOF.bounds),
                   "west_low_attachment_bounds_m":list(WEST.bounds),"porch_guide_bounds_m":list(PORCH.bounds),
                   "footprint_with_west_attachment_m2":footprint.area,"wall_footprint_m2":WALL.area,
                   "footprint_iou_to_r001":footprint.intersection(plan).area/footprint.union(plan).area,
                   "area_outside_r001_m2":footprint.difference(plan).area,
                   "official_ground_floor_area_m2":560.70,"official_total_floor_area_m2":2558.90,
                   "floor_display_z_m":LEVELS,"north_entry_z_m":ENTRY,"eave_candidate_z_m":EAVE,
                   "ridge_candidate_z_m":RIDGE,"roof_peak_delta_to_old_flat_m":RIDGE-src["display_roof_z_m"],
                   "if_above_ground_regular_remainder_m2":2558.90-(footprint.area+3*WALL.area)},
      "display_ground_samples":ground,
      "input_sha256":{p.name:digest(p) for p in (HERE/"campus_input.json",HERE/"terrain_input.json.gz",REGISTRY,BASELINE)},
    }
    (HERE/"取证计算.json").write_text(json.dumps(db,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    context=[(e["name"],local(shape(e["shape"]))) for e in src["nearby_buildings"]]
    roads=[local(shape(e["geometry_local"])) for e in src["nearby_roads"]]
    figure(db,plan,context,roads)
    print(json.dumps({k:v for k,v in db.items() if k!="display_ground_samples"},ensure_ascii=False))


if __name__=="__main__":
    main()

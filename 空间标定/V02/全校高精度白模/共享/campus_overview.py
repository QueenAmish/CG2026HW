"""Render a readable spatial index of first-batch building locations."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.collections import PolyCollection
from shapely.geometry import shape


HERE=Path(__file__).resolve().parent
PROGRAM=HERE.parent
V02=PROGRAM.parent
PALETTE=("#915b30","#2f7679","#66618b","#2e666c")
OFFSETS={"000129":(-108,-91),"000004":(-132,37),"000091":(103,-60),"000010":(91,33),
         "000002":(110,16),"000009":(-125,60),"000136":(-116,-47),"000139":(115,-54),
         "000038":(-142,35),"000051":(114,-51),"000068":(-132,-47),"000271":(113,-42),
         "000012":(-119,56),"000052":(118,20),"000106":(115,-49),"000114":(99,-51),
         "000011":(101,37),"000070":(103,-61),"000135":(-116,-28),"000270":(112,-26),
         "000037":(-125,34),"000122":(128,-42),"000220":(-125,-18),"000294":(110,47)}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rings(geometry):
    if geometry.geom_type=="Polygon":
        yield np.asarray(geometry.exterior.coords)
    elif geometry.geom_type=="MultiPolygon":
        for poly in geometry.geoms:
            yield np.asarray(poly.exterior.coords)


def create(output, batch):
    path=Path("C:/Windows/Fonts/msyh.ttc")
    if path.exists():
        font_manager.fontManager.addfont(str(path))
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=path).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    baseline=read(V02/"M2-全校园体量/校内空间数据.json")
    parts=read(PROGRAM/"全校建筑推进台账.json")["parts"]
    index={row["part_id"]:row for row in parts if row.get("batch")==batch}
    if not index:
        raise ValueError(f"未找到批次 {batch}")
    selected=set(index)
    targets=[shape(row["shape"]) for row in baseline["mass_outlines"] if row["part_id"] in selected]
    left, bottom = min(g.bounds[0] for g in targets), min(g.bounds[1] for g in targets)
    right, top = max(g.bounds[2] for g in targets), max(g.bounds[3] for g in targets)
    reach=max(640.,right-left+285,top-bottom+245)
    cx,cy=(left+right)/2,(bottom+top)/2
    bbox=(cx-reach*.5,cy-reach*.5,cx+reach*.5,cy+reach*.5)
    fig,ax=plt.subplots(figsize=(9.6,9.0),facecolor="#f7f6f0")
    fig.subplots_adjust(left=.085,right=.973,top=.860,bottom=.096)
    ax.set_facecolor("#f6f5ef")
    mass=[]
    marks=[]
    for row in baseline["mass_outlines"]:
        g=shape(row["shape"])
        suffix=row["part_id"].rsplit("-",1)[-1]
        if row["part_id"] not in selected:
            mass.extend(rings(g))
        else:
            marks.append((row,g,suffix))
    ax.add_collection(PolyCollection(mass,facecolor="#d6d4ca",edgecolor="#c7c5ba",linewidth=.34,zorder=3))
    for row in baseline["roads"]:
        g=shape(row["geometry_local"])
        seq=(g,) if g.geom_type=="LineString" else g.geoms
        for line in seq:
            xs,ys=np.asarray(line.coords).T
            ax.plot(xs,ys,color="#b9b8ad",linewidth=.47,zorder=1)
    for row in baseline["water"]:
        geo=next((row[key] for key in ("geometry_local","shape") if key in row),None)
        if geo:
            ax.add_collection(PolyCollection(list(rings(shape(geo))),facecolor="#dce7e6",edgecolor="#a3b6b6",linewidth=.5,zorder=2))
    for idx,(row,g,suffix) in enumerate(marks):
        center=g.centroid
        col=PALETTE[idx%len(PALETTE)]
        ax.add_collection(PolyCollection(list(rings(g)),facecolor=col,edgecolor="#223130",linewidth=.8,zorder=5))
        dx,dy=OFFSETS.get(suffix,((85 if idx%2 else -85), 40 if idx<2 else -40))
        registered=index[row["part_id"]]
        accepted=registered["state"]=="accepted_white_model"
        manifest=PROGRAM/registered["directory"]/"model.json"
        name=read(manifest).get("display_name",row["name"]) if manifest.is_file() else row["name"]
        ax.annotate(name+("\n白模已验收" if accepted else "\n本批制作点位"),xy=(center.x,center.y),
                    xytext=(center.x+dx,center.y+dy),ha="center",va="center",fontsize=10,color="#263334",
                    bbox={"boxstyle":"round,pad=.36","fc":"#fbfaf4","ec":col,"lw":.80},
                    arrowprops={"arrowstyle":"-","color":col,"lw":.95},zorder=8)
    ax.set_xlim(bbox[0],bbox[2]);ax.set_ylim(bbox[1],bbox[3]);ax.set_aspect("equal")
    ax.set_xlabel("V01 东向 X（m）",color="#4e5b5c")
    ax.set_ylabel("V01 北向 Y（m）",color="#4e5b5c")
    ax.set_axisbelow(True)
    ax.grid(color="#d9d8cf",alpha=.63,linewidth=.6)
    for edge in ax.spines.values():
        edge.set_color("#b3b8b1")
    ax.annotate("网格北",xy=(bbox[2]-55,bbox[3]-40),xytext=(bbox[2]-55,bbox[3]-98),ha="center",fontsize=10,
                arrowprops={"arrowstyle":"-|>","color":"#465457","lw":1.3},zorder=10)
    start,floor=bbox[2]-140,bbox[1]+52
    ax.plot((start,start+100),(floor,floor),color="#465457",lw=1.55,zorder=7)
    for x in (start,start+100):ax.plot((x,x),(floor-5,floor+5),color="#465457",lw=1.25,zorder=7)
    ax.text(start+50,floor-22,"100 m",ha="center",fontsize=9,color="#4e5b5c")
    fig.text(.086,.925,f"中山大学南校园 · 第 {int(batch)} 批白模位置",fontsize=23,weight="bold",color="#253435")
    fig.text(.087,.888,"定位采用冻结的 EPSG:32649 米制场景，绘出南校园局部。",fontsize=11,color="#516262")
    fig.savefig(output,dpi=173)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch",default="01")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    path=args.output or PROGRAM/("批次"+args.batch)/("首批楼栋位置.png" if args.batch=="01" else "本批楼栋位置.png")
    create(path,args.batch)

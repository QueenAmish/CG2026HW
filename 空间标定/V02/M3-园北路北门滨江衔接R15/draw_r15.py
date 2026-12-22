"""Publish the recorded route network and the local display profiles."""

import gzip
import json

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import matplotlib.pyplot as plt
import numpy as np
from pyproj import Transformer
from shapely.geometry import Polygon, box, mapping, shape
from shapely.ops import transform

from project_r15 import CITY,ORIGIN,PREVIEW,R09,REVIEW,ROADS,read,write
from plan_common import polygons


FONT=font_manager.FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
INK="#20383c"
BASE="#f4f2e9"
MOTOR="#7b4523"
LOCAL="#285d59"
WALK="#267869"
LOW="#4e4491"


def fill(ax,g,color,*,line=None,alpha=1,z=2):
    for p in polygons(g):
        ax.fill(*p.exterior.xy,fc=color,ec=line,lw=.60,alpha=alpha,zorder=z)


def plot(ax,geom,c,style="-",lw=1.2,z=5):
    if geom.is_empty:
        return
    if geom.geom_type=="LineString":
        ax.plot(*geom.xy,c=c,ls=style,lw=lw,zorder=z)
    elif hasattr(geom,"geoms"):
        for p in geom.geoms:
            plot(ax,p,c,style,lw,z)


def map_review():
    campus=read(REVIEW/"校园接续原地面.geojson")["features"]
    city=read(CITY/"市政分层道路.geojson")["features"]
    with gzip.open(ROADS/"道路裁接与铺边.json.gz","rt",encoding="utf-8") as f:
        routes=json.load(f)["route_profiles"]
    fig,ax=plt.subplots(figsize=(12.15,10.6),dpi=167)
    fig.patch.set_facecolor(BASE)
    ax.set_facecolor("#e7ece8")
    for r in campus:
        fill(ax,shape(r["geometry"]),"#e7e7da",line="#9ba39a",z=1)
    r14=Polygon([(141,323),(163,323),(163,274),(485,274),(485,389),(488,389),(499,500),
                 (380,518),(368,510),(367,434),(163,434),(163,391),(142,391)])
    fill(ax,r14,"#dfdfd1",line="#a2a292",alpha=.8,z=1)
    for f in city:
        role=f["properties"].get("role")
        if role is not None:
            colors={"箱涵投影，宽度参考历史工程记录":"#c7bfe1","地面显示层，已扣除上下层冲突范围":"#efebe0",
                    "OSM 林地参照可植区":"#b9cdad","滨江慢行道几何":"#a8c3a9"}
            if role in colors:
                fill(ax,shape(f["geometry"]),colors[role],line="#a4a7a0",alpha=.64,z=2)
            continue
        p=f["properties"]
        h=p["highway"]
        color=LOW if p["layer"]=="-1" else WALK if h in ("footway","cycleway") else MOTOR
        plot(ax,shape(f["geometry"]),color,"--" if p["layer"]=="-1" else "-",1.8 if h=="secondary" else 1.16)
    extents=box(-78,260,520,817)
    idx=read(R09/"冻结空间索引.json")
    for w in idx["water"]:
        g=shape(w["geometry_local"])
        if g.intersects(extents):
            fill(ax,g,"#9fbfc2",line="#466e73",alpha=.84,z=3)
    accepted={"000049","000277","000278","000287","000289"}
    for f in idx["mass_outlines"]:
        ge=shape(f["shape"])
        if ge.intersects(extents):
            fill(ax,ge,"#a5a18c" if f["part_id"][-6:] in accepted else "#d1d0c3",
                 line="#909189",alpha=.73,z=3)
    for row in routes:
        g=shape(row["center"])
        plot(ax,g,LOCAL if "车行" in row["label"] else WALK,lw=2.0)
        city.append({"type":"Feature","properties":{"role":"校内接续 "+row["label"],
                      "length_m":row["length_m"]},"geometry":row["center"]})
    labels=[("松园湖",272,367,(0,0)),("新体育馆",415,459,(0,0)),("地环大楼",211,455,(0,0)),
            ("R14 西接口",369.54,516.42,(15,11)),("园北路",275,527,(1,11)),
            ("北湖",157,558,(-16,0)),("逸仙路",186,565,(18,0)),("学人馆",103,582,(-11,0)),
            ("校门",181,646,(-18,12)),("北门牌坊",187.9,714.65,(16,-7)),
            ("滨江东路西向",13,654,(4,-14)),("滨江东路东向",347,657,(3,-17)),
            ("珠江与中大码头",157,777,(12,4))]
    for text,x,y,off in labels:
        ax.annotate(text,(x,y),xytext=off,textcoords="offset points",fontproperties=FONT,fontsize=9.2,
                    color=INK,ha="center",zorder=10,bbox=dict(boxstyle="round,pad=.23",fc="#f9f7ef",ec="none",alpha=.92))
    ax.scatter([369.54,178.69,181.45],[516.42,534.45,644.77],s=31,c="#21685a",edgecolor="#faf6e3",zorder=9)
    ax.annotate("北",(.945,.94),xycoords=ax.transAxes,ha="center",color=INK,fontproperties=FONT)
    ax.annotate("",(.945,.94),(.945,.897),xycoords=ax.transAxes,arrowprops=dict(arrowstyle="-|>",color=INK))
    ax.plot([-49,1],[281,281],c=INK,lw=2.)
    ax.text(-24,288,"50 米",ha="center",fontproperties=FONT,fontsize=8.7,color=INK)
    ax.set_aspect("equal")
    ax.set_xlim(-83,529)
    ax.set_ylim(261,820)
    ax.set_xlabel("V01 东向 X（米）",fontproperties=FONT)
    ax.set_ylabel("V01 北向 Y（米）",fontproperties=FONT)
    ax.grid(alpha=.15)
    handles=[Line2D([],[],color=LOCAL,lw=2,label="校园道路"),
             Line2D([],[],color=WALK,lw=2,label="步道与滨江慢行"),
             Line2D([],[],color=MOTOR,lw=2,label="城市车行与进入支路"),
             Line2D([],[],color=LOW,lw=2,ls="--",label="覆盖段的下层路线"),
             Patch(fc="#a5a18c",label="本场景关键既有模型")]
    fig.legend(handles=handles,bbox_to_anchor=(.53,.054),loc="center",ncol=3,prop=FONT,frameon=False)
    fig.text(.098,.945,"从松园湖走到北门滨江",fontproperties=FONT,fontsize=27,color=INK)
    fig.text(.10,.913,"校园石铺、地面公共空间与滨江东路的标高分层",fontproperties=FONT,fontsize=11,color=INK)
    fig.subplots_adjust(top=.887,bottom=.121,left=.101,right=.959)
    fig.savefig(PREVIEW/"道路与滨江分层总图.png",facecolor=fig.get_facecolor(),bbox_inches="tight")
    plt.close(fig)
    transform_wgs=Transformer.from_crs(32649,4326,always_xy=True)
    for f in city:
        g=shape(f["geometry"])
        f["geometry"]=mapping(transform(lambda x,y:transform_wgs.transform(np.asarray(x)+ORIGIN[0],
                                                                            np.asarray(y)+ORIGIN[1]),g))
    write(REVIEW/"R15校园及市政分层路网.geojson",{"type":"FeatureCollection","features":city})


def profile_review():
    row=read(CITY/"市政道路装配.json")
    qa=read(REVIEW/"白模保存件验收.json")["grade_separation"]
    fig,ax=plt.subplots(figsize=(12,5.2),dpi=169)
    fig.patch.set_facecolor(BASE)
    ax.set_facecolor("#eeeee4")
    east=np.asarray(row["carriage_route"]["east"])
    west=np.asarray(row["carriage_route"]["west"])[::-1]
    slow=np.asarray(row["slow_stations"])
    roof=np.asarray(row["roof_stations"])
    ax.fill_between(roof[:,0],roof[:,2]-.5,roof[:,2],color="#b4b0a0",alpha=.9,label="箱涵盖板")
    ax.plot(east[:,0],east[:,2],c=MOTOR,lw=2.4,label="东向机动车道")
    ax.plot(west[:,0],west[:,2],c="#a96651",lw=1.35,ls="--",label="西向机动车道")
    ax.plot(slow[:,0],slow[:,2],c=WALK,lw=2,label="并行慢行坡道")
    for x,tag in ((row["mouth_west"]["x_m"],"西洞口"),(row["mouth_east"]["x_m"],"东洞口")):
        ax.axvline(x,ls=":",color=INK,lw=1)
        ax.text(x,3.77,tag,ha="center",color=INK,fontproperties=FONT)
    ax.set_xlabel("V01 东向 X（米）",fontproperties=FONT)
    ax.set_ylabel("场景显示高程（米）",fontproperties=FONT)
    ax.set_xlim((-68,412))
    ax.set_ylim((-5.0,4.5))
    ax.grid(alpha=.22)
    fig.legend(bbox_to_anchor=(.52,.074),loc="center",ncol=4,prop=FONT,frameon=False)
    fig.text(.10,.94,"滨江东路的下穿和上盖",fontproperties=FONT,fontsize=24,color=INK)
    fig.text(.10,.887,f"保存版布设检查中，广场与机动车行面相差 {min(qa['vertical_separation_m']):.2f}–{max(qa['vertical_separation_m']):.2f} 米",
             fontproperties=FONT,fontsize=10.5,color=INK)
    fig.subplots_adjust(top=.83,bottom=.23,left=.10,right=.96)
    fig.savefig(PREVIEW/"滨江东路与慢行下穿纵断.png",facecolor=fig.get_facecolor(),bbox_inches="tight")
    plt.close(fig)


if __name__=="__main__":
    map_review()
    profile_review()

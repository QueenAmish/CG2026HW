"""Read the accepted survey inputs and draw the Guanghan Hall evidence diagrams."""

import gzip
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from pyproj import Transformer
from shapely.affinity import affine_transform
from shapely.geometry import box, shape

HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
sys.path.insert(0,str(V02/"M2-B3-B1"))
from terrain_surface import HeightField

FONT=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
BG="#f7f6ee"
INK="#284342"
ADD="#447f72"
ROOF="#9b784e"
SITE="#727d4b"
SRC="#a55f4a"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def outline(ax,g,**style):
    points=np.array(g.exterior.coords)
    return ax.plot(points[:,0],points[:,1],**style)[0]


def fill(ax,g,tone,alpha=.23):
    points=np.array(g.exterior.coords)
    ax.fill(points[:,0],points[:,1],facecolor=tone,edgecolor="none",alpha=alpha)


def text(ax,x,y,s,**opts):
    ax.text(x,y,s,fontproperties=FONT,color=INK,**opts)


def setup(ax,label):
    ax.set_title(label,fontproperties=FONT,fontsize=14.6,color=INK,loc="left",pad=10)
    ax.set_facecolor(BG)
    ax.grid(lw=.56,color="#dde0d4")
    ax.set_axisbelow(True)
    for key in ax.spines:
        ax.spines[key].set_color("#aab6a8")
    for item in ax.get_xticklabels()+ax.get_yticklabels():
        item.set_fontproperties(FONT)
    ax.tick_params(colors=INK,labelsize=9.2)


def diagram(plan,manifest,samples,roads,local):
    h=manifest["horizontal_candidate_m"]
    z=manifest["vertical_candidate_m"]
    fig=plt.figure(figsize=(16.2,8.8),facecolor=BG)
    grid=fig.add_gridspec(2,2,left=.068,right=.963,bottom=.123,top=.808,width_ratios=(1.1,1.),hspace=.41,wspace=.20)
    a=fig.add_subplot(grid[:,0])
    b=fig.add_subplot(grid[0,1])
    c=fig.add_subplot(grid[1,1])
    fig.text(.063,.928,"广寒宫 · 冻结轮廓、临湖主入口与标高候选",fontproperties=FONT,fontsize=24.5,
             color=INK,fontweight="bold")
    fig.text(.064,.861,"东南区 210 栋　／　新女学　／　保持 V01 米制平面与原点",fontproperties=FONT,fontsize=12.9,color=INK)
    setup(a,"平面叠合与现场道路")
    body=box(*h["body_wall_bounds"])
    eaves=box(*h["lower_eave_bounds"])
    stairs=box(*h["north_stair_bounds"])
    terrace=box(*h["north_terrace_bounds"])
    fill(a,body,ADD,.31)
    outline(a,body,color=ADD,lw=2.1,label="显示墙身候选")
    outline(a,plan,color=SRC,lw=2.,ls=(0,(5,3)),label="R001 冻结轮廓")
    outline(a,eaves,color=ROOF,lw=1.5,ls=(0,(1.5,2.8)),label="外檐投影候选")
    for p in (stairs,terrace,box(*h["east_porch_bounds"]),box(*h["west_porch_bounds"])):
        fill(a,p,ROOF,.19)
        outline(a,p,color=ROOF,lw=1.)
    for data in roads:
        pp=np.array(local(shape(data["geometry_local"])).coords)
        a.plot(pp[:,0],pp[:,1],color=SITE,lw=1.6)
        if data["osm_id"]=="way/638998129":
            a.scatter([pp[-1,0]],[pp[-1,1]],marker=".",s=41,color=SITE,zorder=5)
            pt=pp[-1]
            a.plot([pt[0],0.],[pt[1],h["north_stair_bounds"][3]],color=SITE,lw=1.2,ls="--")
            text(a,pt[0]+.78,pt[1]+2.5,"前庭步路末点",fontsize=10.2)
    a.plot([0,0],[-19,25],color=INK,lw=.9,ls=":")
    a.annotate("",xy=(29,28),xytext=(29,20.2),arrowprops={"arrowstyle":"-|>","lw":1.5,"color":INK})
    text(a,29,28.4,"北／园东湖",ha="center",fontsize=10.7)
    for x,y,s in ((-5.,8.12,"北平台"),(-2.6,11.28,"中轴石阶"),(20.65,-3.78,"东门楼"),(-25.85,-3.78,"西门楼"),
                  (-8.2,-4.67,"主楼"),(35.2,4.55,"东侧道路")):
        text(a,x,y,s,fontsize=10)
    a.plot([-24,-14],[-22,-22],color=INK,lw=2)
    text(a,-19,-21.48,"10 m",ha="center",fontsize=9)
    a.set_aspect("equal",adjustable="box")
    a.set_xlim(-30.,46.)
    a.set_ylim(-26.,32.)
    a.set_xlabel("u，建筑东西轴（m）",fontproperties=FONT)
    a.set_ylabel("v，建筑南北轴（m）",fontproperties=FONT)
    a.legend(loc="upper left",frameon=False,prop=FONT,fontsize=8.9)

    setup(b,"沿北门中轴剖视")
    for tag,lo,hi in (("B1",-7.03,6.57),("L1",-7.03,6.57),("L2",-7.03,6.57),("L3",-6.42,5.88)):
        level=z[tag]
        height={"B1":z["L1"]-level,"L1":z["L2"]-level,"L2":z["L3"]-level,"L3":z["upper_eave"]-level}[tag]
        b.add_patch(Rectangle((lo,level),hi-lo,height,facecolor="#d2dfd5",edgecolor=ADD,lw=.8))
        text(b,lo+.3,level+.337,f"{tag}  {level:.2f} m",fontsize=9.2)
    b.fill([-7.43,0.,7.54],[30.12,34.64,30.12],facecolor="#dfd3b6",edgecolor=ROOF,lw=1.25)
    b.plot([-7.88,7.94],[z["lower_eave"]]*2,color=ROOF,lw=2.)
    b.axhline(26.00552665,color=SRC,ls=(0,(4,3)),lw=1.2)
    text(b,8.40,26.26,"旧试显平顶 26.01",fontsize=9.5)
    text(b,.52,34.21,"候选主脊 34.64",fontsize=9.5)
    b.plot([r["axis_m"] for r in samples["north_south"]],[r["z_m"] for r in samples["north_south"]],color=SITE,lw=1.2)
    b.set_xlim(-13.5,23.2)
    b.set_ylim(14,35.55)
    b.set_ylabel("显示高程（m）",fontproperties=FONT)

    setup(c,"北台阶、铺地和现有显示地形")
    profile=samples["north_south"]
    c.plot([q["axis_m"] for q in profile],[q["z_m"] for q in profile],color=SITE,lw=1.8,label="现地形采样")
    zs=np.linspace(z["L1"],samples["stair_toe_display_z_m"],h["north_main_stair_risers_candidate"]+1)
    steps=np.linspace(h["north_stair_bounds"][1],h["north_stair_bounds"][3],len(zs))
    c.step([h["body_wall_bounds"][3],*steps],[z["L1"],*zs],where="post",color=ADD,lw=2.1,label="首层平台及台阶候选")
    c.axvline(h["body_wall_bounds"][3],color=INK,lw=.8,ls=":")
    c.set_xlim(5.,23.2)
    c.set_ylim(15.8,19.12)
    c.set_xlabel("v，向北为正（m）",fontproperties=FONT)
    c.set_ylabel("显示高程（m）",fontproperties=FONT)
    c.legend(loc="upper right",frameon=False,prop=FONT)
    text(c,14.63,16.845,"保留庭地坡形",fontsize=9.5)
    fig.text(.067,.048,"剖面为开工评审候选。屋檐、台基、坡度对应来源另见资料与建模依据。高程只在项目显示口径下比较。",
             fontproperties=FONT,fontsize=10.3,color=INK)
    fig.savefig(HERE/"平面及高程对照.png",dpi=151,facecolor=BG)


def room_scheme(spec):
    fig,axes=plt.subplots(3,2,figsize=(14.6,9.9),facecolor=BG)
    fig.suptitle("广寒宫分层空间设计草图",fontproperties=FONT,color=INK,fontweight="bold",fontsize=22,y=.959)
    cards=np.asarray(axes).ravel()
    tone={"dorm":"#bed4c3","public":"#d9caa9","circulation":"#d3dddf","service":"#e7c5b8","roof":"#ded0bd"}

    def area(ax,b,c,title=None):
        x,y,bx,by=b
        ax.add_patch(Rectangle((x,y),bx-x,by-y,facecolor=tone[c],edgecolor="#66776b",lw=.68))
        if title:
            text(ax,(x+bx)/2.,(y+by)/2.,title,ha="center",va="center",fontsize=8.6)

    titles={"B1":"历史基座","L1":"北门和住宿","L2":"东廊与住宿","L3":"内收住宿层","A1":"大屋顶检修"}
    for ax,(level,title) in zip(cards[:5],titles.items(),strict=True):
        z=spec["vertical_candidate_m"][level]
        setup(ax,level+"　"+title+"　"+f"{z:.2f} m")
        ax.set_xlim(-22.8,23.)
        ax.set_ylim(-9,10.)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_frame_on(False)
        area(ax,(-20.3,-7.,20.3,6.55),"circulation")
        if level=="B1":
            for bounds,nam in (((-20,1.25,-2.6,6.22),"旧厨房"),
                               ((-20,-6.7,-10.34,-1.23),"洗消"),
                               ((-10,-6.7,-2.6,-1.23),"备餐与布草"),
                               ((2.6,-6.7,10.06,-1.23),"设备"),
                               ((10.4,-6.7,20.,-1.23),"储藏")):
                area(ax,bounds,"service",nam)
            area(ax,(2.6,1.25,20.,6.22),"public","原膳堂候选")
            area(ax,(-2.25,-6.65,2.28,-1.08),"public","主梯")
            text(ax,0.,0.03,"基座交通",fontsize=8.6,ha="center",va="center")
        elif level=="A1":
            area(ax,(-19.8,-6.58,19.8,6.52),"roof")
            area(ax,(-18.3,-1.08,18.3,1.08),"circulation","檩梁间检修通道")
            for x in (-16,-10.6,-5.3,5.3,10.6,16):
                ax.plot([x,x],[-5.9,5.9],color=ROOF,lw=.72)
            for x in (-12.67,9.57):
                area(ax,(x-1.,2.22,x+1.,4.4),"service","设备")
            area(ax,(-2.28,-6.45,2.24,-1.08),"public","主梯")
        else:
            shrink=level=="L3"
            edge=-6.37 if shrink else -6.85
            land=5.9 if shrink else 6.4
            left,right=(-19.58,19.59) if shrink else (-20.11,20.13)
            west=-15.63 if shrink else -15.96
            area(ax,(left,-1.18,right,1.18),"circulation","南北双列共用走廊")
            area(ax,(left,1.23,west,land),"service","公浴")
            area(ax,(left,edge,west,-1.23),"service","公厕")
            area(ax,(-2.32,1.23,2.32,land),"public","前堂" if level=="L1" else "共享")
            area(ax,(-2.32,edge,2.32,-1.23),"public","楼梯")
            if level=="L1":
                area(ax,(-4.2,land,4.2,9.0),"circulation","北门")
            elif level=="L2":
                area(ax,(right,edge+1,22.23,land-.32),"circulation")
                text(ax,21.16,-.1,"东廊",rotation=90,ha="center",fontsize=7.5)
            mix=spec["typical_dorm"]["illustrative_bed_mix"][level]
            rooms=np.concatenate((np.linspace(west,-2.32,5),np.linspace(2.32,right,5)))
            spans=[(a,b) for i,(a,b) in enumerate(zip(rooms[:-1],rooms[1:],strict=True)) if i!=4]
            for (a,b),n,s in zip(spans,mix["north"],mix["south"],strict=True):
                area(ax,(a,1.23,b,land),"dorm",str(n))
                area(ax,(a,edge,b,-1.23),"dorm",str(s))
    ax=cards[5]
    ax.axis("off")
    notes=["数字为建议的每房床位，现有楼栋的房号和占用分配待核。",
           "斜脊与屋架按历史与现状轮廓复原。A1 只作检修层。",
           "每房有实体组合床、桌柜、椅、书架、风扇与可走路线。",
           "B1 为历史膳堂、厨房及后勤候选。现状室内资料待核。"]
    for i,line in enumerate(notes):
        text(ax,.025,.80-i*.202,line,transform=ax.transAxes,fontsize=11.7)
    fig.subplots_adjust(left=.063,right=.963,top=.89,bottom=.057,wspace=.10,hspace=.14)
    fig.savefig(HERE/"分层空间草图.png",dpi=155,facecolor=BG)


def main():
    manifest=read(HERE/"空间方案.json")
    campus=read(HERE/"campus_input.json")
    original=shape(campus["frozen_plan"])
    origin=np.array((original.centroid.x,original.centroid.y))
    x,y=list(original.exterior.coords)[:2]
    east=np.array(y)-x
    east/=np.linalg.norm(east)
    north=np.array((-east[1],east[0]))
    matrix=[*east,*north,float(-origin@east),float(-origin@north)]
    local=lambda g:affine_transform(g,matrix)
    to_world=lambda a,b:origin+a*east+b*north
    plan=local(original)
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
        terrain=json.load(f)
    surface=HeightField(np.array(terrain["vertices"]),[],terrain["faces"],{})
    h=manifest["horizontal_candidate_m"]
    body=box(*h["body_wall_bounds"])
    eave=box(*h["lower_eave_bounds"])
    site=[]
    for a,b in ((0,h["north_stair_bounds"][3]),(0,9.66),(-20.45,6.8),(20.45,6.8),
                (-20.47,-7.21),(20.47,-7.21),(-26.34,0),(26.34,0),(0,15.63),(0,25.)):
        w=to_world(a,b)
        site.append({"u_m":a,"v_m":b,"campus_xy_m":[float(q) for q in w],
                     "z_m":surface.z_mapping(w)[0]})
    stations={
        "north_south":[{"axis_m":float(v),"z_m":surface.z_mapping(to_world(0,v))[0]} for v in np.linspace(-28.6,33.5,149)],
        "east_west":[{"axis_m":float(u),"z_m":surface.z_mapping(to_world(u,0))[0]} for u in np.linspace(-36,37,149)],
        "stair_toe_display_z_m":site[0]["z_m"]}
    reg=V02/"M2-B1/building_registry_b1_1_draft.sqlite"
    matched=V02/"M2审查/osm_gba_matches_v01.json"
    with sqlite3.connect(reg.as_uri()+"?mode=ro",uri=True) as db:
        db.row_factory=sqlite3.Row
        row=db.execute("SELECT * FROM height_evidence WHERE evidence_id=?",(campus["height_evidence_ids"][0],)).fetchone()
        props=db.execute("SELECT properties_json FROM source_records WHERE source_record_id=?",
                    ("SRC/gba_v01/osm/301319518",)).fetchone()
    zref=campus["coordinates"]["origin_v01"]
    geographical=Transformer.from_crs(32649,4326,always_xy=True).transform(
        origin[0]+zref["easting_m"],origin[1]+zref["northing_m"])
    record={"state":"review_candidate","part_id":campus["part_id"],"geometry_revision":campus["geometry_revision"],
       "origin_xy":origin.tolist(),"local_east":east.tolist(),"local_north":north.tolist(),
       "local_north_grid_bearing_deg":float(np.degrees(np.arctan2(north[0],north[1]))),
       "origin_wgs84_lon_lat":list(geographical),
       "frozen_plan_utm_local_bounds_m":list(plan.bounds),"frozen_plan_area_m2":plan.area,
       "existing_gba_preview_height_m":campus["nominal_relative_display_height_m"],
       "existing_gba_preview_base_m":campus["display_ground_contact_range_m"][0],
       "existing_gba_preview_roof_m":campus["display_roof_z_m"],
       "model_variance_gba_source":json.loads(props[0]).get("model_variance"),"height_evidence":dict(row),
       "candidate_wall_area_m2":body.area,"candidate_wall_iou_to_r001":body.intersection(plan).area/body.union(plan).area,
       "candidate_eave_area_m2":eave.area,"candidate_eave_iou_to_r001":eave.intersection(plan).area/eave.union(plan).area,
       "site_checks_samples":site,"profiles":stations,
       "way_638998129_front_endpoint_building_local_m":
          list(local(shape(next(i for i in campus["nearby_roads"] if i["osm_id"]=="way/638998129")["geometry_local"])).coords[-1]),
       "input_sha256":{file.name:sha(file) for file in (HERE/"campus_input.json",HERE/"terrain_input.json.gz",reg,matched)}}
    (HERE/"取证计算.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    diagram(plan,manifest,stations,campus["nearby_roads"],local)
    room_scheme(manifest)
    print(json.dumps({k:v for k,v in record.items() if k!="profiles"},ensure_ascii=False))


if __name__=="__main__":
    main()

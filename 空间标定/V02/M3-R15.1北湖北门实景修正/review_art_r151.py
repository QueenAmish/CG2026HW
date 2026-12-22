"""Create same-camera comparisons, a crown plan, and the private visual evidence board."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
from matplotlib.collections import PatchCollection
from matplotlib.patches import Ellipse
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
from shapely.geometry import shape

from plan_r151 import ZONES
from project_r151 import ART, BASE_SHA, CHECK, EXTENT, PREVIEW, R09, R15, WORK, digest, read


FONT_PATH=Path("C:/Windows/Fonts/msyh.ttc")
FONT_BOLD=Path("C:/Windows/Fonts/msyhbd.ttc")
PAPER="#f3f1e9"
INK="#1b3a35"
MUTED="#4f6159"
BORDER="#dad9cf"
VIEWS={
    "N01":"松园湖至滨江接续",
    "N04":"北湖转入广场",
    "N10":"学人馆与北湖",
    "N08":"北门及公路正射",
    "N05":"江侧北门石坊",
    "N09":"临江人眼视线",
    "P01":"北湖东岸朝学人馆",
    "P02":"北湖长轴朝北门",
}
NOTES={
    "N01":"相机与原版一致。北湖、园北路、北门与滨江四段可分别判断树冠密度。",
    "N04":"广场中轴和牌坊门洞可辨，两侧为有遮荫的种植区和低矮花植。",
    "N10":"入口灰石及细粒铺装、湖侧植物床与建筑勒脚分别可见。",
    "N08":"保留引道、下穿层和广场的原几何。铺装与种植边界按航片判读。",
    "N05":"牌坊集散面与门洞保留开敞，树冠集中在两侧和后景。",
    "N09":"江侧步道连续，近侧地面的开放空间和树阵可以同时观察。",
    "P01":"湖侧以高干羽状棕榈、低草灌和独立石岸缘形成不同层次。",
    "P02":"沿北湖长轴可检查两侧棕榈列、较低林下植物和远端牌坊。",
}


def font(size,bold=False):
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_PATH),size)


def opened(path):
    with Image.open(path) as f:
        return f.convert("RGB")


def find_pair(key,after_checks,old_added):
    name=key+"_"+VIEWS[key]+".png"
    after=PREVIEW/"修订后"/name
    meta=after_checks["views"][key]
    assert digest(after)==meta["sha256"]
    if key.startswith("P"):
        before=PREVIEW/"修订前补拍"/name
        assert digest(before)==old_added["views"][key]["sha256"]
        assert np.allclose(meta["saved_world_matrix"],old_added["views"][key]["saved_world_matrix"])
    else:
        before=R15/"预览/精修"/name
        saved=read(before.parent/"保存件出图记录.json")
        assert BASE_SHA==saved["source"] and digest(before)==saved["shots"][name]["sha256"]
    return before,after


def board(path,title,sub,rows,labels=("R15 原版","R15.1 保存件"),width=1720):
    left=39
    gap=19
    tile=(width-2*left-gap)//2
    heights=[]
    for _,_,a,b in rows:
        aa,bb=opened(a),opened(b)
        heights.append(round(tile*max(aa.height/aa.width,bb.height/bb.width)))
    surface=Image.new("RGB",(width,158+sum(h+103 for h in heights)),PAPER)
    draw=ImageDraw.Draw(surface)
    draw.text((left,24),title,fill=INK,font=font(41,True))
    draw.text((left,84),sub,fill=MUTED,font=font(23))
    draw.line((left,127,width-left,127),fill=BORDER,width=2)
    y=149
    for (caption,note,a,b),h in zip(rows,heights,strict=True):
        draw.text((left,y),caption,fill=INK,font=font(25,True))
        for index,(src,label) in enumerate(zip((a,b),labels,strict=True)):
            x=left+index*(tile+gap)
            old=opened(src)
            thumb=ImageOps.contain(old,(tile,h),Image.Resampling.LANCZOS)
            draw.text((x,y+36),label,fill=MUTED,font=font(19))
            draw.rectangle((x,y+68,x+tile-1,y+68+h-1),fill="#deded7")
            surface.paste(thumb,(x+(tile-thumb.width)//2,y+68+(h-thumb.height)//2))
        draw.text((left,y+h+74),note,fill=MUTED,font=font(18))
        y+=h+103
    surface.save(path,quality=93,subsampling=0,optimize=True)


def fill(ax,geom,**kwargs):
    if geom.geom_type=="Polygon":
        x,y=geom.exterior.xy
        ax.fill(x,y,**kwargs)
    elif hasattr(geom,"geoms"):
        for g in geom.geoms:
            fill(ax,g,**kwargs)


def crown_map(data):
    font_manager.fontManager.addfont(str(FONT_PATH))
    matplotlib.rcParams["font.family"]=font_manager.FontProperties(fname=str(FONT_PATH)).get_name()
    matplotlib.rcParams["axes.unicode_minus"]=False
    records=read(WORK/"R15真实表面索引.json")
    reference=read(R09/"冻结空间索引.json")
    revisions=read(ART/"北湖北门地表与冠群.geojson")["features"]
    lake=shape(next(f["geometry"] for f in revisions if f["properties"]["id"]=="R15实际显示北湖边缘"))
    old=[(t["xyz_m"][:2],t["radius_m"]*2,t["radius_m"]*2,0.) for t in records["trees"]]
    trees=data["landscape"]["trees"]
    styles=[("#6c886b","#2b6444"),("#8d9b69","#47714c"),("#628966","#2c5e54"),("#77a096","#396962")]
    fig,axs=plt.subplots(1,2,figsize=(16,8.3),dpi=155,facecolor=PAPER,layout="constrained")
    for i,ax in enumerate(axs):
        ax.set_facecolor("#e5e7d9")
        for w in reference["water"]:
            fill(ax,shape(w["geometry_local"]),color="#90b7b3",zorder=3)
        for g in reference["mass_outlines"]:
            fill(ax,shape(g["shape"]),color="#b8b5aa",zorder=2)
        for f in revisions:
            p=f["properties"]
            shape0=shape(f["geometry"])
            if p.get("display_class"):
                colors={1:"#a7b885",2:"#a0aa83",3:"#ccc6b3"}
                if i==1:
                    fill(ax,shape0,color=colors[p["display_class"]],alpha=.7,zorder=1)
        if i==0:
            disks=[Ellipse(xy,w,h,angle=a) for xy,w,h,a in old]
            ax.add_collection(PatchCollection(disks,facecolor="#2d7754",edgecolor="#356947",linewidth=.25,alpha=.57,zorder=7))
        else:
            for zone,(tint,edge) in zip(ZONES,styles,strict=True):
                disks=[]
                palms=[]
                for t in trees:
                    if t["zone"]!=zone:
                        continue
                    xy=t["xy"]
                    w,h=np.asarray(t["radii_m"])*2
                    if t["habit"]=="palm":
                        palms.append(xy)
                    disks.append(Ellipse(xy,w,h,angle=t["bearing_deg"]))
                ax.add_collection(PatchCollection(disks,facecolor=tint,edgecolor=edge,linewidth=.35,alpha=.58,zorder=5))
                if palms:
                    xy=np.asarray(palms)
                    ax.scatter(xy[:,0],xy[:,1],s=8,c="#395636",zorder=8,marker="+")
            for clone in records["trees"]:
                if clone["id"] not in data["landscape"]["superseded_r15_root_ids"]:
                    xy=clone["xyz_m"][:2]
                    ax.add_patch(Ellipse(xy,clone["radius_m"]*2,clone["radius_m"]*2,color="#507e61",alpha=.55,zorder=6))
        for water in ([lake] if lake.geom_type=="Polygon" else lake.geoms):
            lx,ly=water.exterior.xy
            ax.plot(lx,ly,linestyle="--",color="#417879",lw=.8,zorder=4)
        ax.annotate("北门牌坊",xy=(185,720),xytext=(175,746),fontsize=10,color=INK,
                    ha="center",arrowprops={"arrowstyle":"-","color":INK,"lw":.7})
        ax.text(156.,549.,"北湖",fontsize=9,color=INK,ha="center")
        ax.text(91.,576.,"学人馆",fontsize=9,color=INK,ha="center")
        ax.text(291.,512.,"园北路",fontsize=9,color=INK,ha="center",zorder=9)
        ax.text(-57.,725.,"↑ 北",fontsize=11,color=INK)
        ax.plot([-53,-3],[440,440],color=INK,lw=1.5)
        ax.text(-28,444,"50 m",color=INK,ha="center")
        ax.set(xlim=(EXTENT[0],EXTENT[2]),ylim=(EXTENT[1],761),aspect="equal",
               xlabel="V01 东向米制坐标",ylabel="V01 北向米制坐标" if i==0 else "")
        ax.grid(color="#fbfbf4",alpha=.6,linewidth=.6,zorder=0)
        ax.set_title(("原 R15 冠幅","R15.1 保存场景布置")[i],color=INK,fontsize=17,pad=14)
    fig.suptitle("北湖、北门与滨江树冠分布",x=.04,ha="left",color=INK,fontsize=26)
    fig.supxlabel("椭圆为三维显示冠幅参数，十字为高干棕榈，蓝绿色虚线为北湖显示水面边缘。",color=MUTED,fontsize=12)
    fig.savefig(PREVIEW/"树冠分布修订图.png",facecolor=PAPER)
    plt.close(fig)


def run():
    current=read(CHECK/"R15.1装配记录.json")
    newer=read(PREVIEW/"修订后/出图指纹与相机.json")
    added=read(PREVIEW/"修订前补拍/出图指纹与相机.json")
    assert current["scene_sha256"]==newer["saved_source_sha256"] and added["saved_source_sha256"]==BASE_SHA
    pairs={k:find_pair(k,newer,added) for k in VIEWS}
    def rows(ids):
        return [(VIEWS[k],NOTES[k],*pairs[k]) for k in ids]
    board(PREVIEW/"01_全区与正射对照.jpg","R15.1 北湖与北门实景修订",
          "整区与北门同机位 · 校园、水岸和道路保持统一空间坐标",rows(("N01","N08")))
    board(PREVIEW/"02_北湖与学人馆近景.jpg","北湖两岸与学人馆入口",
          "比较连续树列、林下层次、灰石铺地和水边收口",rows(("P02","P01","N10")))
    board(PREVIEW/"03_牌坊与滨江近景.jpg","从校内走到珠江边",
          "比较牌坊中轴、广场种植带、开敞集散面与江侧树荫",rows(("N04","N05","N09")))
    crown_map(current)
    source=WORK/"影像/管院校园风光_北门与北湖.jpg"
    if source.is_file():
        check=WORK/"影像/北湖校方原照与修订同向.jpg"
        board(check,"北湖两岸棕榈 · 校方原照对照",
              "用相同地物确定视向，机位高度、光照与焦距为近似匹配。",
              [("从北湖南端看向北门",
                "两侧连续高干羽状棕榈，树下有矮棕榈和绿篱，远端保留牌坊的开敞轴线。",
                source,pairs["P02"][1])],labels=("中山大学管理学院实景","R15.1 同方向保存件"))
    print("comparison boards complete",len(pairs))


if __name__=="__main__":
    run()

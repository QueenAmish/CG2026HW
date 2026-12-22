"""Create a north-up mosaic and a linked-asset/ground-source index for the whole campus."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import box,shape


ROOT=Path(__file__).resolve().parent
FONT=Path("C:/Windows/Fonts/msyh.ttc")
TEXT="#243533"
PAPER="#f3f1e8"
OUT=ROOT/"预览"


def load(path):
    op=gzip.open if path.suffix==".gz" else open
    with op(path,"rt",encoding="utf-8-sig") as stream:
        return json.load(stream)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def poly(shape_):
    if shape_.geom_type=="Polygon":
        if not shape_.is_empty:
            yield shape_
    else:
        for member in getattr(shape_,"geoms",[]):
            yield from poly(member)


def fill(ax,p,color,edge="none",line=.6):
    for piece in poly(p):
        ax.fill(*piece.exterior.xy,color=color,edgecolor=edge,linewidth=line)
        for hole in piece.interiors:
            ax.fill(*hole.xy,color=PAPER,edgecolor=edge,linewidth=line)


def source_map(feature,geo,manifest):
    font_manager.fontManager.addfont(str(FONT))
    font=font_manager.FontProperties(fname=str(FONT)).get_name()
    plt.rcParams.update({"font.family":font,"axes.unicode_minus":False,"font.size":9,
                         "figure.facecolor":PAPER,"axes.facecolor":PAPER,"text.color":TEXT,
                         "axes.labelcolor":TEXT,"xtick.color":TEXT,"ytick.color":TEXT})
    fig,axes=plt.subplots(figsize=(15.6,11.6))
    fig.subplots_adjust(left=.085,right=.94,top=.86,bottom=.17)
    fig.text(.088,.956,"中山大学南校园 · 全校园环境索引",fontsize=22,weight="bold")
    fig.text(.088,.912,"V01 米制世界坐标  |  校道铺装、水面、开放空间和当前建筑装配",fontsize=11.5)
    full=shape(feature["scope"])
    fill(axes,full,"#e7e8d9","#7c8b76",1.25)
    for row in geo["open_areas"]:
        g=shape(row["geometry_local"])
        if row["kind"] in {"pitch","track","stadium","swimming_pool"}:
            fill(axes,g,"#bec6a3")
        if row["kind"]=="square":
            fill(axes,g,"#c9b892")
    ids={r["id"]:r for r in feature["water"]}
    for row in geo["water"]:
        shp=shape(row["geometry_local"])
        fill(axes,shp,"#c1dae2","#6893a3",.9)
        show=ids[row["osm_id"]]
        if "water_outline_display" in show:
            fill(axes,shape(show["water_outline_display"]),"#87adbc")
        if row["name"]:
            axes.text(shp.centroid.x,shp.centroid.y,row["name"],ha="center",va="center",fontsize=8.)
    for row in geo["roads"]:
        shp=shape(row["geometry_local"])
        paths=[shp] if shp.geom_type=="LineString" else shp.geoms
        for line in paths:
            axes.plot(*line.xy,c="#a39d83",linewidth=.82,alpha=.85)
    for entry in feature["roads"]:
        for finishes in entry["changed_segments"]:
            fill(axes,shape(finishes["shape"]),"#997556" if finishes["style"]=="granite" else "#778992")
    ids={row["part_id"] for row in manifest["detailed"]}
    for row in geo["mass_outlines"]:
        fill(axes,shape(row["shape"]),"#786b66" if row["part_id"] in ids else "#c0ada0")

    x0,y0,x1,y1=feature["integration_window"]
    surround=box(x0,y0,x1,y1)
    axes.plot(*surround.exterior.xy,c="#a44d3c",linewidth=1.65)
    axes.annotate("园东湖 R03",xy=((x0+x1)*.5,y0),xytext=(x0+115.,y0-172.),
                  arrowprops={"color":"#a44d3c","arrowstyle":"-","lw":1.25},fontsize=10.5,color="#953d31")
    for rec in feature.get("site_joins",[]):
        if rec["state"]=="independent_display_grade_transition":
            axes.scatter(*rec["xy_m"],s=40,marker="o",facecolor="white",edgecolor="#90694b")
    axes.annotate("北",(814,614),xytext=(814,520),ha="center",fontsize=10,
                  arrowprops={"arrowstyle":"-|>","lw":1.4,"color":TEXT})
    axes.plot([-791,-691],[-606,-606],color=TEXT,linewidth=2.8)
    axes.text(-741,-585,"100 m",ha="center",fontsize=9)
    axes.set(aspect="equal",xlim=(-855,854),ylim=(-665,661),xlabel="东向 X（m）",ylabel="北向 Y（m）")
    axes.grid(alpha=.15,lw=.4)
    legend=[Patch(color=c,label=n) for c,n in [
        ("#786b66","现有高精度白模"),("#c0ada0","现有建筑体量"),("#997556","资料约束的石材铺装"),
        ("#778992","资料约束的沥青与混凝土"),("#87adbc","显示水面"),("#bec6a3","运动空间")]]
    legend.append(Line2D([0],[0],color="#a44d3c",label="园东湖精修接入范围"))
    fig.legend(handles=legend,loc="lower center",bbox_to_anchor=(.502,.058),frameon=False,ncol=4)
    out=OUT/"全校园环境空间索引.png"
    fig.savefig(out,dpi=155)
    plt.close(fig)
    return out


def mosaic():
    frame_w,frame_h=675,690
    combined=Image.new("RGB",(frame_w*4,frame_h*3),"#e4ebec")
    for i in range(3):
        for j in range(4):
            with Image.open(OUT/f"北向分块_{i}_{j}.png") as img:
                if img.size!=(frame_w,frame_h):
                    raise ValueError("正射拼图分辨率与世界比例不同")
                combined.paste(img.convert("RGB"),(j*frame_w,i*frame_h))
    # An outer margin keeps the photograph unoccluded and preserves the pixel metre ratio.
    page=Image.new("RGB",(combined.width+112,combined.height+200),PAPER)
    page.paste(combined,(56,125))
    draw=ImageDraw.Draw(page)
    large=ImageFont.truetype(str(FONT),41)
    small=ImageFont.truetype(str(FONT),24)
    draw.text((56,23),"中山大学广州校区南校园 · 全校环境正射",fill=TEXT,font=large)
    draw.text((58,85),"北向上 · 同一保存版地表与建筑库 · 林荫层可切换",fill=TEXT,font=small)
    y=combined.height+153
    draw.line((60,y,210,y),fill=TEXT,width=4)
    draw.line((60,y-7,60,y+7),fill=TEXT,width=3)
    draw.line((210,y-7,210,y+7),fill=TEXT,width=3)
    draw.text((241,y-17),"100 m",fill=TEXT,font=small)
    shot=OUT/"全校环境正射总览.png"
    page.save(shot)
    return shot


if __name__=="__main__":
    main=load(ROOT/"全校园空间要素.json")
    geo=load(ROOT/"冻结空间索引.json")
    asset=load(ROOT/"建筑装配清单.json")
    audit=load(ROOT/"全校园环境保存版复核.json")
    products=[source_map(main,geo,asset),mosaic()]
    data={"blend_sha256":audit["blend_sha256"],"images":{p.stem:{"sha256":sha(p)} for p in products}}
    (OUT/"总览图指纹.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n","utf-8")

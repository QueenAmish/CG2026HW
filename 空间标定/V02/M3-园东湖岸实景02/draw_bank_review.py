"""Plot the saved-model sections, spatial limits and local photograph comparison."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
import shapely as sh
from shapely.geometry import box, shape

from extract_readback import load


ROOT=Path(__file__).resolve().parent
SITE=ROOT.parent/"第18批白模验收记录"/"工作暂存"/"xiong295"/"private"
FONT_PATH=Path("C:/Windows/Fonts/msyh.ttc")
TEXT="#223135"
PALE="#f6f6ef"
WATER="#437d9a"
STONE="#9b7951"
TERRACE="#744a81"
SECTION_NAMES={
    "walk_centerline":"A  步道中心线纵剖",
    "walk_to_bank":"B  水面、岸壁与步道",
    "walk_to_terrace":"C  弧廊平台至东侧步道",
    "terrace_approach":"D  岸弯尾部至平台外缘",
}


def polygons(geometry):
    if geometry.geom_type=="Polygon":
        if not geometry.is_empty:
            yield geometry
    else:
        for child in getattr(geometry,"geoms",()):
            yield from polygons(child)


def init_style():
    family="Microsoft YaHei"
    if FONT_PATH.is_file():
        font_manager.fontManager.addfont(str(FONT_PATH))
        family=font_manager.FontProperties(fname=str(FONT_PATH)).get_name()
    plt.rcParams.update({
        "font.family":family, "axes.unicode_minus":False, "font.size":10,
        "figure.facecolor":PALE, "axes.facecolor":"#ffffff", "axes.labelcolor":TEXT,
        "axes.edgecolor":"#b2bab4", "axes.titlecolor":TEXT, "text.color":TEXT,
        "xtick.color":"#40504f","ytick.color":"#40504f",
    })


def profiles(root, stats):
    saved=load(root/"保存版剖面采样.json")
    level=stats["water_display_z_m"]
    fig, axes=plt.subplots(2,2,figsize=(12.5,7.7))
    fig.subplots_adjust(left=.086,right=.975,bottom=.19,top=.85,hspace=.49,wspace=.23)
    fig.text(.085,.952,"园东湖东岸 · 保存版场地剖面",fontsize=18,weight="bold")
    fig.text(.085,.910,"R02 试显   |   拆开读取原地表、显示地面、步道、岸脚、水面和活动中心平台",fontsize=10.5)
    legend={}
    for ax,(key,title) in zip(axes.flat,SECTION_NAMES.items()):
        rows=saved[key]
        t=[row["s_m"] for row in rows]
        specs=(
            ("previous_z_m","R01 参考地表","#8b9188","--",1.45),
            ("current_z_m","R02 可见表面","#2d5548","-",1.7),
            ("path_z_m","步道铺面",STONE,"-",2.1),
            ("lake_z_m","水平显示水面",WATER,"-",2.1),
            ("terrace_z_m","301 栋保存版弧廊平台",TERRACE,"-",2.1),
            ("shore_wall_z_m","岸壁顶", "#4d4336","-",2.25),
        )
        for field,name,color,linestyle,width in specs:
            z=np.asarray([row.get(field) for row in rows],dtype=float)
            if not np.isfinite(z).any():
                continue
            line,=ax.plot(t,z,c=color,ls=linestyle,lw=width,label=name)
            legend.setdefault(name,line)
        ax.axhline(level,color=WATER,ls=":",lw=.80,alpha=.45)
        ax.set(title=title,xlim=(0,t[-1]),xlabel="剖面距离（m）",ylabel="显示高程（m）")
        ax.title.set_position((.0,1.04))
        ax.title.set_ha("left")
        ax.grid(alpha=.23,linewidth=.59)
    fig.legend(legend.values(),legend.keys(),loc="lower center",bbox_to_anchor=(.50,.072),
               ncol=3,frameon=False,fontsize=9.5)
    fig.text(.086,.040,"紫线为弧廊铺面顶，承台与支座保留在建筑模型中。各图竖向比例不同。",fontsize=9.2)
    fig.savefig(root/"预览"/"接续纵横剖面.png",dpi=160)
    plt.close(fig)


def plan(root, geometry):
    axes_box=box(553.,-102.,610.,-58.)
    fig,ax=plt.subplots(figsize=(11.6,8.5))
    fig.subplots_adjust(left=.12,right=.95,bottom=.20,top=.85)
    fig.text(.12,.956,"园东湖东岸 · 接续范围",fontsize=18,weight="bold")
    fig.text(.12,.909,"V01 局部米制坐标   |   301 栋弧廊平台、保留岸线与修接范围",fontsize=10.5)
    palette={
        "lake":("#d2e6e8","#558a95","冻结园东湖轮廓"),
        "water":("#92bcc7","#548b98","水平水面修接"),
        "dry":("#d9dfc7","#96a688","局部地表过渡"),
        "terrace":("#decfe3","#765582","现有 301 栋弧廊平台"),
        "walk":("#ddd0ad","#8c7454","R02 步道"),
    }
    legend=[]
    for key,(color,edge,label) in palette.items():
        g=shape(geometry["coverage"][key])
        for poly in polygons(sh.intersection(g,axes_box)):
            ax.fill(*poly.exterior.xy,facecolor=color,edgecolor=edge,linewidth=1.05)
        legend.append(Patch(facecolor=color,edgecolor=edge,label=label))
    shape_r01=shape(geometry["coverage"]["old_paving"])
    ax.fill(*shape_r01.exterior.xy,facecolor="#bcab8f",edgecolor="#826749",linewidth=1.05)
    legend.append(Patch(facecolor="#bcab8f",edgecolor="#826749",label="R01 四跨石栏旁铺面"))
    bank=np.asarray(geometry["coverage"]["bank_core_xy"])
    line,=ax.plot(bank[:,0],bank[:,1],c=STONE,lw=2.2,label="素石硬岸收口")
    legend.append(line)
    for key,name in (("walk_to_bank","B"),("walk_to_terrace","C"),("terrace_approach","D")):
        points=np.asarray(geometry["section_inputs"][key])
        ax.plot(points[:,0],points[:,1],c=TEXT,ls="--",lw=.9,alpha=.76)
        ax.text(*points[0],f" {name}",weight="bold",fontsize=9,va="bottom")
    ax.annotate("北",xy=(606.,-60.),xytext=(606.,-66.5),ha="center",
                arrowprops={"arrowstyle":"-|>","color":TEXT,"lw":1.5})
    ax.plot([594.,604.],[-99.,-99.],c=TEXT,lw=2.)
    ax.text(599.,-98.5,"10 m",ha="center",va="bottom",fontsize=9)
    ax.set(xlim=(553.,610.),ylim=(-102.,-58.),aspect="equal",xlabel="X 向东（m）",ylabel="Y 向北（m）")
    ax.grid(alpha=.19,linewidth=.53)
    fig.legend(handles=legend,loc="lower center",ncol=3,frameon=False,bbox_to_anchor=(.5,.047),fontsize=9.3)
    fig.savefig(root/"预览"/"接续范围与剖线.png",dpi=155)
    plt.close(fig)


def compare_photos(root):
    """Local-use view pairs. The proof sheet is kept outside the deliverable archive."""
    local=root/"取证暂存"
    images=root/"预览"
    from pyproj import Transformer

    to_grid=Transformer.from_crs(4326,32649,always_xy=True)
    to_tile=Transformer.from_crs(32649,3857,always_xy=True)
    e0,n0=to_grid.transform(113.2925,23.0996)
    x0,y0,x1,y1=557.8,-83.-24.*1140/1320,605.8,-83.+24.*1140/1320
    corner=(427145,227552)
    world=20037508.342789244
    pixels=256.*2**19
    quad=[]
    for x,y in ((x0,y1),(x0,y0),(x1,y0),(x1,y1)):
        mx,my=to_tile.transform(e0+x,n0+y)
        quad.extend(((mx+world)*pixels/(2*world)-256*corner[0],
                     (world-my)*pixels/(2*world)-256*corner[1]))
    with Image.open(SITE/"esri-19-raw.jpg") as raw:
        crop=raw.transform((792,684),Image.Transform.QUAD,quad,Image.Resampling.BICUBIC)
    registered=local/"Esri局部同范围.png"
    crop.save(registered)
    pairs=[
        (SITE/"FAC-DRONE-01.jpg",images/"活动中心与岸弯.png",
         "东南斜向 · 2014 校方航拍 / R02 保存版",
         "对读活动中心南侧弧台与湖面；树冠遮挡实际步道和平台接入口。"),
        (registered,images/"同坐标正射.png",
         "同范围北向俯视 · Esri 工作图 / R02 保存版",
         "按固定 UTM 坐标裁切；弧台和岸弯可对读，树下铺装与栏段尺寸仍待核。"),
    ]
    canvas=Image.new("RGB",(1550,1330),PALE)
    draw=ImageDraw.Draw(canvas)
    large=ImageFont.truetype(str(FONT_PATH),40)
    medium=ImageFont.truetype(str(FONT_PATH),24)
    small=ImageFont.truetype(str(FONT_PATH),19)
    draw.text((35,31),"园东湖东岸 · 实拍与场地接续对读",fill=TEXT,font=large)
    draw.text((38,93),"按照弧廊、岸弯和相邻地物核对方向。展示机位近似，曲线与尺寸仍按试显记录。",fill=TEXT,font=small)
    for i,(p1,p2,title,note) in enumerate(pairs):
        y=128+i*576
        draw.rounded_rectangle((30,y,1520,y+558),radius=16,fill="#ffffff")
        draw.text((58,y+18),title,fill=TEXT,font=medium)
        for x,p in ((54,p1),(780,p2)):
            image=ImageOps.contain(Image.open(p).convert("RGB"),(709,447))
            canvas.paste(image,(x+(709-image.width)//2,y+66+(447-image.height)//2))
        draw.text((58,y+522),note,fill=TEXT,font=small)
    canvas.save(local/"实景与保存版对读.png")


if __name__=="__main__":
    opts=argparse.ArgumentParser(description=__doc__)
    opts.add_argument("--local-photos",action="store_true")
    args=opts.parse_args()
    data=load(ROOT/"岸弯与接续网格.json.gz")
    init_style()
    profiles(ROOT,data["metrics"])
    plan(ROOT,data)
    if args.local_photos:
        compare_photos(ROOT)
    images={}
    for name in ("接续纵横剖面","接续范围与剖线"):
        with (ROOT/"预览"/f"{name}.png").open("rb") as stream:
            images[name]={"sha256":file_digest(stream,"sha256").hexdigest()}
    audit=load(ROOT/"保存版回读.json")
    (ROOT/"诊断图回读.json").write_text(json.dumps({
        "file_sha256":audit["file_sha256"],"views":images
    },ensure_ascii=False,indent=2)+"\n","utf-8")

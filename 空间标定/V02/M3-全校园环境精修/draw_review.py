"""Build same-camera proof sheets and plot the saved road-fit sections."""

from hashlib import file_digest
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps


ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/"M3-全校园环境集成"
VIEW=ROOT/"预览"
FONT=Path("C:/Windows/Fonts/msyh.ttc")
PAPER="#f3f0e7"
INK="#263632"


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def same_view():
    rows=[
        ("01_逸仙路南段.png","01_逸仙路同机位.png","逸仙路南段",
         "检查铺面起伏、石缝和外国语学院前场与校道平接。两幅沿用同一眼高机位。"),
        ("04_松园湖.png","04_松园湖同机位.png","松园湖与善思堂",
         "清除楼栋库内重复的局部水面，用统一显示水面接到弧廊柱脚。"),
        ("03_园西湖.png","03_园西湖岸线.png","园西湖岸线与林荫",
         "核对拐角坡脚与树冠轮廓。现场水位与单株树木位置保留待核。"),
    ]
    base=Image.new("RGB",(1620,113+len(rows)*515),PAPER)
    draw=ImageDraw.Draw(base)
    large=ImageFont.truetype(str(FONT),40)
    label=ImageFont.truetype(str(FONT),23)
    foot=ImageFont.truetype(str(FONT),17)
    draw.text((41,24),"中山大学南校园 · 场地同机位对照",font=large,fill=INK)
    draw.text((43,78),"左为全校集成版，右为 R04 精修版",font=foot,fill=INK)
    for i,(before,after,title,note) in enumerate(rows):
        y=112+i*515
        draw.rounded_rectangle((27,y,1590,y+496),radius=15,fill="#ffffff")
        draw.text((51,y+14),title+" · 上一版",font=label,fill=INK)
        draw.text((833,y+14),title+" · R04",font=label,fill=INK)
        for file,x in ((BASE/"预览"/before,51),(VIEW/after,833)):
            with Image.open(file) as image:
                t=ImageOps.contain(image.convert("RGB"),(735,414))
            base.paste(t,(x+(735-t.width)//2,y+52+(414-t.height)//2))
        draw.text((51,y+467),note,font=foot,fill=INK)
    out=VIEW/"同机位精修对照.png"
    base.save(out)
    return out


def profile(metrics):
    name=font_manager.FontProperties(fname=str(FONT)).get_name()
    font_manager.fontManager.addfont(str(FONT))
    plt.rcParams.update({"font.family":name,"axes.unicode_minus":False,"text.color":INK,
                         "axes.titlecolor":INK,"axes.labelcolor":INK,"figure.facecolor":PAPER})
    fig,(main,cut)=plt.subplots(1,2,figsize=(15.6,6.2),gridspec_kw={"width_ratios":[1.5,1.]})
    fig.subplots_adjust(left=.086,right=.965,top=.72,bottom=.260,wspace=.31)
    fig.text(.086,.935,"逸仙路南段 · 高程与接平复核",fontsize=22,weight="bold")
    fig.text(.087,.866,"以全校集成版显示地表为基线。断面距离采用 V01 米制世界坐标。",fontsize=11.1)
    rows=metrics["road"]["height_sections"]
    s=np.array([r["station_m"] for r in rows])
    styles=[("old_z_m","#96948a","--","原显示面"),("new_grade_m","#496d5c","-","R04 拟合面")]
    handles=[]
    for key,c,style,label in styles:
        centre=[row["points"][1][key] for row in rows]
        art,=main.plot(s,centre,c=c,ls=style,label=label,lw=2.1)
        handles.append(art)
    main.set(xlabel="沿逸仙路里程（m）",ylabel="显示高程（m）",title="中心线纵剖")
    row=min(rows,key=lambda r:abs(r["points"][1]["xy_m"][1]+502.0))
    for key,c,style,_ in styles:
        x=[q["offset_m"] for q in row["points"]]
        z=[q[key] for q in row["points"]]
        cut.plot(x,z,c=c,ls=style,lw=2.0,marker="o",markersize=4.1)
    cut.set(xlabel="距道路中线的水平距离（m）",ylabel="显示高程（m）",
            title="外国语学院前场处横剖",xlim=(-4.25,4.25))
    for ax in (main,cut):
        ax.grid(alpha=.23,linewidth=.66)
        ax.title.set_position((.0,1.043))
        ax.title.set_ha("left")
    fig.legend(handles=handles,loc="lower center",bbox_to_anchor=(.53,.145),ncol=2,frameon=False)
    road=metrics["road"]
    fig.text(.087,.070,f"调坡区域最大高程改变量约 {road['max_ground_adjustment_m']:.2f} m。沿前场与道路边缘渐变接合。",fontsize=10.0)
    png=VIEW/"逸仙路铺面断面复核.png"
    fig.savefig(png,dpi=160)
    plt.close(fig)
    return png


def mosaic():
    w,h=675,690
    target=Image.new("RGB",(w*4+100,h*3+180),PAPER)
    for row in range(3):
        for col in range(4):
            with Image.open(VIEW/f"北向分块_{row}_{col}.png") as tile:
                if tile.size!=(w,h):
                    raise ValueError("北向图的世界比例不同")
                target.paste(tile.convert("RGB"),(50+w*col,114+h*row))
    draw=ImageDraw.Draw(target)
    title=ImageFont.truetype(str(FONT),41)
    label=ImageFont.truetype(str(FONT),24)
    draw.text((51,23),"中山大学广州校区南校园 · R04 全校正射",font=title,fill=INK)
    draw.text((54,77),"北向上 · 保存版路面、湖岸、建筑库和可切换的林荫层",font=label,fill=INK)
    y=target.height-38
    draw.line((54,y,204,y),fill=INK,width=4)
    draw.line((54,y-6,54,y+6),fill=INK,width=3)
    draw.line((204,y-6,204,y+6),fill=INK,width=3)
    draw.text((221,y-17),"100 m",font=label,fill=INK)
    out=VIEW/"R04全校环境正射总览.png"
    target.save(out)
    return out


def main():
    metrics=json.loads((ROOT/"精修几何指标.json").read_text("utf-8"))
    expected=sha(ROOT/"中山大学南校园_全校园环境R04.blend")
    proof=json.loads((VIEW/"R04预览_all.json").read_text("utf-8"))
    if proof["blend_sha256"]!=expected:
        raise ValueError("R04 出图与保存版场景不同")
    files=[same_view(),profile(metrics),mosaic()]
    report={"blend_sha256":expected,"images":{p.stem:{"sha256":sha(p)} for p in files}}
    (VIEW/"总览与对照图索引.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf-8")


if __name__=="__main__":
    main()

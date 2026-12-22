"""Compose saved-model view pairs and plot the road, south apron and bank cuts."""

import argparse
import gzip
from hashlib import file_digest
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


ROOT=Path(__file__).resolve().parent
BACKGROUND="#f2f1e8"
INK="#263532"
FONT=Path("C:/Windows/Fonts/msyh.ttc")


def read(path):
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"rt",encoding="utf-8-sig") as stream:
        return json.load(stream)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def board(path,title,note,rows):
    stage=Image.new("RGB",(1600,122+len(rows)*544),BACKGROUND)
    draw=ImageDraw.Draw(stage)
    fonts=[ImageFont.truetype(str(FONT),p) for p in (39,23,18)]
    draw.text((35,23),title,font=fonts[0],fill=INK)
    draw.text((38,80),note,font=fonts[2],fill=INK)
    for j,(left,right,label_a,label_b,description) in enumerate(rows):
        y=122+j*544
        draw.rounded_rectangle((30,y,1570,y+519),radius=16,fill="#ffffff")
        for x,source,label in ((54,left,label_a),(807,right,label_b)):
            with Image.open(source) as stream:
                thumb=ImageOps.contain(stream.convert("RGB"),(738,413))
            stage.paste(thumb,(x+(738-thumb.width)//2,y+51+(413-thumb.height)//2))
            draw.text((x,y+15),label,font=fonts[1],fill=INK)
        draw.text((54,y+479),description,font=fonts[2],fill=INK)
    stage.save(path)


def profiles(source,output):
    data=read(source)
    f=font_manager.FontProperties(fname=str(FONT))
    font_manager.fontManager.addfont(str(FONT))
    plt.rcParams.update({
        "font.family":f.get_name(),"axes.unicode_minus":False,"font.size":10,
        "figure.facecolor":BACKGROUND,"axes.facecolor":"white","axes.edgecolor":"#9eaba6",
        "axes.labelcolor":INK,"axes.titlecolor":INK,"text.color":INK})
    fig,ax=plt.subplots(1,3,figsize=(15.9,5.7))
    fig.subplots_adjust(left=.075,right=.975,top=.77,bottom=.27,wspace=.27)
    fig.text(.076,.942,"园东湖东岸 · 保存版接点剖面",fontsize=18,weight="bold")
    fig.text(.077,.889,"剖面高程来自两个保存版网格射线。纵向比例因接点而异。",fontsize=10)
    styles=(
        ("previous_z_m","R02 既有显示表面","#7d8d86","--",1.25),
        ("finished_z_m","R03 可见表面","#2b5647","-",1.85),
        ("stone_z_m","铺装完成面","#a3774d","-",2.05),
        ("road_z_m","园东路显示面","#55545d","-",2.1),
        ("water_z_m","园东湖显示水面","#477f9a","-",2.2),
        ("cap_z_m","岸石压顶","#918069","-",2.0),
    )
    legend={}
    for chart,(key,label) in zip(ax,(("road","园东路入步道"),("south","南端平台收口"),("bank","岸壁与水面"))):
        rows=data[key]
        distance=[r["s_m"] for r in rows]
        for column,name,color,line,width in styles:
            z=np.asarray([r[column] for r in rows],dtype=float)
            if np.isfinite(z).any():
                artist,=chart.plot(distance,z,label=name,c=color,ls=line,lw=width)
                legend.setdefault(name,artist)
        chart.set(title=label,xlim=(0,distance[-1]),xlabel="剖面距离（m）",ylabel="显示高程（m）")
        chart.title.set_ha("left")
        chart.title.set_position((0.,1.035))
        chart.grid(alpha=.20)
    fig.legend(legend.values(),legend.keys(),loc="lower center",bbox_to_anchor=(.5,.105),
               frameon=False,ncol=3,fontsize=10)
    fig.savefig(output,dpi=155)
    plt.close(fig)


def main(root,photos):
    preview=root/"预览"
    board(preview/"11_R02与R03同位对照.png","园东湖东岸 · 同位精修对照",
          "同世界坐标、同相机、同一照明条件。两组均使用保存后的场景网格。",
          [
              (preview/"02_同位修前.png",preview/"01_沿岸顺行.png","R02 · 原铺面",
               "R03 · 独立石板与边缘收切","沿岸方向核对铺装尺寸、弯道转折和原石栏脚下的连续性。"),
              (preview/"08_旧版同范围俯视.png",preview/"07_同坐标俯视.png","R02 · 原俯视",
               "R03 · 南侧收口与校道接点","俯视核对南端折角、北侧道路入口与冻结岸线的关系。"),
          ])
    profiles(root/"保存版接点剖面.json",preview/"12_保存版接点剖面.png")
    if photos:
        v=root.parent
        scene_refs=v/"M3-园东湖岸实景01"/"取证暂存"
        site=v/"第18批白模验收记录"/"工作暂存"/"xiong295"/"private"
        rows=[
            (scene_refs/"石栏取证_44.86.jpg",preview/"05_南端接点.png",
             "校方视频约 00:45 · 石栏与近距离石板","R03 · 石栏平台与南侧接点",
             "对读压顶、柱脚、平顶双孔与错缝石板。图中视向近似。"),
        ]
        if (preview/"10_林荫试配斜视.png").exists():
            rows.append((site/"FAC-DRONE-01.jpg",preview/"10_林荫试配斜视.png",
                        "2014 年校方航拍 · 湖岸与弧廊","R03 · 林荫试配可切换",
                        "以建筑、湖形和树冠覆盖核对空间感。树干位置和枝形用于场景试配。"))
        board(root/"取证暂存"/"R03实拍逐项对照.png","园东湖东岸 · 实拍与场地精修",
              "实拍留作本地审核。清晰可见的构造和遮挡处的推定已分开登记。",rows)
    audit=read(root/"保存版终审.json")
    extras={p.stem:{"sha256":digest(p)} for p in
            (preview/"11_R02与R03同位对照.png",preview/"12_保存版接点剖面.png")}
    write={"blend_sha256":audit["blend_sha256"],"images":extras}
    (root/"复核图索引.json").write_text(json.dumps(write,ensure_ascii=False,indent=2)+"\n","utf-8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-photos",action="store_true")
    main(ROOT,parser.parse_args().local_photos)

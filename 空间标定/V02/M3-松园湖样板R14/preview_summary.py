"""Assemble the visual review pages from the fixed-camera Blender renders."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r14 import FINAL, PREVIEW, digest, read, write


FONT=Path("C:/Windows/Fonts/msyh.ttc")
BOLD=FONT.with_name("msyhbd.ttc")
BG="#f4f2eb"
INK="#163336"
BODY="#465b59"
GUIDE="#c6cfc6"
W=1540
PAD=42
GAP=20
CELL=(W-2*PAD-GAP)//2


def font(size,bold=False):
    return ImageFont.truetype(str(BOLD if bold else FONT),size)


def shot(prefix,folder="样板"):
    g=sorted((PREVIEW/folder).glob(prefix+"*.png"))
    if len(g)!=1:
        raise ValueError((prefix,folder,[p.name for p in g]))
    return g[0]


def sheet(title,sub,columns,rows,name):
    top=146
    cell_h=444
    row_h=cell_h+117
    im=Image.new("RGB",(W,top+row_h*len(rows)+26),BG)
    draw=ImageDraw.Draw(im)
    draw.text((PAD,21),title,fill=INK,font=font(44,True))
    draw.text((PAD,81),sub,fill=BODY,font=font(21))
    draw.line((PAD,119,W-PAD,119),fill=GUIDE,width=2)
    record={}
    for ix,(heading,comment,paths,*row_columns) in enumerate(rows):
        y=top+ix*row_h
        labels=row_columns[0] if row_columns else columns
        for col,path in enumerate(paths):
            x=PAD+col*(CELL+GAP)
            if labels:
                draw.text((x,y-12),labels[col],fill=BODY,font=font(20,True))
            with Image.open(path) as source:
                crop=ImageOps.fit(source.convert("RGB"),(CELL,cell_h),Image.Resampling.LANCZOS)
            im.paste(crop,(x,y+19))
            record[path.relative_to(PREVIEW).as_posix()]=digest(path)
        draw.text((PAD,y+470),heading,fill=INK,font=font(25,True))
        draw.text((PAD,y+504),comment,fill=BODY,font=font(21))
    page=PREVIEW/name
    im.save(page,"JPEG",quality=92,optimize=True,subsampling=0)
    return {"file":page.name,"sha256":digest(page),"source_images":record}


def main():
    stamp=digest(FINAL)
    for directory in ("样板","白模","分级对照","夜景"):
        path=PREVIEW/directory
        stored=read(path/"保存件出图记录.json")
        assert stored["scene"]==stamp and stored["views"],directory
        assert all(digest(path/file)==record["sha256"] for file,record in stored["views"].items()),directory
    road_rows=(
        ("85  新体育馆西夹道","连续沥青接回浅色步带。左远端为样板侧向裁边。"),
        ("86  新体育馆东夹道","连续车行面、馆侧无障碍坡道及人行带分别表达。"),
        ("91  东横道到球场","横道外原有的断开条带接回球场侧铺地。"),
        ("88  体育馆南阶","广场接入阶脚，闭合石底座支承两处原花槽。"),
    )
    roads=sheet("体育馆车行、过街与入口","松园湖 R14  ·  同相机的连续场地检查",
                ("R13 原版","R14 保存件"),
                [(title,desc,[shot(title[:2]+"_","原版"),shot(title[:2]+"_")]) for title,desc in road_rows],
                "道路与入口同机位.jpg")
    ring=sheet("园北路串接东西夹道","108.43 米冻结连线  ·  保留原承托与实际路肩",
               ("片区与路口","沿路与节点"),
               [("园北路在馆北贯通","馆北浅铺接实到原路肩。东西短接头、跨缝和沥青带均已重开复验。",
                 [shot("99_"),shot("97_")]),
                ("两端继续接向校园路网","画面边缘是样板裁口，外部道路方向已在 GIS 登记。",
                 [shot("94_"),shot("95_")],("西接头","东接头"))],"园北路与东西接口.jpg")
    garden=sheet("铺装、湖岸与多层植物","不同场地按用途保留通行净空与有证据的植物层次",
                 (),
                 [("低视角检查草面与路缘","短草有叶片截面。方向、疏密与颜色成片缓变，同位置草底联动。",
                   [shot("45_"),shot("80_")]),
                  ("近岸与排水构件","左右分别展示低叶和曲岸实体、嵌入石面的格栅与连通排水缝。",
                   [shot("90_"),shot("73_")]),
                  ("近景全量与自适应分级","同相机、光照与曝光。保持近处叶形，外围使用简化的实体原型。",
                   [shot("45_湖东林径低视角_原叶","分级对照"),
                    shot("45_湖东林径低视角_距离","分级对照")])],
                 "草面与构造近景.jpg")
    lighting=sheet("同舟轩白天与夜间","同一机位下复查室内用灯、室外灯与天空的分时状态",
                   ("白天","夜间"),
                   [("06  西廊及房间","室外人工灯白天关闭，夜景按场景房间占用和路径照明启用部分灯。",
                     [shot("06_"),shot("06_","夜景")])],"分时照明对照.jpg")
    write(PREVIEW/"图册来源.json",{"scene":stamp,"pages":[roads,ring,garden,lighting]})


if __name__=="__main__":
    main()

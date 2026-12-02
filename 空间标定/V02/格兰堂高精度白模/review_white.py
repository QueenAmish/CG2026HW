"""Audit the exported building geometry and lay out the rendered review sheets."""

import argparse
import gzip
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from shapely.geometry import Polygon

from assemble_white import HERE, locks, read, save

VIEWS = "白模视图"


def roof_aperture(data):
    opening=Polygon(data["summaries"]["clock_aperture_local_xy"])
    x0,y0,x1,y1=opening.bounds
    over={"main_roof_skin_m2":0.,"roof_tile_skin_m2":0.}
    total=0
    for row in data["records"]:
        if row["id"]=="Roof/曲面庑殿屋顶 · 基面与飞檐/roof":
            typ="main_roof_skin_m2"
        elif row["id"].startswith("Roof/坡"):
            typ="roof_tile_skin_m2"
        else:
            continue
        points=row["vertices"]
        for face in row["faces"]:
            coords=[points[i][:2] for i in face]
            p,q=zip(*coords)
            if max(p)<=x0 or min(p)>=x1 or max(q)<=y0 or min(q)>=y1:
                continue
            projected=Polygon(coords)
            if projected.area<1e-9:
                continue
            total+=1
            over[typ]=max(over[typ],projected.intersection(opening).area)
    for value in over.values():
        if value>5e-8:
            raise ValueError(f"瓦面或主坡进入钟楼开口 {over}")
    return {"opening_area_m2":opening.area,"max_single_face_overlap":over,"faces_near_opening_audited":total,
            "physically_trimmed_tiles":data["summaries"]["clock_tiles_trimmed"],
            "modelled_flashing":any("八角披水" in r["id"] for r in data["records"])}


def check():
    with gzip.open(HERE/"白模生成数据.json.gz","rt",encoding="utf8") as source:
        data=json.load(source)
    record=read(HERE/"房间陈设与证据.json")
    facts=read(HERE/"几何与动线回读.json")
    if locks()!=read(HERE/"冻结输入哈希.json"):
        raise ValueError("有冻结输入未通过 SHA-256 校验")
    if not facts["passed"] or record["rooms"]!=data["rooms"] or facts["reopened_rooms"]!=len(record["rooms"]):
        raise ValueError("房间交付与保存后的场景不符")
    for level in range(1,5):
        rooms=[r for r in record["rooms"] if r["level"]==level]
        if len(rooms)!=11 or sum(r["mode"]=="stair" for r in rooms)!=2 or any(len(r["assemblies"])<2 for r in rooms):
            raise ValueError(f"楼层 {level} 的空间模型不完整")
    result={"passed":True,"clock_roof_joint":roof_aperture(data),"blender":facts,
            "sculpt_vertices":sum(len(r["vertices"]) for r in data["records"] if "轴心铜像" in r["id"]),
            "planned_room_program_not_a_survey":True,"frozen_input_count":len(locks())}
    save(HERE/"质量验收.json",result)
    print(json.dumps(result,ensure_ascii=False))


def typeface(size,heavy=False):
    for file in ("msyhbd.ttc" if heavy else "msyh.ttc","simhei.ttf","DejaVuSans.ttf"):
        for path in (Path("C:/Windows/Fonts")/file,Path(file)):
            try:
                return ImageFont.truetype(str(path),size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def board(title, subtitle, width,height):
    image=Image.new("RGB",(width,height),"#f3f3ee")
    pen=ImageDraw.Draw(image)
    pen.text((47,35),title,font=typeface(48,True),fill="#242e30")
    pen.text((49,103),subtitle,font=typeface(22),fill="#485555")
    return image,pen


def card(board_img,pen,name,x,y,w,h,label):
    path=HERE/VIEWS/(name+".png")
    with Image.open(path) as source:
        im=ImageOps.contain(source,(w,h),method=Image.Resampling.LANCZOS)
    px=x+(w-im.width)//2
    py=y+(h-im.height)//2
    board_img.paste(im,(px,py))
    pen.text((px,py+im.height+8),label,font=typeface(22,True),fill="#273434")


def panels():
    img,pen=board("格兰堂 · 屋面交接与铜像", "瓦面开口、八角披水和正脊断口 / 参照馆方照片重塑的半身像",1840,1030)
    card(img,pen,"06_钟楼与正脊收口",50,164,840,712,"钟楼坐落于主屋脊开口，瓦面沿八角边收口")
    card(img,pen,"07_孙中山半身像正面",908,164,427,712,"孙中山半身像 · 正面")
    card(img,pen,"08_孙中山半身像侧前方",1357,164,427,712,"孙中山半身像 · 侧前方")
    img.save(HERE/"钟楼与铜像近景.png",optimize=True)

    img,pen=board("格兰堂 · 入口与展览空间", "同一份可编辑 Blender 工程的外立面、门厅与首展厅",1840,1250)
    card(img,pen,"01_格兰堂外立面",50,168,1740,540,"格兰堂整体")
    card(img,pen,"03_二楼门厅",51,755,850,405,"二楼入口门厅")
    card(img,pen,"04_首展厅",939,755,850,405,"中山手创 · 首展厅布局推定")
    img.save(HERE/"内外白模验收图.png",optimize=True)

    img,pen=board("格兰堂 · 四层轴测剖览", "可逐层打开检查室内墙体、门洞、真楼梯和固定陈设",1850,1430)
    for i,label in enumerate(("一楼 · 文献收藏与研究","二楼 · 入口及中山手创","三楼 · 校史及专题展览","四楼 · 科考与临展"),1):
        x=44+883*((i-1)%2)
        y=162+611*((i-1)//2)
        card(img,pen,f"L{i}_楼层剖视",x,y,870,539,label)
    img.save(HERE/"四层剖览.png",optimize=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panels",action="store_true")
    args=parser.parse_args()
    check()
    if args.panels:
        panels()

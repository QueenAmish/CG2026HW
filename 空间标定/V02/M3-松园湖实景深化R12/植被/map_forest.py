"""Export saved root geometry and draw it against the R11 site triangles."""

import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE / "取证暂存"
INDEX = HERE.parents[1] / "M3-核心区步行接合R09" / "冻结空间索引.json"
POINTS = HERE / "R12实存植株落点.npz"


def export():
    import bpy
    sys.path.insert(0,str(HERE))
    from site_support import component, world_vertices

    points = {}
    for obj in bpy.context.scene.objects:
        cid = component(obj)
        if cid.startswith("R12/PLANT/") and obj.get("r12_instance_count"):
            points[cid] = world_vertices(obj).astype(np.float32)
    record = {component(obj):[*obj.location,1. if obj.get("replaced_root") else 0.]
              for obj in bpy.context.scene.objects if obj.type=="EMPTY" and component(obj).startswith("R12/PLANT/")}
    points["tree_xyzm"] = np.asarray(list(record.values()),dtype=np.float32)
    points["tree_keys"] = np.asarray(list(record.keys()))
    np.savez_compressed(POINTS,**points)


def draw():
    from PIL import Image, ImageDraw, ImageFont

    positions=np.load(POINTS)
    geo=np.load(WORK/"R11承托.npz")
    verts,faces,codes = geo["p"],geo["f"],geo["code"]
    profile=json.loads(INDEX.read_text(encoding="utf-8-sig"))
    canvas=Image.new("RGB",(1596,900),(234,234,220))
    pen=ImageDraw.Draw(canvas)
    medium=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",17)
    small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",13)
    title=ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc",33)
    x0,y0,x1,y1 = (172.,272.,482.,432.)
    scale=4.65
    left,top=71,77

    def uv(xy):
        return left+(xy[0]-x0)*scale,top+(y1-xy[1])*scale

    pen.rectangle([left,top,left+(x1-x0)*scale,top+(y1-y0)*scale],fill=(239,239,226))
    soils={0,5,10,13,19,31,42,46,52,71,99,120,130,142}
    hard={1,2,7,8,9,14,15,47,72,100,119,123,201,202,203,204,211,212,213,214,215,216}
    for tri,code in zip(faces,codes,strict=True):
        p=verts[tri]
        if p[:,0].max()<x0 or p[:,0].min()>x1 or p[:,1].max()<y0 or p[:,1].min()>y1:
            continue
        # Clip geographically at plotting bounds, not in the measured mesh.
        pixel=[uv((np.clip(x,x0,x1),np.clip(y,y0,y1))) for x,y,z in p]
        color=(189,202,165) if code in soils else ((207,203,192) if code in hard else (109,155,151))
        if code in (31,130,142):
            color=(174,185,147)
        pen.polygon(pixel,fill=color)
    for part in profile["mass_outlines"]:
        geom=part["shape"]
        outlines=geom["coordinates"] if geom["type"]=="MultiPolygon" else [geom["coordinates"]]
        for ring in outlines:
            p=ring[0]
            if max(x for x,y in p)<x0 or min(x for x,y in p)>x1 or max(y for x,y in p)<y0 or min(y for x,y in p)>y1:
                continue
            pen.polygon([uv((np.clip(x,x0,x1),np.clip(y,y0,y1))) for x,y in p],
                        fill=(178,159,150),outline=(109,91,79),width=2)
    for x in range(180,481,20):
        xx,_=uv([x,y1])
        pen.line((xx,top,xx,top+scale*(y1-y0)),fill=(163,166,151),width=1)
        pen.text((xx-11,top-19),str(x),font=small,fill=(61,72,66))
    for y in range(280,431,20):
        _,yy=uv([x0,y])
        pen.line((left,yy,left+scale*(x1-x0),yy),fill=(163,166,151),width=1)
        pen.text((left-37,yy-8),str(y),font=small,fill=(61,72,66))
    layer={"LITTER":((157,95,51),.75),"TWIG":((109,66,50),1.05),"MULCH":((135,70,40),1.75),
           "SEDGE":((108,123,55),1.03),"BROAD":((75,135,69),1.16),"FERN":((69,117,55),1.73),
           "SHRUB":((20,84,53),2.80),"SHELTER":((22,67,52),3.05)}
    for role,(color,radius) in layer.items():
        for key in positions.files:
            if not key.endswith("/"+role):
                continue
            for p in positions[key]:
                x,y=uv(p)
                pen.ellipse((x-radius,y-radius,x+radius,y+radius),fill=color)
    for x,y,z,old in positions["tree_xyzm"]:
        px,py=uv((x,y))
        pen.ellipse((px-5,py-5,px+5,py+5),fill=(171,86,43) if old else (39,83,61),outline=(250,245,227),width=2)
    scenery = [("善思堂内院",214,388),("善衡堂",174,365),("松园湖",269,359),("亭台",287,336),
                ("同舟轩",338,369),("北坡留白",329,402),("松涛园",393,343),("新体育馆",411,418),("松园路",244,310)]
    for name,x,y in scenery:
        pen.text(uv((x,y)),name,font=medium,fill=(36,52,46),stroke_width=2,stroke_fill=(239,237,218))
    pen.text((71,20),"松园湖林下植被  R12",font=title,fill=(30,60,46))
    legend=[("新增乔木",(39,83,61)),("原位重塑乔木",(171,86,43)),("木本灌丛",(20,84,53)),("蕨与草本",(69,117,55)),("卷叶与枯枝",(135,70,40)),("原硬质通道",(207,203,192))]
    for k,(name,col) in enumerate(legend):
        x=74+k*212
        pen.ellipse((x,838,x+12,850),fill=col)
        pen.text((x+19,834),name,font=medium,fill=(39,49,42))
    pen.text((72,871),"V01 东 X／北 Y  米    网格线间距 20 m    点位从植被修订保存件回读",
             font=small,fill=(52,70,58))
    canvas.save(HERE/"种植与通道.png")


if __name__=="__main__":
    if "--export-points" in sys.argv:
        export()
    else:
        draw()

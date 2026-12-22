
"""Draw a reproducible comparison from frozen geometry and final mesh readback."""

import argparse
import json
from math import hypot
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dashed(draw, a, b, color, width=3, unit=13):
    distance=hypot(b[0]-a[0],b[1]-a[1])
    if distance<.1:
        return
    for start in range(0,round(distance),unit):
        end=min(start+unit*.62,distance)
        points=[(a[0]+(b[0]-a[0])*t/distance,a[1]+(b[1]-a[1])*t/distance)
                for t in (start,end)]
        draw.line(points,fill=color,width=width)


def plotting(root):
    campus=read(root/"campus_input.json")
    model=read(root/"model.json")
    survey=read(root/"专项网格回读.json")
    fonts={}
    def text(draw,xy,word,size=22,color="#344345",anchor=None,bold=False):
        key=(size,bold)
        if key not in fonts:
            name="msyhbd.ttc" if bold else "msyh.ttc"
            try:
                fonts[key]=ImageFont.truetype(name,size)
            except OSError:
                fonts[key]=ImageFont.truetype(str(Path("C:/Windows/Fonts")/name),size)
        draw.text(xy,word,font=fonts[key],fill=color,anchor=anchor)

    view=Image.new("RGB",(1670,1110),"#f1f2ee")
    draw=ImageDraw.Draw(view)
    text(draw,(42,31),"松涛园食堂 359 栋 · 冻结输入和保存版",36,bold=True)
    text(draw,(43,86),"世界坐标以 V01 原点平移，X 向东，Y 向北，标高沿用项目 EGM2008 显示口径。",19,"#556764")
    # Paint the plan in its own rectangle so road paths cannot cross into the profiles.
    plan=Image.new("RGB",(1110,915),"white")
    pd=ImageDraw.Draw(plan)
    text(pd,(32,21),"首层真实楼板投影与周边关系",26,bold=True)
    bounds=(316,265,498,400)
    scale=5.65
    def xy(a):
        x,y=a[:2]
        return (51+(x-bounds[0])*scale,823-(y-bounds[1])*scale)
    def shape(points,color,width=2):
        pd.line([xy(x) for x in points],fill=color,width=width,joint="curve")
    for x in range(320,500,10):
        shape([(x,274),(x,394)],"#e9edeb",1)
        text(pd,xy((x,271)),str(x),15,"#65716b",anchor="mt")
    for y in range(280,400,10):
        shape([(320,y),(494,y)],"#e9edeb",1)
        ux,uy=xy((315.1,y))
        text(pd,(ux,uy),str(y),15,"#65716b",anchor="lm")
    transit=Image.new("RGBA",plan.size)
    td=ImageDraw.Draw(transit)
    for row in campus["nearby_roads"]:
        td.line([xy(point) for point in row["geometry_local"]["coordinates"]],fill="#b7c5bd",width=3)
    window=(52,91,1071,829)
    transit_clip=transit.crop(window)
    plan.paste(transit_clip,window[:2],transit_clip)

    for row in campus["nearby_buildings"]:
        for i,outline in enumerate(row["shape"]["coordinates"]):
            pd.polygon([xy(p) for p in outline],fill="#dedfd5" if not i else "white")
            shape(outline,"#afb5ac",2)
    outline=campus["frozen_plan"]["coordinates"][0]
    for a,b in zip(outline,outline[1:]):
        dashed(pd,xy(a),xy(b),"#a94626",3)
    for a,b in survey["actual_l1_projected_edge_segments"]:
        shape((a,b),"#163d49",3)
    for route,color in (("north-court-to-L1-core","#486990"),
                        ("south-court-to-L1-lobby","#756384"),("east-lane-to-service-L1","#766139")):
        info=next(r for r in model["paths"] if r["id"]==route)
        shape(info["points"],color,3)
    for row in model["site_contacts"]:
        x,y=xy(row["xyz"])
        pd.ellipse((x-4,y-4,x+4,y+4),fill="#a85531",outline="white",width=1)
    for point,word in [((344,365),"松园湖"),((409,391),"北广场 / 体育馆"),
                       ((481,332),"357 栋"),((465,286),"353 春晖园"),((353,294),"松园路"),
                       ((418,372),"北门"),((411,295),"南弧侧门"),((466,340),"东巷服务门")]:
        text(pd,xy(point),word,18,anchor="mm",bold=True)
    shape([(484,374),(484,391)],"#314b45",3)
    xx,yy=xy((484,391))
    pd.polygon([(xx,yy-2),(xx-6,yy+11),(xx+6,yy+11)],"#314b45")
    text(pd,(xx,yy-10),"北",16,"#314b45",anchor="ms")
    v=861
    pd.line((35,v+12,72,v+12),fill="#163d49",width=3)
    text(pd,(82,v),"保存版首层投影",19)
    dashed(pd,(270,v+12),(307,v+12),"#a94626",3)
    text(pd,(316,v),"冻结体量边界",19)
    pd.line((510,v+12,549,v+12),fill="#486990",width=3)
    text(pd,(559,v),"实体路线",19)
    pd.ellipse((758,v+8,766,v+16),fill="#a85531")
    text(pd,(778,v),"支承回读点",19)
    view.paste(plan,(39,132))
    draw.rectangle((39,132,1149,1047),outline="#ced5cf",width=2)

    x0,y0=1175,132
    draw.rectangle((x0,y0,1630,1047),fill="white",outline="#ced5cf",width=2)
    text(draw,(1194,153),"场地两条剖线",26,bold=True)
    for panel,row in enumerate(survey["site_profile"]):
        xs,ys=1221,233+350*panel
        w,h=365,169
        text(draw,(1194,ys-43),f"X = {row['x_m']:.0f} m",18,bold=True)
        data=row["data_y_and_z_m"]
        lo,hi=data[0][0],data[-1][0]
        def pos(y,z):
            return (xs+w*(y-lo)/(hi-lo), ys+h-h*(z-8)/7.5)
        for z in (8,10,12,14):
            dest=pos(lo,z)
            draw.line((dest,pos(hi,z)),fill="#e6eae6",width=1)
            text(draw,(dest[0]-7,dest[1]),str(z),14,"#556764",anchor="rm")
        for y in (290,310,330,350,370,390):
            if y>=lo and y<=hi:
                dest=pos(y,8)
                draw.line((dest,pos(y,15.5)),fill="#edefeb",width=1)
                text(draw,(dest[0],dest[1]+5),str(y),13,"#556764",anchor="mt")
        for coord,color in ((1,"#aa573b"),(2,"#2c6570")):
            pieces=[(y,z1 if coord==1 else z2) for y,z1,z2 in data]
            for (a,za),(b,zb) in zip(pieces,pieces[1:]):
                if za is not None and zb is not None:
                    if coord==1:
                        dashed(draw,pos(a,za),pos(b,zb),color,2,8)
                    else:
                        draw.line((pos(a,za),pos(b,zb)),fill=color,width=3)
        text(draw,(xs,ys+h+33),"Y / m，北向右",17,"#556764")
        text(draw,(xs,ys+h+73),"冻结表面为褐色，保存版地面为蓝色。",16,"#556764")
        text(draw,(xs,ys+h+102),"表面在建筑底座内部取空。",16,"#556764")
    delta=model["display_geometry"]["site"]
    text(draw,(1194,887),"地面挖填估算",20,bold=True)
    text(draw,(1194,926),f"填方 {delta['fill_m3_estimate']:,.0f} m³    挖方 {delta['cut_m3_estimate']:,.0f} m³",18)
    text(draw,(1194,960),f"局部变动 {delta['minimum_delta_m']:.2f} 至 +{delta['maximum_delta_m']:.2f} m",16)
    text(draw,(1194,992),"按显示地面三角片差算，作为接边记录。",16,"#556764")
    text(draw,(41,1061),"坐标叠核以实际楼板保存网格边缘为准，外挑檐、台阶和北门廊在三维文件中单列。",19,"#556764")
    view.save(root/"visual"/"frozen_overlay.png",optimize=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",nargs="?",type=Path,default=Path(__file__).resolve().parent)
    plotting(p.parse_args().folder.resolve())


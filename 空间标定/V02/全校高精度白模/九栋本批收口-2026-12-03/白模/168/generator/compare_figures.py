"""Compose before/after figures and the registered footprint and roof-height check."""
import argparse
import json
import math
from pathlib import Path

from PIL import Image,ImageDraw,ImageFont


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def font(size):
    p=Path("C:/Windows/Fonts/simhei.ttf")
    return ImageFont.truetype(str(p),size) if p.is_file() else ImageFont.load_default()


def pair(images,labels,title,file):
    canvas=Image.new("RGB",(1640,657),(248,248,244))
    d=ImageDraw.Draw(canvas)
    ink=(36,45,41)
    d.text((34,19),title,fill=ink,font=font(32))
    for i,(image,label) in enumerate(zip(images,labels)):
        p=image.convert("RGB")
        p.thumbnail((782,527),Image.Resampling.LANCZOS)
        x=27+810*i
        canvas.paste(p,(x+(782-p.width)//2,65+(527-p.height)//2))
        d.text((x+8,617),label,fill=ink,font=font(21))
    canvas.save(file)


def figures(root,old):
    saved=read(root/"model.json")
    m=read(root/"campus_input.json")
    t=saved["building_number"]
    shots=root/"visual"
    for key,title in (("exterior","体量"),("entry","入口"),("roof","正射屋面"),
                      ("aerial_source_pose","航拍源方向"),("interior","套房内景")):
        a,b=old/(key+".png"),shots/(key+".png")
        if a.is_file() and b.is_file():
            pair([Image.open(a),Image.open(b)],("批次12初版","实景重制版"),f"{t}栋 {title} · 共用相机",
                 shots/f"compare_{key}.png")
    draw_projection(root,saved,m)


def draw_projection(root,saved,campus):
    w,h=1610,980
    im=Image.new("RGB",(w,h),(248,248,244))
    d=ImageDraw.Draw(im)
    txt=(38,48,44)
    col=(45,103,115)
    old=(156,101,62)
    fname=saved["building_number"]
    d.text((48,36),f"{fname} 栋 · R001 同坐标平面与屋面选择",font=font(33),fill=txt)
    frame=saved["reconstruction_frame"]
    u,v=frame["u"],frame["v"]
    x0,y0=frame["origin_xy"]
    def local(p):
        x,y=p[0]-x0,p[1]-y0
        return x*u[0]+y*u[1],x*v[0]+y*v[1]
    panel=(64,153,1090,849)
    geometry=saved["design_ground_outline"]
    shells=[geometry["coordinates"]] if geometry["type"]=="Polygon" else geometry["coordinates"]
    coords=[local(q) for shell in shells for loop in shell for q in loop]
    minx,miny=min(x for x,y in coords),min(y for x,y in coords)
    maxx,maxy=max(x for x,y in coords),max(y for x,y in coords)
    xL,xH,yL,yH=math.floor(minx)-5,math.ceil(maxx)+5,math.floor(miny)-15,math.ceil(maxy)+6
    x1,y1,x2,y2=panel
    zoom=min((x2-x1)/(xH-xL),(y2-y1)/(yH-yL))
    ox=x1+(x2-x1-(xH-xL)*zoom)/2
    oy=y1+(y2-y1-(yH-yL)*zoom)/2
    def here(x,y):
        return ox+(x-xL)*zoom,oy+(yH-y)*zoom
    for x in range(0,math.ceil(xH/10)*10,10):
        a,b=here(x,yL),here(x,yH)
        if x<=xH:
            d.line((a,b),fill=(231,230,221),width=1)
            d.text((a[0],a[1]+12),str(x),font=font(16),fill=txt,anchor="mt")
    for y in range(-10,math.ceil(yH/10)*10,10):
        if y<=yH:
            a,b=here(xL,y),here(xH,y)
            d.line((a,b),fill=(231,230,221),width=1)
            d.text((a[0]-10,a[1]),str(y),font=font(16),fill=txt,anchor="rm")
    for shell, *holes in shells:
        p=[here(*local(x)) for x in shell]
        d.polygon(p,fill=(211,228,230),outline=col,width=5)
        for ring in holes:
            d.polygon([here(*local(x)) for x in ring],fill=(248,248,244),outline=col,width=3)
    for ring in campus["frozen_plan"]["coordinates"]:
        ref=[here(*local(p)) for p in ring]
        for a,b in zip(ref,ref[1:]):
            length=math.dist(a,b)
            for i in range(0,math.ceil(length),17):
                p,q=(min(1,z/length) for z in (i,i+9))
                d.line((a[0]+(b[0]-a[0])*p,a[1]+(b[1]-a[1])*p,
                        a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q),fill=old,width=2)
    entry=next(r for r in saved["paths"] if r["kind"]=="entry")
    d.line([here(*local(x)) for x in entry["points"]],fill=txt,width=4)
    px,py=here(*local(entry["points"][0]))
    d.ellipse((px-4,py-4,px+4,py+4),fill=txt)
    d.text((1113,168),"冻结与修订首层投影叠合",font=font(23),fill=txt)
    d.line((1117,218,1191,218),fill=col,width=5)
    d.text((1210,216),"修订显示包络",font=font(21),fill=txt,anchor="lm")
    for a in range(1117,1184,16):
        d.line((a,271,a+9,271),fill=old,width=3)
    d.text((1210,270),"冻结 R001",font=font(21),fill=txt,anchor="lm")
    d.text((1113,329),"局部参考格距 10 m",font=font(21),fill=txt)
    d.line((1222,536,1222+u[1]*110,536-v[1]*110),fill=txt,width=4)
    px,py=1222+u[1]*110,536-v[1]*110
    d.polygon(((px,py-5),(px-8,py+10),(px+8,py+10)),fill=txt)
    d.text((px,py-28),"北",font=font(21),fill=txt,anchor="mm")
    lines=[("重制主屋面",saved["geometry_planes"]["main_roof_z_m"]),
           ("冻结显示屋面",campus["display_roof_z_m"])]
    if saved["geometry_planes"]["lower_bridge_roof_z_m"]:
        lines.insert(1,("低连接屋面",saved["geometry_planes"]["lower_bridge_roof_z_m"]))
    lines.append(("地上首层",saved["levels"][0]["floor_z_m"]))
    for i,(name,z) in enumerate(lines):
        d.text((1115,592+54*i),f"{name}   {z:.3f} m",font=font(21),fill=txt)
    d.text((1115,843),"高程采用 EGM2008 显示口径",font=font(19),fill=txt)
    d.text((1115,884),"原轮廓及原体块保留作比较",font=font(19),fill=txt)
    im.save(root/"visual"/"frozen_comparison.png")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("building",type=Path)
    p.add_argument("baseline",type=Path)
    a=p.parse_args()
    figures(a.building,a.baseline)


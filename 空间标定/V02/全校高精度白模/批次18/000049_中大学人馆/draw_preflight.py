from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json
from plan_049 import CORE_STATIONS,LEVELS,ROOF,CROWN,ENTRY,RECESS,axis_u,local,shell

folder=Path(__file__).resolve().parent
img=Image.new("RGB",(1500,1120),"#f4f3ee")
draw=ImageDraw.Draw(img)
font_dir=Path("C:/Windows/Fonts")
def txt(x,y,value,size=20,fill="#1a3540"):
    draw.text((x,y),value,font=ImageFont.truetype(str(font_dir/"msyh.ttc"),size),fill=fill)
txt(55,25,"中大学人馆  /  本栋建筑骨架预审",35)
txt(55,78,"北门西侧 · 冻结平面、临湖入口、北端弧形体和楼层关系",22)
for x0 in (43,778): draw.rounded_rectangle((x0,130,x0+670,1051),radius=14,fill="#fffdf8",outline="#d1d9d6",width=2)
txt(65,152,"V01 同坐标平面",27)
txt(800,152,"临湖立面及层位推定",27)
def place(p): return 320+p[0]*8,990-p[1]*6
context=json.loads((folder/"campus_input.json").read_text(encoding="utf-8-sig"))
boundary=[local(*p) for p in context["frozen_plan"]["coordinates"][0]]
draw.polygon([place(p) for p in shell(1)],fill="#e0e8e6",outline="#507c79")
draw.line([place(p) for p in boundary],fill="#bd783d",width=3)
up=shell(7)
draw.line([place(p) for p in up+[up[0]]],fill="#236f89",width=3)
for a,b in zip(range(12,101),range(13,102)): draw.line([place((axis_u(v),v)) for v in (a,b)],fill="#37636c",width=3)
for v in CORE_STATIONS:
    x,y=place((axis_u(v),v))
    draw.rectangle((x-23,y-24,x+23,y+24),fill="#4d7784",outline="#244856")
    txt(x+35,y-11,"分段回转梯",17)
x,y=place((20.96,ENTRY))
draw.line(((x,y),(x+120,y)),fill="#a96142",width=4)
txt(x+14,y+9,"东门→校路",18)
txt(69, 228,"北端圆弧",18)
txt(65,1000,"橙色为冻结墙脚参考，深蓝上部凹龛轮廓",19)
def section(v,z): return 838+v*4.7,986-z*10
for k,z in LEVELS.items():
    a,b=section(0,z),section(119,z)
    draw.line((a,b),fill="#b5c6c3",width=2)
    txt(b[0]+8,b[1]-9,"B1" if k==0 else f"{k:02}",13)
draw.polygon((section(0,4),section(119,4),section(119,18),section(0,18)),outline="#52777f",width=3)
draw.line([section(v,z) for v,z in ((2,19.5),(2,63.7),(102,63.7),(102,65.48),(119,65.48),(119,19.5))],fill="#226d86",width=4)
a,b=RECESS
draw.rectangle((*section(a,LEVELS[9]),*section(b,LEVELS[5])),fill="#d6d7c9",outline="#836748",width=2)
txt(866, 203,"东向",18)
txt(858, 1005,"三层公共区、楼上客房、北冠和中段退入式凹龛",18)
img.save(folder/"独立体量与层位预审.png")


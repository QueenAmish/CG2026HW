from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from plan_098 import *
import json
p=Path(__file__).resolve().parent
d=json.loads((p/"campus_input.json").read_text(encoding="utf-8-sig"))
img=Image.new("RGB",(1520,960),"#f4f1e9")
q=ImageDraw.Draw(img)
def text(x,y,value,size=21,color="#264550"):
    q.text((x,y),value,font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size),fill=color)
text(42,26,"505 栋 · 原附中第三寄宿舍",37)
text(42,82,"同坐标独立结构预审  /  北廊、西校道、三层及地下候选",21)
q.rounded_rectangle((40,133,763,911),radius=16,fill="#fffdf6",outline="#c8d3ce",width=2)
q.rounded_rectangle((781,133,1478,911),radius=16,fill="#fffdf6",outline="#c8d3ce",width=2)
text(67,152,"墙脚、开间与通行",27)
text(810,152,"南北剖面及原层位口径",27)
xy=lambda x,y:(98+13*x,671-22*y)
f=[inverse(*co) for co in d["frozen_plan"]["coordinates"][0]]
q.line([xy(*co) for co in f],fill="#b9864f",width=2)
q.polygon([xy(x,y) for x,y in ((W,S),(E,S),(E,N),(W,N))],fill="#e1e9e8",outline="#3c6a70")
q.polygon([xy(x,y) for x,y in ((W,GALLERY),(E,GALLERY),(E,N),(W,N))],fill="#c5dace",outline="#3c6f6a")
for left,right in zip(ENDROOMS,ENDROOMS[1:]):
    if left==16.10:
        text(*xy(17.0,5.24),"双跑梯及门厅",15)
        continue
    q.rectangle((*xy(left,9.04),*xy(right,0.43)),outline="#9aacab",width=2)
q.line([xy(x,y) for x,y in ((PORT,19),(PORT,12.1),(PORT,9.8),(PORT,5),(24.4,5))],fill="#496c75",width=4)
text(89,746,"北廊与房间实门由同一楼面直接连通",20)
text(89,789,"冻结矩形保留为橙线。地下层按校史和现有地形设置。",19)
text(89,836,"北朝上，内部分隔、柱网和部分窗列均为推定。",19)
z=lambda value:843-(value-13.5)*32
v=lambda y:907+y*39
for level,h in FLOORS.items():
    q.line(((v(S),z(h)),(v(N),z(h))),fill="#57737a",width=3)
    text(v(N)+13,z(h)-11,label(level),18)
q.line([ (v(y),z(h)) for y,h in ((-.38,EAVE),(5.9,RIDGE),(12.87,EAVE))],fill="#315e65",width=5)
q.line(((v(S),z(FLOORS[0])),(v(S),z(EAVE))),fill="#5a7072",width=2)
q.line(((v(N),z(FLOORS[0])),(v(N),z(EAVE))),fill="#5a7072",width=2)
q.line(((v(9.5),z(FLOORS[1])),(v(9.5),z(EAVE))),fill="#6e9694",width=3)
text(821,841,"地下状态以历史线索约束；层高与基底属显示设置。",19)
img.save(p/"独立体量与构造预审.png")


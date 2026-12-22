"""Plot the 425 building evidence geometry and independent room sketch."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib import font_manager
from plan_173 import (CAP,CORRIDOR,E,FLOORS,MAIN,N,NORTH_ROOMS,SOUTH_ROOMS,STAIRS,UPPER,local)
from plan_173 import boundary_y

ROOT=Path(__file__).resolve().parent
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"]=font_manager.FontProperties(fname="C:/Windows/Fonts/msyh.ttc").get_name()
source=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8"))
frozen=[local(x,y) for x,y in source["frozen_plan"]["coordinates"][0]]
fig,axes=plt.subplots(2,2,figsize=(14.5,9.3))
fig.subplots_adjust(left=.074,right=.946,bottom=.083,top=.91,hspace=.45,wspace=.30)
fig.suptitle("425 栋曾宪梓堂南院 · 同栋体量、分层与入庭",fontsize=22)
for ax in axes.flat: ax.grid(alpha=.17)
ax=axes[0,0]
ax.plot(*zip(*frozen),ls="--",color="#7c4755",label="冻结轮廓")
ax.add_patch(Rectangle((0,0),E,N,fc="#e5e9e7",ec="#3a6372",lw=1.6,label="墙身和五层台头"))
a,b,c,d=UPPER
ax.add_patch(Rectangle((a,b),c-a,d-b,fc="#96a6a6",ec="#284655",label="中段局部 6 层"))
ax.add_patch(Rectangle((MAIN-6.0,N),12.,3.1,fc="#a78f7640",ec="#917862",label="北门台阶"))
ax.plot((1,55),(boundary_y(1),boundary_y(55)),color="#726466",ls=":",label="南北两院显示接边线")
ax.plot([MAIN,MAIN,MAIN],[boundary_y(MAIN),N+4.9,10.2],lw=1.7,color="#aa6530")
ax.set_aspect("equal")
ax.set_xlim(-4,59); ax.set_ylim(-3,40)
ax.set_title("同坐标冻结 R001 与分段")
ax.legend(loc="center right",fontsize=8,frameon=False)
ax=axes[0,1]
ax.set_title("北面主入口、五层檐廊与中段六层")
for z in FLOORS.values(): ax.hlines(z,0,E,color="#72868d",lw=.9)
ax.plot([0,0,E,E],[13.39,FLOORS[6],FLOORS[6],13.39],color="#2d5263",lw=1.7)
ax.plot([a,a,c,c],[FLOORS[6],CAP,CAP,FLOORS[6]],color="#2d5263",lw=1.8)
ax.annotate("一层深过厅和双圆柱",xy=(MAIN,14.3),xytext=(15,16.4),arrowprops=dict(arrowstyle="->"),size=10)
ax.annotate("连续瓦披檐",xy=(10,30),xytext=(5.2,31.2),arrowprops=dict(arrowstyle="->"),size=10)
ax.set_xlabel("米")
ax.set_ylabel("显示 Z（米）")
for n,ax in ((1,axes[1,0]),(6,axes[1,1])):
    outline=(0,0,E,N) if n==1 else UPPER
    a,b,c,d=outline
    ax.add_patch(Rectangle((a,b),c-a,d-b,ec="#456c7b",fc="#e8ede9"))
    for side,rows in ((1,NORTH_ROOMS[n]),(-1,SOUTH_ROOMS[n])):
        for j,(x0,x1,title,use) in enumerate(rows):
            y0,y1=((12.17,d-.14) if side==1 else (b+.22,8.88))
            ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fc="#c7d3d1" if j%2 else "#e4daca",ec="#57707b",lw=.70))
            ax.text((x0+x1)/2,(y0+y1)/2,title,ha="center",va="center",fontsize=6.6,wrap=True)
    for key,(x0,x1,y0,y1,*_) in STAIRS.items():
        if n==6 and key=="west": continue
        ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fc="#a8b7c3",ec="#57707b",alpha=.8))
        ax.text((x0+x1)/2,(y0+y1)/2,"双跑梯",size=8,ha="center")
    ax.plot([a+.92,24.82,c-.92],[CORRIDOR,CORRIDOR,CORRIDOR],color="#2a6f6b",lw=2)
    if n==1: ax.plot([MAIN,MAIN],[N+4,CORRIDOR],color="#a85c38",lw=2)
    ax.set_title(f"{n} 层 · 按同栋证据与用途定义")
    ax.set_xlabel("米")
    ax.set_xlim(a-2,c+2)
    ax.set_ylim(-.5,24)
    ax.set_aspect("equal")
fig.savefig(ROOT/"425预审体量和通行.png",dpi=148)

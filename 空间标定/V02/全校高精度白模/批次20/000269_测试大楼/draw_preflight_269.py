"""Create evidence-stage plans independent of the final meshes."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle
from shapely.geometry import shape

from plan_269 import (CAP, ENTRY, FLOORS, LINK_ROUTE, N_ROUTE, S_ROUTE, STAIR,
                      TOP_FLOORS,WING_RECTANGLES,local)
from prepare_269 import local_geom

ROOT=Path(__file__).resolve().parent
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"]=font_manager.FontProperties(fname="C:/Windows/Fonts/msyh.ttc").get_name()
c=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8-sig"))
frozen=local_geom(shape(c["frozen_plan"]))
fig,axes=plt.subplots(2,2,figsize=(13.6,10.2))
fig.subplots_adjust(left=.078,right=.945,bottom=.071,top=.91,wspace=.25,hspace=.29)
fig.suptitle("471 栋测试大楼 · 同栋资料和独立建模草图",fontsize=22)
for i,ax in enumerate(axes.flat[:3]):
    ax.plot(*frozen.exterior.xy,color="#783f46",ls="--",lw=2.5)
    ax.set_aspect("equal")
    ax.set_xlim(-10,62)
    ax.set_ylim(-5,55)
    ax.grid(alpha=.15)
    ax.set_xlabel("横向（米）")
    ax.set_ylabel("纵向（米）")
    high=(1,4,6)[i]
    for name, box in WING_RECTANGLES.items():
        a,b,c,d=box
        there=high<=TOP_FLOORS[name]
        color={"south":"#8799a4","north_high":"#5e8897","north_low":"#a5b897","link":"#a67f67"}[name]
        ax.add_patch(Rectangle((a,b),c-a,d-b,fc=color if there else "none",ec=color,lw=1.8,alpha=.35 if there else 1.))
        if i==0:
            label={"south":"南翼 6 层","north_high":"北东 5 层","north_low":"北西 2 层","link":"4 层"}[name]
            ax.text((a+c)/2,(b+d)/2+2.2,label,ha="center",size=11)
    if i==0:
        ax.plot([-5,6.9,ENTRY,ENTRY],[24,24,24,33.5],color="#a25a35",lw=2)
        ax.annotate("庭院主门",xy=(ENTRY,31.1),xytext=(16,27.9),arrowprops=dict(arrowstyle="->"),color="#8e5539")
        ax.annotate("与园南路留自然高差",xy=(28,-2),xytext=(3,-3),size=9,color="#666")
        ax.set_title("施工图分区与冻结轮廓叠合")
    if i==1:
        ax.add_patch(Rectangle((-2.6,.75),21.21,12.55,fill=False,ec="#3b4e66",lw=2))
        ax.text(8.0,6.9,"四楼讲学厅",ha="center",size=11)
        ax.plot([0,LINK_ROUTE,LINK_ROUTE,55],[S_ROUTE,S_ROUTE,N_ROUTE,N_ROUTE],color="#266a68",lw=2)
        for rect in STAIR.values():
            a,c,b,d=rect[:4]
            ax.add_patch(Rectangle((a,b),c-a,d-b,fill=False,ec="#283f61",ls=":"))
        ax.set_title("四层两翼、走廊与独立楼梯")
    if i==2:
        ax.plot([0,47],[S_ROUTE,S_ROUTE],color="#266a68",lw=2)
        ax.annotate("北翼停于 L5",xy=(45,33),xytext=(31,50),arrowprops=dict(arrowstyle="->"),color="#446570")
        ax.set_title("六楼主要位于南翼")
ax=axes[1,1]
ax.set_title("剖面层位候选 · 由西庭进入")
ax.plot([-6,7,25,42.3,45.4],[15.68,15.72,15.82,16.14,16.13],color="#7c7466",ls="--")
ax.step([39.0,39.8,40.6,41.4,42.2],[16.14,16.30,16.46,16.62,16.78],where="post",lw=2,color="#a25a35")
for n,z in FLOORS.items():
    ax.hlines(z,42.2,57.4,colors="#4b7281")
    ax.text(57.6,z,f"L{n}  {z:.2f}",size=9,va="center")
ax.hlines(CAP,42.2,57.4,colors="#53626b",ls=":")
ax.set_xlabel("步入方向距离（米）")
ax.set_ylabel("显示 Z（米）")
ax.set_xlim(-7,67)
ax.set_ylim(14.7,38)
ax.grid(alpha=.2)
fig.savefig(ROOT/"471独立体量与通行预审.png",dpi=145)

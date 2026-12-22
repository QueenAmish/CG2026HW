"""由保存 Blender 的复核结果重绘入口和临湖代表剖面。"""
import gzip
import json
from pathlib import Path

import matplotlib
from matplotlib import font_manager

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from site_geometry import Field


HERE=Path(__file__).resolve().parent
paper="#f7f6ef"
dark="#2b3d3a"
river="#6796a1"
grade="#667978"
sand="#aa7744"
line="#3d6862"

font=Path("C:/Windows/Fonts/msyh.ttc")
if font.exists():
    font_manager.fontManager.addfont(str(font))
    plt.rcParams["font.sans-serif"]=[font_manager.FontProperties(fname=font).get_name()]
plt.rcParams.update({"axes.unicode_minus":False,"font.size":10,"text.color":dark,"axes.labelcolor":dark,
                     "xtick.color":dark,"ytick.color":dark})

def plot(ax,rows,x,y,label,color,ls="-"):
    xx=[r[x] for r in rows]
    yy=[float("nan") if r[y] is None else r[y] for r in rows]
    ax.plot(xx,yy,label=label,color=color,linewidth=1.8,linestyle=ls)

info=json.loads((HERE/"模型专项复核.json").read_text(encoding="utf8"))
design=json.loads((HERE/"预审尺度与程序.json").read_text(encoding="utf8"))
with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf8") as f:
    source=Field(design,json.load(f))
p=info["representative_site_sections"]
fig,ax=plt.subplots(1,2,figsize=(14.1,5.25),dpi=170,facecolor=paper)
fig.subplots_adjust(left=.070,right=.974,top=.735,bottom=.19,wspace=.26)
fig.text(.067,.910,"善思堂入口与湖侧　|　保存网格代表剖面",fontsize=20.5,weight="bold")
fig.text(.068,.847,"从定版 Blender 网格分别发射竖向射线，同剖线叠入冻结三角面。",color=grade,fontsize=10.4)
for view in ax:
    view.set_facecolor(paper)
    view.grid(alpha=.19)
    for edge in view.spines.values():
        edge.set_color("#bdc9c3")

entry=p["south_entry"]
plot(ax[0],[g|{"raw":source(17.875,g["v"])} for g in entry],"v","raw","冻结地形",grade,(0,(4,2)))
plot(ax[0],entry,"v","ground_z","显示地面和铺地",line)
plot(ax[0],entry,"v","walk_z","大弧阶与二层平台",sand)
ax[0].set(xlabel="南北剖线 v（m）",ylabel="显示 Z（m）",xlim=(-35.5,.5),ylim=(9,15.15))
ax[0].set_title("南侧 23 道主阶与二楼入门",loc="left",pad=9,weight="bold")
ax[0].legend(loc="upper left",frameon=False,fontsize=8.5)

lake=p["lakeside"]
plot(ax[1],[g|{"raw":source(g["u"],3.15)} for g in lake],"u","raw","冻结三角面",grade,(0,(4,2)))
plot(ax[1],lake,"u","water_z","开放水面显示",river)
plot(ax[1],lake,"u","walk_z","首层步廊与圆台",sand)
plot(ax[1],lake,"u","underside_top_z","临湖弧翼承板",line)
ax[1].set(xlabel="东西剖线 u（m）",ylabel="显示 Z（m）",xlim=(45.4,66.3),ylim=(7.8,15.12))
ax[1].set_title("首层步廊与架空弧翼",loc="left",pad=9,weight="bold")
ax[1].legend(loc="upper right",frameon=False,fontsize=8.5)
fig.text(.067,.050,
         "湖水显示面为设计值 9.37 m。保留开水域，岸线过渡带最宽 0.21 m。地面线用于验证显示几何的连续关系。",
         fontsize=8.6,color=grade)
fig.savefig(HERE/"visual/site_profiles.png",facecolor=paper)


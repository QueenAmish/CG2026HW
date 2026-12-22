"""Read the frozen outline and draw the three evidence-constrained assembly plans."""
from pathlib import Path
import gzip,json
from matplotlib import pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon,Rectangle
from plan_267 import FLOORS,ROOMS,SHAFT

ROOT=Path(__file__).resolve().parent
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"]="Microsoft YaHei"
plt.rcParams["axes.unicode_minus"]=False
data=json.load(gzip.open(ROOT/"construction_267.json.gz","rt",encoding="utf8"))
fig,axes=plt.subplots(1,3,figsize=(16,7),layout="constrained")
for i,ax in enumerate(axes,1):
    ax.add_patch(Polygon(data["perimeter"],closed=True,edgecolor="#274653",facecolor="#e3ece8",linewidth=1.8))
    a,b,c,d=SHAFT
    ax.add_patch(Rectangle((a,c),b-a,d-c,facecolor="#dfd2b6",edgecolor="#806941",hatch="///",linewidth=.8))
    for identifier,name,use,room,rect,door,source in ROOMS[i]:
        x0,x1,y0,y1=room
        strong=source!="610-PROGRAM"
        ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,facecolor="#bbdcd3" if strong else "#e4dcce",
            edgecolor="#627f79",linewidth=.65))
        ax.text((x0+x1)*.5,(y0+y1)*.5,name,ha="center",va="center",fontsize=8)
        ax.plot(*door,marker=".",color="#4b6565",markersize=3)
    ax.plot([33.7 if i==1 else 19.9,9.37,9.37,8.72,.40,.40],
            [9.36,9.36,17.9,20.35,21.35,32.15],color="#50798c",linestyle="--",linewidth=1.35)
    ax.set(xlim=(-7,35),ylim=(-2,38),title=f"L{i}  显示标高 {FLOORS[i]:.2f} m",xlabel="建筑轴 U（m）")
    ax.set_aspect("equal")
    ax.grid(alpha=.14)
axes[0].set_ylabel("建筑轴 V（m）")
fig.suptitle("610 栋教工活动中心 · 冻结平面与用途推定预审",fontsize=19)
fig.savefig(ROOT/"610骨架与通行预审.png",dpi=125)

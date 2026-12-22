"""Draw the entry foundation section from saved-mesh probe results."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon

root=Path(__file__).resolve().parent
data=json.loads((root/"entry_support_profile.json").read_text(encoding="utf-8"))
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams.update({"font.family":"Microsoft YaHei","font.size":11,"axes.unicode_minus":False})
fig,ax=plt.subplots(figsize=(10.1,6.1),facecolor="#f9faf9")
fig.subplots_adjust(left=.12,right=.96,bottom=.17,top=.77)
ax.set_facecolor("#f9faf9")
ax.grid(lw=.45,alpha=.35,zorder=0)
u,z=zip(*data["skin_grade_stations"])
ax.fill_between(u,z,14.76,color="#d6e0d2",alpha=.60,zorder=2)
ax.plot(u,z,color="#3d6a50",lw=1.80,label="显示地面 · 保存网格射线",zorder=6)
for k,row in enumerate(sorted(data["solid_stair_plate_sections"],key=lambda row:row["u0"])):
    lo,hi=row["u0"],row["u1"]
    a,b,top=row["bottom0_z"],row["bottom1_z"],row["top_z"]
    ax.add_patch(Polygon([(lo,a),(hi,b),(hi,top),(lo,top)],facecolor="#aac7d1",edgecolor="#284f5f",
                         linewidth=1.1, hatch="///",zorder=4,
                         label="平台与踏步实体断面 · 保存版网格顶点" if k==0 else None))
ax.axvline(49.64,color="#637b86",ls=":",lw=1.0)
ax.annotate("门槛与上落坪",xy=(50.18,15.86),xytext=(49.88,16.14),color="#203e4a",
            arrowprops={"arrowstyle":"-", "color":"#556d77"})
ax.annotate("侧颊伸入显示地面",xy=(51.19,15.38),xytext=(52.42,15.93),color="#203e4a",
            arrowprops={"arrowstyle":"-", "color":"#556d77"})
ax.tick_params(colors="#49636c")
ax.set_xlim(49.30,55.38)
ax.set_ylim(14.77,16.25)
ax.set_xlabel("局部轴 U（m）")
ax.set_ylabel("EGM2008 显示 Z（m）")
for spine in ax.spines.values():
    spine.set_color("#bdc9c9")
ax.legend(loc="upper right",frameon=False,fontsize=9)
fig.text(.12,.94,"106 栋东端候选入口",weight="bold",fontsize=23,va="top",color="#193b49")
fig.text(.12,.87,"V = 7.80 m · 门前坪、六级实心台阶与东侧校道",fontsize=12,va="top",color="#4e6875")
fig.text(.12,.045,"采样与断面来自同一最终保存版。平台和台阶的最低面位于显示地面以下。",fontsize=10,color="#203e4a")
fig.savefig(root/"visual"/"entry_support_profile.png",dpi=161)

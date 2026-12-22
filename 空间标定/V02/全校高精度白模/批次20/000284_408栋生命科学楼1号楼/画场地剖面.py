from pathlib import Path
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

p=Path(__file__).resolve().parent
report=json.loads((p/"408几何专项复验.json").read_text(encoding="utf-8"))
model=json.loads((p/"model.json").read_text(encoding="utf-8"))
plt.rcParams.update({"font.sans-serif":["Microsoft YaHei","DejaVu Sans"],"axes.unicode_minus":False,
                     "figure.facecolor":"#fbfcfe","axes.facecolor":"#fbfcfe","font.size":10})
fig, axes=plt.subplots(2,2,figsize=(13.2,8.2))
coords={"east":("东：报告厅门楼与校道","横轴 u / m"),
        "north":("北：主入口与旧生物楼前场","纵轴 v / m"),
        "south":("南：服务台阶与临路绿带","纵轴 v / m"),
        "west":("西：中庭侧勒脚","横轴 u / m")}
for ax,name in zip(axes.flat,("east","north","south","west"),strict=True):
    s=report["four_terrain_profiles"][name]
    points=[x["axis_m"] for x in s]
    base=[x["baseline_z"] for x in s]
    top=[x.get("support_z",math.nan) for x in s]
    ax.plot(points,base,label="保存地形面",lw=2.1,color="#597c51")
    ax.plot(points,top,label="脚下最高支承",lw=1.8,color="#b47328")
    ax.axhline(model["levels"][0]["floor_z_m"],color="#577995",ls="--",lw=1.,label="候选首层")
    ax.set(xlabel=coords[name][1],ylabel="项目显示 Z / m",ylim=(min(base)-.35,16.36))
    ax.set_title(coords[name][0],loc="left",weight="bold")
    ax.grid(alpha=.24)
axes[0,0].legend(loc="lower right",fontsize=8)
fig.suptitle("408 栋 1 号楼｜保存网格的四向场地剖面",fontsize=17,weight="bold",x=.475)
fig.subplots_adjust(left=.085,right=.97,top=.89,bottom=.11,hspace=.40,wspace=.24)
fig.text(.086,.038,"地形曲线采自 Campus_Model 内的局部地形面。台阶、铺地和首层均来自同一最终模型。",fontsize=9,color="#42555c")
fig.savefig(p/"visual"/"site_profiles.png",dpi=180,bbox_inches="tight",pad_inches=.19)
print("contact errors max",max(s["error_m"] for s in report["site_contacts"]))
print("correspondence",report["saved_model_sha256"],"doors",sum(row["connected_doorways"] for row in report["room_access"]))


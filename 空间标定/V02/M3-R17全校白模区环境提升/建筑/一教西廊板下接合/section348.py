"""Plot the accepted section along the recorded world-axis front of the slab."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fonts
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
data=json.loads((HERE/"板底、柱边和地坪的密剖.json").read_text("utf-8"))
plan=json.loads((HERE/"西廊南段实网托脚控制.json").read_text("utf-8"))
font=Path("C:/Windows/Fonts/msyh.ttc")
if font.exists():
    fonts.fontManager.addfont(font)
    plt.rcParams["font.family"]=fonts.FontProperties(fname=font).get_name()
plt.rcParams["axes.unicode_minus"]=False

grade=[(row["u"],g["z"]) for row in data["measured_rim"] for g in row["section"] if g["s"]== -4.522]
foot=[q for q in plan["row_checks"] if q["s"]>-4.69]
u=[q["u"] for q in foot]
bed=[q["z"]-plan["bed_embed_m"] for q in foot]
upper=plan["slab_underside_m"]
fig,axes=plt.subplots(2,1,figsize=(10.4,6.85),height_ratios=(1.,1.14),constrained_layout=True)
fig.suptitle("一教西廊南段板下支承   S = -4.522 m",fontsize=16,x=.055,ha="left")
for ax in axes:
    ax.set_facecolor("#fbfbfa")
    ax.grid(alpha=.20)
    ax.plot([r[0] for r in grade],[r[1] for r in grade],c="#777052",lw=2,label="原场地肩线")
    ax.axhline(upper,c="#414c58",lw=1.5,label="原楼板底 Z17.532")
    ax.fill_between(u,bed,[plan["top_m"]]*len(u),color="#7395a0",alpha=.55,label="新增实体勒脚")
    ax.axvline(plan["u_limits_m"][1],c="#4a6679",lw=1,ls="--")
    ax.set_ylabel("标高 Z（米）")
    ax.set_xlabel("沿廊方向 U（米，向北为正）")

axes[0].set_xlim(-15.75,-7.45)
axes[0].set_ylim(17.22,17.64)
axes[0].set_title("沿原板前缘的上坡支承",loc="left",fontsize=12)
axes[0].legend(loc="lower left",frameon=False,ncol=3,fontsize=9)
axes[1].set_xlim(-8.45,-7.35)
axes[1].set_ylim(14.20,17.80)
axes[1].set_title("靠阶端及下层开放槽",loc="left",fontsize=12)
axes[1].axvline(plan["shaft_start_u"],color="#81736d",ls=":",lw=1.2)
axes[1].axvline(plan["existing_stair_south_u"],color="#81736d",ls=":",lw=1.2)
axes[1].annotate("勒脚止于 U -7.795",xy=(-7.795,17.32),xytext=(-8.37,16.62),
                 arrowprops={"arrowstyle":"-","color":"#4a6679"},color="#334653")
axes[1].annotate("低层槽底 Z14.386",xy=(-7.63,14.386),xytext=(-8.21,15.17),
                 arrowprops={"arrowstyle":"-","color":"#777052"},color="#665d43")
axes[1].text(-7.69,17.59,"原柱南端",ha="left",fontsize=9,color="#605853")
axes[1].text(-7.448,17.59,"原六阶南端",ha="right",fontsize=9,color="#605853")
fig.savefig(HERE/"西廊南段托脚实测纵剖.png",dpi=148,facecolor="white")

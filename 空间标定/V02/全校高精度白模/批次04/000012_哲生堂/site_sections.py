"""Plot surveyed-reference and saved-display sections without touching either geometry."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

HERE=Path(__file__).resolve().parent
report=json.loads((HERE/"专项回读.json").read_text(encoding="utf-8"))
meta=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
fill=report["terrain"]["grade_display_volumes"]
for f in ("Microsoft YaHei","SimHei"):
    try:
        font_manager.findfont(f,fallback_to_default=False)
    except ValueError:
        continue
    plt.rcParams["font.family"]=f
    break
plt.rcParams["axes.unicode_minus"]=False
panels={
    "north_course":"北门—铺地—联路",
    "south_course":"南侧辅助门—南路",
    "east_high_corner":"东南高侧墙脚—东路",
    "west_low_corner":"西北低侧墙脚—西路",
}
figure,axies=plt.subplots(2,2,figsize=(12.6,7.5),layout="constrained")
figure.set_facecolor("#f7f8f6")
figure.suptitle(
    f"哲生堂场地保存版剖面  |  填 {fill['fill_display_m3']:.1f} m³ / 挖 {fill['cut_display_m3']:.1f} m³（显示量）",
    fontsize=16,color="#273631")
for key,ax in zip(panels,axies.flat):
    rows=report["terrain"]["dense_profile_curves"][key]
    coord="v" if key.endswith("course") else "u"
    x=np.array([r[coord] for r in rows])
    z1=np.array([r["TIN_z_m"] for r in rows])
    z2=np.array([r["mesh_z_m"] if r["mesh_z_m"] is not None else np.nan for r in rows])
    ax.plot(x,z1,ls=(0,(3,4)),lw=1.45,color="#5d6a61",label="冻结参考地形")
    ax.plot(x,z2,lw=2,color="#296f81",label="保存后显示地面")
    ax.fill_between(x,z1,z2,where=z2>z1,facecolor="#9cc4a9",alpha=.5,label="试显填方")
    ax.fill_between(x,z1,z2,where=z2<z1,facecolor="#d9a085",alpha=.52,label="试显挖方")
    if key=="north_course":
        L1=meta["levels"][0]["floor_z_m"]
        ax.plot([8.94,9.135,9.141],[L1,L1,L1-.014],lw=2.1,color="#ae5f39",label="石阶实读")
        ax.vlines(9.141,14.37,L1-.014,color="#ae5f39",lw=1.65)
    ax.set_title(panels[key],loc="left",fontsize=13)
    ax.set_ylabel("显示 Z（m）")
    ax.set_xlabel(f"局部 {coord}（m）")
    ax.grid(alpha=.22)
    ax.legend(loc="best",fontsize=8,ncols=2)
figure.savefig(HERE/"visual"/"site_cross_sections.png",dpi=165,bbox_inches="tight")
plt.close(figure)

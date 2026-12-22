"""Plot the reference and display grade along the east entrance axis."""
import json
from pathlib import Path
from matplotlib import pyplot as plt
from matplotlib import font_manager

p=Path(__file__).resolve().parent
data=json.loads((p/"model.json").read_text(encoding="utf8"))
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"]="Microsoft YaHei"
fig,ax=plt.subplots(figsize=(10.8,4.6),layout="constrained")
xyz=data["site_section"]
x=[row[0] for row in xyz]
ax.plot(x,[r[2] for r in xyz],":",lw=2.3,label="冻结校园显示地形")
ax.plot(x,[r[3] for r in xyz],lw=1.8,label="局部平顺显示地面")
start=x[0]-.20
landing=start+1.37
head=[start,landing,landing+.32,landing+.64,landing+.97]
floor=data["levels"][0]["floor_z_m"]
foot=min(xyz,key=lambda r:abs(r[0]-(head[-1]+.04)))[3]+.012
ax.step(head,[floor,floor-1/4*(floor-foot),floor-2/4*(floor-foot),floor-3/4*(floor-foot),foot],
        where="post",color="#544f41",lw=2.,label="入口平台与三阶")
ax.scatter([row[0] for row in xyz[::5]],[row[3] for row in xyz[::5]],c="#5a7267",marker=".",s=25)
ax.set(title="610 栋东入口 · 地形过渡剖面",xlabel="建筑局部 U 轴（米）",ylabel="项目显示高程（米）",
       xlim=(start,35))
ax.grid(alpha=.19)
ax.legend(loc="upper right")
fig.savefig(p/"610东入口接地剖面.png",dpi=140)

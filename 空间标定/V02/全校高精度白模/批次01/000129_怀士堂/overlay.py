"""Produce a 1:1 plan-check drawing from the emitted meshes and the frozen R001 polygon."""

import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parent
spec=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
b=spec["design_representation"]["campus_basis_transform"]
O=np.asarray(b["origin"])
x,y=(np.asarray(b[w]) for w in ("x_hat","y_hat"))
C=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
source=np.asarray(C["frozen_plan"]["coordinates"][0])-O
r001=Polygon(np.c_[source@x,source@y])
with gzip.open(ROOT/"geometry.json.gz","rt",encoding="utf8") as f:
    generated=json.load(f)
A=next(r for r in generated if r["id"]=="floor-B1")
body=np.asarray(A["vertices"])
B1=next(l["floor_z_m"] for l in spec["levels"] if l["id"]=="B1")
restored=unary_union([Polygon(np.c_[(body[f,:2]-O)@x,(body[f,:2]-O)@y])
                      for f in A["faces"] if len(f)==3 and np.max(np.abs(body[f,2]-B1))<1e-6])
for f in ("C:/Windows/Fonts/msyh.ttc","C:/Windows/Fonts/simhei.ttf"):
    if Path(f).exists():
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name()
        break
plt.rcParams["axes.unicode_minus"]=False
fig,ax=plt.subplots(figsize=(10.8,8.2))
fig.patch.set_facecolor("#f4f3ec")
ax.set_facecolor("#fcfcf7")
cx,cy=r001.exterior.xy
ax.fill(cx,cy,"#e8eddd")
ax.plot(cx,cy,color="#263f36",lw=2.6,label="冻结 R001 轮廓")
X,Y=restored.exterior.xy
ax.plot(X,Y,dashes=(2.4,2.8),color="#da8541",lw=1.65,label="白模实际 B1 楼板投影")
p=spec["paths"][0]["points"]
uv=np.asarray(p)[:,:2]-O
ax.plot(uv@x,uv@y,color="#9b365b",lw=1.22,label="北侧主门到礼堂")
ax.scatter([0],[0],s=40,c="#9b365b")
ax.annotate("北立面中点\n世界 XY 28.930664, -132.006356",(0,0),xytext=(-21.,3.55),
            arrowprops={"arrowstyle":"->","color":"#52615e"},fontsize=11)
ax.annotate("大草坪方向",(16.0,2.55),xytext=(16.0,-3.2),ha="center",fontsize=11,
            arrowprops={"arrowstyle":"-|>","color":"#263f36"})
ax.set_aspect("equal")
ax.set_xlim(-23,22)
ax.set_ylim(-38,7.4)
ax.set_xlabel("沿建筑正面轴，米")
ax.set_ylabel("沿建筑北向轴，米")
ax.grid(alpha=.137)
ax.legend(loc="lower right",frameon=False,fontsize=9.8)
fig.text(.125,.934,"怀士堂 · 冻结基线与实际模型叠合",fontsize=21,color="#263f36",weight="bold")
fig.text(.125,.892,"以北边端点生成米制建筑轴。台阶和檐挑由影像推定，另行建模。",fontsize=12.1,color="#465950")
fig.subplots_adjust(left=.12,right=.97,bottom=.08,top=.86)
(ROOT/"visual").mkdir(exist_ok=True)
fig.savefig(ROOT/"visual/footprint_overlay.png",dpi=148)
print("R001 vs generated base sym-diff m2",r001.symmetric_difference(restored).area)

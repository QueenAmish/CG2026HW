"""Draw the 505 display wall outline and approach grade against the fixed survey inputs."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from shapely.geometry import Polygon, box

from plan_098 import E, FLOORS, N, PORT, S, W, inverse

ROOT = Path(__file__).resolve().parent
CAMPUS = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8-sig"))
MODEL = json.loads((ROOT / "model.json").read_text(encoding="utf8"))
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"] = font_manager.FontProperties(fname="C:/Windows/Fonts/msyh.ttc").get_name()

figure, (axis, section) = plt.subplots(2, 1, figsize=(12, 7.4), height_ratios=(1.22, 1))
figure.subplots_adjust(left=.093, bottom=.1, right=.96, top=.93, hspace=.49)

frozen = Polygon([inverse(x, y) for x, y in CAMPUS["frozen_plan"]["coordinates"][0]])
display = box(W, S, E, N)
for geom, color, linestyle, label in ((frozen, "#222c33", "-", "冻结 R001"), (display, "#a02c39", "--", "白模墙身")):
    x, y = geom.exterior.xy
    axis.plot(x, y, color=color, linewidth=2.0, linestyle=linestyle, label=label)
axis.fill(*display.exterior.xy, color="#b6867f", alpha=.14)
axis.axvline(PORT, ymin=.52, ymax=.9, color="#23666d", linestyle=":")
axis.annotate("北侧进入", xy=(PORT, N+.1), xytext=(PORT+.75, N+4.05),
              arrowprops={"color":"#23666d", "arrowstyle":"->"}, color="#23666d")
axis.legend(loc="upper right", frameon=False)
axis.set_xlim(-2, 49)
axis.set_ylim(-2, 18.8)
axis.set_aspect("equal")
axis.set_title(f"505 栋墙身和冻结轮廓 · 面积 {display.area:.1f} / {frozen.area:.1f} m² · IoU {display.intersection(frozen).area/display.union(frozen).area:.4f}")
axis.set_xlabel("本栋局部 X（米）")
axis.set_ylabel("局部 Y（米）")

rows = MODEL["contact_section"]
section.plot([row[1] for row in rows], [row[2] for row in rows], color="#303741", label="冻结参考地形")
section.plot([row[1] for row in rows], [row[3] for row in rows], color="#257d79", linewidth=2, label="独立显示补片")
section.step([11.6,12.742,13.182,13.661],[FLOORS[1],FLOORS[1]-.172,FLOORS[1]-.338,FLOORS[1]-.338],
             where="post", color="#a02c39", linewidth=1.8, label="门槛与台阶")
section.fill_between([row[1] for row in rows], [row[2] for row in rows], [row[3] for row in rows],
                     color="#80bbad", alpha=.19)
section.set_title("北门纵剖 · 显示标高沿用项目 EGM2008 口径")
section.set_xlabel("沿入口向北的局部 Y（米）")
section.set_ylabel("显示 Z（米）")
section.legend(loc="best", frameon=False)
for a in (axis, section):
    a.grid(alpha=.16)
    a.spines[["top","right"]].set_visible(False)
figure.savefig(ROOT / "轮廓叠合和北门接地剖面.png", dpi=145)
print(display.intersection(frozen).area / display.union(frozen).area)

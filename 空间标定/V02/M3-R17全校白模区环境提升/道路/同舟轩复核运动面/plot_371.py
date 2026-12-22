"""Map the actual native footprint, active paving mask, and surveyed tree feet."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import PolyCollection
from matplotlib.patches import Circle
import numpy as np


HERE = Path(__file__).resolve().parent


def main():
    font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
    plt.rcParams["font.family"] = "Microsoft YaHei"
    plt.rcParams["axes.unicode_minus"] = False
    data = json.loads((HERE / "实网保存着色与树脚.json").read_text(encoding="utf8"))
    p0, p1 = np.asarray((324.95, 366.66)), np.asarray((332.88, 369.62))
    axis = (p1 - p0) / np.linalg.norm(p1 - p0)
    side = np.array((-axis[1], axis[0])) * .825
    first, last = p0 + axis * .36, p1 - axis * .36
    paving = np.array((first + side, last + side, last - side, first - side))
    figure, (overview, detail) = plt.subplots(1, 2, figsize=(11.5, 6.1), layout="constrained")
    faces = [[point[:2] for point in face["xyz"]] for face in data["root_slot_footprint_faces"]]
    for panel, xlim, ylim, title in ((overview, (317., 360.), (348., 393.), "已登记的 371 场地与八个树脚"),
                                     (detail, (324.6, 330.6), (365.8, 370.3), "西引道北沿的现有树脚")):
        panel.add_collection(PolyCollection(faces, facecolors="#d7e3bd", edgecolors="none", label="代码120的原场地"))
        panel.fill(*paving.T, color="#b89e81", label="两根边石之间的原水洗石遮罩")
        for row in data["root_checks"]:
            x, y = row["root_xyz"][:2]
            if row["stone_factor"] > .5:
                panel.add_patch(Circle((x, y), .325, color="#719251", label="向草地开放的根颈范围"))
                panel.scatter(x, y, color="#763527", s=18, zorder=4)
                panel.annotate("24460", (x, y), xytext=(6, 10), textcoords="offset points", color="#763527")
            else:
                panel.scatter(x, y, color="#32503c", s=18, zorder=4)
        panel.set(xlim=xlim, ylim=ylim, aspect="equal", title=title, xlabel="V01 向东（m）", ylabel="V01 向北（m）")
        panel.grid(alpha=.28)
    detail.legend(loc="upper left", frameon=True, fontsize=8)
    figure.suptitle("同舟轩西侧 · 已保存的材质域、步面和树脚", fontsize=16, color="#253b4c")
    figure.savefig(HERE / "371原引道和树脚控制.png", dpi=140, facecolor="white")


if __name__ == "__main__":
    main()

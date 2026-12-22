"""Draw the two pad/bridge contacts from the saved mesh rays."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np


HERE = Path(__file__).resolve().parent
PLOT = HERE / "桥头保存网格纵剖.png"


def main():
    font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
    plt.rcParams["font.family"] = "Microsoft YaHei"
    plt.rcParams["axes.unicode_minus"] = False
    lines = json.loads((HERE / "工作/桥头保存版纵剖读数.json").read_text(encoding="utf8"))
    figure, axes = plt.subplots(2, 1, figsize=(11.7, 7.0), layout="constrained")
    for panel, (key, collection) in zip(axes, lines.items(), strict=True):
        data = np.asarray(collection, dtype=float)
        distance = data[:, 0]
        panel.plot(distance, data[:, 2], color="#607357", label="原干岸与既有灰色岸道", linewidth=2.2)
        panel.plot(distance, data[:, 1], color="#334960", label="既有桥踏面", linewidth=2.0)
        panel.plot(distance, data[:, 3], color="#b25d3f", label="新增石铺上沿", linewidth=1.65)
        panel.axvline(0., color="#78848a", linestyle="--", linewidth=.9)
        panel.set(ylabel="V01 显示高程（m）", xlabel="从原桥脚沿中线距离（m）",
                  title="东北桥脚接既有沿湖步面" if "NORTH" in key else "西南桥脚接短站坪")
        panel.spines[["top", "right"]].set_visible(False)
        panel.legend(frameon=False, fontsize=9)
        panel.grid(alpha=.28)
    figure.suptitle("园西湖桥头 · 保存网格沿实际步线回读", fontsize=17, color="#243b51")
    figure.savefig(PLOT, dpi=142, facecolor="white")


if __name__ == "__main__":
    main()

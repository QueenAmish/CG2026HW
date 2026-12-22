"""从怀士堂独立试件已提取的网格切线绘制同尺度前后剖面。"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection


ROOT = Path(__file__).resolve().parent / "怀士堂北门构造"
SOURCE = ROOT / "承梁及柱头保存剖面.json"


def main():
    record = json.loads(SOURCE.read_text(encoding="utf-8"))
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    gray, dark_blue = "#667170", "#196d78"
    styles = {
        "roof-portico": (gray, 2, "原屋檐"), "portico-columns": (gray, 1, "原砖柱／柱帽"),
        "R17-000129-N-PORTICO-BEAM": (dark_blue, 2, "新承梁"),
        "R17-000129-N-PORTICO-CAP-W": (dark_blue, 1.25, "新雀替"),
    }
    figure, panels = plt.subplots(1, 2, figsize=(9.2, 5.1), sharex=True, sharey=True,
                                 layout="constrained", facecolor="white")
    figure.suptitle("怀士堂北门廊　西列柱中轴保存剖面", fontweight="bold", fontsize=16)
    x0, x1, z0, z1 = record["plot_bounds"]
    for index, (panel, title) in enumerate(zip(panels, ("补件前", "补件后"), strict=True)):
        for key, (color, size, label) in styles.items():
            if index or not key.startswith("R17"):
                segments = record["curves"][key]
                segments = [pair for pair in segments if min(p[1] for p in pair) < z1 and max(p[1] for p in pair) > z0]
                panel.add_collection(LineCollection(segments, colors=color, linewidths=size, label=label))
        panel.set_title(title, loc="left", fontsize=12, pad=10)
        panel.set(xlim=(x0, x1), ylim=(z0, z1), xlabel="本栋 V 向北（m）", aspect="equal")
        panel.set_xticks([-.75, -.5, -.25, 0, .25, .5])
        panel.grid(color="#dce3e1", alpha=.7, linewidth=.55)
        panel.spines[["top", "right"]].set_visible(False)
    panels[0].set_ylabel("项目显示 Z（m）")
    panels[0].annotate("檐底露缝", (0.05, 26.52), (-.72, 26.68), arrowprops={"arrowstyle": "->"})
    panels[1].annotate("承梁接入原屋檐", (.13, 26.77), (-.68, 27.34),
                       arrowprops={"arrowstyle": "->", "color": dark_blue}, color=dark_blue)
    panels[1].annotate("雀替落入原柱帽", (.05, 26.04), (-.78, 25.76),
                       arrowprops={"arrowstyle": "->", "color": dark_blue}, color=dark_blue)
    figure.savefig(ROOT / "承梁及柱头同轴剖面.png", dpi=155, facecolor=figure.get_facecolor())
    plt.close(figure)


if __name__ == "__main__":
    main()

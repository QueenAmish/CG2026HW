"""以保存网格提取的线段画出广寒宫北檐的同轴穿缝剖面。"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection


ROOT = Path(__file__).resolve().parent / "广寒宫下檐构造"
record = json.loads((ROOT / "下檐朝北局部剖面.json").read_text(encoding="utf-8"))
u, v, z = record["center"]
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
fig, plots = plt.subplots(1, 2, figsize=(9.1, 4.8), sharex=True, sharey=True, layout="constrained")
fig.suptitle(f"广寒宫北檐实体剖面　U = {u:.3f} m", fontsize=15, fontweight="bold")
for index, (plot, name) in enumerate(zip(plots, ("原檐边", "独立补件"), strict=True)):
    for code, segments in record["curves"].items():
        new = code.startswith("R17-")
        if not index and new:
            continue
        plot.add_collection(LineCollection(segments, colors="#19707c" if new else "#576463",
                                           linewidths=2.1 if new else 1.4))
    plot.set(title=name, xlim=(v - .24, v + .135), ylim=(z - .20, z + .11), xlabel="本栋 V 向北（m）", aspect="equal")
    plot.spines[["top", "right"]].set_visible(False)
    plot.grid(color="#e5eae9", linewidth=.55)
    plot.annotate("檐边封口" if index else "原檐边露口", (v, z), (v - .19, z + .075),
                  color="#19707c" if index else "#273237",
                  arrowprops={"arrowstyle": "->", "color": "#19707c" if index else "#273237"})
plots[0].set_ylabel("项目显示 Z（m）")
fig.savefig(ROOT / "下檐朝北局部剖面.png", dpi=155)
plt.close(fig)

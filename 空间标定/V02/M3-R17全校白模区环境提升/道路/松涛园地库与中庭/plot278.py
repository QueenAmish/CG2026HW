"""Draw signed ground and stair sections with the actual B1 footprint."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.collections import LineCollection
import numpy as np


HERE = Path(__file__).resolve().parent
WORK = HERE / "工作"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def main():
    font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
    plt.rcParams["font.family"] = "Microsoft YaHei"
    plt.rcParams["axes.unicode_minus"] = False
    plan = read(HERE / "松涛园地下区限界.json")
    uses = read(HERE / "松涛园独立重开与通路复验.json")
    sections = read(WORK / "真网南北与原梯间切线.json")
    fig = plt.figure(figsize=(13.8, 7.9), layout="constrained")
    grid = fig.add_gridspec(2, 2, width_ratios=(.88, 1.3))
    ax = fig.add_subplot(grid[:, 0])
    boundary = np.asarray(plan["outline"] + plan["outline"][:1])
    ax.fill(*boundary.T, color="#ceded8", alpha=.7, label="地下周壁芯内的剪切范围")
    ax.plot(*boundary.T, color="#497d73", linewidth=1.1)
    hard = np.asarray(plan["protected_grade_xy"])
    ax.scatter(hard[:, 0], hard[:, 1], color="#626b94", s=10, label="外部原门阶和步路")
    recovered = np.asarray([row["xyz"] for row in uses["working_routes"] if row["recovered_stair_or_room"]])
    ax.scatter(recovered[:, 0], recovered[:, 1], color="#c26035", s=15, label="恢复首击的原下梯")
    for i, row in enumerate(sections):
        xy = np.asarray(row["values"], dtype=float)[:, 0]
        ax.plot((row["x"], row["x"]), (min(xy), max(xy)), linestyle="--", linewidth=1., color="#707882")
        ax.annotate("剖面 " + "AB"[i], (row["x"], max(xy)), xytext=(4, 4), textcoords="offset points", fontsize=8)
    ax.set(xlim=(336., 466.), ylim=(291., 378.), xlabel="V01 向东（m）", ylabel="V01 向北（m）", title="签名地下周壁限界")
    ax.set_aspect("equal")
    ax.grid(alpha=.24)
    ax.legend(loc="lower left", fontsize=8, frameon=False)
    for i, row in enumerate(sections):
        ax = fig.add_subplot(grid[i, 1])
        data = np.asarray(row["values"], dtype=float)
        y = data[:, 0]
        for j, color, width, name in ((1, "#98543c", 1.45, "原公共地表"), (2, "#48816d", 2.05, "裁接后公共地表"),
                                       (3, "#274966", 2.0, "原 B1 楼板"), (4, "#73808c", 1.55, "原首层板底"),
                                       (5, "#b07633", 1.75, "原下梯踏面")):
            if np.isfinite(data[:, j]).any():
                ax.plot(y, data[:, j], color=color, linewidth=width, label=name)
        side = row["side_edges_yz"]
        if side:
            ax.add_collection(LineCollection(side, colors=["#69734c"], linewidths=1.3, label="保留土体切侧"))
        ax.set(xlim=(y.min(), y.max()), ylim=(8.7, 14.25), xlabel="V01 向北（m）", ylabel="显示高程（m）",
               title=f"剖面 {'AB'[i]} · {row['name']}，X = {row['x']:.1f} m")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(loc="lower right", fontsize=7.5, ncol=2, frameon=False)
        ax.grid(alpha=.24)
    fig.suptitle("松涛园 359 栋 · 实际场地与负一层通路", fontsize=17, color="#257467")
    fig.savefig(HERE / "松涛园场地限界和保存剖面.png", dpi=143, facecolor="white")


if __name__ == "__main__":
    main()

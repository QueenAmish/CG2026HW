"""Plot the four saved-ground contact profiles from the independent review."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties


HERE = Path(__file__).resolve().parent


def main():
    font = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    report = json.loads((HERE / "保存母版复验.json").read_text(encoding="utf-8"))
    data = {r["id"]: r["profile"] for r in report["profiles"]}
    wells = report["mesh_support_before_after"]
    placements = {"371 west-platform-long": ("同舟轩 · 木台纵剖", "建筑局部 v / m", None),
                  "371 gallery-cross": ("同舟轩 · 展室横剖", "建筑局部 u / m", None),
                  "359 west approach": ("松涛园 · 南弧西段 X=386.2 m", "V01 Y / m", 386.2),
                  "359 east approach": ("松涛园 · 南弧东段 X=419.7 m", "V01 Y / m", 419.7)}
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 7.2), layout="constrained")
    for ax, (key, (name, label, canteen_x)) in zip(axes.flat, placements.items(), strict=True):
        track = data[key]
        s = [v["station"] for v in track]
        pre = [v["z_before_m"] for v in track]
        after = [v["z_after_m"] for v in track]
        ax.plot(s, pre, "--", color="#91757a", linewidth=1.3, label="初版地表")
        ax.plot(s, after, color="#247879", linewidth=1.55, label="回读修正地表")
        ax.fill_between(s, pre, after, color="#7ca89a", alpha=.20, linewidth=0)
        if key == "371 west-platform-long":
            ax.plot([0, 12.34], [9.50, 9.50], "-", color="#3c464c", linewidth=1.5, label="木台保存面")
        elif key == "371 gallery-cross":
            ax.plot((0, 8.1), (9.58, 9.58), "-", color="#3c464c", linewidth=1.5, label="展室保存面")
        else:
            used_label = False
            for component in wells:
                if not component["id"].startswith("359 "):
                    continue
                best_x = min(component["probes"], key=lambda r: abs(r["xy_m"][0] - canteen_x))["xy_m"][0]
                near = [p for p in component["probes"] if p["xy_m"][0] == best_x]
                ax.plot([p["xy_m"][1] for p in near], [p["top_m"] for p in near], "o-", markersize=2.7, linewidth=1.35,
                        color="#3c464c", label="踏步及平台保存面" if not used_label else None)
                used_label = True
        ax.set(title=name, xlabel=label, ylabel="显示 Z / m")
        ax.title.set_fontproperties(font)
        ax.xaxis.label.set_fontproperties(font)
        ax.yaxis.label.set_fontproperties(font)
        ax.legend(prop=font, loc="best", framealpha=.85)
        ax.grid(color="#9c9990", alpha=.29, linewidth=.55)
    fig.suptitle("R10 同坐标接地剖面", fontproperties=font, fontsize=14)
    fig.savefig(HERE / "接地剖面对照.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    main()

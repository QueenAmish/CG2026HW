"""Create a coordinate lookup map for the saved grass-root batches."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import FontProperties
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    fonts = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    layers = read(HERE / "草被落位与来源.json")
    with np.load(HERE / "草被落点.npz") as coords:
        plants = np.concatenate([coords[k][:, :2] for k in coords.files if k.endswith("_xyz_m")])
        wet = coords["wet_joint_crevice_xyz_m"][:, :2].copy()
    candidate = V02 / "M3-全校园环境精修/精修几何指标.json"
    shoreline = next(p for p in read(candidate)["lakes"] if p["id"] == "way/300957326")
    water = np.asarray(shoreline["water_outline_display"]["coordinates"][0])
    routes = read(ROOT / "园林/构件与坐标.json")["footpaths"]
    cmap = LinearSegmentedColormap.from_list("cover count", ("#ecf0d6", "#8eaa53", "#3b6144", "#204b42"))

    fig, axs = plt.subplots(1, 2, figsize=(13.6, 7), width_ratios=(1.25, 1.), layout="constrained")
    for ax, xlim, ylim in zip(axs, [(246, 347), (278,306.7)], [(298, 400), (328.4,350)], strict=True):
        ax.set_facecolor("#f4f6ed")
        ax.fill(water[:, 0], water[:, 1], facecolor="#d9ebe7", edgecolor="#739a99", linewidth=.8)
        hiss = ax.hist2d(plants[:, 0], plants[:, 1], bins=(np.arange(246,348,.62), np.arange(298,400.8,.62)),
                        cmin=1, cmap=cmap, vmin=0, vmax=150, rasterized=True)
        for walk in routes:
            width = walk["clear_width_m"]
            line = np.asarray(walk["centerline_xy_m"])
            ax.plot(line[:, 0], line[:, 1], color="#b99672", linewidth=.7 + .19 * width, dashes=(5, 3), alpha=.79)
        ax.grid(color="#a0aa9c", alpha=.24, linewidth=.45)
        ax.set(xlim=xlim, ylim=ylim, xlabel="V01 X / m", ylabel="V01 Y / m", aspect="equal")
    fig.colorbar(hiss[3], ax=axs[1], shrink=.61, label="簇数 / 0.38 m²").ax.yaxis.label.set_fontproperties(fonts)
    axs[0].set_title(f"照片定位后的四个近景覆盖范围 · {layers['count']:,} 簇", fontproperties=fonts, fontsize=12)
    axs[1].set_title("亭台周围的低湿痕落位", fontproperties=fonts, fontsize=11)
    axs[1].scatter(wet[::8, 0], wet[::8, 1], s=2.2, color="#355178", alpha=.82, label="窄缝湿草抽样")
    axs[1].plot([291.44], [339.46], marker="+", color="#b76c87", markersize=9, linestyle="None", label="亭顶平面定位")
    axs[1].legend(loc="upper left", prop=fonts, framealpha=.92)
    for x, y, name in ((263.5, 309.7, "松园路"), (330.5, 370.8, "同舟轩"), (286.5, 344.0, "亭台"), (292.8, 382.8, "北岸")):
        axs[0].text(x, y, name, color="#273b34", fontsize=9, fontproperties=fonts,
                    bbox={"facecolor": "#f2f5e7", "edgecolor": "none", "alpha": .88, "pad": 1.4})
    fig.savefig(HERE/"草被布点图.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()

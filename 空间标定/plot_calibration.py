"""Plot the metric overlays used to review the Blender coordinate reference."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.font_manager as fonts
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MultipleLocator


def polygons(layer):
    for feature in layer:
        xy = np.asarray(feature["vertices"])[:, :2] + feature["anchor"][:2]
        yield from (xy[face] for face in feature["faces"])


def lines(layer):
    for feature in layer:
        for line in feature["paths"]:
            yield np.asarray(line)[:, :2] + feature["anchor"][:2]


def plot(payload, target):
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        fonts.fontManager.addfont(str(font))
        plt.rcParams["font.family"] = fonts.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["font.size"] = 10

    layers = payload["layers"]
    relief = layers["terrain"][0]
    shape = (relief["properties"]["rows"], relief["properties"]["columns"], 3)
    raster = np.asarray(relief["vertices"]).reshape(shape)
    fig, ax = plt.subplots(figsize=(12.8, 9.5), facecolor="#f5f4f0")
    fig.subplots_adjust(left=0.095, right=0.91, top=0.865, bottom=0.16)
    fig.text(0.095, 0.966, "中大南校园 · 坐标标定底稿 V01", va="top", fontsize=23, color="#271c18", weight="bold")
    fig.text(0.095, 0.907, "UTM 49N 网格东、北方向  ·  平面显示单位为米", va="center", fontsize=11, color="#534944")
    ax.set_facecolor("#f0eee8")
    ground = ax.pcolormesh(raster[:, :, 0], raster[:, :, 1], raster[:, :, 2], shading="nearest", cmap="YlGn", alpha=0.53, vmin=0, vmax=26, rasterized=True)
    if layers["water"]:
        ax.add_collection(PolyCollection(list(polygons(layers["water"])), facecolor="#6fadc6", edgecolor="none", antialiased=False, zorder=3))
    if layers["roads"]:
        ax.add_collection(LineCollection(list(lines(layers["roads"])), colors="#536369", linewidths=0.65, alpha=0.80, zorder=4))
    ax.add_collection(PolyCollection(list(polygons(layers["buildings"])), facecolor="#d4b684", edgecolor="none", antialiased=False, zorder=5))
    ax.add_collection(LineCollection(list(lines(layers["boundary"])), colors="#943b28", linewidths=1.6, zorder=6))

    offsets = {"计算原点": (8, -15), "怀士堂": (8, -12), "惺亭": (-28, 8), "格兰堂": (8, 12), "马丁堂": (8, -10), "南校园图书馆": (7, 8), "北门": (8, 8)}
    for point in payload["checks"]:
        x, y, _z = point["expected_xyz_m"]
        label = point["name"]
        if point["source_id"] == "clip-bbox":
            continue
        ax.scatter(x, y, s=28 if label == "计算原点" else 14, marker="+", lw=1.2, color="#6b211b", zorder=7)
        ax.annotate(label, (x, y), xytext=offsets.get(label, (8, 8)), textcoords="offset points", fontsize=8, color="#351c18", zorder=8, bbox={"facecolor": "#fffcf1", "alpha": 0.80, "edgecolor": "none", "pad": 1.0})

    ax.axvline(0, color="#8a7c71", lw=0.65, ls="--", alpha=0.55, zorder=2)
    ax.axhline(0, color="#8a7c71", lw=0.65, ls="--", alpha=0.55, zorder=2)
    ax.set_aspect("equal")
    ax.set_xlim(raster[:, :, 0].min() - 65, raster[:, :, 0].max() + 65)
    ax.set_ylim(raster[:, :, 1].min() - 65, raster[:, :, 1].max() + 65)
    ax.set_xlabel("X  投影东向差值（m）")
    ax.set_ylabel("Y  投影北向差值（m）")
    ax.xaxis.set_major_locator(MultipleLocator(200))
    ax.yaxis.set_major_locator(MultipleLocator(200))
    ax.grid(alpha=0.20, color="#555651", linewidth=0.5)
    for spine in ax.spines.values():
        spine.set_color("#c8bcae")

    ax.annotate("格网北", xy=(0.95, 0.94), xytext=(0.95, 0.87), xycoords="axes fraction", ha="center", color="#352d28", fontsize=9, arrowprops={"arrowstyle": "-|>", "color": "#352d28", "lw": 1.35})
    xmin, _xmax = ax.get_xlim()
    ymin, _ymax = ax.get_ylim()
    bar_x, bar_y = xmin + 95, ymin + 76
    ax.plot([bar_x, bar_x + 200], [bar_y, bar_y], color="#302820", lw=2.1, zorder=9, solid_capstyle="butt")
    ax.text(bar_x + 100, bar_y + 17, "200 m", color="#302820", ha="center", fontsize=9, zorder=9)
    handles = [
        Line2D([0], [0], color="#943b28", lw=1.6, label="OSM 校界"),
        Patch(facecolor="#d4b684", label="建筑轮廓"),
        Line2D([0], [0], color="#536369", lw=0.85, label="道路中心线"),
        Patch(facecolor="#6fadc6", label="水面轮廓"),
        Line2D([0], [0], color="#6b211b", marker="+", lw=0, label="数值检查点"),
    ]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.50, -0.145), frameon=False, ncol=5, fontsize=9)
    cbar = fig.colorbar(ground, ax=ax, fraction=0.036, pad=0.025, aspect=31)
    cbar.set_label("FABDEM 地面估算（m，EGM2008）", color="#534944", fontsize=10)
    cbar.outline.set_edgecolor("#bcb6a9")
    fig.savefig(target, dpi=156)
    plt.close(fig)

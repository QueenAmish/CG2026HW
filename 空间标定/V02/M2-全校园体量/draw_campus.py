"""Produce the full-campus review sheets from the same Blender scene."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
INK, MUTED, PAPER = "#20312d", "#506460", "#f7f7f1"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def header(size, title, subtitle):
    fig = plt.figure(figsize=size, facecolor=PAPER)
    fig.text(.056, .958, title, color=INK, fontsize=24, weight="bold", va="top")
    fig.text(.057, .901, subtitle, color=MUTED, fontsize=10.5, va="top")
    return fig


def save(figure, path):
    figure.savefig(path, dpi=150, facecolor=PAPER)
    plt.close(figure)


def raw(ax, folder, view, map_coords=False):
    settings = {}
    if map_coords:
        x, y, _ = view["target_xyz_m"]
        width = view["ortho_scale_m"]
        height = width * view["resolution_px"][1] / view["resolution_px"][0]
        settings["extent"] = (x - width / 2, x + width / 2, y - height / 2, y + height / 2)
    ax.imshow(plt.imread(folder / view["image"]), interpolation="none", **settings)
    ax.axis("off")


def mapped_features(data):
    found = {}
    targets = (
        ("怀士堂", "怀士堂", (-22, 12)), ("南校园图书馆", "南校园图书馆", (15, -14)),
        ("格兰堂", "格兰堂", (-12, 16)), ("英东体育馆", "英东体育馆", (7, -17)),
    )
    for text, label, offset in targets:
        hit = next((r for r in data["mass_outlines"] if text in r["name"]), None)
        if hit:
            found[label] = shape(hit["shape"]).representative_point(), offset
    for label, offset in (("园东湖", (15, -14)), ("园西湖", (-9, -14)), ("松园湖", (19, 12))):
        hit = next((r for r in data["water"] if r["name"] == label), None)
        if hit:
            found[label] = shape(hit["geometry_local"]).representative_point(), offset
    return found


def top_view(folder, info, maps, stat):
    fig = header((15.2, 10.4), "中山大学南校园 · 全校园体量总览", "北向正射白模　｜　建筑、地形、道路、水体与植被分布")
    ax = fig.add_axes([.060, .128, .715, .725])
    raw(ax, folder, info, map_coords=True)
    for label, (p, offset) in mapped_features(maps).items():
        ax.annotate(label, (p.x, p.y), xytext=offset, textcoords="offset points", fontsize=9.1, color=INK,
                    va="center", ha="center", arrowprops={"arrowstyle": "-", "color": "#597371", "lw": .72},
                    bbox={"boxstyle": "round,pad=.23", "fc": PAPER, "ec": "#bac9c3", "alpha": .94})
    ax.text(.949, .945, "N", transform=ax.transAxes, ha="center", color=INK, fontsize=10, weight="bold")
    ax.annotate("", (.949, .927), (.949, .865), xycoords="axes fraction",
                arrowprops={"arrowstyle": "-|>", "lw": 1.2, "color": INK})
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    x, y = xmin + 65, ymin + 55
    ax.plot([x, x + 100], [y, y], color=INK, lw=2.2)
    ax.text(x + 50, y + 13, "100 m", ha="center", fontsize=9, color=INK)
    fig.text(.793, .805, f"{stat['registered_volume_preview_count']} 个建筑部件", color=INK, fontsize=16, weight="bold")
    fig.text(.794, .739, "连续校园地表", color=MUTED, fontsize=10)
    fig.text(.794, .693, f"{stat['vegetation_summary']['display_tree_proxy_count']:,} 个植被体量代理", color=MUTED, fontsize=10)
    legend = [Patch(facecolor=h, label=name) for name, h in (
        ("建筑体量", "#ece5d6"), ("车行与步行线", "#929b98"), ("运动场和绿地", "#aeba95"),
        ("有水平面试显的水体", "#6a99ac"), ("其余参考岸线", "#79a0a6"), ("树冠代理", "#52764c"))]
    fig.legend(handles=legend, loc="upper left", bbox_to_anchor=(.783, .625), frameon=False,
               fontsize=9.3, labelspacing=.89, labelcolor=INK)
    fig.text(.057, .047, "局部米制坐标与 EGM2008 显示高程　｜　© OpenStreetMap contributors", color=MUTED, fontsize=8.6)
    save(fig, folder / "全校北向总览.png")


def oblique(folder, info, stats):
    fig = header((15.4, 10.5), "全校园三维白模", "原生地形的空间走势保留，小范围整平与随坡接合共同完成建筑接地。")
    ax = fig.add_axes([.048, .135, .902, .731])
    raw(ax, folder, info)
    mode = stats["registered_building_grade_modes"]
    fig.text(.065, .086, f"{mode.get('balanced_platform',0)} 处挖填平衡试显　｜　{mode.get('conforming_bottom',0)} 个随坡接地体量",
             fontsize=10.5, color=MUTED)
    save(fig, folder / "全校园三维总览.png")


def zoom_views(folder, views):
    fig = header((15.2, 7.2), "中轴与园东 · 白模空间对照", "同一份 Blender 场景的局部正交斜视")
    for x, key, name in ((.052, "axis", "中轴与草坪"), (.514, "east", "园东湖与亲新广场")):
        fig.text(x, .788, name, color=INK, fontsize=12.4, weight="bold")
        ax = fig.add_axes([x, .124, .433, .623])
        raw(ax, folder, views[key])
    fig.text(.058, .049, "道路、树群与建筑共用显示地表。树冠为可隐藏的程序化层。", color=MUTED, fontsize=9.4)
    save(fig, folder / "中轴与园东局部.png")


def draw(folder):
    plt.rcParams.update({"font.sans-serif": ["Microsoft YaHei", "Noto Sans CJK SC", "DejaVu Sans"],
                         "axes.unicode_minus": False})
    stat = read(folder / "全校园体量统计.json")
    views = read(folder / "相机与渲染.json")
    top_view(folder, views["top"], read(folder / "校内空间数据.json"), stat)
    oblique(folder, views["oblique"], stat)
    zoom_views(folder, views)
    print("wrote the annotated campus map and two 3D comparison sheets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    draw(parser.parse_args().output)

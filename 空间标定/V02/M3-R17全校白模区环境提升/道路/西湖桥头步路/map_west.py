"""Plot the saved and identified West Lake bridge approaches in V01 coordinates."""

import gzip
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
PLAN = STAGE / "工作/精修/显示计算"
INDEX = PLAN / "西湖园林周边地表.json"
PACK = PLAN / "西湖园林周边地表.npz"
BRIDGE = PLAN / "园西湖石材.json.gz"
WINDOW = (-495., -416., -438., -345.)


def load():
    metadata = json.loads(INDEX.read_text(encoding="utf8"))
    with gzip.open(BRIDGE, "rt", encoding="utf8") as stream:
        bridge = json.load(stream)
    return metadata, np.load(PACK), bridge


def terrain_categories(metadata, package):
    for index in (6, 7, 8, 9, 13, 14, 15):
        object_id, name, group, materials = metadata["objects"][index]
        triangles = package[f"p{index}"]
        slot_ids = package[f"m{index}"]
        reduced = (triangles[:, :, 0].min(1) <= WINDOW[2]) & (triangles[:, :, 0].max(1) >= WINDOW[0])
        reduced &= (triangles[:, :, 1].min(1) <= WINDOW[3]) & (triangles[:, :, 1].max(1) >= WINDOW[1])
        for slot in np.unique(slot_ids[reduced]):
            mat = materials[int(slot)]
            if "园西湖" in mat:
                kind = "水面"
            elif "临水石面" in mat:
                kind = "岸脚和石护面"
            elif "步行硬地" in mat or "车道" in mat:
                kind = "现有硬路"
            elif "site" in mat or "court" in mat:
                kind = "已登记单栋场地"
            else:
                kind = "地表与绿地"
            yield kind, object_id, mat, triangles[reduced & (slot_ids == slot)]


def main():
    from matplotlib import font_manager
    font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
    plt.rcParams["font.family"] = "Microsoft YaHei"
    plt.rcParams["axes.unicode_minus"] = False
    metadata, pack, bridge = load()
    paving_path = HERE / "桥头实铺与草木避让.geojson"
    pavement = json.loads(paving_path.read_text(encoding="utf8"))["features"] if paving_path.exists() else []
    bounds = [(-479., -412., -460., -388.), (-475., -381., -440., -350.)]
    fig, rows = plt.subplots(1, 2, figsize=(13.4, 7.5), layout="constrained")
    palette = {"地表与绿地": "#dae3bc", "已登记单栋场地": "#e7d0a4", "现有硬路": "#a8a5a1",
               "水面": "#6fabb9", "岸脚和石护面": "#b6a080"}
    groups = list(terrain_categories(metadata, pack))
    deck_a = np.asarray(bridge["origin"])
    deck_b = deck_a + bridge["length"] * np.asarray(bridge["frame"][0])
    for ax, area, name in zip(rows, bounds, ("西南桥头与既有路地", "东北桥头、沿湖硬地与转角")):
        for kind in palette:
            selected = [tri for group, ident, mat, tri in groups if group == kind]
            if not selected:
                continue
            polygons = np.concatenate(selected)
            apart = (polygons[:, :, 0].min(1) > area[2]) | (polygons[:, :, 0].max(1) < area[0])
            apart |= (polygons[:, :, 1].min(1) > area[3]) | (polygons[:, :, 1].max(1) < area[1])
            polygons = polygons[~apart]
            ax.add_collection(PolyCollection(polygons[:, :, :2], facecolor=palette[kind], edgecolors="none", label=kind))
        ax.plot(*np.array([deck_a, deck_b]).T, color="#594141", linewidth=5, solid_capstyle="butt", label="原桥面轴")
        ax.scatter([deck_a[0], deck_b[0]], [deck_a[1], deck_b[1]], color="#4f2b39", s=28)
        for feature in pavement:
            outline = np.asarray(feature["geometry"]["coordinates"][0])
            if (outline[:, 0].min() < area[2] and outline[:, 0].max() > area[0]
                    and outline[:, 1].min() < area[3] and outline[:, 1].max() > area[1]):
                ax.fill(*outline.T, color="#9d513b", alpha=.82, label="新增石铺足迹")
        trees = [[x, y] for _, _, _, (x, y, z), hidden in metadata["trees"]
                 if not hidden and area[0] <= x <= area[2] and area[1] <= y <= area[3]]
        if trees:
            ax.scatter(*np.array(trees).T, color="#325c39", marker="o", s=18, alpha=.8, label="保存乔木点")
        ax.set(xlim=area[::2], ylim=area[1::2], title=name, xlabel="V01 向东（m）", ylabel="V01 向北（m）")
        ax.set_aspect("equal")
        ax.grid(color="#738693", alpha=.30, linewidth=.6)
    rows[1].legend(loc="upper right", frameon=True, fontsize=8)
    fig.suptitle("园西湖石桥两端 · 合并版实际地表与桥位", fontsize=17)
    fig.savefig(HERE / "桥头场地预审图.png", dpi=150, facecolor="white")


if __name__ == "__main__":
    main()

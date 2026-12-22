"""Draw the model-derived roof, stair opening and two-form vertical seam."""

import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import shapely as sh
from shapely.geometry import shape

from audit277 import HERE, SOFFIT, SPACE, B1, SLAB, STAIR, Hits, original_indices, read, overlap
from split277 import OUT


def main():
    font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
    plt.rcParams["font.family"] = "Microsoft YaHei"
    plt.rcParams["axes.unicode_minus"] = False
    zones = read(HERE / "000277原板下限界与保护.geojson")["features"]
    check = read(HERE / "新馆原改三角与通路回读.json")
    with np.load(SPACE / "场地056.npz") as raw, np.load(OUT) as packet:
        origin = raw["tri"]
        bounds = (444.5, 405., 459.2, 445.)
        kept = overlap(origin, bounds)
        before = Hits(origin[kept], ["raw"] * int(kept.sum()))
        kept[original_indices(raw, packet)] = False
        inserted = packet["new"]
        new_soil = np.concatenate((origin[kept], inserted[overlap(inserted, bounds)]))
        after = Hits(new_soil, ["soil"] * len(new_soil))
    with np.load(SPACE / "000277.npz") as building:
        xyz = building["tri"]
        ids = np.asarray([row["id"] for row in read(SPACE / "000277.json")["parts"]])[building["owner"]]
        chosen = np.isin(ids, (B1, SLAB, STAIR))
        floor = Hits(xyz[ids == B1], ids[ids == B1])
        native = Hits(xyz[chosen], ids[chosen])
        slab = Hits(xyz[ids == SLAB], ids[ids == SLAB])
    fig = plt.figure(figsize=(13.5, 7.85), layout="constrained")
    grid = fig.add_gridspec(2, 2, width_ratios=(1., 1.25))
    overview = fig.add_subplot(grid[:, 0])
    colors = {"clip_below_signed_soffit": "#b7d3cb", "clear_native_indoor_stairwell": "#c46737",
              "keep_source_triangles_above_soffit": "#d7a95a"}
    for feature in zones:
        geom = shape(feature["geometry"])
        for i, poly in enumerate(sh.get_parts(geom)):
            kind = feature["properties"]["kind"]
            overview.fill(*poly.exterior.xy, facecolor=colors[kind], alpha=.70, linewidth=.65,
                          edgecolor="#62766c", label=feature["properties"]["name"] if i == 0 else None)
    contacts = np.asarray([row["xyz"][:2] for row in check["outdoor_contact_controls"]])
    overview.scatter(*contacts.T, s=18, color="#273f63", label="原外口和转角控制", zorder=4)
    for letter, x, low, high in (('A', 454.5, 406., 443.), ('B', 450.3, 426., 440.)):
        overview.plot([x, x], [low, high], color="#778794", linestyle="--", linewidth=.85)
        overview.text(x + .35, high + .8, letter, fontsize=8)
    overview.set(xlim=(367., 486.), ylim=(388., 511.), aspect="equal", title="原底板、东南梯井与四向步口",
                 xlabel="V01 向东（m）", ylabel="V01 向北（m）")
    overview.grid(alpha=.24)
    overview.legend(loc="lower left", fontsize=8, frameon=False)
    for i, (x, c, label, limits) in enumerate(((454.5, "A", "原顶板内的保留土与下部净空", (406., 443.)),
                                                (450.3, "B", "真实内梯井与原踏面", (426., 440.)))):
        ax = fig.add_subplot(grid[i, 1])
        y = np.linspace(*limits, 426)
        def measures(tree, maximum):
            return np.asarray([h["z"] if (h := tree.at(x, ay, maximum)) else np.nan for ay in y])
        origin_z, next_z = measures(before, 14.), measures(after, 14.)
        below = next_z.copy()
        below[next_z >= SOFFIT - .002] = np.nan
        left_upper = next_z.copy()
        left_upper[next_z < SOFFIT - .002] = np.nan
        ax.plot(y, origin_z, color="#9e593a", linewidth=1.45, label="原公共地表")
        ax.plot(y, below, color="#4a8776", linewidth=2., label="实体板下方的让位结果")
        ax.plot(y, left_upper, color="#d3a243", linewidth=2.05, label="恢复原位的板上部分")
        floor_z = measures(floor, 5.)
        bottom, top = measures(slab, SOFFIT + .004), measures(slab, 9.)
        ax.plot(y, floor_z, color="#274b6a", linewidth=1.8, label="原 B1 楼板")
        ax.fill_between(y, bottom, top, color="#8c9298", alpha=.68, label="首层实体板")
        if i == 1:
            reading = [native.at(x, j, 8.30) for j in y]
            tread = np.asarray([r["z"] if r and r["id"] == STAIR else np.nan for r in reading])
            ax.plot(y, tread, linewidth=2.0, color="#bd6031", label="签名 B1 内梯")
        ax.set(xlim=(y[0], y[-1]), ylim=(4.0, 9.05), xlabel="V01 向北（m）", ylabel="显示高程（m）",
               title=f"剖面 {c} · {label}，X = {x:.1f} m")
        ax.grid(alpha=.26)
        ax.spines[["right", "top"]].set_visible(False)
        ax.legend(loc="lower left", fontsize=7, frameon=False, ncol=2)
    fig.suptitle("新体育馆 369 栋 · 板底断开与原步口", fontsize=17, color="#2a675d")
    fig.savefig(HERE / "新馆原板及断开剖面.png", dpi=141, facecolor="white")


if __name__ == "__main__":
    main()

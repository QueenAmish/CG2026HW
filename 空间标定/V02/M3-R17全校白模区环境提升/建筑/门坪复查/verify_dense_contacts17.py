"""沿已保存的门阶与地表画同轴断面，复验实际裁接面及范围外射线。"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
import numpy as np

from analyze_contacts17 import TriangleRaycast, read, source, write


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "预审"
VISUAL = HERE / "对读"
CASES = {
    "000004": {"name": "马丁堂北入口", "key": "martin_north", "heading": (117.038879, 37.637522, 120.625984, 36.910694),
               "width": .282, "pad": .26, "walk_z": 20.158, "cross": (-2.3, 1.15), "sections": (.22, .50, .79)},
    "000136": {"name": "永芳堂南侧门坪", "key": "yongfang_bottom", "heading": (-144.499541, -69.406890, -123.550910, -73.578723),
               "width": 1.66, "pad": .24, "walk_z": 15.8, "cross": (-2.00, 2.12), "sections": (.31, .49, .60)},
}


def world_frame(heading):
    p = np.array(heading[:2])
    vector = np.array(heading[2:]) - p
    length = np.linalg.norm(vector)
    u = vector / length
    v = np.array([-u[1], u[0]])
    return p, u, v, length


def sampler(triangles):
    ids = np.arange(len(triangles))
    return TriangleRaycast(triangles, ids, ids)


def heights(tree, points, normal=.3):
    return np.array([next((h for h, _, _, nz in values if nz > normal), np.nan) for values in tree.vertical(points)])


def load_trim(code, mode):
    raw = np.load(RESULTS / f"{code}-{mode}-地表裁接.npz")
    return sampler(raw["before"]), sampler(raw["after"])


def compare_faces(code, setup):
    start, u, v, length = world_frame(setup["heading"])
    w, pad = setup["width"], setup["pad"]
    ux = np.arange(-pad - .17, length + pad + .17, .025)
    vx = np.arange(-pad - .17, w + pad + .17, .025)
    a, b = np.meshgrid(ux, vx)
    stations = start + a.ravel()[:, None] * u + b.ravel()[:, None] * v
    is_core = (a >= 0.) & (a <= length) & (b >= 0.) & (b <= w)
    is_outer = (a < -pad - .002) | (a > length + pad + .002) | (b < -pad - .002) | (b > w + pad + .002)
    base, edited = load_trim(code, "original")
    old = heights(base, stations).reshape(a.shape)
    new = heights(edited, stations).reshape(a.shape)
    order_path = RESULTS / f"{code}-reordered-地表裁接.npz"
    reordered_delta = None
    if order_path.is_file():
        _, swapped = load_trim(code, "reordered")
        diff = heights(swapped, stations).reshape(a.shape) - new
        reordered_delta = round(float(np.nanmax(np.abs(diff))), 9)
    difference = old - new
    active = np.isfinite(difference) & (difference > .001)
    if not np.any(active):
        raise RuntimeError(f"{code} 没有可核裁接面积")
    bounds = [np.min(stations[active.ravel()], axis=0), np.max(stations[active.ravel()], axis=0)]
    _, meta, bank, building = source(setup["key"])
    target_id = next(m["id"] for m in meta if m["id"] in {"site.north_main.treads.stone", "site.stone_steps/limestone"})
    target = next(m for m in meta if m["id"] == target_id)
    owned = sampler(bank[target["key"]])
    old_overlap = is_core & np.isfinite(old) & (old - setup["walk_z"] > .002)
    new_overlap = is_core & np.isfinite(new) & (new - setup["walk_z"] > .002)
    outside_delta = float(np.nanmax(np.abs(difference[is_outer])))
    misses = np.isfinite(old) & ~np.isfinite(new)
    report = {"code": code, "name": setup["name"], "spacing_m": .025, "total_grid": int(a.size),
              "original_grid_hits": int(np.isfinite(old).sum()), "new_grid_hits": int(np.isfinite(new).sum()),
              "new_unsupported_probes": int(misses.sum()), "core_originally_above_2mm": int(old_overlap.sum()),
              "core_reopened_above_2mm": int(new_overlap.sum()), "outside_max_delta_m": round(outside_delta, 9),
              "reordered_max_delta_m": reordered_delta, "world_active_bounds_m": np.round(bounds, 4).tolist(),
              "area_cut_more_than_1mm_m2": round(float(active.sum()) * .025 ** 2, 4),
              "passed": bool(not new_overlap.any() and not misses.any() and outside_delta < .0001
                             and (reordered_delta is None or reordered_delta < .001))}
    fig = plt.figure(figsize=(11.2, 7.8), layout="constrained")
    grid = fig.add_gridspec(3, 2, width_ratios=(1.35, 1.))
    ax = fig.add_subplot(grid[:, 0])
    fig.suptitle(setup["name"] + "　保存网格局部裁接", fontsize=15)
    map_values = np.ma.masked_where(~active, difference * 1000.)
    mesh = ax.pcolormesh(a, b, map_values, shading="nearest", cmap="Blues", vmin=0.)
    fig.colorbar(mesh, ax=ax, shrink=.75, label="原地表下降量 / mm")
    ax.plot([0, 0, length, length, 0], [0, w, w, 0, 0], c="#252a32", lw=1.4, label="保存踏面边线")
    ax.set(xlabel="沿门阶宽度 / m", ylabel="垂直阶边 / m")
    ax.set_box_aspect(1.12)
    ax.legend(loc="upper right", frameon=False)
    profiles = []
    scan = np.linspace(*setup["cross"], 520)
    for ii, fraction in enumerate(setup["sections"]):
        x = length * fraction
        path = start + x * u + scan[:, None] * v
        site = heights(base, path)
        fixed = heights(edited, path)
        saved = heights(owned, path, .65)
        walls = [next((h for h, j, _, nz in values if meta[j]["use"] == "building"
                       and meta[j]["id"] != target_id and .72 < nz and setup["walk_z"] - .22 <= h <= setup["walk_z"] + .4), np.nan)
                 for values in building.vertical(path)]
        sec = fig.add_subplot(grid[ii, 1])
        sec.axvspan(0, w, alpha=.16, color="#babdc3")
        sec.plot(scan, site, label="原地表", c="#a45b39", lw=1.8, ls="--")
        sec.plot(scan, fixed, label="复开地表", c="#187758", lw=1.4)
        sec.plot(scan, walls, label="相邻固体上表面", c="#637184", lw=.9, ls=":")
        sec.plot(scan, saved, label="签名建筑踏面", c="#1d2a42", lw=1.6)
        sec.set(xlim=setup["cross"], ylabel="工程 Z / m", title=f"{chr(65 + ii)}　门阶横向 {x:.2f} m")
        limits = (setup["walk_z"] - .66, setup["walk_z"] + .67)
        sec.set_ylim(*limits)
        sec.grid(axis="y", alpha=.17)
        if ii == 0:
            sec.legend(loc="upper right", fontsize=8, mode="expand", bbox_to_anchor=(0., 1.23, 1., .1),
                       ncol=2, frameon=False)
        if ii == 2:
            sec.set_xlabel("垂直阶边 / m")
        ax.axvline(x, c="#252a32", ls=":", alpha=.7, lw=.8)
        ax.text(x, w + .06, chr(65 + ii), ha="center", va="bottom", fontsize=9)
        cross_core = (scan >= 0.) & (scan <= w) & np.isfinite(saved) & np.isfinite(fixed)
        profiles.append({"station_u_m": round(x, 5), "signed_tread_hits_in_core": int(cross_core.sum()),
                         "max_reopened_terrain_above_signed_tread_m": round(float(np.nanmax(fixed[cross_core] - saved[cross_core])), 6)})
    report["sections"] = profiles
    VISUAL.mkdir(exist_ok=True)
    fig.savefig(VISUAL / f"{code}-同向断面.png", dpi=140)
    plt.close(fig)
    write(RESULTS / f"{code}-密网回读.json", report)
    print(report, flush=True)
    if not report["passed"]:
        raise RuntimeError(f"{code} 密网回读未通过")


if __name__ == "__main__":
    if (font := Path("C:/Windows/Fonts/msyh.ttc")).is_file():
        font_manager.fontManager.addfont(font)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    for number, entry in CASES.items():
        compare_faces(number, entry)

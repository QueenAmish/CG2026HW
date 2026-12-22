"""Show the amended public section, native stair and preserved sides from actual triangles."""

import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import shapely as sh
from shapely.geometry import Polygon

import prepare129 as p
from check129 import packet_test


def main():
    font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
    plt.rcParams["font.family"] = "Microsoft YaHei"
    plt.rcParams["axes.unicode_minus"] = False
    index = p.read(p.FIELD / "场地索引.json")
    _, _, source = p.land(index, p.SITE_KEY)
    with np.load(p.TARGET) as q:
        patch = {name: q[name] for name in q.files}
    selected, _ = packet_test(source, patch)
    old, new = p.baked_physical(source, patch, selected)
    with np.load(p.HERE / "怀士堂原护壁及踏步完整三角.npz") as source_parts:
        wall = source_parts[p.SIDE]
        native = p.hits(source_parts[p.GATE], p.GATE)
    wall_xy = sh.unary_union([g for tri in p.uv(wall) if (g := Polygon(tri)).area > 1e-9], grid_size=.00002)
    metadata = p.read(p.META)
    fig, (plan, sect) = plt.subplots(1, 2, figsize=(12.1, 6.8), gridspec_kw={"width_ratios": (1, 1.55)}, layout="constrained")
    for i, edge in enumerate(sh.get_parts(wall_xy)):
        plan.fill(*edge.exterior.xy, color="#7e8487", alpha=.62, label="签名原护壁" if i == 0 else None)
    plan.fill(*p.CLIP.exterior.xy, color="#b8cfc5", alpha=.64, label="适用裁接限界")
    aim = np.array([r["u_v"] for r in metadata["full_width_checks"]])
    plan.scatter(*aim.T, s=10, color="#4c785e", label="踏面及坪的通过点")
    old_rows = p.uv(np.asarray([r["xyz"] for r in metadata["reviewed_buried_controls"]]))
    plan.scatter(*old_rows.T, s=23, color="#a05535", label="8个原覆盖点")
    plan.plot([9.55] * 2, [-18.05, -14.16], color="#69757d", linestyle="--")
    plan.set(xlabel="沿建筑横轴（m）", ylabel="建筑向北（m）", xlim=(8.16, 10.95), ylim=(-18.12, -14.10),
             aspect="equal", title="梯口、边墙与保留外缘")
    plan.grid(alpha=.23)
    plan.legend(loc="lower left", borderaxespad=.55, fontsize=7.5, frameon=False, ncol=2)
    y = np.linspace(-18.03, -14.26, 420)
    points = p.xy(np.column_stack((np.full(len(y), 9.55), y)))
    def study(obj, cap):
        return np.asarray([v["z"] if (v := obj.at(*xy, cap)) else np.nan for xy in points])
    before, after, tread = study(old, 18.2), study(new, 18.2), study(native, 18.2)
    sect.plot(y, before, color="#a4603f", linewidth=1.9, label="覆盖踏步的原公共面")
    trimmed = after.copy()
    trimmed[y < -17.62] = np.nan
    sect.plot(y, trimmed, color="#6d9e79", linewidth=1.8, label="藏于签名原阶内的公共面")
    sect.plot(y, tread, color="#304e6b", linewidth=2.15, label="原七级和Z16.350门坪")
    sect.axvline(-17.620, color="#798083", linewidth=.9, linestyle="--")
    sect.set(xlabel="沿原梯向北（m）", ylabel="模型显示高程（m）", ylim=(15.97, 17.76),
             title="原中心线保存网格剖面")
    sect.grid(alpha=.23)
    sect.legend(loc="lower left", frameon=False, fontsize=9)
    sect.spines[["top", "right"]].set_visible(False)
    fig.suptitle("怀士堂校友侧 · 原下沉踏面和侧壁接合", fontsize=17, color="#285d50")
    fig.savefig(p.HERE / "怀士堂原下梯接地与侧壁剖面.png", dpi=141, facecolor="white")


if __name__ == "__main__":
    main()

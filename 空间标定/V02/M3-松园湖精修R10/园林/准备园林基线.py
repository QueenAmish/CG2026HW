"""Read-only R09/R04 survey preparation for the garden and review scene."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from shapely.geometry import box, shape


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R09 = V02 / "M3-核心区步行接合R09"
R04 = V02 / "M3-全校园环境精修"
TIN = R09 / "接地网格" / "精修后连续地表.npz"
FROZEN = R09 / "冻结空间索引.json"
ASSEMBLY = R09 / "R08场地装配.json.gz"
SHORE = R04 / "精修几何指标.json"
WORK = HERE / "取证暂存"
REVIEW_WINDOW = (178.0, 288.0, 475.0, 426.0)


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8-sig") as stream:
            return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def crop_tin(path, bounds):
    with np.load(path) as data:
        vertices, faces = data["vertices"], data["faces"]
    x0, y0, x1, y1 = bounds
    xy = vertices[faces[:, :3], :2]
    lower = xy.min(axis=1)
    upper = xy.max(axis=1)
    keep = (upper[:, 0] >= x0) & (lower[:, 0] <= x1)
    keep &= (upper[:, 1] >= y0) & (lower[:, 1] <= y1)
    faces = faces[keep].copy()
    vid, inverse = np.unique(faces[:, :3].reshape(-1), return_inverse=True)
    faces[:, :3] = inverse.reshape(-1, 3)
    return vertices[vid], faces, np.flatnonzero(keep)


def rgb(item):
    if "hex" in item:
        return item["hex"]
    raw = np.clip(item.get("rgba_linear", (0.4, 0.4, 0.4))[:3], 0, 1)
    return tuple(np.where(raw <= 0.0031308, raw * 12.92, 1.055 * raw ** (1 / 2.4) - 0.055))


def plot(vertices, faces, data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.font_manager import FontProperties

    font = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    triangle_xy = vertices[faces[:, :3], :2]
    palette = [rgb(item) for item in data["palette"]]
    colors = [palette[i] for i in faces[:, 3]]
    fig, axes = plt.subplots(2, 1, figsize=(16, 11.8), layout="constrained")
    for ax, limits in zip(axes, [((184, 465), (295, 414)), ((236, 322), (315, 407))], strict=True):
        ax.add_collection(PolyCollection(triangle_xy, facecolors=colors, linewidth=0, antialiased=False))
        for rec in data["buildings"]:
            outline = shape(rec["shape"])
            for poly in outline.geoms if outline.geom_type == "MultiPolygon" else [outline]:
                ax.fill(*poly.exterior.xy, facecolor="#f6eee6", edgecolor="#8d5263", alpha=.37, linewidth=1.0)
            p = outline.representative_point()
            if limits[0][0] < p.x < limits[0][1] and limits[1][0] < p.y < limits[1][1]:
                ax.text(p.x, p.y, rec["name"], fontproperties=font, ha="center", va="center", fontsize=8)
        for rec in data["roads"]:
            road = shape(rec["geometry_local"])
            if road.geom_type == "LineString":
                ax.plot(*road.xy, color="#6c4e49", linewidth=.8, linestyle="--", alpha=.7)
        wet = shape(data["water"]["water_outline_display"])
        shoreline = shape(data["water"]["frozen_outline"])
        ax.plot(*shoreline.exterior.xy, color="#235498", linewidth=.85, linestyle="--")
        ax.plot(*wet.exterior.xy, color="#12646d", linewidth=1.4)
        ax.plot(291.44, 339.46, marker="+", markersize=10, color="#ba3143")
        ax.set(xlim=limits[0], ylim=limits[1], xlabel="X / m", ylabel="Y / m", aspect="equal")
        ax.set_xticks(np.arange(10 * (limits[0][0] // 10 + 1), limits[0][1], 10))
        ax.set_yticks(np.arange(10 * (limits[1][0] // 10 + 1), limits[1][1], 10))
        ax.grid(alpha=.24, linewidth=.6, color="#50534a")
    axes[0].set_title("R09 保存地表分类、冻结建筑与水边", fontproperties=font, fontsize=15)
    axes[1].set_title("湖岸放大     深青线为 R04 水面实体边，红十字为照片配准亭顶", fontproperties=font, fontsize=12)
    fig.savefig(WORK / "R09园林落位基线.png", dpi=180)
    plt.close(fig)


def plot_components(data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Rectangle

    manifest = read(HERE / "构件与坐标.json")
    components = {x["component_id"]: x for x in manifest["components"]}
    wet = shape(data["water"]["water_outline_display"])
    font = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    keys = {
        "north_lake_path": "北岸步带与短阶", "pavilion_approach": "亭台南来向", "alumni_existing_west": "同舟轩西入口",
        "shansi_entry": "善思堂主阶来向", "songtao_south": "松涛园南弧", "access_road": "现有连接道路",
    }
    fig, (regional, detail) = plt.subplots(2, 1, figsize=(12, 10), layout="constrained")
    for ax, limits in ((regional, ((184, 465), (295, 414))), (detail, ((279, 304), (327.5, 351)))):
        xmin, xmax = limits[0]
        ymin, ymax = limits[1]
        ax.set_facecolor("#f1f3e8")
        ax.fill(*wet.exterior.xy, facecolor="#abd4ce", edgecolor="#357d77", linewidth=1.4)
        for row in data["buildings"]:
            outline = shape(row["shape"])
            if outline.geom_type == "MultiPolygon":
                polys = outline.geoms
            else:
                polys = [outline]
            for p in polys:
                ax.fill(*p.exterior.xy, facecolor="#ead9c7", edgecolor="#b77d66", linewidth=.65, alpha=.9)
            label = outline.representative_point()
            if ax == regional and xmin < label.x < xmax and ymin < label.y < ymax:
                ax.text(label.x, label.y, row["name"], color="#563a32", fontproperties=font, fontsize=8, ha="center", va="center")
        for route in manifest["footpaths"]:
            xs, ys = zip(*route["centerline_xy_m"], strict=True)
            key = route["id"]
            ax.plot(xs, ys, color="#645e50" if key == "access_road" else "#b36537", linewidth=1.15,
                    dashes=(2.7, 2.0), marker="o", markersize=1.7, markevery=[0, -1], label=keys[key])
        center = manifest["pavilion_center_xy_m"]
        ax.plot(*center, "+", color="#963e4b", markersize=9, markeredgewidth=1.55)
        x, y = zip(*manifest["planter_arc"]["centerline_xy_m"], strict=True)
        ax.plot(x, y, color="#3f663e", linewidth=2.1, label="花池栽植中线")
        for i, (prefix, caption) in enumerate((("pavilion.terrace.body", "亭台基座包络"), ("pavilion.plinth", "石基座包络"))):
            a, b = components["R10.GARDEN." + prefix]["bounds_m"]
            ax.add_patch(Rectangle(a[:2], b[0] - a[0], b[1] - a[1], fill=False,
                                   edgecolor="#a75e58", linestyle=":" if i else "--", linewidth=.95, label=caption))
        ax.set(xlim=limits[0], ylim=limits[1], xlabel="X / m", ylabel="Y / m", aspect="equal")
        ax.grid(linewidth=.45, alpha=.27, color="#807e71")
        ax.annotate("N", xy=(xmax - .055 * (xmax - xmin), ymax - .05 * (ymax - ymin)),
                    xytext=(xmax - .055 * (xmax - xmin), ymax - .20 * (ymax - ymin)),
                    ha="center", fontsize=8, color="#424138", arrowprops={"arrowstyle": "-|>", "color": "#424138"})

    for key, label, dx, dy in (("songtao.south.lamp.1", "灯具", 0, 3.1), ("songtao.south.lamp.2", "灯具", 0, 2.8),
                                ("songtao.north.drain.1", "检修盖", -.9, 2.1), ("songtao.north.drain.2", "检修盖", 0, 2.75)):
        a, b = components["R10.GARDEN." + key]["bounds_m"]
        p, q = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        regional.plot(p, q, "s", markersize=3, color="#354857")
        regional.text(p + dx, q + dy, label, ha="center", color="#354857", fontsize=8, fontproperties=font)

    regional.set_title("R10 松园湖园林构件定位  ·  V01 局部米制坐标", fontproperties=font, fontsize=15)
    detail.set_title("亭台、花池与南侧步入  ·  水位 Z=8.638315 m", fontproperties=font, fontsize=11)
    detail.annotate("亭顶投影 (291.44, 339.46)", xy=center, xytext=(292.3, 329.4), color="#963e4b",
                    fontproperties=font, fontsize=8, arrowprops={"arrowstyle": "-", "color": "#963e4b"})
    regional.legend(loc="upper left", prop=font, facecolor="#fcfaf4", ncol=3)
    destination = HERE / "预览"
    destination.mkdir(exist_ok=True)
    fig.savefig(destination / "园林构件坐标图.png", dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--component-map", action="store_true")
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    vertices, faces, source_face_indices = crop_tin(TIN, REVIEW_WINDOW)
    np.savez_compressed(WORK / "园林局部支承.npz", vertices=vertices, faces=faces,
                        source_face_indices=source_face_indices)
    extent = box(*REVIEW_WINDOW)
    frozen = read(FROZEN)
    pine = next(row for row in read(SHORE)["lakes"] if row["id"] == "way/300957326")
    pine["frozen_outline"] = next(row["geometry_local"] for row in frozen["water"] if row["osm_id"] == pine["id"])
    data = {
        "frame": "V01 / EPSG:32649 / X east Y north Z up / EGM2008 display m",
        "extent": REVIEW_WINDOW,
        "palette": read(ASSEMBLY)["palette"],
        "roads": [row for row in frozen["roads"] if shape(row["geometry_local"]).intersects(extent)],
        "buildings": [row for row in frozen["mass_outlines"] if shape(row["shape"]).intersects(extent)],
        "water": pine,
        "inputs": [{"path": str(path.relative_to(V02).as_posix()), "sha256": fingerprint(path)}
                   for path in (TIN, FROZEN, ASSEMBLY, SHORE)],
    }
    write(WORK / "园林局部支承.json", data)
    if args.plot:
        plot(vertices, faces, data)
    if args.component_map:
        plot_components(data)
    ids, counts = np.unique(faces[:, 3], return_counts=True)
    for i, count in zip(ids, counts, strict=True):
        print(i, count, data["palette"][i]["name"])
    print(f"V01 review subset: {len(vertices):,} vertices, {len(faces):,} triangles")


if __name__ == "__main__":
    main()

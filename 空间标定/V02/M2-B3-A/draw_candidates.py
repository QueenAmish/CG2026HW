"""Draw north-up, equal-scale GIS figures from the candidate inventories."""

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, PathPatch
from matplotlib.path import Path as DrawPath
from matplotlib.ticker import FuncFormatter, MultipleLocator
from pyproj import Transformer
from shapely.geometry import shape
from shapely.geometry.polygon import orient
from shapely.ops import transform

sys.dont_write_bytecode = True
from analyze_candidates import read_json

HERE = Path(__file__).resolve().parent
TO_UTM = Transformer.from_crs(4326, 32649, always_xy=True)
PAPER = "#f5f6f3"
INK = "#172b32"
SECONDARY = "#465b61"
SCOPE = "#4a418f"
BOUNDARY = "#394347"
BUILDING = "#b4bec6"
B2 = "#007e80"
WARNING = "#ad5c20"
MISSING = "#8c3d6c"
WATER = "#8bc8e0"
WATER_EDGE = "#377794"
ROAD = "#5d6a70"
GREEN = "#d2e5cc"
ZONE_COLORS = {"B3A-01": "#25776a", "B3A-02": "#62519d", "B3A-03": "#a86129"}


def polygons(geometry):
    return [geometry] if geometry.geom_type == "Polygon" else geometry.geoms


def paint_area(ax, geometry, **style):
    for polygon in polygons(geometry):
        boundary = orient(polygon, sign=1)
        paths = [DrawPath(list(ring.coords), closed=True) for ring in [boundary.exterior, *boundary.interiors]]
        ax.add_patch(PathPatch(DrawPath.make_compound_path(*paths), **style))


def draw_line(ax, geometry, **style):
    for line in ([geometry] if geometry.geom_type == "LineString" else geometry.geoms):
        ax.plot(*line.xy, **style)


def read_gis(path):
    rows = read_json(path)["features"]
    return [
        {**f["properties"], "geometry": transform(TO_UTM.transform, shape(f["geometry"])) if f["geometry"] else None}
        for f in rows
    ]


def paint_index(ax, campus, areas, selected=None):
    paint_area(ax, campus, facecolor="#e6ebe7", edgecolor=BOUNDARY, linewidth=.8)
    for key, geometry in areas.items():
        tone = ZONE_COLORS[key]
        paint_area(ax, geometry, facecolor=tone, edgecolor=tone, alpha=.20 if selected and key != selected else .78,
                   linewidth=1.2)
        mark = geometry.representative_point()
        ax.text(mark.x, mark.y, key[-2:], ha="center", va="center", fontweight="bold", fontsize=8,
                color=INK if selected and key != selected else "white")
    xmin, ymin, xmax, ymax = campus.bounds
    ax.set(xlim=(xmin - 50, xmax + 50), ylim=(ymin - 40, ymax + 40), aspect="equal")
    ax.set_axis_off()


def draw_map(ax, features, region):
    campus, scope = [
        next(r["geometry"] for r in features if r["kind"] == kind) for kind in ("campus_boundary", "analysis_scope")
    ]
    paint_area(ax, campus, facecolor="#eff1ed", edgecolor=BOUNDARY, linestyle=(0, (5, 3)), linewidth=1.15, zorder=1)
    paint_area(ax, scope, facecolor="#ffffff", edgecolor="none", alpha=.85, zorder=2)
    for r in features:
        geometry = r["geometry"]
        kind = r["kind"]
        if kind == "open_space":
            paint_area(ax, geometry, facecolor=GREEN, edgecolor="#91a68e", linewidth=.55, zorder=3)
        elif kind == "water":
            paint_area(ax, geometry, facecolor=WATER, edgecolor=WATER_EDGE, linewidth=.9, zorder=4)
    for r in features:
        if r["kind"] == "road" and r["route_role"] == "centerline":
            warning = bool(r["grade_tags"])
            draw_line(ax, r["geometry"], color=WARNING if warning else ROAD,
                      linestyle=(0, (3, 2)) if warning else "-",
                      linewidth=1.15 if warning else 1, zorder=5)

    for r in features:
        if r["kind"] != "building":
            continue
        risk = bool(r["risk_flags"])
        paint_area(ax, r["geometry"], facecolor="#efd7c3" if risk else BUILDING,
                   edgecolor=WARNING if risk else "#58646c", linewidth=.9, zorder=6)
        if r["b21_xy_readback_passed"]:
            paint_area(ax, r["geometry"], facecolor="none", edgecolor=B2, linewidth=2.1, zorder=7)
            if risk:
                paint_area(ax, r["geometry"], facecolor="none", edgecolor=WARNING, linewidth=1.1,
                           linestyle=(0, (2, 2)), zorder=8)

    for r in features:
        if r["kind"] == "geometry_issue" and r["geometry"] is not None:
            point = r["geometry"]
            ax.scatter(point.x, point.y, color=MISSING, edgecolor="white", s=77, linewidth=1.3,
                       marker="D", zorder=10)

    paint_area(ax, scope, facecolor="none", edgecolor=SCOPE, linestyle=(0, (6, 3)), linewidth=2.05, zorder=8)
    xmin, ymin, xmax, ymax = scope.bounds
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    span_x, span_y = 630, 582
    ax.set(xlim=(cx - span_x / 2, cx + span_x / 2), ylim=(cy - span_y / 2, cy + span_y / 2),
           aspect="equal", facecolor="white")
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(MultipleLocator(100))
        axis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
    ax.tick_params(axis="both", colors=SECONDARY, labelsize=8, length=3)
    for spine in ax.spines.values():
        spine.set_color("#c8d0cb")
    ax.set_xlabel("东向 E（m）", fontsize=9, color=SECONDARY, labelpad=5)
    ax.set_ylabel("北向 N（m）", fontsize=9, color=SECONDARY, labelpad=6)
    ax.grid(color="#dfe4e1", linewidth=.65, zorder=0)
    ax.annotate("", xy=(.952, .912), xytext=(.952, .850), xycoords="axes fraction",
                arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.35}, zorder=11)
    ax.text(.952, .93, "N", ha="center", va="center", transform=ax.transAxes, color=INK,
            fontsize=10, fontweight="bold", zorder=11)
    start, bottom = cx - span_x / 2 + 26, cy - span_y / 2 + 23
    ax.plot([start, start + 100], [bottom, bottom], color=INK, linewidth=2.3, zorder=12)
    ax.plot([start + 50, start + 100], [bottom, bottom], color="#75898b", linewidth=2.3, zorder=13)
    for delta, label in ((0, "0"), (50, "50"), (100, "100 m")):
        ax.text(start + delta, bottom + 6, label, ha="center", va="bottom", color=INK, fontsize=8, zorder=12)

    names = {r.get("source_id") or r["stable_id"]: r for r in features if r["geometry"] is not None}
    for label in region["labels"]:
        feature = names[label["key"]]
        mark_geometry = feature["geometry"].intersection(scope)
        if feature["kind"] == "road":
            mark_geometry = feature["geometry"]
            mark_geometry = (mark_geometry if mark_geometry.geom_type == "LineString"
                             else max(mark_geometry.geoms, key=lambda g: g.length))
            mark = mark_geometry.interpolate(.53, normalized=True)
        else:
            mark = mark_geometry.representative_point()
        ax.annotate(label["label"], (mark.x, mark.y), xytext=label["offset"], textcoords="offset points",
                    ha="center", va="center", fontsize=9, color=INK, zorder=15,
                    bbox={"boxstyle": "round,pad=.22", "facecolor": "white", "edgecolor": "#d4deda", "alpha": .96},
                    arrowprops={"arrowstyle": "-", "color": "#527078", "lw": .7, "shrinkB": 4})


def side_panel(fig, stat, campus, areas):
    index = fig.add_axes([.746, .665, .216, .195])
    paint_index(index, campus, areas, stat["id"])
    panel = fig.add_axes([.751, .13, .218, .52])
    panel.set_axis_off()
    items = [
        Line2D([0], [0], color=BOUNDARY, linestyle=(0, (5, 3)), label="OSM 校界"),
        Line2D([0], [0], color=SCOPE, linestyle=(0, (6, 3)), label="候选区有效边界"),
        Patch(facecolor=BUILDING, edgecolor="#58646c", label="B1.1 建筑轮廓"),
        Patch(facecolor="none", edgecolor=B2, linewidth=2, label="B2.1 样本 XY 回读通过"),
        Patch(facecolor="#efd7c3", edgecolor=WARNING, label="高度、身份或范围待核"),
        Line2D([0], [0], color=ROAD, label="OSM 道路中心线"),
        Line2D([0], [0], color=WARNING, linestyle="--", label="桥、隧道或台阶"),
        Patch(facecolor=WATER, edgecolor=WATER_EDGE, label="OSM 水体 · 水位待核"),
        Patch(facecolor=GREEN, edgecolor="#91a68e", label="广场、草坪、球场等"),
        Line2D([0], [0], color=MISSING, marker="D", linestyle="None", label="缺轮廓 · 仅粗定位"),
    ]
    panel.legend(handles=items, loc="upper left", bbox_to_anchor=(0, 1), frameon=False, handlelength=2,
                 fontsize=9.3, labelcolor=INK, borderaxespad=0, labelspacing=.71)
    b, w, r = [stat[key] for key in ("buildings", "water", "roads")]
    lines = [
        f"{b['part_count']} 个建筑部件  /  {len(b['b21_xy_passed_ids'])} 个回读样本",
        f"{r['centerline_way_count']} 条中心线  /  {w['count']} 处水体",
        f"东西 {stat['span_east_north_m'][0]:.0f} m  ·  南北 {stat['span_east_north_m'][1]:.0f} m",
    ]
    for y, line in zip([.37, .30, .23], lines):
        panel.text(.02, y, line, transform=panel.transAxes, color=SECONDARY, fontsize=9.2)
    panel.text(.02, .085, "XY 回读仅核对几何。\n道路宽度与湖面高程待核。", transform=panel.transAxes,
               color=SECONDARY, fontsize=8.8, linespacing=1.55)


def main(output):
    config = read_json(HERE / "候选区配置.json")
    stats = {s["id"]: s for s in read_json(output / "候选区域指标.json")["candidates"]}
    rows = {c["id"]: read_gis(output / "gis" / f'{c["id"]}.geojson') for c in config["candidates"]}
    campus = next(r["geometry"] for r in rows["B3A-01"] if r["kind"] == "campus_boundary")
    areas = {key: next(r["geometry"] for r in features if r["kind"] == "analysis_scope")
             for key, features in rows.items()}
    plt.rcParams.update({"font.sans-serif": ["Microsoft YaHei", "Noto Sans CJK SC", "DejaVu Sans"],
                         "axes.unicode_minus": False})
    for region in config["candidates"]:
        key, name = region["id"], region["name"]
        fig = plt.figure(figsize=(12.8, 9.25), facecolor=PAPER)
        fig.text(.066, .954, key, color=ZONE_COLORS[key], fontsize=10.5, fontweight="bold")
        fig.text(.066, .908, name, color=INK, fontsize=27, fontweight="bold")
        fig.text(.069, .873, region["focus"], color=SECONDARY, fontsize=10.6)
        draw_map(fig.add_axes([.091, .106, .639, .747]), rows[key], region)
        side_panel(fig, stats[key], campus, areas)
        fig.text(.07, .033, "中山大学广州校区南校园  ·  EPSG:32649 格网北  ·  统一比例  ·  © OpenStreetMap contributors",
                 color=SECONDARY, fontsize=8.7)
        fig.savefig(output / f"{key}_GIS.png", dpi=155)
        plt.close(fig)
    fig = plt.figure(figsize=(10.6, 7.6), facecolor=PAPER)
    fig.text(.075, .910, "南校园样板区选址", color=INK, fontsize=27, fontweight="bold")
    fig.text(.077, .860, "三处候选在同一 UTM 平面的位置", color=SECONDARY, fontsize=11.5)
    paint_index(fig.add_axes([.06, .13, .66, .70]), campus, areas)
    for y, region in zip((.66, .54, .42), config["candidates"]):
        key = region["id"]
        fig.text(.724, y, f'{key}  {region["name"]}', color=ZONE_COLORS[key], fontsize=11, fontweight="bold")
        fig.text(.725, y - .037, f'{stats[key]["area_m2"] / 10000:.2f} ha', color=SECONDARY, fontsize=9)
    fig.text(.076, .051, "校界为 OSM 参考范围  ·  EPSG:32649  ·  © OpenStreetMap contributors",
             color=SECONDARY, fontsize=8.8)
    fig.savefig(output / "三处候选区校内索引.png", dpi=155)
    plt.close(fig)
    print("wrote four north-up GIS figures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    main(parser.parse_args().output)

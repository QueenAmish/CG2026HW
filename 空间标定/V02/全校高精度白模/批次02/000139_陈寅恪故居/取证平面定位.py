"""把校史馆无尺标导览形状定位到 V01，只生成取证草图。"""

from __future__ import annotations

from pathlib import Path
import gzip
import hashlib
import json
import math

import matplotlib.pyplot as plt
from matplotlib import font_manager
from pyproj import Transformer
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, shape, mapping
from shapely.strtree import STRtree


DIR = Path(__file__).resolve().parent
INPUT = DIR / "campus_input.json"
TERRAIN = DIR / "terrain_input.json.gz"
CONTEXT = json.loads(INPUT.read_text(encoding="utf-8"))
FACT = shape(CONTEXT["frozen_plan"])
with gzip.open(TERRAIN, "rt", encoding="utf-8") as reader:
    DEM = json.load(reader)


# 导览图南在上、东在左。像素只用于比例与房间邻接读取，图无坐标和尺标。
GUIDE = {
    "1F": {
        "image": "https://bwgxsgpe.sysu.edu.cn/exhibition/cyqgj/maps/map1.png",
        "frame_px": (230, 188, 1912, 1196),
        "shell_px": [(230, 188), (1912, 188), (1912, 656), (2160, 656),
                     (2160, 1105), (1881, 1105), (1881, 1196), (230, 1196)],
        "porch_px": (676, 1196, 1403, 1412),
        "doorsill_px": (889, 1196),
        "spaces_px": {
            "南五拱廊": (280, 242, 1858, 508),
            "东侧展区": (282, 535, 676, 1142),
            "正厅": (711, 537, 1080, 1120),
            "讲解员室": (1110, 535, 1605, 929),
            "西侧附跨": (1900, 704, 2110, 1051),
            "木楼梯": (1040, 935, 1400, 1138),
            "西次梯": (1646, 958, 1849, 1138),
        },
    },
    "2F": {
        "image": "https://bwgxsgpe.sysu.edu.cn/exhibition/cyqgj/maps/map2.png",
        "frame_px": (230, 105, 2048, 1191),
        "shell_px": [(230, 105), (2048, 105), (2048, 610), (2316, 610),
                     (2316, 1093), (2003, 1093), (2003, 1191), (230, 1191)],
        "porch_px": (714, 1191, 1468, 1374),
        "spaces_px": {
            "书房与工作台": (287, 161, 772, 436),
            "南廊与西课室": (780, 161, 1992, 436),
            "卧室": (286, 467, 711, 1130),
            "客厅": (748, 468, 1170, 907),
            "生平与手稿展厅": (1205, 467, 1730, 905),
            "西侧附跨": (2035, 666, 2260, 1030),
            "木楼梯": (1144, 931, 1489, 1136),
            "西次梯": (1769, 933, 1958, 1138),
        },
    },
}


def rect(limits):
    x0, y0, x1, y1 = limits
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def terrain_sampler(x, y):
    point = Point(x, y)
    for index in tree.query(point, predicate="intersects"):
        va, vb, vc = triangles_xyz[index]
        vx, vy = vb[0] - va[0], vb[1] - va[1]
        wx, wy = vc[0] - va[0], vc[1] - va[1]
        px, py = x - va[0], y - va[1]
        det = vx * wy - vy * wx
        l_b = (px * wy - py * wx) / det
        l_c = (vx * py - vy * px) / det
        return va[2] + l_b * (vb[2] - va[2]) + l_c * (vc[2] - va[2])
    return None


origin = CONTEXT["coordinates"]["origin_v01"]
center = FACT.centroid
nw, ne, se, sw, _ = FACT.exterior.coords
angle = math.atan2(ne[1] + se[1] - nw[1] - sw[1], ne[0] + se[0] - nw[0] - sw[0])
cs, sn = math.cos(angle), math.sin(angle)
fact_rotated = affinity.rotate(FACT, -angle, origin=(center.x, center.y), use_radians=True)
west, south, east, north = fact_rotated.bounds


def plan_world(floor, geometry):
    """东西方向对齐主体加西侧附跨的中点，保留原主体的南北深度。"""
    data = GUIDE[floor]
    x0, y0, x1, y1 = data["frame_px"]
    ratio = (north - south) / (y1 - y0)
    x_axis = (x0 + max(p[0] for p in data["shell_px"])) / 2
    y_axis = (y0 + y1) / 2
    scale_translate = affinity.affine_transform(
        geometry, [-ratio, 0, 0, ratio, center.x + ratio * x_axis, center.y - ratio * y_axis]
    )
    return affinity.rotate(scale_translate, angle, origin=(center.x, center.y), use_radians=True)


triangles_xyz = [[DEM["vertices"][i] for i in ids] for ids in DEM["faces"]]
triangle_plans = [Polygon([(v[0], v[1]) for v in t]) for t in triangles_xyz]
tree = STRtree(triangle_plans)
shell = {floor: plan_world(floor, Polygon(data["shell_px"])) for floor, data in GUIDE.items()}
porches = {floor: plan_world(floor, rect(data["porch_px"])) for floor, data in GUIDE.items()}
stairs = plan_world("1F", rect((2160, 742, 2267, 970)))
basement_steps = plan_world("1F", rect((1912, 300, 2217, 492)))
candidate = shell["1F"].union(porches["1F"])
point_local = {
    "北门门槛": (889, 1196), "北门门廊外": (889, 1412), "东墙中点": (230, 692),
    "主体南墙中点": (1060, 188), "西便门侧": (2160, 855),
    "西侧地下室外阶": (2190, 395), "白路东端方向": (-850, 1474),
    "白路西段方向": (1983, 1510), "铜像试显站位": (1410, 1820),
}
points = {key: plan_world("1F", Point(xy)) for key, xy in point_local.items()}
transform = Transformer.from_crs(32649, 4326, always_xy=True)
stations = {}
for name, p in points.items():
    utm = (p.x + origin["easting_m"], p.y + origin["northing_m"])
    z = terrain_sampler(p.x, p.y)
    stations[name] = {"evidence_status": "hypothetical_display_station",
                      "local_xy_m": [round(p.x, 4), round(p.y, 4)], "terrain_display_z_m": z,
                      "utm_easting_northing_m": list(utm), "lon_lat": list(transform.transform(*utm))}

metadata = {
    "part_id": CONTEXT["part_id"], "geometry_revision": CONTEXT["geometry_revision"],
    "candidate_id": "RESIDENCE309-SURVEY-PREVIEW-01", "status": "review_pending_display_hypothesis",
    "horizontal_crs": "EPSG:32649", "datum": "EGM2008 preview context", "source_true_base_height_m": None,
    "transformation": {"rotation_degrees_from_positive_X": math.degrees(angle),
                       "v01_translation_easting_northing_m": [origin["easting_m"], origin["northing_m"]],
                       "frozen_structural_anchor_xy_m": [center.x, center.y],
                       "frozen_reference_dimensions_m": [east - west, north - south],
                       "envelope_fit": "match short edge depth and closed east-west envelope midpoint; apply one scale per image"},
    "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (INPUT, TERRAIN)},
    "floor_guide": GUIDE, "frozen_plan": mapping(FACT),
    "candidate_ground_outline": mapping(candidate), "candidate_1F_shell": mapping(shell["1F"]),
    "candidate_2F_shell": mapping(shell["2F"]), "candidate_1F_porch": mapping(porches["1F"]),
    "candidate_2F_north_balcony": mapping(porches["2F"]), "west_secondary_steps": mapping(stairs),
    "west_outer_steps": mapping(basement_steps), "terrain_sampling_stations": stations,
    "statistics": {"frozen_area_m2": FACT.area, "candidate_ground_outline_m2": candidate.area,
                   "ground_outline_iou": FACT.intersection(candidate).area / FACT.union(candidate).area,
                   "candidate_only_m2": candidate.difference(FACT).area, "frozen_only_m2": FACT.difference(candidate).area},
}
(DIR / "拟定平面与体量.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

font_path = Path("C:/Windows/Fonts/msyh.ttc")
if font_path.exists():
    font_manager.fontManager.addfont(str(font_path))
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=font_path).get_name()
plt.rcParams["axes.unicode_minus"] = False
figure, axes = plt.subplots(1, 3, figsize=(16, 6.2), gridspec_kw={"width_ratios": [1.15, 1, 1]})
figure.suptitle("陈寅恪故居 309 号 · 官方无尺标导览与 V01 工作轮廓", fontsize=16, x=.47)


def draw(axis, poly, edge, fill=None, label=None, lw=1.4, ls="-"):
    x, y = poly.exterior.xy
    if fill:
        axis.fill(x, y, color=fill, alpha=.36)
    axis.plot(x, y, color=edge, lw=lw, linestyle=ls, label=label)


plot = axes[0]
for row in CONTEXT["nearby_roads"]:
    road = shape(row["geometry_local"])
    if isinstance(road, LineString):
        plot.plot(*road.xy, "-", color="#a4a9b0", lw=1.0)
draw(plot, FACT, "#26333e", None, "冻结 R001", lw=1.9, ls="--")
draw(plot, candidate, "#9e5d16", "#f9c47c", "独立接地候选 1F")
draw(plot, stairs, "#a52f05", lw=0.8)
draw(plot, basement_steps, "#a52f05", lw=0.8)
xw, xc, xn = (points[k] for k in ("白路东端方向", "北门门廊外", "白路西段方向"))
plot.plot([xw.x, xc.x, xn.x], [xw.y, xc.y, xn.y], color="#39709b", lw=1.0, ls=":", label="白路方向试显")
q = points["铜像试显站位"]
plot.scatter(q.x, q.y, marker="D", c="#8351a5", s=21, label="北草坪雕像试显站位")
plot.legend(fontsize=8, loc="lower left")
plot.set_xlim(center.x - 36, center.x + 45)
plot.set_ylim(center.y - 28, center.y + 28)
plot.set_title("V01 平面坐标叠合（米）")
plot.set_xlabel("东向局部 X")
plot.set_ylabel("北向局部 Y")

for axis, floor in zip(axes[1:], GUIDE):
    data = GUIDE[floor]
    draw(axis, shell[floor], "#463b33", "#ecd0aa")
    draw(axis, porches[floor], "#a05a1c", "#fdc284")
    for name, limits in data["spaces_px"].items():
        region = plan_world(floor, rect(limits))
        draw(axis, region, "#496d90", "#a8d0ee", lw=.65, ls="--")
        axis.text(*region.centroid.coords[0], name, ha="center", va="center", fontsize=8)
    axis.set_title(f"{floor} 功能区定位草图")
    axis.set_xlim(center.x - 16.5, center.x + 15.5)
    axis.set_ylim(center.y - 9, center.y + 15)
    axis.set_axis_off()

for axis in axes:
    axis.set_aspect("equal")
figure.text(.5, .09, "北向朝上。虚线方框为功能定位，门洞、弧墙和细部以馆方导览及照片复核。", ha="center", fontsize=10)
figure.tight_layout(rect=(.02, .10, .99, .95))
figure.savefig(DIR / "平面定位与轮廓差异.png", dpi=190)
print(json.dumps({"statistics": metadata["statistics"], "stations": stations}, ensure_ascii=False))

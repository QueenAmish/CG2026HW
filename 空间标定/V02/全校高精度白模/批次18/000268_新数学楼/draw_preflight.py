"""Draw the geometry and circulation figures for the 266 building preflight."""
from collections import deque
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager, ticker
from matplotlib.patches import Polygon as PatchPolygon, Rectangle
from matplotlib.tri import LinearTriInterpolator, Triangulation
from shapely import contains_xy
from shapely.geometry import LineString, Polygon, box, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
INPUT = V02 / "全校高精度白模/批次18/000268_新数学楼"
CAMPUS = V02 / "M2-全校园体量"
WORK = HERE / "预审图"
WORK.mkdir(exist_ok=True)
PLAN = json.loads((HERE / "预审方案.json").read_text(encoding="utf-8"))
FROZEN = json.loads((INPUT / "campus_input.json").read_text(encoding="utf-8"))
DATA = json.loads((CAMPUS / "校内空间数据.json").read_text(encoding="utf-8"))
FONT_PATH = Path("C:/Windows/Fonts/msyh.ttc")
if FONT_PATH.is_file():
    font_manager.fontManager.addfont(FONT_PATH)
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT_PATH).get_name()
plt.rcParams.update({"axes.unicode_minus": False, "savefig.facecolor": "#ffffff", "axes.facecolor": "#f7f9fa"})

ZONES = {key: Polygon(value) for key, value in PLAN["world_xy_m"].items()}
WING_LABELS = {
    "north_wing": "北翼屋顶",
    "center_east": "东侧联络体",
    "southeast_wing": "东南翼屋顶",
    "southwest_wing": "西南翼屋顶",
}
COLORS = {
    "north_wing": "#b5ccb9",
    "center_east": "#d2dbdf",
    "southeast_wing": "#b9c9d9",
    "southwest_wing": "#cfcec2",
}
WALLS = unary_union([ZONES[key] for key in WING_LABELS])
BASE = shape(FROZEN["frozen_plan"])
FROZEN_ROWS = {row["part_id"][-6:]: row for row in DATA["mass_outlines"]}
ENTRY = PLAN["candidate_entrance"]
BASIS = PLAN["local_sketch_basis"]
BASIS_ORIGIN = np.asarray(BASIS["origin_xy_m"])
BASIS_MATRIX = np.asarray([BASIS["u"], BASIS["v"]])
UV_ZONES = {
    key: Polygon((np.asarray(ZONES[key].exterior.coords) - BASIS_ORIGIN) @ BASIS_MATRIX.T)
    for key in WING_LABELS
}
UV_WALLS = unary_union(list(UV_ZONES.values()))


def draw_polygon(ax, geom, **styles):
    for member in getattr(geom, "geoms", [geom]):
        if member.is_empty or member.geom_type != "Polygon":
            continue
        ax.add_patch(PatchPolygon(list(member.exterior.coords), closed=True, **styles))


def outline_symbols(ax, size=9):
    ax.annotate("北", (.965, .955), xytext=(.965, .845), xycoords="axes fraction",
                ha="center", va="center", fontsize=size,
                arrowprops={"arrowstyle": "-|>", "lw": 1.2, "color": "#233448"})


def setup_world(ax):
    ax.set_xlim(79, 223)
    ax.set_ylim(-466, -297)
    ax.set_aspect("equal")
    ax.xaxis.set_major_locator(ticker.MultipleLocator(20))
    ax.yaxis.set_major_locator(ticker.MultipleLocator(20))
    ax.grid(color="#dce4e8", linewidth=.7)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9)
    ax.set_xlabel("V01 X / m（向东）", fontsize=9)
    ax.set_ylabel("V01 Y / m（向北）", fontsize=9)
    outline_symbols(ax)


def draw_world():
    fig, ax = plt.subplots(figsize=(11.4, 10.8), layout="constrained")
    setup_world(ax)
    for ident, label in [("000071", "269 锡昌堂"), ("000273", "259 紫荆园"), ("000111", "261 参考楼")]:
        geom = shape(FROZEN_ROWS[ident]["shape"])
        draw_polygon(ax, geom, facecolor="#e4e9eb", edgecolor="#7d8b93", linewidth=1.05, zorder=2)
        pos = geom.representative_point()
        ax.text(pos.x, pos.y, label, ha="center", va="center", color="#334450", fontsize=10, zorder=3)
    draw_polygon(ax, ZONES["reference_campus_268"], facecolor="#fff2e0", edgecolor="#b76e26",
                 linewidth=1.3, hatch="///", zorder=4)
    small = ZONES["reference_campus_268"].centroid
    ax.annotate("校号 268 小楼\n图面定位", (small.x - 2, small.y), (130, -370), ha="right",
                color="#6f4b28", fontsize=9, arrowprops={"arrowstyle": "-", "color": "#6f4b28"})
    draw_polygon(ax, ZONES["reference_campus_265"], facecolor="#fff2e0", edgecolor="#b76e26", zorder=3)
    small = ZONES["reference_campus_265"].centroid
    ax.text(small.x, small.y, "265", ha="center", va="center", fontsize=9, color="#6f4b28")
    draw_polygon(ax, BASE, facecolor="none", edgecolor="#b42d56", linewidth=2.4,
                 linestyle="--", zorder=6)
    for name, label in WING_LABELS.items():
        draw_polygon(ax, ZONES[name], facecolor=COLORS[name], alpha=.54,
                     edgecolor="#20435c", linewidth=1.25, zorder=4)
        pos = ZONES[name].representative_point()
        ax.text(pos.x, pos.y, label, ha="center", va="center", fontsize=8, zorder=7, color="#16283b")
    route = np.asarray(ENTRY["route_xy_m"])
    ax.plot(route[:7, 0], route[:7, 1], color="#147254", linewidth=1.7, zorder=8)
    ax.annotate("西院主入口", route[3], (121, -418), color="#147254",
                fontsize=10, arrowprops={"arrowstyle": "->", "color": "#147254", "lw": 1.5}, zorder=9)
    for row in PLAN["eigen_sections"]:
        a, b = np.asarray(row["world_line_m"])
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#555267", linestyle=":", lw=1.15, zorder=5)
        label_xy = b + np.array([1, 1])
        if row["id"] == "A-A":
            label_xy = b + np.array([-7, 3])
        ax.text(*label_xy, row["id"], color="#555267", fontsize=9)
    ax.plot([], [], linestyle="--", lw=2.4, color="#b42d56", label="R001 冻结部件投影")
    ax.plot([], [], lw=1.25, color="#20435c", label="266 新数学楼候选外廓分翼")
    ax.plot([], [], lw=1.7, color="#147254", label="西校道至门厅候选路线")
    ax.legend(loc="lower right", frameon=True, fontsize=8.5)
    ax.set_title("266 栋新数学楼与 R001 同坐标叠合\n红虚线为项目部件 000268，斜线小块为另栋校园 268",
                 color="#172c3b", fontsize=19, pad=14)
    fig.savefig(WORK / "同坐标体量叠合.png", dpi=160)
    plt.close(fig)


def draw_sections():
    with gzip.open(INPUT / "terrain_input.json.gz", "rt", encoding="utf-8") as fd:
        frozen_terrain = json.load(fd)
    vertices = np.asarray(frozen_terrain["vertices"])
    triangular_mesh = Triangulation(vertices[:, 0], vertices[:, 1], frozen_terrain["faces"])
    grade = LinearTriInterpolator(triangular_mesh, vertices[:, 2])
    deck_names = {
        "north_wing": "north_deck",
        "center_east": "center_links",
        "southeast_wing": "southeast_deck",
        "southwest_wing": "southwest_deck",
    }
    fig, axs = plt.subplots(2, figsize=(11.3, 7.8), layout="constrained")
    for ax, row in zip(axs, PLAN["eigen_sections"]):
        points = np.asarray(row["world_line_m"])
        line = LineString(points)
        t = np.linspace(0, line.length, 300)
        samples = points[0] + (points[1] - points[0]) * (t / line.length)[:, None]
        grade_profile = grade(samples[:, 0], samples[:, 1])
        ax.plot(t, grade_profile, color="#645134", lw=1.6, label="冻结场地剖线")
        for name, level in deck_names.items():
            intersection = line.intersection(ZONES[name])
            for cross in getattr(intersection, "geoms", [intersection]):
                if cross.is_empty or cross.geom_type != "LineString":
                    continue
                start, end = sorted(line.project(point) for point in cross.boundary.geoms)
                roof_z = PLAN["roof"]["levels_m"][level]
                ax.fill_between([start, end], [15.46] * 2, [roof_z] * 2, color=COLORS[name],
                                edgecolor="#375064", alpha=.69, lw=.8, zorder=1)
                at = (t >= start) & (t <= end)
                ax.fill_between(t[at], grade_profile[at], 15.46,
                                color="#aa9a82", edgecolor="#8b7a64", alpha=.7, lw=.6, zorder=2)
        old = BASE.intersection(line)
        for cross in getattr(old, "geoms", [old]):
            if cross.is_empty or cross.geom_type != "LineString":
                continue
            distances = sorted(line.project(point) for point in cross.boundary.geoms)
            ax.add_patch(Rectangle((distances[0], 14.9), distances[1] - distances[0],
                                   FROZEN["display_roof_z_m"] - 14.9, fill=False, edgecolor="#b42d56",
                                   linestyle="--", linewidth=1.45, zorder=3))
        for floor in PLAN["levels"][:-1]:
            ax.axhline(floor["floor_z_m"], color="#93a4ad", lw=.53, ls=":", alpha=.85, zorder=2)
        ax.set_xlim(0, line.length)
        ax.set_ylim(12.8, 43)
        ax.set_xlabel("剖线距离 / m", fontsize=9)
        ax.set_ylabel("项目 Z / m", fontsize=9)
        ax.set_title(row["id"] + "　" + row["label"], loc="left", fontsize=13)
        ax.legend(loc="upper left", fontsize=8)
    fig.suptitle("266 栋候选剖面与冻结地形\n彩色屋面与层位为预审尺寸，红虚线为 R001 平顶", fontsize=16)
    fig.savefig(WORK / "候选与冻结剖面对照.png", dpi=160)
    plt.close(fig)


def draw_opening(ax, start, width, bottom, height, style, index, bay, count):
    if style == "solid":
        return
    if style == "slits":
        if index in [1, 2, 3, 5, 6]:
            ax.add_patch(Rectangle((start + width * .31, bottom + height * .62),
                                   width * .38, height * .14, fc="#364854", ec="none"))
        return
    if style == "lobby" and index in (0, 1):
        ax.add_patch(Rectangle((start + width * .13, bottom + .13), width * .72, height * .83,
                               fc="#6b9baf", ec="#315367", lw=.35))
        ax.plot([start + width * .49] * 2, [bottom + .2, bottom + height * .90], color="#294349", lw=.5)
        return
    if style == "open":
        ax.add_patch(Rectangle((start + width * .10, bottom + height * .3), width * .80, height * .52,
                               fc="#66848c", ec="#304a53", lw=.22))
        ax.plot([start + width * .10, start + width * .90], [bottom + height * .39] * 2,
                color="#e5eeee", lw=.65)
        return
    if style == "asym" and (bay in (0, count - 1) or (index < 2 and bay % 2 == 0)):
        return
    ax.add_patch(Rectangle((start + width * .28, bottom + height * .27),
                           width * .36, height * .64, fc="#658391", ec="#334f61", lw=.30))
    if style in ("ribs", "asym"):
        ax.plot([start + width * .11] * 2, [bottom, bottom + height], color="#825f55", lw=.52)


def draw_elevations():
    fig, axes = plt.subplots(2, 2, figsize=(16.0, 9.2), layout="constrained")
    fig.suptitle("266 栋新数学楼 · 四个独立立面骨架", fontsize=21, color="#182a39")
    base = PLAN["levels"][0]["floor_z_m"]
    story_z = [row["floor_z_m"] for row in PLAN["levels"][:-1]]
    for ax, side in zip(axes.flat, PLAN["elevation_sections"]):
        for block in side["parts"]:
            a, b = block["axis"]
            high = block["roof"]
            is_estimate = block["estimate"] == "inferred"
            ax.add_patch(Rectangle((a, base), b - a, high - base, ec="#57636e",
                                   fc=("#dfe4e4" if is_estimate else "#d6b9ad"),
                                   linestyle=("--" if is_estimate else "-"), lw=.95))
            count = block["bays"]
            delta = (b - a) / count
            for level, floor_z in enumerate(story_z):
                cap = story_z[level + 1] if level + 1 < len(story_z) else min(high, 39.6)
                if cap <= floor_z:
                    continue
                for i in range(count):
                    draw_opening(ax, a + i * delta, delta, floor_z, cap - floor_z, block["style"], level, i, count)
            if high >= 41:
                for i in range(count):
                    ax.add_patch(Rectangle((a + (i + .34) * delta, 39.79),
                                           .39 * delta, min(high - 39.9, 1.49), fc="#f7f9fa", ec="#77564f", lw=.24))
            ax.text((a + b) / 2, 13.12, block["name"], ha="center", fontsize=7, color="#243745")
        ax.axhline(15.00, color="#625039", lw=.8, zorder=1)
        for z in story_z:
            ax.axhline(z, color="#69717b", lw=.3, ls=":", zorder=4, alpha=.72)
        ax.set_xlim(-.8, max(r["axis"][1] for r in side["parts"]) + .8)
        ax.set_ylim(12.0, 43)
        ax.set_title(side["label"], fontsize=13, loc="left", pad=10)
        ax.set_xlabel("沿本面主要开间展开距离 / m", fontsize=8)
        ax.set_ylabel("候选层位 Z / m", fontsize=8)
        ax.tick_params(labelsize=8)
    fig.text(.51, .01, "实框段的构成可由相同方向影像核对，开间尺寸属估计。虚框段的门窗节奏为推定。", ha="center", fontsize=9)
    fig.savefig(WORK / "四向开间骨架.png", dpi=160)
    plt.close(fig)


def draw_room(ax, record, boundary):
    xmin, ymin, xmax, ymax = record["rect_uv_m"]
    area = box(xmin, ymin, xmax, ymax).intersection(boundary)
    if area.is_empty:
        raise ValueError(f"Room {record['id']} does not meet the candidate envelope")
    known = record["use_state"] == "documented"
    draw_polygon(ax, area, facecolor="#b8d4d9" if known else "#e8e3d5", edgecolor="#4a6472",
                 linewidth=.75, zorder=3)
    pos = area.representative_point()
    ax.text(pos.x, pos.y, record["id"] + "\n" + record["name"].removeprefix(record["id"]).strip(),
            ha="center", va="center", fontsize=5.4, color="#163646", zorder=6)

def planned_circulation(floor):
    steps = [row for row in PLAN["stairs"] if floor["id"] in row["level_access"]]
    fixtures = [*floor["rooms"], *steps]
    obstacles = unary_union([box(*row["rect_uv_m"]) for row in fixtures])
    # The 0.45 m buffer is a preflight check of clear distance on either side of a route.
    clear = UV_WALLS.buffer(-.45).difference(obstacles.buffer(.45))
    u_values, v_values = np.arange(-1, 41, .25), np.arange(0, 64, .25)
    grid_u, grid_v = np.meshgrid(u_values, v_values)
    available = set(zip(*np.where(contains_xy(clear, grid_u, grid_v))))
    start = (84, 111)
    if start not in available:
        raise ValueError(f"Circulation start outside the study route for {floor['id']}")
    visited = {start: None}
    frontier = deque([start])
    while frontier:
        row, column = frontier.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            target = row + dr, column + dc
            if target in available and target not in visited:
                visited[target] = row, column
                frontier.append(target)
    return visited, fixtures


def draw_circulation(ax, floor):
    visited, fixtures = planned_circulation(floor)
    world = lambda node: (node[1] * .25 - 1, node[0] * .25)
    paths = []
    for fixture in fixtures:
        a, b, c, d = fixture["rect_uv_m"]
        side = fixture["door_side"]
        mid = {"n": ((a + c) / 2, d), "s": ((a + c) / 2, b),
               "e": (c, (b + d) / 2), "w": (a, (b + d) / 2)}[side]
        du, dv = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}[side]
        pairs = []
        for distance in (.65, .85):
            for along in (0, -.25, .25, -.5, .5, -1, 1, -1.5, 1.5):
                u = mid[0] + distance * du - along * dv
                v = mid[1] + distance * dv + along * du
                pairs.append(((round(v / .25), round((u + 1) / .25)), along))
        solution = next(((node, along) for node, along in pairs if node in visited), None)
        if solution is None:
            raise ValueError(f"Door access unresolved for {floor['id']}/{fixture['id']}")
        node, along = solution
        door_xy = (mid[0] - along * dv, mid[1] + along * du)
        points = [door_xy]
        while node is not None:
            points.append(world(node))
            node = visited[node]
        paths.append(points)
    for row in paths:
        points = np.asarray(row)
        ax.plot(points[:, 0], points[:, 1], color="#23815d", linewidth=.62, alpha=.88, zorder=4)
        ax.plot(*points[0], marker="o", ms=2.6, color="#db7a26", zorder=7)

def draw_levels():
    fig, axes = plt.subplots(2, 4, figsize=(18, 13.3), layout="constrained")
    fig.suptitle("266 栋逐层关系草图 · 位置与房间分隔为候选", fontsize=20, color="#16283b")
    for ax, floor in zip(axes.flat, PLAN["levels"]):
        ax.set_aspect("equal")
        ax.set_xlim(-8, 42)
        ax.set_ylim(-2, 66.6)
        ax.set_xticks([0, 10, 20, 30, 40])
        ax.set_yticks([0, 10, 20, 30, 40, 50, 60])
        ax.grid(color="#e5e9eb", lw=.6, zorder=0)
        ax.tick_params(labelsize=7, length=2)
        ax.set_title(f"{floor['id']}  {floor['title']}\nZ ≈ {floor['floor_z_m']:.2f} m", fontsize=11, loc="left")
        for key, val in UV_ZONES.items():
            draw_polygon(ax, val, facecolor=COLORS[key] if floor["id"] == "RF" else "#f4f3ec",
                         edgecolor="#718494", alpha=.78, linewidth=.95, zorder=2)
            if floor["id"] == "RF":
                pos = val.representative_point()
                ax.text(pos.x, pos.y + 3.7, WING_LABELS[key], ha="center", fontsize=6.5, color="#2e4c5b", zorder=6)
        if floor["id"] != "RF":
            draw_circulation(ax, floor)
        for room in floor["rooms"]:
            draw_room(ax, room, UV_WALLS)
        for stairs in PLAN["stairs"]:
            if floor["id"] not in stairs["level_access"]:
                continue
            a, b, c, d = stairs["rect_uv_m"]
            ax.add_patch(Rectangle((a, b), c - a, d - b, fc="#d6c2e5", ec="#68547c", lw=.8,
                                   hatch="/", zorder=5))
            ax.text((a + c) / 2, (b + d) / 2, stairs["id"], color="#3e2a59", ha="center",
                    va="center", fontsize=6, zorder=7)
        if floor["id"] == "L1":
            route = np.array(ENTRY["route_uv_m"])
            ax.plot(route[:7, 0], route[:7, 1], color="#107754", linewidth=2, zorder=5)
            ax.annotate("西门厅", route[3], (-4.8, 24.7), fontsize=7,
                        color="#107754", arrowprops={"arrowstyle":"->", "color":"#107754", "lw":.8})
        ax.set_xlabel("U / m", fontsize=7)
        ax.set_ylabel("V / m", fontsize=7)
    fig.text(.5, .008, "蓝色房间有用途来源，米色房间按本栋用途补全，橙点示门位，紫色为楼梯，绿线为公共路线。", ha="center", fontsize=9)
    fig.savefig(WORK / "逐层平面草图.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    draw_world()
    draw_sections()
    draw_elevations()
    draw_levels()
    exact_overlap = BASE.intersection(WALLS).area
    print(json.dumps({
        "candidate_footprint_m2": round(WALLS.area, 3),
        "frozen_footprint_m2": round(BASE.area, 3),
        "intersection_m2": round(exact_overlap, 3),
        "candidate_outside_frozen_m2": round(WALLS.area - exact_overlap, 3),
        "frozen_outside_candidate_m2": round(BASE.area - exact_overlap, 3),
        "candidate_xy_bounds_m": [round(value, 3) for value in WALLS.bounds],
        "floor_sketches": len(PLAN["levels"]),
        "walkable_plan_route_floors": sum(bool(planned_circulation(floor)[0]) for floor in PLAN["levels"][:-1]),
        "room_sketches": sum(len(floor["rooms"]) for floor in PLAN["levels"]),
    }, ensure_ascii=False, indent=2))

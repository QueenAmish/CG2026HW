from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Patch
from pyproj import Transformer
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Polygon, box, shape


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
sys.path.insert(0, str(V02 / "M2-B3-B1"))
from terrain_surface import HeightField

FONT = FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
BG, INK, MUTE = "#f7f6ee", "#203a40", "#525f60"
GRID, OSM, HERITAGE, DISPLAY, TERRAIN = "#d8ddd6", "#203a40", "#b45d3e", "#287b76", "#788348"
PAPER_POINTS = [
    (243,120), (292,130), (288,141), (282,141), (281,147), (261,142), (257,157),
    (285,163), (281,181), (346,194), (349,187), (371,191), (374,182), (393,187),
    (392,194), (388,195), (387,207), (381,206), (369,268), (376,270), (371,293),
    (350,289), (352,279), (331,275), (333,267), (267,254), (263,272), (234,266),
    (231,283), (254,288), (252,295), (259,296), (256,306), (215,299), (221,264), (212,262),
]
DISPLAY_RING = [
    (-27.91, 21.52), (-12.20, 21.52), (-12.20, 18.32), (-16.75, 18.32),
    (-16.75, 15.6), (11.40, 15.6), (11.40, 17.5), (20.20, 17.5),
    (20.20, 19.60), (29.72, 19.60), (29.72, -18.5), (20.20, -18.5),
    (20.20, -16.12), (11.6, -16.12), (11.6, -15.4), (-14.45, -15.4),
    (-14.45, -17.60), (-18.5, -17.60), (-18.5, -19.15), (-13.7, -19.15),
    (-13.7, -22.45), (-27.91, -22.45),
]


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def txt(ax, x, y, value, **options):
    return ax.text(x, y, value, fontproperties=FONT, color=options.pop("color", INK), **options)


def setup(ax, title):
    ax.set_title(title, fontproperties=FONT, loc="left", fontsize=15.7, fontweight="medium", pad=12, color=INK)
    ax.set_facecolor(BG)
    ax.set_axisbelow(True)
    ax.grid(color=GRID, linewidth=.55, zorder=0)
    ax.tick_params(colors=MUTE, labelsize=9)
    for spine in ax.spines.values():
        spine.set_color(GRID)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_fontproperties(FONT)


def draw_ring(ax, geom, **options):
    x, y = geom.exterior.xy
    return ax.plot(x, y, **options)[0]


def shade(ax, geom, color, alpha=.17):
    x, y = geom.exterior.xy
    ax.fill(x, y, color=color, linewidth=0, alpha=alpha)


def world_frame(frozen):
    center = np.asarray([frozen.centroid.x, frozen.centroid.y])
    ring = np.asarray(frozen.exterior.coords)
    edges = np.diff(ring, axis=0)
    long_side = edges[np.argmax(np.linalg.norm(edges, axis=1))]
    v = long_side / np.linalg.norm(long_side)
    if v[1] < 0:
        v = -v
    u = np.asarray([v[1], -v[0]])
    wr = [u[0], v[0], u[1], v[1], *center]
    lw = [*u, *v, -float(center @ u), -float(center @ v)]
    return center, u, v, wr, lw


def protection_alignment(base):
    # Page-69 red dash centrelines manually read in PDF points, never served as a cadastral survey.
    # The angle is estimated independently from the long west wall in the protection sheet.
    w0, w1 = np.array([212.6, 260.9]), np.array([242.9, 120.3])
    v = (w1 - w0) / np.linalg.norm(w1 - w0)
    u = np.array([-v[1], v[0]])
    east_top, east_bottom = np.array([392.6, 187.5]), np.array([370.2, 292.3])
    east_mid = (east_top + east_bottom) / 2
    width = float((east_mid - w0) @ u)
    ratio = (base.bounds[2] - base.bounds[0]) / width
    e_points = sorted((east_top @ v, east_bottom @ v))
    east_y_ref = .59
    ring = np.array(PAPER_POINTS)
    mapped = Polygon(np.c_[(ring - east_mid) @ u * ratio + base.bounds[2],
                           (ring - east_mid) @ v * ratio + east_y_ref])
    if not mapped.is_valid:
        raise ValueError("保护图描边无效")
    ruler_ratio = 20.0 / (529.7 - 479.9)
    return mapped, {
        "page_number_one_based": 69,
        "paper_coordinate_units": "PDF points",
        "paper_west_baseline_endpoints": [w0.tolist(), w1.tolist()],
        "paper_east_alignment_endpoints": [east_top.tolist(), east_bottom.tolist()],
        "paper_site_u_direction": u.tolist(),
        "m_per_paper_point_alignment": ratio,
        "m_per_paper_point_apparent_ruler": ruler_ratio,
        "east_facade_width_aligned_m": (e_points[1] - e_points[0]) * ratio,
        "east_to_west_length_by_apparent_ruler_m": width * ruler_ratio,
        "status": "shape_comparison_only_unregistered_document",
    }


def terrain_field():
    with gzip.open(HERE / "terrain_input.json.gz", "rt", encoding="utf-8") as stream:
        terrain = json.load(stream)
    points = np.asarray(terrain["vertices"], dtype=float)
    return HeightField(points, np.empty((0, 3)), terrain["faces"], {"kind": terrain["kind"]})


def bank_counts(total, level):
    middle = 22 if total >= 38 or level == "L2" else (20 if total >= 34 else 18)
    wings = total - middle
    return wings // 2, middle, wings - wings // 2


def seat_points(data, level, pitch):
    for row, (ui, count) in enumerate(zip(data["row_u_preview_m"], data["row_counts_preview"], strict=True), 1):
        for bank, ((v0, v1), bank_count) in enumerate(zip(data["section_v_bounds_preview_m"], bank_counts(count, level), strict=True)):
            mid = (v0 + v1) * .5
            if level == "L2" and bank != 1 and row in data["stair_relief_rows_preview"]:
                mid += (bank - 1) * (10 - bank_count) * pitch * .5
            for j in range(bank_count):
                v = mid + (j - (bank_count - 1) * .5) * pitch
                u = ui - (0.54 if level == "L1" else 0.37) * (v / 14) ** 2
                yield u, v


def north(ax, x, y, vector):
    tail = np.array([x, y])
    head = tail + 6.2 * np.asarray(vector)
    ax.annotate("", xy=head, xytext=tail, arrowprops=dict(arrowstyle="-|>", color=INK, linewidth=1.4))
    txt(ax, head[0], head[1] + 1.25, "格网北", ha="center", fontsize=9.5)


def scalebar(ax, x, y):
    ax.plot([x, x+10], [y, y], color=INK, lw=2.2)
    ax.plot([x, x], [y-.5, y+.5], color=INK, lw=1)
    ax.plot([x+10, x+10], [y-.5, y+.5], color=INK, lw=1)
    txt(ax, x+5, y+1.05, "10 m", ha="center", fontsize=9)


def horizontal_section(raw, candidate, protected, world_transform, design, sites, base):
    fig = plt.figure(figsize=(17, 9.2), facecolor=BG)
    fig.subplots_adjust(left=.059, right=.970, top=.807, bottom=.158, wspace=.22)
    a, b = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.14, 1.]})
    fig.text(.062, .950, "梁銶琚堂 · 487 栋", fontproperties=FONT, fontsize=27, color=INK, weight="bold")
    fig.text(.064, .888, "保护图形制、冻结 GIS 与场地接合候选", fontproperties=FONT, fontsize=14, color=MUTE)
    setup(a, "平面与邻接　V01 世界米制坐标")
    setup(b, "主轴剖面　西舞台—东大厅—前广场")
    for neighbour in raw["nearby_buildings"]:
        poly = shape(neighbour["shape"])
        if poly.geom_type != "Polygon":
            continue
        shade(a, poly, "#a7ad9f", .29)
        draw_ring(a, poly, color="#aaad9f", linewidth=.85)
        if neighbour["part_id"].endswith(("000106", "000137")):
            label = "486 张弼士堂" if neighbour["part_id"].endswith("000106") else "488 研究生宿舍"
            txt(a, poly.centroid.x, poly.centroid.y, label, ha="center", va="center", fontsize=8.7, color=MUTE)
    for road in raw["nearby_roads"]:
        line = shape(road["geometry_local"])
        for item in getattr(line, "geoms", (line,)):
            if item.geom_type == "LineString":
                a.plot(*item.xy, color=TERRAIN, linewidth=.6, alpha=.83, zorder=1)
    for style, poly in [("old", protected), ("new", candidate), ("frozen", shape(raw["frozen_plan"]))]:
        if style != "frozen":
            poly = affine_transform(poly, world_transform)
        if style == "new":
            shade(a, poly, DISPLAY, .15)
            draw_ring(a, poly, color=DISPLAY, linewidth=1.55, zorder=4)
        elif style == "old":
            draw_ring(a, poly, color=HERITAGE, linewidth=1.3, linestyle="-.", zorder=3)
        else:
            draw_ring(a, poly, color=OSM, linewidth=1.2, linestyle=(0, (5, 2.3)), zorder=5)
    stair = affine_transform(box(design["site"]["east_landing_u_m"], -15.7,
                                 design["site"]["east_approach_u_m"], 15.7), world_transform)
    shade(a, stair, TERRAIN, .23)
    draw_ring(a, stair, color=TERRAIN, linewidth=1.)
    line = affine_transform(LineString([(-41, 0), (42, 0)]), world_transform)
    a.plot(*line.xy, color=MUTE, linewidth=.95, linestyle=":", zorder=4)
    e, n = affine_transform(LineString([(0, 0), (0, 1)]), world_transform).coords[1]
    txt(a, e-9, n+2, "487", fontsize=17, color=DISPLAY)
    txt(a, e+31, n-3.8, "东主门", fontsize=10, color=DISPLAY)
    a.set(xlim=(-155, 2.5), ylim=(-259, -145.5), aspect="equal")
    scalebar(a, -149, -254)
    north(a, -7.5, -165., (0., 1.))
    a.set_xlabel("X / m", labelpad=3, color=MUTE)
    a.set_ylabel("Y / m", labelpad=3, color=MUTE)

    values = design["vertical_preview_z_m"]
    us, hs = zip(*base)
    b.plot(us, hs, color=TERRAIN, linewidth=2.2, label="冻结校园显示地形", zorder=5)
    b.scatter([v["local_u_m"] for v in sites], [v["frozen_terrain_z_m"] for v in sites], s=13, color=TERRAIN, zorder=7)
    b.fill_between(us, hs, 14.4, color=TERRAIN, alpha=.17)
    profile_x = [-27.9, -27.9, -20.5, -13.2, -13.2, 4.2, 12.5, 17.0, 17.0, 29.72, 29.72]
    profile_z = [values["west_high_roof"]-3.6, values["west_high_roof"]-1.15, values["west_high_roof"],
                 values["west_high_roof"]-1.1, values["auditorium_roof"]-.7, values["auditorium_roof"],
                 values["auditorium_roof"]-.35, values["auditorium_roof"]-.7, values["east_roof"]-.48,
                 values["east_roof"], values["east_roof"]-.42]
    b.plot(profile_x, profile_z, color=DISPLAY, linewidth=2.8)
    b.hlines(raw["display_roof_z_m"], -28., 29.72, color=OSM, ls="--", alpha=.65, lw=1.)
    for x, start, end in ((-27.9, 16.04, 31.5), (29.72, 18.15, values["east_roof"]-.42)):
        b.vlines(x, start, end, color=DISPLAY, lw=1.9)
    b.hlines(values["L1_stage"], -23.5, -13.2, color=DISPLAY, lw=2.6)
    b.plot([-11.6, 16.2, 31.1], [values["L1_front_stalls"], values["L1_rear_stalls"], values["L1_foyer"]], color=DISPLAY, lw=2.3)
    b.step(np.linspace(5.5, 16.21, 12), np.linspace(values["L2_first_row"], values["L2_last_row"], 12), where="post", color=DISPLAY, linewidth=2)
    b.hlines(values["L2_foyer"], 18.4, 29.72, color=DISPLAY, lw=2.2)
    rr = design["site"]
    u0,u1=rr["east_landing_edges_u_m"]
    h=(rr["foyer_z_m"]+rr["east_approach_z_m"])*.5
    a,bn=rr["east_stair_run_counts"]
    b.step(np.linspace(rr["east_landing_u_m"],u0,bn+1),np.linspace(rr["foyer_z_m"],h,bn+1),where="post",color=DISPLAY,linewidth=2.)
    b.hlines(h,u0,u1,color=DISPLAY,linewidth=2.)
    b.step(np.linspace(u1,rr["east_approach_u_m"],a+1),np.linspace(h,rr["east_approach_z_m"],a+1),where="post",color=DISPLAY,linewidth=2.)
    for x, y, caption in [(-26.1, 35.05, "旧体量顶标高 34.55"), (-22.4, 33.76, "西部高体量"),
                          (-24.1, 18.27, "浅舞台"), (-7.5, 18.00, "下层 25 排"),
                          (6.65, 25.95, "楼座 12 排"), (18.1, 23.45, "二楼会议区"),
                          (21.5, 19.05, "入口大厅"), (27.4, 16.18, "前场 17.20"), (-43.0, 16.0, "西侧主轴 15.63")]:
        txt(b, x, y, caption, fontsize=8.8)
    b.set(xlim=(-44., 42.), ylim=(14.9, 36.6))
    b.set_xlabel("建筑局部 U / m   向东为正", fontproperties=FONT, color=MUTE)
    b.set_ylabel("Z_display (EGM2008) / m", color=MUTE)
    legend = [Line2D([0], [0], color=OSM, ls="--", lw=1.5, label="R001 冻结轮廓／旧高度"),
              Line2D([0], [0], color=HERITAGE, ls="-.", lw=1.3, label="保护图相似配准轮廓"),
              Line2D([0], [0], color=DISPLAY, lw=2.1, label="独立显示方案"),
              Line2D([0], [0], color=TERRAIN, lw=1.7, label="道路源线／冻结地形")]
    fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(.5, .085), ncol=4, prop=FONT, frameon=False, labelcolor=MUTE)
    fig.text(.063, .043, "对齐仅约束形制。地形是现有校园显示面，室内、门槛及屋顶高程为候选。剖面纵向比例放大。", fontproperties=FONT, fontsize=10, color=MUTE)
    fig.savefig(HERE / "平面及高程对照.png", dpi=145, facecolor=BG)
    plt.close(fig)


ROOM_LABELS = {
    "L1-FOYER": "东大堂", "L1-NORTH-WC": "北侧公厕", "L1-STAGE": "浅舞台", "L1-BACK-X": "西接收",
    "L1-BACK-N": "北后场", "L1-BACK-S": "南后场", "L1-NORTH-WING": "北翼", "L1-SOUTH-WING": "南翼",
    "L2-MEET1": "第一会议室", "L2-MEET2": "第二会议室", "L2-CTRL": "音控", "L2-CIRC": "公共通道",
}


def diagram_floors(proto, design, axis_v):
    fig, axes = plt.subplots(1, 2, figsize=(17, 7.2), facecolor=BG)
    fig.subplots_adjust(left=.059, right=.967, top=.815, bottom=.183, wspace=.22)
    fig.text(.063, .932, "梁銶琚堂 · 可核空间与陈设方案", fontproperties=FONT, fontsize=23, color=INK, fontweight="bold")
    auditorium = design["auditorium"]
    for ax, level in zip(axes, ("L1", "L2"), strict=True):
        seats = auditorium[level]
        setup(ax, f'{level}    {seats["historical_rows"]} 排参考　{seats["official_count"]} 座')
        draw_ring(ax, proto, color=OSM, linewidth=1.35, alpha=.85)
        for r in sorted(design["spaces"], key=lambda q: q["id"] != "L2-CIRC"):
            if r["level"] != level:
                continue
            x0, y0, x1, y1 = r["extent_uv"]
            inferred = r["status"].startswith("inferred")
            tint = HERITAGE if inferred else DISPLAY
            p = Rectangle((x0, y0), x1-x0, y1-y0, facecolor=tint, edgecolor=tint, lw=.65, alpha=.14 if inferred else .16)
            ax.add_patch(p)
            if r["id"] in ROOM_LABELS:
                xc, yc = (x0+x1)*.5, (y0+y1)*.5
                if r["id"] == "L2-CIRC":
                    yc = 10.0
                txt(ax, xc, yc, ROOM_LABELS[r["id"]], ha="center", va="center", fontsize=8.45,
                    rotation=90 if r["id"] in {"L2-CIRC", "L2-MEET1", "L2-MEET2", "L1-BACK-X"} else 0,
                    color=INK)
        x, y = zip(*seat_points(seats, level, auditorium["seat_centres_pitch_preview_m"]))
        ax.scatter(x, y, s=5.6, color=DISPLAY, linewidths=0, alpha=.9, zorder=4)
        if level == "L1":
            ax.plot([4.07, 4.07], [-14.9, 14.9], color=HERITAGE, linewidth=1.05, ls="--")
            ax.hlines([-7.3, 7.3], -13.2, 18.5, color=DISPLAY, linewidth=.6, ls=":")
            for y0 in (-9., 9.):
                ax.annotate("", xy=(-13.6, y0), xytext=(-10.0, y0+np.sign(y0)*4.),
                            arrowprops=dict(arrowstyle="->", color=HERITAGE, linewidth=1.2))
            ax.annotate("", xy=(29.0, 0.), xytext=(37.1, 0.), arrowprops=dict(arrowstyle="->", color=HERITAGE, linewidth=1.2))
            txt(ax, 33.3, 2.28, "东入口", fontsize=9)
            txt(ax, 3.3, -16.95, "中间走廊", fontsize=7.85, ha="center", color=HERITAGE)
        else:
            for vy in [-8.6, 8.6]:
                ax.add_patch(Rectangle((8.61, vy-1.14), 3.34, 2.28, fill=False, edgecolor=HERITAGE, linewidth=1.1, linestyle="--"))
            txt(ax, -20.5, -3.8, "舞台与观众厅挑空", fontsize=10, color=MUTE)
        scalebar(ax, -29.6, -25.2)
        north(ax, 33., 11., [axis_v[0], axis_v[1]])
        for u, title in [(-16.7, "西"), (25.25, "东")]:
            txt(ax, u, -24.95, title, fontsize=8.9, color=MUTE)
        ax.set(xlim=(-32., 39.3), ylim=(-28., 26.), aspect="equal")
        ax.set_xlabel("U / m", color=MUTE)
        ax.set_ylabel("V / m", color=MUTE)
    fig.legend(handles=[Patch(color=DISPLAY, alpha=.22, label="用途或层位有依据，房间边界为候选"),
                        Patch(color=HERITAGE, alpha=.22, label="根据用途补足")],
               loc="lower center", bbox_to_anchor=(.5, .085), ncol=2, prop=FONT, frameon=False, labelcolor=MUTE)
    fig.text(.063, .045, "每点为一座。排数和走道参考 2018 原图。2026 清单分层合计 1443，总量栏另印 1433。局部检修带见方案数据。",
             fontproperties=FONT, fontsize=10, color=MUTE)
    fig.savefig(HERE / "分层空间草图.png", dpi=145, facecolor=BG)
    plt.close(fig)


def main():
    raw, design = read(HERE / "campus_input.json"), read(HERE / "空间方案.json")
    fz = shape(raw["frozen_plan"])
    center, u, v, local_to_world, world_to_local = world_frame(fz)
    local = affine_transform(fz, world_to_local)
    protected, protection_meta = protection_alignment(local)
    candidate = Polygon(DISPLAY_RING)
    elevation = terrain_field()
    z = lambda up, vp: elevation.z_mapping(center + up*u + vp*v)[0]
    checkpoints = []
    for title, up in [("西侧参考", -35.), ("舞台后低侧", -25.), ("厅中央", 0.),
                      ("门槛投影", 29.72), ("台阶上平台投影", design["site"]["east_landing_u_m"]),
                      ("台阶底／原始场坪接点", design["site"]["east_approach_u_m"]), ("东侧外场", 40.)]:
        xy = center + up*u
        checkpoints.append({"label": title, "local_u_m": up, "V01_xy_m": xy.tolist(), "frozen_terrain_z_m": z(up, 0.)})
    raw_profile = [(float(up), z(up, 0.)) for up in np.arange(-43.0, 42.01, .2)]
    epsg = raw["coordinates"]["origin_v01"]
    en = center + [epsg["easting_m"], epsg["northing_m"]]
    site_side = []
    for side, up, vp in (("east_north", 29.72, 18.5), ("east_south", 29.72, -17.5),
                         ("west_north", -27.91, 20.7), ("west_south", -27.91, -21.5),
                         ("north_gallery", -4.9, 16.), ("south_landing", 0.0, -15.9)):
        site_side.append({"location": side, "uv_m": [up, vp], "xy_v01_m": (center + up*u + vp*v).tolist(),
                          "z_existing_display_m": z(up, vp)})
    assert candidate.is_valid
    for room in design["spaces"]:
        assert candidate.covers(box(*room["extent_uv"])), room["id"]
    stair_clear = box(8.61, 7.46, 11.95, 9.74).union(box(8.61, -9.74, 11.95, -7.46))
    for level in ("L1", "L2"):
        row_data = design["auditorium"][level]
        pace = design["auditorium"]["seat_centres_pitch_preview_m"]
        max_pan = design["auditorium"]["seat_pan_width_preview_m"]
        assert len(row_data["row_counts_preview"]) == row_data["historical_rows"]
        assert sum(row_data["row_counts_preview"]) == row_data["official_count"]
        assert len(list(seat_points(row_data, level, pace))) == row_data["official_count"]
        assert all((num-1)*pace + max_pan <= v1-v0 for total in row_data["row_counts_preview"]
                   for num, (v0,v1) in zip(bank_counts(total, level), row_data["section_v_bounds_preview_m"]))
        if level == "L2":
            assert all(not stair_clear.intersects(box(ui-.22, vi-.24, ui+.22, vi+.24))
                       for ui, vi in seat_points(row_data, level, pace))
    facts = {
        "part_id": raw["part_id"], "geometry_revision": raw["geometry_revision"],
        "sha256": {name: sha(HERE / name) for name in ("terrain_input.json.gz", "campus_input.json", "空间方案.json")},
        "frame": {"center_v01_xy_m": center.tolist(), "center_epsg32649_m": en.tolist(),
                  "center_wgs84_lon_lat": list(Transformer.from_crs(32649, 4326, always_xy=True).transform(*en)),
                  "u_world": u.tolist(), "v_world": v.tolist(),
                  "world_from_local_rowmajor_2x3": [u[0], v[0], center[0], u[1], v[1], center[1]],
                  "crs": raw["coordinates"]["crs"], "h0_display_m": raw["coordinates"]["h0_display_m"],
                  "vertical_datum": raw["coordinates"]["vertical_datum"]},
        "frozen_gis": {"local_bounds_uv_m": local.bounds, "area_m2": local.area, "original_relative_preview_height_m": raw["nominal_relative_display_height_m"],
                       "original_display_roof_z_m": raw["display_roof_z_m"], "true_height_m": raw["true_height_m"],
                       "true_base_H_m": raw["true_base_H_m"], "source_ids": raw["frozen_source_ids"]},
        "comparison": {"protection_alignment": protection_meta, "protected_outline_aligned_local_uv": list(protected.exterior.coords),
                       "protected_outline_aligned_area_m2_shape_comparison": protected.area,
                       "preliminary_display_wall_local_uv": list(candidate.exterior.coords), "preliminary_display_area_m2": candidate.area,
                       "preliminary_display_iou_R001": candidate.intersection(local).area / candidate.union(local).area,
                       "preliminary_display_symmetric_difference_m2": candidate.symmetric_difference(local).area},
        "profile": {"frozen_terrain_definition": "Existing frozen campus display terrain, not a site survey",
                    "centerline_checkpoints": checkpoints, "local_terrain_vertex_interpolation_profile_u_z": raw_profile,
                    "exterior_side_contacts": site_side, "proposed_display_z_m": design["vertical_preview_z_m"]},
    }
    write_json(HERE / "取证计算.json", facts)
    horizontal_section(raw, candidate, protected, local_to_world, design, checkpoints, raw_profile)
    # V01 grid north expanded in the building local frame.
    diagram_floors(candidate, design, np.asarray([u[1], v[1]]))
    print(f"GIS {local.area:.3f} m2, proposed {candidate.area:.3f} m2, IoU {facts['comparison']['preliminary_display_iou_R001']:.6f}")
    print(f"Protection shape ruler {protection_meta['m_per_paper_point_apparent_ruler']:.3f}; alignment {protection_meta['m_per_paper_point_alignment']:.3f} m/pt")
    print("L1 981, L2 462 seats. Technical plan only.")


if __name__ == "__main__":
    main()

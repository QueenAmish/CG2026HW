"""Recompute the Shanheng Hall research overlay and display-level alternatives."""

import gzip
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from pyproj import Transformer
from shapely.affinity import affine_transform
from shapely.geometry import Polygon, box, shape
from shapely.ops import nearest_points

matplotlib.use("Agg")
from matplotlib import pyplot as plt

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
OSM = HERE.parents[4] / "资料/南校园_OSM快照_2026-11-30.json.gz"
REGISTRY = V02 / "M2-B1/building_registry_b1_1_draft.sqlite"
sys.path.insert(0, str(V02 / "M2-B3-B1"))
from terrain_surface import HeightField

INK = "#194440"
TEXT = "#536b66"
PAPER = "#f6f6ed"
ACCENT = "#975433"
LEVELS = (12.13, 16.08, 19.61, 23.13, 26.65, 30.17)
PARAPET = {"S": 31.23, "N": 34.73}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def lake_source(origin):
    with gzip.open(OSM, "rt", encoding="utf-8") as stream:
        data = json.load(stream)
    elements = data["elements"]
    way = next(row for row in elements if row["type"] == "way" and row["id"] == 300957326)
    nodes = {row["id"]: row for row in elements if row["type"] == "node"}
    transform = Transformer.from_crs(4326, 32649, always_xy=True)
    points = [transform.transform(nodes[nid]["lon"], nodes[nid]["lat"]) for nid in way["nodes"]]
    return Polygon(np.array(points) - origin)


def setup():
    font = Path("C:/Windows/Fonts/msyh.ttc")
    if font.is_file():
        font_manager.fontManager.addfont(str(font))
        plt.rcParams["font.sans-serif"] = [font_manager.FontProperties(fname=font).get_name()]
    plt.rcParams.update({"axes.unicode_minus": False, "font.size": 9, "axes.labelcolor": TEXT,
                         "xtick.color": TEXT, "ytick.color": TEXT, "text.color": INK})


def polygon_artist(ax, geo, color, alpha):
    parts = geo.geoms if geo.geom_type == "MultiPolygon" else [geo]
    for part in parts:
        ax.fill(*part.exterior.xy, color=color, alpha=alpha)


def report_image(ground, footprint, buildings, roads, lake, parts, centerline, local_angle, z_old):
    setup()
    fig = plt.figure(figsize=(14.3, 7.3), dpi=155, facecolor=PAPER)
    gs = fig.add_gridspec(2, 2, width_ratios=(1.2, 1), left=.065, right=.965, top=.825, bottom=.14,
                          hspace=.55, wspace=.22)
    fig.text(.064, .934, "善衡堂 387 栋　|　轮廓、高差和楼层候选", fontsize=23, weight="bold")
    fig.text(.064, .882, "冻结平面与高程显示参照　·　楼层候选依据房号、院史与立面窗带", fontsize=11.5, color=TEXT)
    plan = fig.add_subplot(gs[:, 0])
    cross = fig.add_subplot(gs[0, 1])
    land = fig.add_subplot(gs[1, 1])
    for ax in (plan, cross, land):
        ax.set_facecolor(PAPER)
        for border in ax.spines.values():
            border.set_color("#b5c9bc")
    polygon_artist(plan, lake, "#347c8a", .45)
    for name, geo in buildings:
        polygon_artist(plan, geo, "#a2aaa2", .39)
        p = geo.representative_point()
        if p.x >= -56 and -23 < p.y < 70:
            plan.text(p.x, p.y, name, color=TEXT, ha="center", va="center", fontsize=9)
    for name, geo in roads:
        if name:
            plan.plot(*geo.xy, color="#8b8572", lw=1.25)
    plan.text(-50.6, 34.3, "逸仙路", rotation=86, color=TEXT, fontsize=8.1)
    plan.plot(*footprint.exterior.xy, color=INK, lw=1.75, zorder=4)
    for name, geo, color in parts:
        polygon_artist(plan, geo, color, .56)
    plan.text(-23.5, 36.6, "北主楼", ha="center", va="center", weight="bold")
    plan.text(-13.3, 0.15, "南主楼", ha="center", va="center", weight="bold")
    plan.text(-32.3, 16.5, "西门厅", ha="center", va="center", fontsize=8.6, rotation=90)
    plan.annotate("西门进楼", xy=(-37.12, 19.5), xytext=(-54.7, 22.5), fontsize=8.5,
                  arrowprops={"arrowstyle":"->", "color":ACCENT})
    plan.plot((-22, -22), (-10, 49), color=ACCENT, ls="--", alpha=.72, lw=.95)
    plan.text(-21.3, 47.8, "剖切线", color=ACCENT, fontsize=8.4)
    plan.text(4.1, 15.2, "朝东内院", color=TEXT, fontsize=9)
    start, end = nearest_points(footprint, lake)
    plan.plot((start.x, end.x), (start.y, end.y), color="#2e7481", ls=":", lw=1.6)
    plan.text(76.5, 40.2, f"松园湖\n最近约 {start.distance(end):.1f} m", color="#205766",
              ha="center", va="center", linespacing=1.55)
    plan.set_xlim(-58, 108)
    plan.set_ylim(-25, 71)
    plan.set_aspect("equal", "box")
    plan.set_xlabel("建筑东轴 u（m）")
    plan.set_ylabel("建筑北轴 v（m）")
    plan.set_title(f"平面　|　北轴与格网北向差 {local_angle:.2f}°", loc="left", fontsize=12, weight="bold")
    plan.grid(color="#bccebf", alpha=.21)
    plan.legend(handles=[Line2D([0], [0], color=INK, lw=1.75, label="冻结 R001"),
                         Patch(facecolor="#aeae9a", alpha=.5, label="相邻来源轮廓"),
                         Patch(facecolor="#317668", alpha=.63, label="主楼候选平面"),
                         Patch(facecolor="#bd8f46", alpha=.55, label="门厅与收边研究区")],
                loc="upper center", bbox_to_anchor=(.49, -.175), ncol=2, frameon=False, fontsize=8.5)

    cross.axhline(z_old, ls="--", color=ACCENT, lw=1.45)
    cross.text(47, z_old+.63, f"冻结试显平顶 {z_old:.3f} m", color=ACCENT, ha="right", fontsize=9)
    ranges = (("S", -8.535, 8.54, "#72a489"), ("N", 27.55, 43.57, "#5d988c"))
    for wing, lo, hi, color in ranges:
        cross.fill_between((lo, hi), LEVELS[0], PARAPET[wing], color=color, alpha=.23, edgecolor=INK, lw=1.15)
        cross.hlines(LEVELS[:5 if wing=="S" else 6], lo, hi, color=INK, lw=.64, alpha=.75)
        cross.text((lo+hi)/2, PARAPET[wing]+.43, f"{'南' if wing=='S' else '北'} {PARAPET[wing]:.2f} m",
                   ha="center", weight="bold", fontsize=8.8)
    cross.plot(*np.array(centerline).T, color="#8c8067", lw=1.4)
    cross.set_ylim(9, 46)
    cross.set_xlim(-13, 48)
    cross.set_xlabel("沿建筑北轴 v（m），取 u = −22 m")
    cross.set_ylabel("显示高程（m）")
    cross.set_title("双翼高程候选　|　南五层、北六层", loc="left", fontsize=12, weight="bold")
    cross.grid(color="#bccebf", alpha=.25)

    el = ground["west_to_court"]
    uv = [i["local_xy_m"][0] for i in el]
    z = [i["frozen_display_z_m"] for i in el]
    land.plot(uv, z, color="#8c8067", lw=1.9, label="冻结显示地形")
    land.axvspan(-37.19,-26.15, color="#bd8f46", alpha=.16)
    land.plot((-38.3,-26.25), (LEVELS[0],)*2, color=INK, lw=2.2, label="门厅楼面候选")
    land.text(-37, 12.60, "西向短阶", fontsize=8.5, ha="right")
    land.text(-25.55, 11.53, "东向开院", fontsize=8.5)
    land.set_ylim(9.7, 13.05)
    land.set_xlim(-53, 5)
    land.set_title("场地剖面　|　西侧逸仙路到东内院", loc="left", fontsize=12, weight="bold")
    land.set_xlabel("沿建筑东轴 u（m），取 v = 18.75 m")
    land.set_ylabel("显示高程（m）")
    land.grid(color="#bccebf", alpha=.25)
    land.legend(loc="lower left", fontsize=8.3, frameon=False)
    fig.text(.065, .053, "高程对比用于白模取舍。层高、门槛、檐口和内院高程仍需现场核尺。", color=TEXT, fontsize=9.5)
    fig.savefig(HERE / "取证平面与高度对照.png", facecolor=PAPER)
    plt.close(fig)


def main():
    plans = read(HERE / "campus_input.json")
    p = np.array(plans["frozen_plan"]["coordinates"][0])
    a = (p[11] + p[12]) / 2
    east = p[0] - p[1]
    east /= np.linalg.norm(east)
    north = np.array([-east[1], east[0]])
    origin = plans["coordinates"]["origin_v01"]
    utm = np.array([origin["easting_m"], origin["northing_m"]])
    transform = [*east, *north, float(-a @ east), float(-a @ north)]

    def local(geo):
        return affine_transform(geo, transform)

    plan = local(shape(plans["frozen_plan"]))
    north_wing = plan.intersection(box(-52, 27.55, 2, 48))
    south_wing = plan.intersection(box(-28.76, -10, 2, 8.54))
    west_end = plan.intersection(box(-45, -5.22, -28.76, 9.97))
    connector = plan.difference(north_wing.union(south_wing).union(west_end))
    parts = [("north_main", north_wing, "#317668"), ("south_main", south_wing, "#5b9a89"),
             ("west_entry_approach", west_end, "#bd8f46"), ("connection", connector, "#bd8f46")]
    assert abs(sum(geo.area for _,geo,_ in parts)-plan.area) < 1e-6
    lake = local(lake_source(utm))
    buildings = [(node["name"], local(shape(node["shape"]))) for node in plans["nearby_buildings"]]
    roads = [(node["name"], local(shape(node["geometry_local"]))) for node in plans["nearby_roads"]]
    with gzip.open(HERE / "terrain_input.json.gz", "rt", encoding="utf-8") as f:
        m = json.load(f)
    xyz = np.array(m["vertices"])
    field = HeightField(xyz, [], m["faces"], {})

    def z(x, y):
        return field.z_mapping(a+x*east+y*north)[0]

    sampling = {
        "west_to_court": [(float(x), 18.75) for x in np.linspace(-53, 5, 117)],
        "north_wall": [(x, 44.15) for x in (-37.13, -29., -19., -8.74)],
        "south_wall": [(-13., y) for y in (-16., -14., -12., -10., -8.6)],
        "east_court": [(x, 19.) for x in (-26.14, -22, -18, -12, -8, -2, 0, 4, 6, 9, 13, 19)],
    }
    ground = {key: [{"local_xy_m":[x,y], "frozen_display_z_m":z(x,y)} for x,y in pts]
              for key,pts in sampling.items()}
    section = [(float(y), z(-22,y)) for y in np.linspace(-13,48,123)]
    with sqlite3.connect(REGISTRY.as_uri()+"?mode=ro",uri=True) as registry:
        val, iou, status = registry.execute(
            "SELECT height_value_m, geometry_match_iou, review_status FROM height_evidence WHERE evidence_id=?",
            (plans["height_evidence_ids"][0],)).fetchone()
        props = json.loads(registry.execute(
            "SELECT properties_json FROM source_records WHERE source_record_id=?",
            ("SRC/gba_v01/osm/300917764",)).fetchone()[0])
    local_angle = float(np.degrees(np.arctan2(north[0],north[1])))
    result = {
        "state":"research_candidate",
        "part_id":plans["part_id"], "geometry_revision":plans["geometry_revision"],
        "basis":{"origin_xy":a.tolist(),"local_east":east.tolist(),"local_north":north.tolist(),
                 "local_north_grid_azimuth_degrees":local_angle},
        "footprint_bounds_local_m":list(plan.bounds), "frozen_footprint_area_m2":plan.area,
        "research_plan_groups":[{"name":name,"z_status":"candidate","area_m2":geo.area,"bounds_local_m":list(geo.bounds)}
                                for name,geo,_ in parts],
        "songyuan_distance_m":plan.distance(lake),
        "frozen_display_surface_samples":ground,
        "frozen_gba":{"relative_height_m":val,"iou_crs84":iou,"review_status":status,
                      "raw_model_variance":props["model_variance"],"flat_roof_display_z_m":plans["display_roof_z_m"]},
        "display_candidate":{"level_z_m":LEVELS,"southern_floor_count":5,"northern_floor_count":6,
                             "parapet_z_m_by_wing":PARAPET,"above_L1_parapet_m_by_wing":
                             {k:v-LEVELS[0] for k,v in PARAPET.items()}},
        "input_sha256":{path.name:digest(path) for path in
                        (HERE/"campus_input.json", HERE/"terrain_input.json.gz", OSM, REGISTRY)},
    }
    (HERE/"取证计算.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    report_image(ground,plan,buildings,roads,lake,parts,section,local_angle,plans["display_roof_z_m"])
    print(json.dumps({**result, "frozen_display_surface_samples":list(ground)},ensure_ascii=False))


if __name__ == "__main__":
    main()

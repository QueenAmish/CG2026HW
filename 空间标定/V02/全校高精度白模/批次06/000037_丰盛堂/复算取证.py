"""Reproduce the 583 site takeoff and provisional vertical section."""

import gzip
import hashlib
import json
import math
from pathlib import Path
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
from pyproj import Transformer
from shapely import LineString, Point, Polygon, STRtree, from_wkb, geometry
from shapely.affinity import translate
from shapely.ops import nearest_points


HERE = Path(__file__).resolve().parent
RASTER_SIZE = (675, 607)
SOURCES = ("campus_input.json", "terrain_input.json.gz")
CAD_SHEET_SHA256 = "296e1c204ea2129b881fcd1b5c882222eb722369ee4fa49980c28f114e1b17ac"
CAD_586_CORNERS = np.array([[867.04, 489.92], [856.00, 542.48], [820.84, 535.04], [831.88, 482.60]])
CAD_583_TIE = {
    "north_join": [[782.92, 537.56], 0],
    "south_join": [[772.60, 588.32], 2],
    "south_long_end": [[756.04, 604.28], 11],
    "south_long_start": [[694.60, 591.56], 12],
    "south_west_step": [[686.32, 581.36], 14],
    "north_west_step": [[699.70, 533.15], 22]
}
CAD_583_DISPLAY = {
    "east_wall": [[783.64, 534.08], [771.88, 591.80]],
    "canopy_front": [[786.20, 537.50], [787.65, 544.00], [788.75, 551.20], [788.55, 558.40],
                     [787.80, 566.60], [786.45, 573.70], [783.75, 581.80], [780.70, 587.10], [776.90, 589.65]],
    "stair_toe": [[802.1, 536.68], [795.48, 551.41], [791.64, 566.90], [788.30, 582.36], [791.05, 597.83]],
    "stair_head": [[798.1, 539.0], [791.40, 552.3], [788.45, 566.30], [783.80, 583.0], [785.92, 592.60]],
    "portico_columns": [[786.44, 545.90], [786.41, 558.00], [783.76, 570.48], [778.56, 583.06]],
    "south_side_stair": [[755.3, 612.4], [757.0, 617.3], [759.8, 617.9], [758.7, 612.9]],
    "A5_overlap_hint": [[758.5, 555.3], [766.0, 557.0], [763.5, 569.2], [755.3, 566.5]]
}
# Ground reference rings and readings must stay explicit even if later display
# grading selects different threshold or planting levels.
SECTION_LINES = {
    "A entry": [(-42., 0.), (55., 0.)],
    "B-C cross section": [(-13., -53.), (-13., 46.)],
    "North door": [(21., 30.), (50., 30.)],
    "South door": [(19., -38.), (50., -38.)],
    "C NW exterior stair": [(-43., 44.), (-32., 26.)],
}
CANDIDATE_TESTS = {
    "east_door": (25.45, 0.), "east_top_landing": (31., 0.), "east_stair_toe": (36.8, 0.),
    "east_road": (45.5, 0.), "north_round_foot": (33., 32.5), "north_round_road": (46., 34.6),
    "south_round_foot": (31., -38.), "south_round_road": (45., -37.3),
    "south_B_escape_approach": (17., -47.), "west_B_edge": (-40., -24.),
    "west_C_edge": (-40., 21.), "northwest_C_approach": (-45., 24.), "court_center": (-12., 0.)
}
ROOF_PIXEL_GUIDES = {
    "north_roof": [[235, 190], [252, 249], [435, 275], [449, 166], [336, 144], [333, 153], [272, 149], [266, 161]],
    "south_roof": [[227, 315], [407, 346], [407, 432], [228, 410], [214, 376]],
    "north_sky_strip": [[266, 163], [442, 197], [439, 223], [266, 189]],
    "south_sky_strip": [[235, 334], [418, 368], [412, 408], [228, 374]],
    "east_portico_cover": [[482, 241], [528, 255], [497, 418], [465, 444], [414, 415], [446, 400]],
    "north_round_cover": [[444, 219], [457, 196], [488, 175], [515, 178], [533, 194], [533, 223], [511, 246], [467, 247]],
    "south_round_cover": [[419, 404], [439, 403], [464, 420], [490, 447], [489, 471], [472, 493], [439, 499], [413, 478], [405, 450]]
}
LEVELS = {
    "A": {"floor_display_z_m": [10.29, 14.27, 18.02, 21.77],
          "roof_display_z_m": 25.56, "roof_candidate_range_display_z_m": [24., 27.],
          "limits": "东侧 A4 多源互证，三楼和 A4 房号同存，保留首层大空间挑空和各层独立通路"},
    "B": {"floor_display_z_m": [8.96, 12.80, 16.55, 20.30, 24.05, 27.80, 31.55],
          "roof_display_z_m": 35.3, "roof_candidate_range_display_z_m": [33., 38.],
          "limits": "南臂为较有依据的 B 候选，六层历史房号和总务底图 A7，七层用途推定"},
    "C": {"floor_display_z_m": [7.85, 11.55, 15.30, 19.05, 22.80, 26.55, 30.30, 34.05, 37.80],
          "roof_display_z_m": 41.55, "roof_candidate_range_display_z_m": [38.5, 45.0],
          "limits": "北臂有 C 西北角工程与 1–9 层互证，楼板高程推定，屋面设备突出另记"},
}


def load_inputs():
    campus = json.loads((HERE / SOURCES[0]).read_text(encoding="utf-8-sig"))
    with gzip.open(HERE / SOURCES[1], "rt", encoding="utf-8") as stream:
        terrain = json.load(stream)
    return campus, terrain


def collect_lingnan(campus):
    project = HERE.parents[2]
    database = (project / "M2-B1" / "building_registry_b1_1_draft.sqlite").resolve()
    if not database.is_file():
        return None
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as connection:
        row = connection.execute(
            """SELECT p.part_id, g.geometry_revision_id, g.geometry_wkb FROM building_entities e
              JOIN building_parts p ON e.entity_id=p.entity_id
              JOIN geometry_revisions g ON p.part_id=g.part_id
              WHERE e.name='岭南堂' AND g.horizontal_epsg=32649
              ORDER BY g.revision_no LIMIT 1"""
        ).fetchone()
    if row is None:
        return None
    origin = campus["coordinates"]["origin_v01"]
    return (
        row[0], row[1],
        translate(from_wkb(row[2]), xoff=-origin["easting_m"], yoff=-origin["northing_m"])
    )


def similarity(src, dest):
    """Fit PDF X-right, Y-down to the V01 right-handed horizontal map."""
    src = np.asarray(src, dtype=float).copy()
    dest = np.asarray(dest, dtype=float)
    src[:, 1] *= -1
    src_center = src.mean(axis=0)
    dst_center = dest.mean(axis=0)
    x, y = (src - src_center).T
    u, v = (dest - dst_center).T
    normalizer = np.dot(x, x) + np.dot(y, y)
    a = (np.dot(x, u) + np.dot(y, v)) / normalizer
    b = (np.dot(x, v) - np.dot(y, u)) / normalizer
    matrix = np.array([[a, -b], [b, a]])
    affine = np.array([[a, b], [b, -a]])
    shift = dst_center - matrix @ src_center
    return affine, shift, float(math.hypot(a, b))


def main():
    campus, terrain = load_inputs()
    footprint = geometry.shape(campus["frozen_plan"])
    vertices = np.asarray(terrain["vertices"])
    triangles = vertices[np.asarray(terrain["faces"])]
    cells = [Polygon(tri[:, :2]) for tri in triangles]
    index = STRtree(cells)
    raw = np.asarray(footprint.exterior.coords)
    center = np.asarray(footprint.centroid.coords[0])
    axis = raw[11] - raw[12]
    axis /= np.linalg.norm(axis)
    across = np.array([-axis[1], axis[0]])
    datum = campus["coordinates"]["origin_v01"]
    origin = np.array([datum["easting_m"], datum["northing_m"]])
    to_geo = Transformer.from_crs(32649, 4326, always_xy=True)
    to_utm = Transformer.from_crs(4326, 32649, always_xy=True)
    lon, lat = to_geo.transform(*(origin + center))

    def world(u, v):
        return center + u * axis + v * across

    def uv(xy):
        return [float((xy-center) @ axis), float((xy-center) @ across)]

    def ground(uv_pair):
        point = world(*uv_pair)
        for idx in index.query(Point(point), predicate="intersects"):
            tri = triangles[idx]
            plane = np.linalg.solve(np.c_[tri[:, :2], np.ones(3)], tri[:, 2])
            return float(plane @ [*point, 1.])
        return None

    nb = next(item for item in campus["nearby_buildings"] if item["part_id"].endswith("000011"))
    ref = np.asarray(nb["shape"]["coordinates"][0])[[0, 2, 3, 4]]
    matrix, offset, units = similarity(CAD_586_CORNERS, ref)
    fit = lambda q: matrix @ np.asarray(q) + offset
    residual = np.linalg.norm(np.asarray([fit(x) for x in CAD_586_CORNERS]) - ref, axis=1)
    tie_errors = {name: float(np.linalg.norm(fit(point) - raw[point_id]))
                  for name, (point, point_id) in CAD_583_TIE.items()}
    plan_features = {
        label: [{"sheet_pt": q, "v01_world_xy_m": fit(q).tolist(), "local_uv_m": uv(fit(q))}
                for q in points]
        for label, points in CAD_583_DISPLAY.items()
    }

    tile_scale = 2**19
    tx = (lon + 180.) / 360. * tile_scale
    ty = (1. - math.asinh(math.tan(math.radians(lat))) / math.pi) * tile_scale / 2.
    tile_base = np.floor([tx, ty]) - 1.
    image_corner = np.floor(256. * (np.array([tx, ty]) - tile_base) - [368., 312.])

    def from_pixel(pixel):
        tile_x, tile_y = tile_base + (np.array(pixel) + image_corner) / 256.
        plon = tile_x * 360. / tile_scale - 180.
        plat = math.degrees(math.atan(math.sinh(math.pi * (1. - 2. * tile_y / tile_scale))))
        return np.array(to_utm.transform(plon, plat)) - origin

    roof_controls = {
        label: [{"pixel_xy": pixel, "apparent_v01_world_xy_m": from_pixel(pixel).tolist()}
                for pixel in pixels]
        for label, pixels in ROOF_PIXEL_GUIDES.items()
    }
    zone_polygons = {
        "A four-floor east block.": footprint.intersection(Polygon([world(x, y) for x, y in [(14., -47.), (40., -47.), (40., 47.), (14., 47.)]])),
        "B seven-floor south wing.": footprint.intersection(Polygon([world(x, y) for x, y in [(-46., -47.), (14., -47.), (14., 0.), (-46., 0.)]])),
        "C nine-floor north wing.": footprint.intersection(Polygon([world(x, y) for x, y in [(-46., 0.), (14., 0.), (14., 47.), (-46., 47.)]])),
    }
    road_points = []
    for item in campus["nearby_roads"]:
        geo = geometry.shape(item["geometry_local"])
        nearest = nearest_points(footprint, geo)[1]
        uv_pair = uv(np.array(nearest.coords[0]))
        road_points.append({"osm_id": item["osm_id"], "nearest_xy_m": list(nearest.coords[0]),
                            "distance_to_R001_m": geo.distance(footprint), "local_uv_m": uv_pair,
                            "TIN_display_z_m": ground(uv_pair)})
    lingnan = collect_lingnan(campus)
    anchors = [
        {"id": k, "uv_m": q, "v01_world_xy_m": world(*q).tolist(), "TIN_display_z_m": ground(q)}
        for k, q in CANDIDATE_TESTS.items()
    ]
    result = {
        "part_id": campus["part_id"],
        "geometry_revision": campus["geometry_revision"],
        "input_sha256": {x: hashlib.sha256((HERE / x).read_bytes()).hexdigest() for x in SOURCES},
        "coordinates": campus["coordinates"],
        "center_local_world_m": center.tolist(),
        "center_utm_m": (origin + center).tolist(),
        "center_wgs84": [lon, lat],
        "u_world": axis.tolist(),
        "v_world": across.tolist(),
        "grid_long_axis_azimuth_deg": math.degrees(math.atan2(*axis)) % 360,
        "R001_area_m2": footprint.area,
        "R001_local_uv_bounds_m": np.vstack([np.min([uv(x) for x in raw], axis=0),
                                            np.max([uv(x) for x in raw], axis=0)]).tolist(),
        "CAD_triage": {
            "source": "FS-04", "source_pdf_sha256": CAD_SHEET_SHA256,
            "public_PDF_page": 1, "sheet_coordinates_in_PDF_points": True,
            "method": "Read the publicly embedded CAD base with temporary chart annotations switched off. Match four neighbouring 586 wall corners to its frozen outline by similarity. Check six 583 points separately.",
            "fit_matrix": matrix.tolist(), "fit_offset_m": offset.tolist(), "m_per_pdf_point": units,
            "586_control_error_m": residual.tolist(), "583_independent_tie_errors_m": tie_errors,
            "fit_586_RMSE_m": float(np.sqrt(np.mean(residual**2))),
            "fit_583_ties_RMSE_m": float(np.sqrt(np.mean(np.array(list(tie_errors.values()))**2))),
            "evidence_limits": "Source geometry, facade projection and survey epoch differ. Nearby corners are a working scale check, not a survey adjustment.",
            "plan_features": plan_features
        },
        "satellite_roof_reference": {
            "source": "FS-03", "image_size_px": RASTER_SIZE, "tile_zoom": 19,
            "tile_top_left_xy": tile_base.astype(int).tolist(), "crop_top_left_offset_px": image_corner.astype(int).tolist(),
            "nominal_pixel_size_horizontal_m": 0.275, "roof_points": roof_controls,
            "limits": "Roof guides include finite rendering, shadow and unknown parallax. They do not locate the surveyed wall foot."
        },
        "candidate_plan_components": {label: {"geometry_world": geometry.mapping(poly), "area_m2": poly.area}
                                    for label, poly in zone_polygons.items()},
        "environment_context": {
            "roads": road_points,
            "nearby_building_separation_m": [{"id": r["part_id"], "name": r["name"],
                "distance_m": footprint.distance(geometry.shape(r["shape"]))} for r in campus["nearby_buildings"]],
            "lingnan_status": None if lingnan is None else {"id": lingnan[0], "revision": lingnan[1],
                "distance_m": footprint.distance(lingnan[2]), "centroid_world_m": list(lingnan[2].centroid.coords[0])},
            "native_TIN_vertices_faces": [len(vertices), len(triangles)], "site_samples": anchors,
            "sections_uv_m": SECTION_LINES,
        },
        "display_candidates": {
            "levels": LEVELS,
            "east_entry_lower_landing_display_z_m": 8.98, "east_entry_upper_landing_display_z_m": 10.29,
            "east_entry_stair_count_candidate": 8, "north_round_roof_Z_m": 12.2, "south_round_roof_Z_m": 13.1,
            "local_inner_connector_visual_roof_Z_m": 29.1,
            "true_base_H_m": None, "true_height_m": None, "true_vertical_survey": None, "active_display_profile": None
        }
    }
    (HERE / "证据校准.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    font_path = Path("C:/Windows/Fonts/msyh.ttc")
    if font_path.is_file():
        font_manager.fontManager.addfont(font_path)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=font_path).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    fig, (map_ax, section_ax) = plt.subplots(1, 2, figsize=(16.4, 8.7), gridspec_kw={"width_ratios":[1.4, 1.0]})
    fig.subplots_adjust(left=.055, right=.985, bottom=.17, top=.90, wspace=.25)

    def draw_polygon(ax, item, **kwargs):
        if item.is_empty:
            return
        if item.geom_type == "MultiPolygon":
            for p in item.geoms:
                draw_polygon(ax, p, **kwargs)
            return
        ax.fill(*item.exterior.xy, **kwargs)
        for hole in item.interiors:
            ax.fill(*hole.xy, color="white", linewidth=0, zorder=kwargs.get("zorder", 2))

    bx = (-55, 85)
    by = (367, 503)
    map_ax.set(xlim=bx, ylim=by, aspect="equal", title="冻结轮廓、校方底图与屋面影像套合", xlabel="V01 东向 X（米）", ylabel="V01 北向 Y（米）")
    samples = np.array([u for u in vertices if bx[0] <= u[0] <= bx[1] and by[0] <= u[1] <= by[1]])
    if samples.size:
        map_ax.tricontour(samples[:,0], samples[:,1], samples[:,2], levels=np.arange(5, 13,.75),
                          colors="#c5ced4", linewidths=.6)
    palette = ["#f7bc70", "#89bfdb", "#8bc3a6"]
    for (label, poly), color in zip(zone_polygons.items(), palette):
        draw_polygon(map_ax, poly, facecolor=color, alpha=.40, linewidth=0, zorder=3)
    map_ax.plot(*footprint.exterior.xy, color="#11191c", linewidth=2.0, zorder=7)
    for item in campus["nearby_buildings"]:
        other = geometry.shape(item["shape"])
        draw_polygon(map_ax, other, facecolor="#f1efeb", edgecolor="#7b7977", linewidth=1.3, zorder=2)
        p = other.centroid
        map_ax.text(p.x,p.y,item["name"],ha="center",va="center",fontsize=8,zorder=7)
    for item in campus["nearby_roads"]:
        geo = geometry.shape(item["geometry_local"])
        for line in geo.geoms if geo.geom_type=="MultiLineString" else (geo,):
            map_ax.plot(*line.xy, color="#0b809b", lw=1.35, alpha=.76, zorder=2)
    for label in ("east_wall", "canopy_front", "stair_toe", "south_side_stair", "A5_overlap_hint"):
        rows = plan_features[label]
        ar = np.array([x["v01_world_xy_m"] for x in rows])
        map_ax.plot(ar[:,0], ar[:,1], color="#963d81", lw=1.4, ls="-.", zorder=8)
    p = np.array([x["v01_world_xy_m"] for x in plan_features["portico_columns"]])
    map_ax.scatter(p[:,0], p[:,1], c="#963d81", s=13, zorder=9)
    for label in ("north_roof", "south_roof", "north_sky_strip", "south_sky_strip", "north_round_cover", "south_round_cover"):
        rows = [x["apparent_v01_world_xy_m"] for x in roof_controls[label]]
        rr = np.array(rows + rows[:1])
        map_ax.plot(rr[:,0], rr[:,1], color="#cf6400", ls="--", lw=1, zorder=5)
    for label, p in [("A  东前厅", (19., 0)), ("B  南臂", (-15., -24.)), ("C  北臂", (-15., 24.)),
                     ("西开中庭", (-22., -.8)), ("北圆体", (28.8,32.)), ("南圆体", (28.3,-36.8))]:
        a = world(*p)
        map_ax.text(*a, label, fontsize=9, zorder=12, ha="center", va="center",
                    bbox={"facecolor":"white","edgecolor":"none","alpha":.77,"pad":2})
    for label, coords in list(SECTION_LINES.items())[:2]:
        w = np.array([world(*p) for p in coords]); map_ax.plot(w[:,0],w[:,1],ls=":",lw=1,color="#343077",zorder=6)
    map_ax.text(74, 411, "岭南堂方向 →", fontsize=8, ha="center", color="#545455")
    map_ax.annotate("格网北", xy=(-46, 501), xytext=(-46, 486), arrowprops={"color":"#1e2b26", "width":1.3,"headwidth":6},
                    ha="center", fontsize=8, color="#1e2b26")
    map_ax.plot([-51,-31],[372,372],lw=2,color="#142126")
    map_ax.text(-41,373.6,"20 m",ha="center",fontsize=8)
    map_ax.grid(alpha=.15)
    map_ax.legend(handles=[
        Line2D([0],[0],color="#11191c",label="冻结 R001"),
        Line2D([0],[0],color="#0b809b",label="V01 路线"),
        Line2D([0],[0],color="#963d81",ls="-.",label="校方 CAD 定向候选"),
        Line2D([0],[0],color="#cf6400",ls="--",label="正射图屋面视投影"),
    ],loc="upper center", bbox_to_anchor=(.56,-.105),ncol=2,fontsize=8,frameon=False)

    section_ax.set(title="三体层数及接地设定", xlabel="局部横向 V（米，北为正）", ylabel="场景显示 Z（米）", xlim=(-55,45), ylim=(4,52.8))
    station = np.linspace(-53.,45.,175)
    for u_pos, color, line, label in [(-13.,"#39404d","-","双翼中部原 TIN"),(35.,"#785848","--","东侧台地原 TIN")]:
        zs = [ground((u_pos,v)) for v in station]
        section_ax.plot(station, zs, color=color, ls=line,lw=1.15, label=label, zorder=10)
    for name, color, left, right in (("A",palette[0],-10.,10.),("B",palette[1],-35.1,-11.65),("C",palette[2],11.5,35.94)):
        q = LEVELS[name]
        base = q["floor_display_z_m"][0]
        roof = q["roof_display_z_m"]
        section_ax.fill_between([left,right],base,roof,color=color,alpha=.40)
        for z in q["floor_display_z_m"]+[roof]:
            section_ax.plot([left,right],[z,z],color=color,lw=1.25)
        section_ax.text((left+right)/2,roof+.77, f"{name} {len(q['floor_display_z_m'])} 层", ha="center", fontsize=9)
        section_ax.text((left+right)/2,base-2.05, f"{base:.2f}",color="#454c56",ha="center",fontsize=8)
    section_ax.axhline(campus["display_roof_z_m"],ls=":",lw=.9,color="#97405d")
    section_ax.text(-53,50.2,"旧统一顶面 51.33 m（试显）",fontsize=8,color="#97405d")
    section_ax.set_yticks(np.arange(5,51,5))
    section_ax.grid(alpha=.16)
    section_ax.legend(loc="upper right",ncols=1,fontsize=8,frameon=False)
    fig.suptitle("583 丰盛堂 / 第四教学楼  ·  用于白模的空间取证", fontsize=19, x=.49)
    fig.text(.60,.056,"A 区绘在中间仅为东前厅的示意投影，各区高程独立。高度为显示候选。",fontsize=8, color="#565c63")
    fig.text(.60,.033,"底图为自绘矢量。屋面影像位置未经视差改正。冻结数据保持来源状态。",fontsize=8, color="#565c63")
    fig.savefig(HERE / "同坐标定位与候选剖面.png", dpi=165, facecolor="white")
    print("Roof inset registration RMSE (m)", result["CAD_triage"]["fit_586_RMSE_m"], result["CAD_triage"]["fit_583_ties_RMSE_m"])


if __name__ == "__main__":
    main()


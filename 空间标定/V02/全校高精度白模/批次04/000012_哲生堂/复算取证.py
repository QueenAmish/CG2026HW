"""Calculate the 571 presentation candidates without changing the frozen inputs."""
from pathlib import Path
import gzip
import hashlib
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from pyproj import Transformer
from shapely import Point, Polygon, STRtree, geometry

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_inputs():
    campus = json.loads((HERE / "campus_input.json").read_text(encoding="utf-8"))
    with gzip.open(HERE / "terrain_input.json.gz", "rt", encoding="utf-8") as stream:
        terrain = json.load(stream)
    return campus, terrain


def main():
    campus, terrain = read_inputs()
    frozen = geometry.shape(campus["frozen_plan"])
    center = np.array(frozen.centroid.coords[0])
    sw, se = np.asarray(frozen.exterior.coords)[1:3]
    u_axis = (se - sw) / np.linalg.norm(se - sw)
    v_axis = np.array([-u_axis[1], u_axis[0]])
    datum = campus["coordinates"]["origin_v01"]
    origin = np.array([datum["easting_m"], datum["northing_m"]])
    to_wgs84 = Transformer.from_crs(32649, 4326, always_xy=True)
    from_wgs84 = Transformer.from_crs(4326, 32649, always_xy=True)

    def world(u, v):
        return center + u * u_axis + v * v_axis

    def local(xy):
        delta = np.asarray(xy) - center
        return np.column_stack((delta @ u_axis, delta @ v_axis))

    def corners(half_l, half_d):
        return np.array([world(-half_l, half_d), world(-half_l, -half_d),
                         world(half_l, -half_d), world(half_l, half_d), world(-half_l, half_d)])

    building_roof = Polygon(corners(23.55, 9.88))
    building_wall = Polygon(corners(21.05, 8.30))
    gallery = Polygon(corners(22.28, 9.22))

    triangles_3d = np.asarray(terrain["vertices"])[np.asarray(terrain["faces"])]
    triangles_xy = np.array([Polygon(tri[:, :2]) for tri in triangles_3d], dtype=object)
    index = STRtree(triangles_xy)

    def sample(u, v):
        x, y = world(u, v)
        for face_index in index.query(Point(x, y), predicate="intersects"):
            tri = triangles_3d[face_index]
            plane = np.linalg.solve(np.column_stack((tri[:, 0], tri[:, 1], np.ones(3))), tri[:, 2])
            return float(plane[0] * x + plane[1] * y + plane[2])
        return None

    north_road = next(x for x in campus["nearby_roads"] if x["osm_id"] == "way/301016514")
    south_road = next(x for x in campus["nearby_roads"] if x["osm_id"] == "way/301016538")
    length_axis = geometry.LineString([world(0, -33), world(0, 27)])
    roads = {}
    for label, record in [("north", north_road), ("south", south_road)]:
        intersection = length_axis.intersection(geometry.shape(record["geometry_local"]))
        xy = np.asarray(intersection.coords[0])
        grid_uv = local([xy])[0]
        roads[label] = {"osm_id": record["osm_id"], "xy_m": xy.tolist(),
                        "v_m": float(grid_uv[1]), "TIN_z_m": sample(*grid_uv)}

    # Pixel centers chosen from a 235 dpi rendering of the paper's PDF page 6,
    # with image origin at the top-left corner of the (185, 1185, 795, 1490) crop.
    elevation_pixels = {
        "eave_tip_left": [25, 98], "eave_tip_right": [581, 98],
        "ground_line_y": 266, "wall_left": [55, 218], "wall_right": [552, 218],
        "gallery_left": [40, 215], "gallery_right": [565, 215],
        "main_ridge_y": 29, "ridge_ornament_high_y": 14,
        "center_eave_y": 118, "gallery_floor_y": 216, "mid_wall_panel_center_y": 163,
        "columns_x": [99, 153, 207, 261, 344, 398, 452, 507],
        "main_ridge_end_x": [106, 499],
    }
    # Coordinates of four eave tips and two ridge endpoints in the 575 x 475
    # diagnostic crop of z19 World Imagery. The SW tip is partly under canopy.
    ortho_pixels = {
        "NW": [233, 173], "NE": [401, 208], "SE": [387, 280], "SW": [220, 243],
        "ridge_W": [248, 213], "ridge_E": [368, 238],
    }
    zoom_factor = 2**19
    lon, lat = to_wgs84.transform(*(origin + center))
    center_tile_x = (lon + 180) / 360 * zoom_factor
    center_tile_y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) * 0.5 * zoom_factor
    tile_x, tile_y = int(center_tile_x) - 1, int(center_tile_y) - 1
    cut_x = int((center_tile_x - tile_x) * 256 - 320)
    cut_y = int((center_tile_y - tile_y) * 256 - 235)

    def ortho_uv(pixel):
        x = tile_x + (pixel[0] + cut_x) / 256
        y = tile_y + (pixel[1] + cut_y) / 256
        lon = x / zoom_factor * 360 - 180
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / zoom_factor))))
        xy = np.array(from_wgs84.transform(lon, lat)) - origin
        return local([xy])[0].tolist()

    ortho_coords = {key: ortho_uv(p) for key, p in ortho_pixels.items()}
    nw, ne, se, sw, ridge_w, ridge_e = map(np.asarray, ortho_coords.values())
    ortho_len = (np.linalg.norm(ne - nw) + np.linalg.norm(se - sw)) / 2
    ortho_depth = (np.linalg.norm(nw - sw) + np.linalg.norm(ne - se)) / 2
    ratio = ortho_len / (elevation_pixels["eave_tip_right"][0] - elevation_pixels["eave_tip_left"][0])
    z_origin = 14.56
    display = {
        "L1_finished_floor_relative_m": 0.0, "L2_finished_floor_relative_m": 4.28,
        "L3_finished_floor_relative_m": 8.73, "L4_roof_inset_floor_relative_m": 12.50,
        "L1_display_z_m": z_origin,
        "center_eave_relative_m": 12.54, "main_ridge_relative_m": 20.07, "highest_ornament_relative_m": 21.28,
        "north_stoop_bottom_display_z_m": 14.37, "north_door_landing_display_z_m": z_origin,
        "status": "photo_scaled_and_inferred_design_preview",
        "shown_height_range_m": [19.5, 22.5], "measured_height_m": None, "measured_base_H_m": None,
        "main_ridge_length_m": 33.68,
        "legible_L4_room_zone_before_partitions_uv_m": [[-15.1, -5.4], [15.1, 5.4]],
    }
    anchor_uv = [(-23.55,-9.88),(23.55,-9.88),(23.55,9.88),(-23.55,9.88),
                 (-21.05,-8.30),(21.05,-8.30),(21.05,8.30),(-21.05,8.30),
                 (0,-18.931),(0,-8.30),(0,0),(0,8.30),(0,9.45),(0,14.331),(-27,0),(27,0)]
    anchors = [{"uv_m": [u,v], "xy_m": world(u, v).tolist(),
                "TIN_z_m": sample(u, v)} for u, v in anchor_uv]
    neighbors = []
    for record in campus["nearby_buildings"]:
        other = geometry.shape(record["shape"])
        neighbors.append({"name": record["name"], "part_id": record["part_id"],
                          "R001_separation_m": frozen.distance(other),
                          "xy_vertices": list(other.exterior.coords)})
    report = {
        "part_id": campus["part_id"], "geometry_revision": campus["geometry_revision"],
        "coordinates": campus["coordinates"], "candidate_footprint_status": "white_model_design_only",
        "inputs_sha256": {name: sha(HERE / name) for name in ("campus_input.json", "terrain_input.json.gz")},
        "center_xy_m": center.tolist(), "center_utm_m": (origin + center).tolist(),
        "center_lon_lat": [lon, lat], "u_axis": u_axis.tolist(), "v_axis": v_axis.tolist(),
        "u_grid_azimuth_deg": math.degrees(math.atan2(*u_axis)) % 360,
        "frozen": {"plan_area_m2": frozen.area, "uv_ring_m": local(frozen.exterior.coords).tolist(),
                   "roof_z_preview_m": campus["display_roof_z_m"],
                   "height_preview_m": campus["nominal_relative_display_height_m"]},
        "candidate_polygons": {
            name: {"xy_ring_m": list(shape.exterior.coords), "area_m2": shape.area,
                   "iou_with_R001": shape.intersection(frozen).area / shape.union(frozen).area}
            for name, shape in (("outer_wall", building_wall), ("gallery_outer_edge", gallery), ("roof_eaves", building_roof))
        },
        "elevation_source": {"evidence_id": "ZS-05", "pdf_page": 6, "fig": 13,
                             "dpi": 235, "original_crop_xyxy": [185, 1185, 795, 1490],
                             "pixel_anchors": elevation_pixels, "ratio_m_per_px": ratio},
        "ortho_source": {"evidence_id": "ZS-07", "zoom": 19, "tile_origin_xy": [tile_x, tile_y],
                         "crop_offset_xy": [cut_x, cut_y], "pixel_anchors": ortho_pixels,
                         "displayed_uv_m": ortho_coords, "average_span_uv_m": [ortho_len, ortho_depth],
                         "ridge_length_m": np.linalg.norm(ridge_e - ridge_w),
                         "apparent_center_uv_offset_m": np.stack((nw, ne, se, sw)).mean(axis=0).tolist(),
                         "provisional_local_plan_error_m": [0.9, 1.8]},
        "candidate_display_profile": display,
        "nearby_buildings": neighbors,
        "centerline_encounters": roads,
        "TIN_dimensions": {"vertices": len(terrain["vertices"]), "triangles": len(terrain["faces"])},
        "TIN_anchors": anchors,
    }
    (HERE / "证据校准.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for name in ["Microsoft YaHei", "Microsoft JhengHei", "SimHei"]:
        try:
            font_manager.findfont(name, fallback_to_default=False)
        except ValueError:
            continue
        plt.rcParams["font.family"] = name
        break
    plt.rcParams["axes.unicode_minus"] = False
    fig = plt.figure(figsize=(13.4, 8.1), layout="constrained", facecolor="#f7f8f7")
    gs = fig.add_gridspec(2, 2, width_ratios=[1.42, 1.0])
    ax = fig.add_subplot(gs[:, 0])
    ax.set_title("同一世界坐标下的外墙、檐和道路", loc="left", fontsize=13, pad=9)
    for record in campus["nearby_roads"]:
        line = geometry.shape(record["geometry_local"])
        extent = geometry.box(7, 279, 114, 378)
        clipped = line.intersection(extent)
        if clipped.geom_type=="LineString" and not clipped.is_empty:
            ax.plot(*clipped.xy, color="#87949b", linewidth=1.15, alpha=0.8)
    for row in neighbors:
        x, y = np.array(row["xy_vertices"]).T
        ax.fill(x, y, facecolor="#d4d9d4", edgecolor="#9ca39b", alpha=0.65)
        c = Polygon(row["xy_vertices"]).centroid
        ax.text(max(c.x,12),min(c.y,370),row["name"],fontsize=9,ha="center",color="#3e4c41")
    ax.plot(*frozen.exterior.xy, "--", color="#24252f", lw=1.4, label="冻结 R001")
    ax.plot(*building_roof.exterior.xy, color="#be6545", lw=2.25, label="屋檐候选")
    ax.plot(*gallery.exterior.xy, color="#85657b", lw=1.3, label="二层廊板候选")
    ax.fill(*building_wall.exterior.xy, facecolor="#b7d2d5", edgecolor="#2f6b76", lw=1.5, label="墙脚候选")
    ax.plot(*np.array([world(0,-23),world(0,20)]).T, ":", color="#2c4c6a", lw=1.45)
    ax.plot(*world(0,8.30), marker="^", color="#2f6b76", ms=7)
    ax.text(*world(1.8,12.0), "主入口", fontsize=8, color="#2f6b76")
    for (u, v, label) in [(0,15.8,"北"),(29,4,"东"),(1,-21.2,"南"),(-28,-2,"西")]:
        ax.text(*world(u,v),label,fontsize=9,color="#465361")
    ax.annotate("格网北", xy=(99, 364), xytext=(99,353), ha="center", fontsize=8,
                arrowprops={"arrowstyle":"->", "color":"#303a42"})
    ax.plot([84,104],[287,287],color="#293134",lw=2)
    ax.text(94,283.5,"20 m",ha="center",fontsize=8)
    ax.set_xlim(9,110)
    ax.set_ylim(279,374)
    ax.set_aspect("equal")
    ax.set_xlabel("V01 场景 X（m）")
    ax.set_ylabel("V01 场景 Y（m）")
    ax.legend(loc="upper left", fontsize=8)
    ax.grid(alpha=0.18)

    sect = fig.add_subplot(gs[0, 1])
    sect.set_title("中轴显示剖面（层位方案）", loc="left", fontsize=12, pad=8)
    sect.set_xlim(-15, 15)
    y_foot = z_origin
    sect.plot([-8.30,-8.30,8.30,8.30],[y_foot,y_foot+12.52,y_foot+12.52,y_foot],
              color="#316572", lw=2)
    r = np.linspace(0, 1, 81)
    roof_z = z_origin + 12.54 + 7.53 * r**1.38
    for side in (-1,1):
        sect.plot(side*9.88*(1-r),roof_z,color="#b76143",lw=2.4)
    sect.scatter([0],[z_origin+21.28],s=18,marker="x",color="#ab5338")
    sect.axhline(campus["display_roof_z_m"],ls="--",lw=1,color="#7e8791")
    sect.text(-14.7,campus["display_roof_z_m"]+0.2,"旧平屋顶 32.74",fontsize=7,color="#596774")
    for i,(half_width,relative) in enumerate([(8.30,0.0),(8.30,4.28),(8.30,8.73),(5.4,12.50)],1):
        sect.plot([-half_width,half_width],[z_origin+relative]*2,color="#316572",lw=1.6)
        sect.text(half_width+0.4,z_origin+relative+0.25,f"L{i}  {z_origin+relative:.2f}",fontsize=8)
    sect.text(-2.9,z_origin+15.32,"屋面下活动空间",fontsize=8,color="#355562")
    sect.set_ylim(12.4,37.6)
    sect.set_xlabel("局部 v（m）")
    sect.set_ylabel("显示 Z（m）")
    sect.grid(alpha=0.18)

    ground = fig.add_subplot(gs[1, 1])
    ground.set_title("主门—北路与后侧参考地形", loc="left", fontsize=12, pad=8)
    distance = np.linspace(-22, 19, 165)
    ground.plot(distance,[sample(0,v) for v in distance],lw=2,color="#556b58",label="冻结显示 TIN")
    ground.plot([-8.3,8.3],[z_origin,z_origin],color="#2f6b76",lw=2,label="L1 候选")
    vz = roads["north"]["v_m"]
    rz = roads["north"]["TIN_z_m"]
    ground.plot([8.3,9.14,9.14,9.45,vz],[z_origin,z_origin,14.37,14.37,rz],
                color="#b76143",lw=2, label="北门候选接合")
    for side,row in roads.items():
        ground.scatter([row["v_m"]],[row["TIN_z_m"]],s=19,c="#3e536e")
        ground.text(row["v_m"],row["TIN_z_m"]+0.08,"北路" if side=="north" else "南路",ha="center",fontsize=8)
    ground.set_xlim(-22,19)
    ground.set_ylim(13.5,15.5)
    ground.grid(alpha=0.19)
    ground.set_ylabel("显示 Z（m）")
    ground.set_xlabel("局部 v（m）")
    ground.legend(loc="lower left", fontsize=8)
    fig.suptitle("哲生堂（571 栋）｜取证与尺寸候选", fontsize=17, ha="left", x=0.01)
    fig.savefig(HERE / "选址与轮廓剖面对照.png", dpi=175, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()


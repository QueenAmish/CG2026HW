"""Produce a reversible geometric study for Blackstone Lodge without editing the frozen project."""

import gzip
import hashlib
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from pyproj import Geod, Transformer
from shapely import affinity
from shapely.geometry import Point, Polygon, mapping, shape
from shapely.ops import nearest_points


HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parents[1]
V02 = HERE.parents[2]
FROZEN = V02 / "M2-全校园体量"
PART_ID = "SYSU-SC-DRAFT-PART-000091"
ORIGIN = np.array([734809.8384190148, 2556389.1946327644])


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def mesh_sampler(mesh, lower, upper):
    vertices = np.asarray(mesh["vertices"], dtype=float)
    faces = vertices[np.asarray(mesh["faces"], dtype=int)]
    keep = np.all(faces[:, :, :2].min(axis=1) <= upper, axis=1) & np.all(
        faces[:, :, :2].max(axis=1) >= lower, axis=1
    )
    triangles = faces[keep]
    anchors = triangles[:, 0, :2]
    sides = np.transpose(triangles[:, 1:, :2] - anchors[:, None, :], (0, 2, 1))
    nondegenerate = np.abs(np.linalg.det(sides)) > 1e-9
    triangles, anchors, sides = triangles[nondegenerate], anchors[nondegenerate], sides[nondegenerate]
    inverse = np.linalg.inv(sides)

    def sample(xy):
        weights = np.einsum("kij,kj->ki", inverse, np.asarray(xy) - anchors)
        valid = (weights >= -1e-8).all(axis=1) & (weights.sum(axis=1) <= 1.00000001)
        possible = (triangles[:, 0, 2] + (weights * (triangles[:, 1:, 2] - triangles[:, 0, 2, None])).sum(axis=1))[valid]
        if possible.size == 0:
            raise ValueError(f"terrain coverage missing at {xy}")
        if possible.max() - possible.min() > 1e-5:
            raise ValueError(f"terrain surface is ambiguous at {xy}")
        return float(possible.mean())

    return sample


def main():
    plan_path = FROZEN / "校内空间数据.json"
    height_path = FROZEN / "体量来源与接地.json"
    terrain_path = FROZEN / "校园场景数据.json.gz"
    plan = read(plan_path)
    record = next(row for row in read(height_path)["parts"] if row["part_id"] == PART_ID)
    frozen = shape(next(row["shape"] for row in plan["mass_outlines"] if row["part_id"] == PART_ID))
    center = np.asarray(frozen.centroid.coords[0])
    corners = np.asarray(frozen.exterior.coords)
    u = corners[1] - corners[0]
    u /= np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    local = affinity.affine_transform(frozen, [*u, *v, -u.dot(center), -v.dot(center)])

    # A typological L study with an open southeast angle. These linear measures
    # form a design hypothesis, not an inversion of the footprint or photography.
    l_study = Polygon([(-8.6, -10), (-0.4, -10), (-0.4, 2.6), (8.6, 2.6), (8.6, 10), (-8.6, 10)])
    raw_center = np.asarray(l_study.centroid.coords[0])
    l_study = affinity.translate(l_study, xoff=-raw_center[0], yoff=-raw_center[1])
    transform = [u[0], v[0], u[1], v[1], *center]
    candidate = affinity.affine_transform(l_study, transform)
    sample_stations = {
        "NW_tower": (-8.6, 10),
        "SW_wing": (-8.6, -10),
        "N_outer_end": (8.6, 10),
        "E_return_end": (8.6, 2.6),
        "SE_inner_return": (-0.4, 2.6),
        "S_wing_outer_end": (-0.4, -10),
        "W_threshold": (-8.6, -1.0),
        "W_bottom_step": (-11.4, -1.0),
        "N_threshold": (-5.2, 10.0),
        "N_bottom_step": (-5.2, 11.4),
    }
    with gzip.open(terrain_path, "rt", encoding="utf-8") as stream:
        scene_data = json.load(stream)
    frozen_display = mesh_sampler(scene_data["terrain_mesh"], center - 33, center + 33)
    native = mesh_sampler(scene_data["native"], center - 33, center + 33)
    roads = [(row, shape(row["geometry_local"])) for row in plan["roads"] if row.get("geometry_local")]
    nearby = sorted(roads, key=lambda row: candidate.distance(row[1]))[:4]
    samples = {}
    for key, loc in sample_stations.items():
        uv = np.asarray(loc) - raw_center
        xy = center + uv[0] * u + uv[1] * v
        samples[key] = {
            "uv_m": uv.tolist(),
            "world_xy_m": xy.tolist(),
            "native_display_z_m": native(xy),
            "existing_campus_display_z_m": frozen_display(xy),
        }
        if "step" in key:
            road, ln = min(roads, key=lambda row: Point(xy).distance(row[1]))
            pt, _ = nearest_points(ln, Point(xy))
            samples[key]["nearest_road"] = {
                "id": road["osm_id"], "name": road.get("name"),
                "distance_m": float(pt.distance(Point(xy))),
                "closest_xy_m": list(pt.coords[0]),
                "campus_display_z_m": frozen_display(pt.coords[0]),
            }
    projected = Transformer.from_crs(32649, 4326, always_xy=True)
    lonlat = projected.transform(*(center + ORIGIN))
    end = projected.transform(*(center + ORIGIN + 100 * u))
    az = Geod(ellps="WGS84").inv(*lonlat, *end)[0] % 360
    platform = next(row for row in plan["site_platforms"] if row["part_id"] == PART_ID)
    area_intersection = frozen.intersection(candidate).area
    area_union = frozen.union(candidate).area
    result = {
        "part_id": PART_ID,
        "entity_id": record["entity_id"],
        "frozen_geometry_revision": record["geometry_revision"],
        "status": "research_hypothesis_pending_review",
        "measured_layout": None,
        "anchor": {
            "origin_utm_m": ORIGIN.tolist(), "world_center_m": center.tolist(),
            "utm_center_m": (center + ORIGIN).tolist(), "wgs84_lon_lat": list(lonlat),
            "u_east_along_osm_axis": u.tolist(), "v_north_along_osm_axis": v.tolist(),
            "u_grid_azimuth_deg": math.degrees(math.atan2(u[0], u[1])) % 360,
            "u_geodesic_azimuth_deg": az,
        },
        "frozen_xy_outline": mapping(frozen),
        "study_xy_outline": mapping(candidate),
        "study_uv_outline": mapping(l_study),
        "frozen_rotated_rectangle_long_short_m": [float(np.linalg.norm(corners[1] - corners[0])),
                                                  float(np.linalg.norm(corners[2] - corners[1]))],
        "design_raw_reference_center_uv_m": raw_center.tolist(),
        "area_m2": {
            "frozen": frozen.area, "study": candidate.area, "intersection": area_intersection,
            "union": area_union, "symmetric_difference": frozen.symmetric_difference(candidate).area,
            "added": candidate.difference(frozen).area, "removed": frozen.difference(candidate).area,
            "intersection_over_union": area_intersection / area_union,
            "max_bidirectional_outline_distance_m": candidate.hausdorff_distance(frozen),
            "study_outside_prior_pad_limit": candidate.difference(shape(platform["limit"])).area,
        },
        "existing_preview": {
            "ground_contact_m": record["display_ground_contact_range_m"],
            "nominal_height_m": record["nominal_relative_display_height_m"],
            "roof_z_m": record["display_roof_z_m"],
            "measurement_status": "preview",
        },
        "stations": samples,
        "inputs_sha256": {str(path.relative_to(V02)): digest(path) for path in (plan_path, height_path, terrain_path)},
    }
    (HERE / "候选轮廓与地势核验.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    fonts = Path("C:/Windows/Fonts/msyh.ttc")
    cn = FontProperties(fname=str(fonts))
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.4), sharex=True, sharey=True, layout="constrained")
    for ax in axes:
        ax.set_aspect("equal")
        ax.set_xlim(-18, 15)
        ax.set_ylim(-15, 15)
        ax.grid(alpha=0.17)
        ax.set_xlabel("沿 R001 东向长度轴 u（m）", fontproperties=cn)
        ax.set_ylabel("沿 R001 局部北向 v（m）", fontproperties=cn)
        ax.scatter(*[0, 0], color="#172940", s=16, zorder=7)
        ax.annotate("局部北", xy=(13.2, 13.2), xytext=(13.2, 9.4), ha="center", fontproperties=cn,
                    arrowprops={"arrowstyle": "-|>", "color": "#354963"})
        ax.axhline(0, linewidth=0.55, color="#547286")
        ax.axvline(0, linewidth=0.55, color="#547286")
    axes[0].fill(*local.exterior.xy, color="#d7e3ec", alpha=0.8)
    axes[0].plot(*local.exterior.xy, linewidth=2, color="#204977")
    axes[0].set_title("冻结 R001 · 四点 OSM 矩形", fontproperties=cn)
    axes[1].fill(*l_study.exterior.xy, color="#e09458", alpha=0.45)
    axes[1].plot(*local.exterior.xy, linewidth=1.7, color="#204977", linestyle="--")
    axes[1].plot(*l_study.exterior.xy, linewidth=2, color="#842d26")
    axes[1].set_title("同一世界质心、同一轴向 · 试定 ∟ 平面", fontproperties=cn)
    callouts = {
        "W_threshold": ("西主门候选", (-11.8, -4.8)),
        "N_threshold": ("北侧门候选", (-10, 11.5)),
        "NW_tower": ("西北三层方塔", (-17.4, 6.1)),
        "SE_inner_return": ("东南内角 · 推定", (3.2, -4.2)),
    }
    for key, (label, label_xy) in callouts.items():
        uv = samples[key]["uv_m"]
        axes[1].scatter(*uv, s=16, color="#8e2d12", zorder=5)
        axes[1].annotate(label, xy=uv, xytext=label_xy, fontproperties=cn, fontsize=9,
                         arrowprops={"arrowstyle": "-", "color": "#8e3d21"})
    fig.suptitle("黑石屋 306 · 首层轮廓证据冲突的投影草图", fontproperties=cn, fontsize=16)
    fig.savefig(HERE / "R001与L形研究草图.png", dpi=185)
    plt.close(fig)
    print(json.dumps({"geometry": result["area_m2"], "stations": samples}, ensure_ascii=False))


if __name__ == "__main__":
    main()

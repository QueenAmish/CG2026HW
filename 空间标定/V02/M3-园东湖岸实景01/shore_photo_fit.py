"""Rank possible vantage points for the published 00:44 Yuandong Lake frame."""

from pathlib import Path
import json
from math import atan, degrees, radians, sin, cos

import numpy as np
from shapely import orient_polygons
from shapely.geometry import Point, shape


HERE = Path(__file__).resolve().parent
MASSING = HERE.parent / "M2-全校园体量/校内空间数据.json"
SOURCE = "way/262345157"
IMAGE_WH = (1080, 1920)
# Water-to-masonry contact at the distant shore. Occluded parts remain outside the fit.
WATERLINE_PIXELS = np.asarray([
    (42, 1120), (100, 1115), (151, 1112), (200, 1101), (247, 1092),
    (343, 1093), (397, 1092), (452, 1092), (502, 1094), (559, 1092),
    (603, 1091), (660, 1092), (713, 1092), (745, 1092), (809, 1095),
    (850, 1100), (899, 1105), (950, 1108), (1000, 1111), (1045, 1115),
], dtype=float)


def registered_lake():
    source = json.loads(MASSING.read_text("utf-8-sig"))
    row = next(entry for entry in source["water"] if entry["osm_id"] == SOURCE)
    return orient_polygons(shape(row["geometry_local"]))


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def ray_depths(origin, heading, focal, edges, delta):
    forward = np.asarray([cos(heading), sin(heading)])
    right = np.array([forward[1], -forward[0]])
    lateral = (WATERLINE_PIXELS[:, 0] - IMAGE_WH[0] / 2.) / focal
    rays = forward + lateral[:, None] * right
    offsets = edges - origin
    divisor = cross(rays[:, None, :], delta[None, :, :])
    with np.errstate(divide="ignore", invalid="ignore"):
        distance = cross(offsets, delta) / divisor
        fraction = cross(offsets[None, :, :], rays[:, None, :]) / divisor
    valid = (np.abs(divisor) > 1e-8) & (distance > .05) & (fraction >= 0) & (fraction < 1)
    # Ray travels from the camera over the near bank, across the lake, to the first opposite edge.
    order = np.sort(np.where(valid, distance, np.inf), axis=1)[:, :2]
    if any(order[:, 0] > 16.) or not np.isfinite(order[:, 1]).all() or any(order[:, 1] - order[:, 0] < 15.):
        return None
    return order[:, 1]


def fit(lake):
    line = lake.exterior
    ring = np.asarray(line.coords)
    edges, delta = ring[:-1], np.diff(ring, axis=0)
    candidates = {}
    actual = WATERLINE_PIXELS[:, 1]
    for chainage in np.arange(0.4, line.length, .9):
        pin = line.interpolate(float(chainage))
        a = np.array(line.interpolate(float(max(0., chainage - .35))).coords[0])
        b = np.array(line.interpolate(float(min(line.length, chainage + .35))).coords[0])
        tangent = (b - a) / np.linalg.norm(b - a)
        outward = np.array([tangent[1], -tangent[0]])
        heading = np.arctan2(-outward[1], -outward[0])
        cand = []
        for approach_m in (1.7, 2.6, 3.4, 4.2, 5.2, 6.5):
            origin = np.asarray(pin.coords[0]) + outward * approach_m
            if lake.covers(Point(origin)):
                continue
            for yaw_delta in np.arange(-28., 28.01, 4.):
                yaw = heading + radians(yaw_delta)
                for focal in (880., 1000., 1130., 1260., 1410., 1580.):
                    far = ray_depths(origin, yaw, focal, edges, delta)
                    if far is None:
                        continue
                    x = 1. / far
                    coef = np.clip(np.dot(x-x.mean(), actual-actual.mean()) / np.dot(x-x.mean(),x-x.mean()),
                                   1.65 * focal, 3.0 * focal)
                    vertical_zero = (actual - coef * x).mean()
                    pred = vertical_zero + coef * x
                    sigma = float(np.sqrt(np.mean((pred - actual)**2)))
                    cand.append({"rms_px": sigma, "shore_chainage_m": float(chainage), "shore_xy": list(pin.coords[0]),
                                 "camera_xy": origin.tolist(), "camera_relative_water_m": float(coef / focal),
                                 "yaw_deg_ccw_from_east": degrees(yaw) % 360, "pitch_deg": degrees(atan((vertical_zero - IMAGE_WH[1]/2.) / focal)),
                                 "focal_px": focal, "offshore_distance_m": approach_m, "predicted_pixel_y": [round(v,2) for v in pred]})
        if cand:
            candidates[round(float(chainage), 5)] = min(cand, key=lambda item: item["rms_px"])
    if not candidates:
        raise ValueError("摄影画面与冻结岸线缺少可比较落位")
    ordered = sorted(candidates.values(), key=lambda item: item["rms_px"])
    clustered = []
    for row in ordered:
        if all(abs(old["shore_chainage_m"] - row["shore_chainage_m"]) > 7. for old in clustered):
            clustered.append(row)
    return ordered, clustered


if __name__ == "__main__":
    all_candidates, sites = fit(registered_lake())
    out = {"source": SOURCE, "frame_url": "https://www.sysu.edu.cn/news/info/1911/1418401.htm", "frame_time_s": 44,
           "frame_size_px": IMAGE_WH, "trace_px": WATERLINE_PIXELS.tolist(), "compared_positions": len(all_candidates),
           "distinct_best": sites[:12],
           "scope": "Approximate bearing and shore placement search using far shoreline profile; absolute lens and camera remain unknown. No site measurement."}
    (HERE / "岸线影像配准.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", "utf-8")
    for row in sites[:12]:
        print(f"{row['rms_px']:.2f} px  at {row['shore_xy']}  heading {row['yaw_deg_ccw_from_east']:.1f}")

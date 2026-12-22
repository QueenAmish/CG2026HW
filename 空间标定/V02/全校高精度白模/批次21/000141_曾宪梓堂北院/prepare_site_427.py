"""Prepare the independent 427 display terrain from the frozen local TIN."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.spatial import Delaunay
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from design_427 import ANCHOR, U, V, TERRAIN, ground_function


ROOT = Path(__file__).resolve().parent
DESIGN = json.loads((ROOT / "开工图坐标.json").read_text(encoding="utf-8"))
FROZEN = ground_function()
LIMITS = (-24.45, -17.7, 64.1, 26.5)


def smoothstep(value):
    x = max(0.0, min(1.0, value))
    return x * x * (3.0 - 2.0 * x)


def design_z(u, v):
    z = FROZEN(u, v)
    if z is None:
        raise ValueError(f"Missing terrain at {u}, {v}")
    if v <= -17.7 or v >= -4.0:
        return z
    west_weight = smoothstep((u - 10.2) / 3.65)
    east_weight = smoothstep((35.9 - u) / 4.0)
    depth_weight = smoothstep((v + 17.7) / 3.7) * smoothstep((-4.0 - v) / 2.1)
    target = np.interp(v, [-17.7, -12.4, -8.0, -5.7, -4.0], [12.62314, 13.04, 13.25, 13.25, 13.30])
    return round(z + west_weight * east_weight * depth_weight * (float(target) - z), 5)


def station_points():
    south_route = [(u, -17.7) for u in (-23.7, -21.5, -19.5, -17.0, -14.0, -11.0, -8.0, -5.0, -2.0, 1.0, 4.0, 7.0, 10.0, 13.0, 16.0, 19.0, 22.9)]
    south_route += [(22.9, v) for v in (-16.5, -15.0, -13.5, -12.4, -11.0, -10.0, -9.0, -8.0, -7.32)]
    checks = [(s["uv"][0], s["uv"][1]) for s in DESIGN["site_samples"]]
    return south_route, checks


def vertices_and_faces():
    u0, v0, u1, v1 = LIMITS
    samples = set()
    for u in np.linspace(u0, u1, 145):
        for v in np.linspace(v0, v1, 78):
            samples.add((round(float(u), 6), round(float(v), 6)))
    p = np.asarray(TERRAIN["vertices"], dtype=float)
    offsets = p[:, :2] - ANCHOR
    uv = np.column_stack([offsets @ U, offsets @ V])
    for a, b in uv:
        if u0 < a < u1 and v0 < b < v1:
            samples.add((round(float(a), 6), round(float(b), 6)))
    # Mark points where the frozen triangles cross the four patch edges. The
    # edge interpolant then stays on the original triangles, including the
    # south boundary assigned to the common courtyard.
    edges = {tuple(sorted((face[j], face[(j + 1) % 3]))) for face in TERRAIN["faces"] for j in range(3)}
    for i, j in edges:
        a, b = uv[i], uv[j]
        d = b - a
        for axis, borders, lower, upper in ((0, (u0, u1), v0, v1), (1, (v0, v1), u0, u1)):
            if abs(d[axis]) < 1e-9:
                continue
            for edge_value in borders:
                t = (edge_value - a[axis]) / d[axis]
                if 0.0 < t < 1.0:
                    out = a + t * d
                    if lower < out[1 - axis] < upper:
                        samples.add(tuple(round(float(x), 6) for x in out))
    route, checks = station_points()
    samples.update(route)
    samples.update(checks)
    plan = np.array(sorted(samples))
    original = np.array([FROZEN(*point) for point in plan])
    surface = np.array([design_z(*point) for point in plan])
    faces = Delaunay(plan).simplices
    a, b, c = plan[faces[:, 0]], plan[faces[:, 1]], plan[faces[:, 2]]
    ab, ac = b - a, c - a
    signed = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    keep = abs(signed) > 1e-10
    faces, signed = faces[keep], signed[keep]
    for index in np.flatnonzero(signed < 0):
        faces[index, 1], faces[index, 2] = faces[index, 2], faces[index, 1]
    fill_area = np.abs(signed) * .5
    delta = surface - original
    average = np.mean(delta[faces], axis=1)
    centres = np.mean(plan[faces], axis=1)
    materials = []
    for u, v in centres:
        in_court = (-24.45 <= u <= 45.3 and -17.7 <= v <= -14.55)
        in_connector = (20.4 <= u <= 25.55 and -16.1 <= v <= -8.2)
        in_approach = (13.55 <= u <= 32.15 and -8.35 <= v <= -6.7)
        in_west_road = (-24.45 <= u <= -21.05)
        materials.append(1 if in_court or in_connector or in_approach or in_west_road else 0)
    vertices = np.column_stack([plan, surface]).tolist()
    pad = [[u, v, design_z(u,v)] for u, v in route]
    check = [{"id": sample["id"], "uvz": [*sample["uv"], design_z(*sample["uv"])]} for sample in DESIGN["site_samples"]]
    info = {"limits_uv": LIMITS, "vertices": vertices, "faces": faces.tolist(), "materials": materials,
            "court_route_uvz": pad, "contacts": check,
            "display_volume_sample_m3": {"fill": round(float(np.sum(np.maximum(average, 0) * fill_area)), 5),
                                         "cut": round(float(np.sum(np.maximum(-average, 0) * fill_area)), 5)},
            "display_max_cut_fill_m": [round(float(delta.min()), 5), round(float(delta.max()), 5)]}
    body = Polygon(DESIGN["outlines"]["primary"]["local_uv_m"])
    for side in ("west", "east"):
        shape = Polygon(DESIGN["outlines"][f"{side}_projection"]["local_uv_m"])
        clipped = orient(shape.difference(body), sign=1)
        if clipped.geom_type != "Polygon" or len(clipped.interiors):
            raise ValueError("Unexpected shared annex boundary")
        info[f"{side}_projection_uv"] = [list(row) for row in clipped.exterior.coords[:-1]]
    return info


if __name__ == "__main__":
    design = vertices_and_faces()
    (ROOT / "site_427.json").write_text(json.dumps(design, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(len(design["vertices"]), len(design["faces"]), design["display_volume_sample_m3"], design["display_max_cut_fill_m"])

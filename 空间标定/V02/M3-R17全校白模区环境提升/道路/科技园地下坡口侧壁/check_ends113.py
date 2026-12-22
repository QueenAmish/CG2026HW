"""Resolve the actual saved dirt walls at the low and high 705 ramp thresholds."""

from hashlib import file_digest
import json
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
FIELD = STAGE / "工作/精修/分栋查地/下沉梯回读"
FRAME = STAGE.parent / "全校高精度白模/批次23/000113_中大科技园二期/骨架尺度与坐标.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    snapshot = read(FIELD / "场地索引.json")
    row = next(row for row in snapshot["objects"] if row["key"] == "CAMPUS/TERRAIN/-3/-2/0")
    path = FIELD / (row["file"] + ".npz")
    with path.open("rb") as stream:
        assert row["sha"] == file_digest(stream, "sha256").hexdigest()
    frame = read(FRAME)
    basis = np.asarray((frame["east_u_dir"], frame["north_v_dir"]))
    origin = np.asarray(frame["world_origin_sw"])
    with np.load(path) as saved:
        tris = saved["tri"].astype(float)
        triangles = saved["face"].tolist()
    tris[..., :2] = (tris[..., :2] - origin) @ basis.T
    low, high = tris.min(1), tris.max(1)
    result = []
    for label, u_limit, floor in (("B2", 18.5, 7.32), ("B1", 39.1, 10.72)):
        bounds = np.array([[u_limit - .4, 17.24], [u_limit + .4, 21.28]])
        keep = (low[:, :2] <= bounds[1]).all(1) & (high[:, :2] >= bounds[0]).all(1)
        parts, face = tris[keep], np.asarray(triangles)[keep]
        vector = parts[:, 1:, :2] - parts[:, :1, :2]
        determinants = np.linalg.det(vector)
        nondegenerate = abs(determinants) > 1e-10
        parts, face, vector = parts[nondegenerate], face[nondegenerate], vector[nondegenerate]
        inverse = np.linalg.inv(vector)
        sections = []
        for v in np.linspace(17.34, 21.18, 33):
            stations = np.linspace(u_limit - .10, u_limit + .10, 201)
            offset = np.column_stack((stations, np.full(len(stations), v)))[:, None, :] - parts[None, :, 0, :2]
            barycentric = np.einsum("...ij,...ijk->...ik", offset, inverse[None, ...])
            inside = (barycentric >= -2e-8).all(2) & (barycentric.sum(2) <= 1. + 2e-8)
            z = parts[None, :, 0, 2] + (barycentric * (parts[None, :, 1:, 2] - parts[None, :, :1, 2])).sum(2)
            max_z = np.where(inside, z, -np.inf).max(axis=1)
            slope_z = floor + np.minimum(0 if label == "B1" else .10, np.maximum(-.10 if label == "B1" else 0, stations - u_limit)) * 3.4 / 20.6
            obstacles = np.flatnonzero((max_z > slope_z + .055) & (max_z < floor + (3.1 if label == "B2" else 1.5)))
            hit_faces = sorted(set(face[np.nonzero(inside[obstacles])[1]].tolist()))
            entry = {"v": round(float(v), 6), "peak_public_z": round(float(max_z.max()), 6), "face_ids_in_threshold": hit_faces}
            if obstacles.size:
                start, end = obstacles[0], obstacles[-1]
                entry.update({"occluded_u": [round(float(stations[start]), 6), round(float(stations[end]), 6)],
                              "public_z_across_lip": [[round(float(stations[i]), 6), round(float(max_z[i]), 6)] for i in obstacles[::3]]})
            sections.append(entry)
        result.append({"threshold": label, "u_original_lip": u_limit, "original_deck_z": floor, "checked_lanes": len(sections),
                       "lanes_with_surface_in_mouth": sum("occluded_u" in s for s in sections), "profiles": sections})
    target = HERE / "端口纵断与车辆净空.json"
    target.write_text(json.dumps({"saved_site": snapshot["parent"], "terrain_npz_sha": row["sha"], "end_profiles": result},
                                 indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print([(r["threshold"], r["lanes_with_surface_in_mouth"], r["checked_lanes"], r["profiles"][16]) for r in result])


if __name__ == "__main__":
    main()

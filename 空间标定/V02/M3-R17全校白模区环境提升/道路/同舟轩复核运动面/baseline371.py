"""Compare the eight points to earlier terrain matrices without loading another scene."""

import json
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
SOURCES = (
    V02 / "M3-核心区步行接合R09/接地网格/精修后连续地表.npz",
    V02 / "M3-松园湖精修R10/园林/取证暂存/园林局部支承.npz",
)


def triangulate(path, samples):
    with np.load(path) as field:
        points = field["vertices"]
        faces = field["faces"]
    allowed = ((points[:, 0] > 301.) & (points[:, 0] < 371.) & (points[:, 1] > 339.) & (points[:, 1] < 404.))
    candidate = faces[allowed[faces[:, :3]].any(1)]
    tris = points[candidate[:, :3]]
    lo, hi = tris[:, :, :2].min(1), tris[:, :, :2].max(1)
    report = []
    for entry in samples:
        x, y, current = entry["root_xyz"]
        xy = np.asarray((x, y))
        near = np.flatnonzero(((lo <= xy) & (hi >= xy)).all(1))
        layers = []
        for i in near:
            triangle = tris[i]
            matrix = (triangle[1:, :2] - triangle[:1, :2]).T
            if abs(np.linalg.det(matrix)) < 1e-9:
                continue
            bary = np.linalg.solve(matrix, xy - triangle[0, :2])
            if bary.min() < -.00001 or bary.sum() > 1.00001:
                continue
            base_z = triangle[0, 2] + np.dot(bary, triangle[1:, 2] - triangle[0, 2])
            layers.append((float(base_z), int(candidate[i, 3])))
        if layers:
            level, code = max(layers)
            report.append({"tree": entry["id"], "prior_ground_code": code, "prior_ground_z_m": level,
                           "current_tree_minus_prior_ground_m": current - level})
        else:
            report.append({"tree": entry["id"], "prior_ground_code": None})
    return report


def main():
    source = json.loads((HERE / "实网保存着色与树脚.json").read_text(encoding="utf8"))
    check = {str(path.relative_to(V02)): triangulate(path, source["root_checks"]) for path in SOURCES}
    (HERE / "前期场地基线对读.json").write_text(json.dumps(check, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()

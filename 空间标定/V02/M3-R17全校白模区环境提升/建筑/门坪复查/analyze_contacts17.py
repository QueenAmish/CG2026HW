"""对保存三角进行分层剖查，保留构件本面和其他承托面的读数。"""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.strtree import STRtree


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
WORK = STAGE / "工作"
INPUT = HERE / "网格回读"
OUTPUT = HERE / "预审"
WALK = {"floor", "floor_finish", "stair", "steps", "stair_landing", "ramp", "paving", "threshold", "site", "site_path", "platform",
        "foundation", "stair_structure", "porch", "apron"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class TriangleRaycast:
    def __init__(self, triangles, owners, faces):
        cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        valid = abs(cross[:, 2]) > 1e-8
        self.xyz = triangles[valid]
        self.owners = owners[valid]
        self.faces = faces[valid]
        self.normal_z = cross[valid, 2] / np.linalg.norm(cross[valid], axis=1)
        self.polygons = sh.polygons(self.xyz[:, :, :2])
        self.tree = STRtree(self.polygons)

    def vertical(self, xy):
        out = [[] for _ in xy]
        qi, ti = self.tree.query(sh.points(xy), predicate="intersects")
        if not len(ti):
            return out
        tris = self.xyz[ti]
        a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
        a0, b0, p = b[:, :2] - a[:, :2], c[:, :2] - a[:, :2], xy[qi] - a[:, :2]
        denominator = a0[:, 0] * b0[:, 1] - a0[:, 1] * b0[:, 0]
        u = (p[:, 0] * b0[:, 1] - p[:, 1] * b0[:, 0]) / denominator
        v = (a0[:, 0] * p[:, 1] - a0[:, 1] * p[:, 0]) / denominator
        z = a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2])
        for i, sequence, height in zip(qi, ti, z, strict=True):
            out[i].append((float(height), int(self.owners[sequence]), int(self.faces[sequence]), float(self.normal_z[sequence])))
        return [sorted(set(raw), reverse=True) for raw in out]


def source(key):
    original = read(INPUT / f"{key}.json")
    meta = original["objects"]
    scene = np.load(INPUT / f"{key}.npz")
    bank, owners, faces = [], [], []
    for idx, row in enumerate(meta):
        raw = scene[row["key"]]
        bank.extend([raw])
        owners.extend([np.full(len(raw), idx)])
        faces.extend([scene[f"slot_{row['key']}"][:, 0]])
    return original, meta, scene, TriangleRaycast(np.concatenate(bank), np.concatenate(owners), np.concatenate(faces))


def ground_hits(rows, meta):
    return [next((r for r in row if meta[r[1]]["use"] == "terrain" and abs(r[3]) > .35), None) for row in rows]


def record(hit, meta):
    if hit is None:
        return None
    z, owner, face, normal = hit
    obj = meta[owner]
    return {"id": obj["id"], "role": obj["role"], "z": round(z, 6), "face": face, "nz": round(normal, 5)}


def original_probe(original):
    old = read(WORK / "门阶筛查对象.json")
    pts = np.load(WORK / "门阶筛查位置.npz")
    hits = np.load(WORK / "门阶公共地表首轮.npz")
    selector = next(i for i, item in enumerate(old) if item["b"] == original["code"] and item["id"] == original["targets"]["component"])
    where = (pts["owner"] == selector)
    xyz = pts["xyz"][where]
    x, y, x1, y1 = original["world_box_m"]
    portion = (xyz[:, 0] >= x) & (xyz[:, 1] >= y) & (xyz[:, 0] <= x1) & (xyz[:, 1] <= y1)
    heights = hits["z"][where][portion]
    return xyz[portion], heights, pts["inside"][where][portion], pts["area"][where][portion]


def describe_cases(key):
    original, meta, geom, sampler = source(key)
    target = original["targets"]["component"]
    points, old_heights, interior, areas = original_probe(original)
    layers = sampler.vertical(points[:, :2])
    ground = ground_hits(layers, meta)
    close, bad = [], []
    extrema = []
    for p, old, footprint_inside, a, stack, terrain in zip(points, old_heights, interior, areas, layers, ground, strict=True):
        if terrain is None or not np.isfinite(old):
            continue
        z = terrain[0]
        close.append(z - old)
        depth = z - p[2]
        if depth <= .034:
            continue
        nearby = [k for k in stack if meta[k[1]]["use"] == "building" and meta[k[1]]["id"] != target]
        actual_surface = next((k for k in sorted(stack, key=lambda hit: abs(hit[0] - p[2]))
                               if meta[k[1]]["id"] == target and abs(k[0] - p[2]) < .008), None)
        over = [k for k in nearby if p[2] + .025 < k[0] <= z + .18 and abs(k[3]) >= .63]
        visible_after = next((k for k in nearby if abs(k[3]) >= .70 and .03 < k[0] - p[2] < 1.45), None)
        row = {"point_m": np.round(p, 6).tolist(), "inside_old_outline": bool(footprint_inside), "weighted_area_m2": float(a),
               "penetration_m": round(depth, 6), "public_surface": record(terrain, meta),
               "target_triangle": record(actual_surface, meta),
               "nearby_structure_above": [record(k, meta) for k in over[:10]], "nearby_higher_top": record(visible_after, meta)}
        extrema.append((depth, row))
        bad.append(row)
    stats = Counter(row["public_surface"]["id"] for row in bad)
    OUTPUT.mkdir(exist_ok=True)
    result = {"case": key, "parts": target, "code": original["code"], "access_samples_in_window": len(points), "reopened_ground": len(close),
              "reproduced_primary_z_within_2cm": int(sum(abs(x) < .02 for x in close)),
              "max_first_scan_delta_m": round(max((abs(x) for x in close), default=0.), 6),
              "public_above_sample_count": len(bad), "public_above_sample_area_m2": round(sum(r["weighted_area_m2"] for r in bad), 5),
              "source_tiles": dict(stats), "primary": [r for _, r in sorted(extrema, key=lambda x: -x[0])[:9]],
              "sample_geometry_sha256": original["probe_geometry_sha"], "above_points": bad}
    write(OUTPUT / f"{key}.json", result)
    print(key, len(points), len(bad), result["public_above_sample_area_m2"], stats,
          {d["id"] for r in bad for d in r["nearby_structure_above"]}, flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--case", nargs="+")
    opt = cli.parse_args()
    for key in opt.case or [p.stem for p in sorted(INPUT.glob("*.json"))]:
        describe_cases(key)


if __name__ == "__main__":
    main()

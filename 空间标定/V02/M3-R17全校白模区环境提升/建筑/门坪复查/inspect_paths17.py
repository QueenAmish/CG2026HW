"""按实际可踩面筛选门阶，汇总每级水平面的地表余高。"""

import argparse
from pathlib import Path

import numpy as np
import shapely as sh

from analyze_contacts17 import ground_hits, source, write


HERE = Path(__file__).resolve().parent


def rings(geom):
    if geom.geom_type == "Polygon":
        return [np.asarray(geom.exterior.coords)[:-1].round(6).tolist()]
    if geom.geom_type in {"MultiPolygon", "GeometryCollection"}:
        return [ring for piece in geom.geoms for ring in rings(piece)]
    return []


def inspect(key):
    header, meta, bank, sample = source(key)
    target_id = header["targets"]["component"]
    target = next(m for m in meta if m["id"] == target_id)
    raw = bank[target["key"]]
    cross = np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0])
    size = np.linalg.norm(cross, axis=1)
    planar = (size > 1e-8) & (cross[:, 2] > size * .999) & (np.ptp(raw[:, :, 2], axis=1) < .006)
    faces = raw[planar]
    levels = np.round(faces[:, :, 2].mean(axis=1), 3)
    rows = []
    for z in np.unique(levels):
        floor = sh.union_all(sh.polygons(faces[levels == z, :, :2]))
        if floor.area < .04:
            continue
        x0, y0, x1, y1 = floor.bounds
        step = min(.065, max(.027, ((x1 - x0) * (y1 - y0) / 11000.) ** .5))
        x, y = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
        xy = np.stack([x.ravel(), y.ravel()], axis=1)
        xy = xy[sh.contains_xy(floor, xy[:, 0], xy[:, 1])]
        if not len(xy):
            continue
        stack = sample.vertical(xy)
        hits = ground_hits(stack, meta)
        gains = np.array([hit[0] - z if hit else np.nan for hit in hits])
        overlap = np.isfinite(gains) & (gains > .003)
        over = [next((meta[k[1]]["id"] for k in s if meta[k[1]]["use"] == "building"
                      and meta[k[1]]["id"] != target_id and z + .018 < k[0] <= z + .22 and k[3] > .65), None)
                for s in stack]
        covered = {name: over.count(name) for name in set(over) if name}
        edge_samples = []
        for ring in rings(floor.simplify(.0005)):
            for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
                length = float(np.linalg.norm(np.subtract(a, b)))
                if length < .1:
                    continue
                t = np.linspace(.035, .965, min(36, max(4, int(length / .11))))
                points = np.array(a) + t[:, None] * np.subtract(b, a)
                g = ground_hits(sample.vertical(points), meta)
                edge_samples.append({"a": a, "b": b, "length_m": round(length, 4),
                                     "public_minus_walk_m": [round(v[0] - z, 4) if v else None for v in g]})
        rows.append({"z_m": float(z), "area_m2": round(floor.area, 5), "bounds_m": np.array(floor.bounds).round(6).tolist(),
                     "rings": rings(floor.simplify(.0005)), "samples": len(xy),
                     "overlap": int(overlap.sum()), "above_34mm": int((gains > .034).sum()),
                     "min_public_minus_walk_m": round(float(np.nanmin(gains)), 5),
                     "max_public_minus_walk_m": round(float(np.nanmax(gains)), 5),
                     "overlap_bounds_m": (np.r_[xy[overlap].min(axis=0), xy[overlap].max(axis=0)].round(6).tolist() if overlap.any() else None),
                     "within_22cm_of_distinct_tops": covered, "edge_samples": edge_samples})
    write(HERE / "预审" / (key + "_踏面.json"), {"key": key, "target": target_id, "levels": rows})
    print(key, target_id)
    for r in rows:
        print(" ", r["z_m"], r["area_m2"], r["overlap"], "/", r["samples"], r["min_public_minus_walk_m"],
              r["max_public_minus_walk_m"], r["overlap_bounds_m"], r["within_22cm_of_distinct_tops"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", nargs="*")
    arg = cli.parse_args()
    for item in arg.case or [p.stem for p in sorted((HERE / "网格回读").glob("*.json"))]:
        inspect(item)

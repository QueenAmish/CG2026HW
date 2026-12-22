"""Check for false horizontal obstructions through the 277 under-slab seam."""

import numpy as np
import shapely as sh
from shapely.geometry import shape

import audit277 as audit
from split277 import HERE, OUT


def intersects(positions, normals, tri):
    """Test the real new triangles against short rays crossing the inside edge."""
    edges1, edges2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    visited = []
    lo, hi = tri[:, :, :2].min(1), tri[:, :, :2].max(1)
    for origin, direction in zip(positions, normals, strict=True):
        end = origin + direction * .42
        near = ((hi >= np.minimum(origin[:2], end[:2])) & (lo <= np.maximum(origin[:2], end[:2]))).all(1)
        if not near.any():
            visited.append(0)
            continue
        a, b, subset = edges1[near], edges2[near], tri[near]
        cross = np.cross(direction, b)
        denom = np.sum(a * cross, axis=1)
        ok = abs(denom) > 1e-11
        if not ok.any():
            visited.append(0)
            continue
        a, b, subset, cross = a[ok], b[ok], subset[ok], cross[ok]
        denom = denom[ok]
        relative = origin - subset[:, 0]
        pushed = np.cross(relative, a)
        u = np.sum(relative * cross, axis=1) / denom
        v = (pushed @ direction) / denom
        dist = np.sum(b * pushed, axis=1) / denom
        got = (u >= -1e-8) & (v >= -1e-8) & (u + v <= 1.00000001) & (dist >= 0.) & (dist <= .42)
        visited.append(int(got.sum()))
    return visited


def main():
    sign = audit.read(HERE / "000277板底断开候选复核.json")
    if audit.digest(OUT) != sign["candidate_raw_new_sha256"]:
        raise ValueError("The checked 277 candidate changed")
    scope = audit.read(HERE / "000277原板下限界与保护.geojson")["features"]
    top = shape(next(r["geometry"] for r in scope if r["properties"]["kind"] == "keep_source_triangles_above_soffit"))
    footprint = sh.union_all([shape(r["geometry"]) for r in scope], grid_size=.00005)
    trace = top.boundary.intersection(footprint.buffer(-.36))
    ro, directions, notes = [], [], []
    for p in sh.get_parts(trace):
        for t in np.arange(.22, p.length, .48):
            point = np.array(p.interpolate(t).coords[0])
            forward = np.array(p.interpolate(min(p.length, t + .052)).coords[0])
            reverse = np.array(p.interpolate(max(0., t - .052)).coords[0])
            along = forward - reverse
            if np.linalg.norm(along) < 1e-9:
                continue
            norm = np.array((-along[1], along[0])) / np.linalg.norm(along)
            start = point - norm * .21
            for z in (4.45, 5.20, 6.02, 7.81):
                ro.append((*start, z))
                directions.append((*norm, 0.))
                notes.append({"xy": point.tolist(), "z_m": z})
    with np.load(OUT) as field:
        faces = field["new"].astype("f4").astype(float)
    records = intersects(np.asarray(ro), np.asarray(directions), faces)
    if not records:
        raise ValueError("No meaningful horizontal guard stations")
    crossings = [r | {"terrain_hits": n} for r, n in zip(notes, records, strict=True)]
    passed = not any(records)
    result = {"passed": passed, "tested_seam_length_m": trace.length, "ray_count": len(records),
              "hit_count": sum(records), "mesh_sha256": sign["candidate_raw_new_sha256"], "crossings": crossings}
    audit.save(HERE / "新馆断开边室内水平复验.json", result)
    if not passed:
        raise ValueError([q for q in crossings if q["terrain_hits"]])
    print("277_horizontal", len(records), trace.length, sum(records), flush=True)


if __name__ == "__main__":
    main()

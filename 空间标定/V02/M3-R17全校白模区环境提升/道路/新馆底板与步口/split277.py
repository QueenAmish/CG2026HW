"""Separate the 277 protected soffit fragments without joining them to the B1 bed."""

from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Polygon

import audit277 as review


HERE = Path(__file__).resolve().parent
TILE = "CAMPUS/TERRAIN/1/1/0"
OUT = HERE / "场地056_277板底断开候选.npz"
NUMERICAL = 1.e-9


def area(triangles):
    a = triangles[:, 1, :2] - triangles[:, 0, :2]
    b = triangles[:, 2, :2] - triangles[:, 0, :2]
    return .5 * (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])


def append_clipped(ring, above, boundary, colors):
    vertices = []
    sign = 1. if above else -1.
    for i, point in enumerate(ring):
        before = ring[i - 1]
        a, b = sign * (before[3] - boundary), sign * (point[3] - boundary)
        if a * b < -1.e-19:
            cross = (before * b - point * a) / (b - a)
            cross[3] = boundary
            vertices.append(cross)
        if b >= -NUMERICAL:
            vertices.append(point)
    rows = []
    for j in range(1, len(vertices) - 1):
        coordinates = np.asarray([vertices[0], vertices[j], vertices[j + 1]])
        xyz = coordinates[:, (0, 1, 3) if above else (0, 1, 2)]
        if area(xyz[None, ...])[0] > 1.e-11:
            rows.append(xyz)
            colors.append(0 if above else review.CODE_ID)
    return rows


def split(path):
    with np.load(path) as f:
        source = {key: f[key] for key in f.files}
    new, ids, references = source["new"], source["owners"], source["source_triangle"]
    among = ids == review.CODE_ID
    originals = review.as_height(source["raw"][references[among]], new[among, :, :2])
    restored, adjusted, own, remap = [], [], [], []
    l1_limit = review.SOFFIT
    replacements = dict(zip(np.flatnonzero(among), originals, strict=True))
    for i, tri in enumerate(new):
        if i not in replacements:
            adjusted.append(tri)
            own.append(int(ids[i]))
            remap.append(int(references[i]))
            continue
        old_z = replacements[i]
        if old_z.max() <= l1_limit:
            adjusted.append(tri)
            own.append(review.CODE_ID)
            remap.append(int(references[i]))
            continue
        if old_z.min() >= l1_limit:
            z = np.column_stack((tri[:, :2], old_z))
            kept = [z]
            colors = [0]
            restored.append(z)
        else:
            x = np.column_stack((tri, old_z))
            colors = []
            retain = append_clipped(x, True, l1_limit, colors)
            restored.extend(retain)
            kept = retain + append_clipped(x, False, l1_limit, colors)
        adjusted.extend(kept)
        own.extend(colors)
        remap.extend([int(references[i])] * len(kept))
    adjusted, own, remap = np.asarray(adjusted), np.asarray(own, dtype="i4"), np.asarray(remap, dtype="i4")
    # Original triangles where all descendants now equal raw can remain as-is in the receiver.
    live = np.unique(remap[own > 0])
    usable = np.isin(remap, live)
    original_area = area(source["raw"])[live]
    revised_area = np.bincount(remap[usable], weights=area(adjusted[usable]), minlength=len(source["raw"]))[live]
    if max(abs(original_area - revised_area)) > 3.e-6:
        raise ValueError("New XY subdivision changes an original source area")
    after = {"raw": source["raw"][live], "ids": source["ids"][live], "new": adjusted[usable],
             "owners": own[usable], "source_triangle": np.searchsorted(live, remap[usable]).astype("i4"),
             "indices": source["ids"][remap[usable]]}
    outsiders = (ids > 0) & ~among
    olds = (after["owners"] > 0) & (after["owners"] != review.CODE_ID)
    if not (np.array_equal(new[outsiders], after["new"][olds]) and np.array_equal(source["indices"][outsiders], after["indices"][olds])):
        raise ValueError("A different building's signed new triangle changed")
    changed_to_277 = after["new"][after["owners"] == review.CODE_ID]
    return source, after, np.asarray(restored), changed_to_277, float(max(abs(original_area - revised_area))), int(outsiders.sum())


def vertical_safety(tile_before, lowered, restored, polygons):
    old_277 = tile_before["new"][tile_before["owners"] == review.CODE_ID]
    old_shape = review.occupancy(old_277)
    top_guard = sh.union_all([g for row in polygons["features"] if row["properties"]["kind"] == "keep_source_triangles_above_soffit"
                             for g in [sh.geometry.shape(row["geometry"])]], grid_size=.00005)
    # The internal join terminates at the actual slab underside. Exclude the pre-existing perimeter taper.
    trace = top_guard.boundary.intersection(old_shape.buffer(-.065))
    cross = lowered[(lowered[:, :, 2].max(1) > 8.29) & (lowered[:, :, 2].min(1) < 7.95)]
    bridges = [item for item in cross if (g := Polygon(item[:, :2])).area > 1e-9 and trace.buffer(.004).intersects(g)]
    if len(bridges) or restored[:, :, 2].min() < review.SOFFIT - .000005:
        raise ValueError("A new interior triangle spans down into the B1 room from retained upper grade")
    return {"protected_footprint_internal_seam_m": trace.length, "false_wall_triangles_near_interior_seam": len(bridges),
            "restored_lowest_z_m": float(restored[:, :, 2].min()), "restored_highest_z_m": float(restored[:, :, 2].max()),
            "unwanted_vertical_join_if_used_m": review.SOFFIT - 4.23900019}


def verify_routes():
    before, after, edits = review.load_public({TILE: OUT})
    previous = review.read(HERE / "新馆原改三角与通路回读.json")
    with np.load(review.SPACE / "000277.npz") as f:
        t = f["tri"]
        d = review.read(review.SPACE / "000277.json")
        names = np.asarray([x["id"] for x in d["parts"]])[f["owner"]]
    live = review.Hits(t, names)
    restored = []
    lost = []
    paired = 0
    for path in previous["route_controls"]:
        for entry in path["controls"]:
            xy = entry["xyz"]
            initial = entry["new_first"]
            recent = review.first(live, after, xy, entry["under_soffit_sample_cap_m"])
            if initial and recent:
                paired += 1
                if initial["id"] != recent["id"] or abs(initial["z"] - recent["z"]) > .0007:
                    lost.append([path["id"], entry["i"], initial, recent])
            elif (initial is None) != (recent is None):
                lost.append([path["id"], entry["i"], initial, recent])
    for entry in previous["outdoor_contact_controls"]:
        level = after.at(*entry["xyz"][:2])
        old = entry["prior_ground"]
        if level is None or old is None or abs(level["z"] - old["z"]) > .0006:
            lost.append([entry["id"], level, old])
    for entry in previous["occupied_area_checks"]:
        xy = entry["xyz"]
        cast = after.at(xy[0], xy[1], review.SOFFIT - .001)
        restored.append({"point": xy, "public_below_B1_ceiling": cast, "passed": cast is not None and cast["z"] < 4.30})
    return {"route_actual_first_hits_verified": paired, "entry_ground_contacts_verified": len(previous["outdoor_contact_controls"]),
            "B1_occupancy_points": restored, "bad_route_deltas": lost,
            "passed": not lost and all(row["passed"] for row in restored)}


def main():
    reference = review.read(HERE / "新馆原改三角与通路回读.json")
    entries = reference["raw_new_tiles"]
    if len(entries) != 1 or entries[0]["tile"] != TILE:
        raise ValueError("This correction is limited to the signed new gym tile")
    row = entries[0]
    path = review.STAGE / row["file"]
    if review.digest(path) != row["digest"]:
        raise ValueError("Re-run the independent audit after the public plan is regenerated")
    oldest, patched, upper, lowered, error, outsiders = split(path)
    geometry = review.read(HERE / "000277原板下限界与保护.geojson")
    proof = vertical_safety(oldest, lowered, upper, geometry)
    np.savez_compressed(OUT, **patched)
    contacts = verify_routes()
    report = {"passed": contacts["passed"], "replace_only_candidate_tile": TILE, "original_raw_new_sha256": row["digest"],
              "candidate_raw_new_sha256": review.digest(OUT), "candidate_file": OUT.name,
              "other_building_triangles_unchanged": outsiders, "xy_area_error_m2": error,
              "original_277_changed_triangles": int(np.sum(oldest["owners"] == review.CODE_ID)),
              "candidate_277_changed_triangles": len(lowered), "restored_above_soffit_triangles": len(upper),
              "restored_above_soffit_area_m2": float(area(upper).sum()), "seam": proof, "route_proof": contacts,
              "combine": "Substitute this tile packet and its digest for the matching existing candidate in the generic bake; do not rerun an XY feather around the soffit guard."}
    review.save(HERE / "000277板底断开候选复核.json", report)
    if not report["passed"]:
        raise ValueError(contacts)
    print("277-soffit-separated", review.digest(OUT), "above area", report["restored_above_soffit_area_m2"], "false wall", proof,
          "unchanged points", contacts["route_actual_first_hits_verified"], flush=True)


if __name__ == "__main__":
    main()

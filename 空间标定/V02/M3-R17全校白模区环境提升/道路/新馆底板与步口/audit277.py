"""Independently audit the signed 369 geometry against the public raw→new triangle plan."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Point, Polygon, mapping, shape


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
SPACE = STAGE / "工作/精修/分栋查地"
PLAN = SPACE / "下部让位"
MODEL = STAGE.parent / "全校高精度白模/批次18/000277_新体育馆/model.json"
BOX = (365., 386., 481., 512.)
B1 = "369-B1-base-slab"
SLAB = "369-L1-main-slab"
STAIR = "369-B1-interior-stair"
SOFFIT = 8.34
FLOOR = 8.70
CODE_ID = 277
INTEREST = ("outdoor-ring-walk", "external-stairs", "flush-ramp", "athlete-step", "-grade-door", "-stair-columns", "S-public-stair")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def occupancy(tri):
    points = np.asarray(tri)
    return sh.unary_union([g for p in points if (g := Polygon(p[:, :2])).area > 1e-9], grid_size=.00005)


def overlap(tris, limits):
    lo, high = tris[:, :, :2].min(1), tris[:, :, :2].max(1)
    return ((high >= limits[:2]) & (lo <= limits[2:])).all(1)


def original_indices(source, edits):
    """Use both the original face index and exact raw world triangle to match a patch."""
    ids = edits["ids"]
    selected = np.flatnonzero(np.isin(source["face"], np.unique(ids)))
    index = {(int(source["face"][i]), source["tri"][i].astype("f8").tobytes()): i for i in selected}
    out = [index.get((int(face), row.tobytes()), -1) for face, row in zip(ids, edits["raw"], strict=True)]
    if min(out, default=0) < 0 or len(set(out)) != len(out):
        raise ValueError("The raw→new packet no longer matches the original public triangles")
    return np.asarray(out)


def as_height(triangles, xy):
    vectors = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    return triangles[:, 0, 2, None] - ((xy - triangles[:, :1, :2]) * (vectors[:, :2] / vectors[:, 2:3])[:, None, :]).sum(axis=2)


def above(shape_xy, heights, elevation):
    """Clip an old affine height field at the actual slab soffit."""
    if heights.max() <= elevation:
        return None
    if heights.min() >= elevation:
        return Polygon(shape_xy)
    points = []
    for i, (xy, z) in enumerate(zip(shape_xy, heights, strict=True)):
        old = heights[i - 1]
        other = shape_xy[i - 1]
        if (old - elevation) * (z - elevation) < 0:
            points.append(other + (xy - other) * (elevation - old) / (z - old))
        if z >= elevation:
            points.append(xy)
    return Polygon(points) if len(points) >= 3 else None


class Hits:
    """Vertical hits against the actual plan triangles, with no Blender scene required."""

    def __init__(self, triangles, ids):
        xy = triangles[:, :, :2]
        det = np.cross(np.pad(xy[:, 1] - xy[:, 0], ((0, 0), (0, 1))), np.pad(xy[:, 2] - xy[:, 0], ((0, 0), (0, 1))))[:, 2]
        valid = abs(det) > 1e-9
        self.tri = triangles[valid].astype(float)
        self.ids = np.asarray(ids, dtype=object)[valid]
        self.tree = sh.STRtree(sh.polygons(xy[valid]))

    def at(self, x, y, cap=32.):
        xy = np.asarray((x, y), dtype=float)
        here = self.tree.query(sh.box(x - .00005, y - .00005, x + .00005, y + .00005))
        if not len(here):
            return None
        tri = self.tri[here]
        edge1, edge2 = tri[:, 1, :2] - tri[:, 0, :2], tri[:, 2, :2] - tri[:, 0, :2]
        p = xy - tri[:, 0, :2]
        div = edge1[:, 0] * edge2[:, 1] - edge1[:, 1] * edge2[:, 0]
        w1 = (p[:, 0] * edge2[:, 1] - p[:, 1] * edge2[:, 0]) / div
        w2 = (edge1[:, 0] * p[:, 1] - edge1[:, 1] * p[:, 0]) / div
        z = tri[:, 0, 2] + w1 * (tri[:, 1, 2] - tri[:, 0, 2]) + w2 * (tri[:, 2, 2] - tri[:, 0, 2])
        in_tri = (w1 >= -.00006) & (w2 >= -.00006) & (w1 + w2 <= 1.00006) & (z <= cap + .0001)
        if not any(in_tri):
            return None
        positions = np.flatnonzero(in_tri)
        best = positions[z[positions].argmax()]
        return {"z": float(z[best]), "id": str(self.ids[here[best]])}


def load_public(replacement_by_tile=None) -> tuple[Hits, Hits, list]:
    land = read(SPACE / "场地索引.json")
    catalog = read(PLAN / "逐面改动.json")
    changes = {row["key"]: row for row in catalog["tiles"]}
    start, end, ids_start, ids_end = [], [], [], []
    owners = []
    for row in land["objects"]:
        lo, hi = row["minimum"], row["maximum"]
        if lo[0] > BOX[2] or lo[1] > BOX[3] or hi[0] < BOX[0] or hi[1] < BOX[1]:
            continue
        key = row["key"]
        with np.load(SPACE / (row["file"] + ".npz")) as source:
            t = source["tri"]
            keep = overlap(t, BOX)
            start.append(t[keep])
            ids_start.extend([key] * int(keep.sum()))
            if key in changes:
                plan_info = changes[key]
                path = (replacement_by_tile or {}).get(key, PLAN / plan_info["file"])
                if key not in (replacement_by_tile or {}) and digest(path) != plan_info["digest"]:
                    raise ValueError("The public plan changed during independent review")
                with np.load(path) as edits:
                    src = original_indices(source, edits)
                    keep[src] = False
                    o = edits["owners"] == CODE_ID
                    if o.any():
                        owners.append({"file": str(path.relative_to(STAGE)), "digest": plan_info["digest"], "tile": key,
                                       "new": edits["new"][o], "raw": edits["raw"][edits["source_triangle"][o]],
                                       "codes": source["code"][src[edits["source_triangle"][o]]],
                                       "old_parent": source["face"][src[edits["source_triangle"][o]]]})
                    replacement = edits["new"]
                    local = overlap(replacement, BOX)
                    end.append(replacement[local])
                    ids_end.extend([key] * int(local.sum()))
            end.append(t[keep])
            ids_end.extend([key] * int(keep.sum()))
    if not owners:
        raise ValueError("No original or amended triangle set with owner 000277 exists")
    return Hits(np.concatenate(start), ids_start), Hits(np.concatenate(end), ids_end), owners


def first(native, ground, p, cap):
    layers = [hit for state in (native, ground) if (hit := state.at(*p[:2], cap))]
    return max(layers, key=lambda r: r["z"], default=None)


def cases(before, after, native, plan_foot):
    model = read(MODEL)
    contact_rows, routes, public_recovered = [], [], []
    for row in model["site_contacts"]:
        x, y, z = row["xyz"]
        pre, post = before.at(x, y), after.at(x, y)
        d = None if pre is None or post is None else post["z"] - pre["z"]
        contact_rows.append({"id": row["id"], "xyz": [x, y, z], "prior_ground": pre, "planned_ground": post,
                             "first_real_surface": first(native, after, (x, y), z + .245), "delta_m": d})
    for path in model["paths"]:
        rows = []
        for i, (x, y, z) in enumerate(path["points"]):
            in_b1 = path["level"] == "B1" and z < 8.28 and plan_foot.covers(Point(x, y))
            cap = min(SOFFIT - .003, max(z + .30, 8.03)) if in_b1 else z + .24
            pos = [x, y, z]
            old_public, new_public = before.at(x, y), after.at(x, y)
            before_hit, after_hit = first(native, before, pos, cap), first(native, after, pos, cap)
            status = before_hit and after_hit and before_hit["id"].startswith("CAMPUS/TERRAIN/") and after_hit["id"].startswith("369-")
            if in_b1 and status:
                public_recovered.append({"path": path["id"], "i": i, "xyz": pos, "old": before_hit, "new": after_hit})
            rows.append({"i": i, "xyz": pos, "in_b1": bool(in_b1), "old_ground": old_public, "new_ground": new_public,
                         "old_first": before_hit, "new_first": after_hit, "under_soffit_sample_cap_m": cap})
        routes.append({"id": path["id"], "level": path["level"], "controls": rows})
    return contact_rows, routes, public_recovered


def main():
    spec = read(SPACE / "000277.json")
    with np.load(SPACE / "000277.npz") as pack:
        data, owners = pack["tri"], pack["owner"]
        ids = np.array([row["id"] for row in spec["parts"]])
    def pick(name, z=None):
        selected = data[ids[owners] == name].astype(float)
        if z is not None:
            selected = selected[np.max(abs(selected[:, :, 2] - z), axis=1) < .00025]
        return occupancy(selected)
    base, slab = pick(B1, 4.30), pick(SLAB, SOFFIT)
    staircase = pick(STAIR)
    before, after, edits = load_public()
    moved_xy, high_xy = [], []
    terminals = []
    for tile in edits:
        raw, new = tile["raw"], tile["new"]
        z = as_height(raw, new[:, :, :2])
        changed = np.max(z - new[:, :, 2], axis=1) > 1e-6
        moved_xy.append(new[changed][:, :, :2])
        high_xy.extend(piece for tri, raw_z in zip(new[changed], z[changed], strict=True)
                       if (piece := above(tri[:, :2], raw_z, SOFFIT)) is not None and piece.area > 1e-9)
        terminals.append({"file": tile["file"], "digest": tile["digest"], "tile": tile["tile"], "native_lowest_z": float(z.min()),
                          "native_highest_z": float(z.max()), "new_triangles": len(new), "codes": dict(Counter(map(str, tile["codes"]))),
                          "old_poly_count": len(set(tile["old_parent"]))})
    changed = occupancy(np.concatenate(moved_xy))
    high = sh.unary_union(high_xy, grid_size=.00005)
    new_well = base.difference(slab).intersection(changed)
    supported_clip = changed.intersection(slab).difference(high)
    preserve_over_ceiling = high.intersection(slab)
    roads = []
    for component in ids:
        if any(feature in component for feature in INTEREST):
            geometry = pick(component)
            roads.append({"component": component, "intersection_m2": geometry.intersection(changed).area,
                          "minimum_distance_m": geometry.distance(changed)})
    fixtures = read(STAGE / "实景精修/复核/室内与公共地表/000277.json")["low_levels"][0]["occupied_probe"]
    fixture_notes = []
    for x, y, z, old_guess in fixtures:
        original, rebuilt = before.at(x, y), after.at(x, y)
        fixture_notes.append({"xyz": [x, y, z], "old_ground": original, "new_ground": rebuilt,
                              "covered_by_saved_plate": slab.covers(Point(x, y)), "included_in_proposed_B1_clearance":
                              supported_clip.covers(Point(x, y)) or new_well.covers(Point(x, y))})
    assembly = Hits(data, ids[owners])
    contacts, paths, recovered = cases(before, after, assembly, changed)
    report = {"source_000277_sha256": spec["input"], "raw_new_tiles": terminals, "native_B1_slab_area_m2": base.area,
              "active_plan_area_m2": changed.area, "native_soffit_z_m": SOFFIT, "native_L1_surface_z_m": FLOOR,
              "original_grades_above_soffit_within_plan_m2": high.area, "above_soffit_still_within_native_slab_m2": preserve_over_ceiling.area,
              "soffit_guard_bounds_world_xy": preserve_over_ceiling.bounds,
              "old_plan_outside_native_soffit_m2": changed.difference(slab).area, "actual_enclosed_stairwell_opening_m2": new_well.area,
              "actual_stair_projection_inside_well_m2": new_well.intersection(staircase).area,
              "allowable_under_plate_m2": supported_clip.area, "controlled_area_union_m2": supported_clip.union(new_well).area,
              "native_outer_access": roads, "route_controls": paths, "outdoor_contact_controls": contacts,
              "recovered_effective_treads_and_rooms": recovered, "occupied_area_checks": fixture_notes}
    save(HERE / "新馆原改三角与通路回读.json", report)
    entries = [("原顶板底以下可让位", supported_clip, "clip_below_signed_soffit", B1 + " + " + SLAB),
               ("实际东南下梯井", new_well, "clear_native_indoor_stairwell", STAIR),
               ("板底以上须保护原三角", preserve_over_ceiling, "keep_source_triangles_above_soffit", SLAB)]
    save(HERE / "000277原板下限界与保护.geojson", {"type": "FeatureCollection", "crs_description": "V01 local metres",
          "features": [{"type": "Feature", "geometry": mapping(poly), "properties": {"name": name, "kind": kind,
                        "component": component, "actual_L1_soffit_z_m": SOFFIT, "B1_floor_z_m": 4.30}}
                       for name, poly, kind, component in entries]})
    print(json.dumps({key: report[key] for key in ("active_plan_area_m2", "above_soffit_still_within_native_slab_m2",
                     "actual_enclosed_stairwell_opening_m2", "controlled_area_union_m2")}, ensure_ascii=False),
          "checks", sum(len(r["controls"]) for r in paths), len(contacts), len(recovered), flush=True)


if __name__ == "__main__":
    main()

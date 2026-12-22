"""Derive the 492 lower stair public tile packet from the exact signed scene arrays."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Point, Polygon, box, mapping
from shapely.geometry.polygon import orient

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
SPACE = STAGE / "工作/精修/分栋查地"
FIELD = SPACE / "合并后回读"
SITE_KEY = "CAMPUS/TERRAIN/0/-1/0"
ROAD_KEY = "CAMPUS/TERRAIN/0/-1/1"
BASE_SHA = "216fc46985abd9df67610d972bf0582e9b3191a76bd317d99af87100ffe0e218"
GATE = "lower-entry-landing"
SIDE = "lower-entry-retainer"
DOOR = "alumni-service-door"
TARGET = HERE / "场地038_怀士堂南下梯_216fc469.npz"
META = HERE / "怀士堂下梯分面与通行回读.json"
PROBE = STAGE / "实景精修/复核/路点逐栋/000129.json"
SOURCE = STAGE.parent / "全校高精度白模/批次01/000129_怀士堂/model.json"
BUILDING = STAGE / "实景精修/装配/实网格/000129.blend"
AXES = np.array(((.989304028, -.145868229), (.145868229, .989304028)))
ORIGIN = np.array((28.930664, -132.006356))
BELOW = 16.289
CODE = 129
CLIP = box(8.470, -17.620, 10.630, -14.275)
APPROACH = [7.9, -18.35, 11.25, -13.55]

sys.path.insert(0, str(HERE.parent / "新馆底板与步口"))
from audit277 import Hits, as_height  # Same V01 world-space ray test used for the adjacent tasks.


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def uv(points):
    return (points[..., :2] - ORIGIN) @ AXES.T


def xy(points):
    return np.asarray(points) @ np.linalg.inv(AXES.T) + ORIGIN


def covered(coords, bbox):
    lo, hi = coords.min(1), coords.max(1)
    return ((hi >= bbox[:2]) & (lo <= bbox[2:])).all(1)


def land(index, key):
    row = next(r for r in index["objects"] if r["key"] == key)
    name = row["file"] + ".npz"
    path = FIELD / name
    with np.load(path) as data:
        return name, sha(path), {k: data[k] for k in data.files}


def area(triangles):
    a, b = triangles[:, 1, :2] - triangles[:, 0, :2], triangles[:, 2, :2] - triangles[:, 0, :2]
    return .5 * (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])


def sub_faces(part):
    for small in sh.get_parts(part):
        if small.geom_type != "Polygon" or small.area <= 1e-11:
            continue
        if len(small.exterior.coords) == 4 and not small.interiors:
            yield np.asarray(orient(small, sign=1.).exterior.coords[:-1])
        else:
            for tri in sh.get_parts(sh.constrained_delaunay_triangles(small)):
                if tri.area > 1.e-11:
                    yield np.asarray(orient(tri, sign=1.).exterior.coords[:-1])


def edits(host):
    t = host["tri"].astype(float)
    project = uv(t)
    nearby = np.flatnonzero(covered(project, CLIP.bounds) & (area(t) > 1.e-10))
    raw, new, tags, by, used = [], [], [], [], []
    removed = 0.
    for i in nearby:
        geometry = Polygon(project[i])
        lowered = geometry.intersection(CLIP)
        if lowered.area < 1e-10:
            continue
        if host["code"][i] != 0:
            open_treads = box(8.5301, -17.6198, 10.5699, -14.275)
            if geometry.intersection(open_treads).area > .00005:
                raise ValueError(f"An original public classification reached inside the clear stair: {host['code'][i]}")
            continue
        chunks = {0: list(sub_faces(geometry.difference(CLIP))), CODE: list(sub_faces(lowered))}
        pipe, owners = [], []
        actual_drop = 0.
        for kind, pieces in chunks.items():
            if not pieces:
                continue
            world = xy(np.asarray(pieces))
            depths = as_height(np.repeat(t[i:i + 1], len(world), axis=0), world)
            working = np.minimum(BELOW, depths) if kind else depths
            emitted = np.concatenate((world, working[..., None]), axis=2)
            if kind:
                actual_drop += float(np.sum(area(emitted)[np.any(depths - working > .00001, axis=1)]))
            pipe.extend(emitted)
            owners.extend([kind] * len(emitted))
        pipe = np.asarray(pipe)
        if abs(area(pipe).sum() - area(t[i:i + 1])[0]) > 3e-6:
            raise ValueError(f"Planar area changed for source tile face {host['face'][i]}")
        if actual_drop <= 1e-10:
            # Already clear triangles remain byte-identical in the receiving tile.
            continue
        by.extend([len(raw)] * len(pipe))
        tags.extend(owners)
        raw.append(t[i])
        used.append(i)
        new.extend(pipe)
        removed += actual_drop
    by = np.asarray(by, dtype="i4")
    r = np.asarray(used, dtype="i4")
    parents = host["face"][r]
    return {"raw": np.asarray(raw), "ids": parents, "new": np.asarray(new), "indices": parents[by],
            "owners": np.asarray(tags, dtype="i4"), "source_triangle": by}, r, removed


def selected_native():
    data = read(SPACE / "000129.json")
    if data["input"] != sha(BUILDING):
        raise ValueError("The signed 000129 array no longer matches the building SHA")
    names = np.asarray([d["id"] for d in data["parts"]])
    roles = {d["id"]: d["role"] for d in data["parts"]}
    with np.load(SPACE / "000129.npz") as record:
        geom = record["tri"]
        labels = names[record["owner"]]
        nearby = covered(uv(geom), APPROACH)
    return data, geom, labels, nearby, roles


def hits(xyz, name):
    return Hits(xyz, np.broadcast_to(name, (len(xyz),)))


def both(one, two):
    available = list(filter(None, (one, two)))
    return max(available, key=lambda item: item["z"], default=None)


def baked_physical(source, packet, changed):
    before = source["tri"]
    initial = covered(uv(before), APPROACH)
    kept = initial.copy()
    kept[changed] = False
    tri_after = np.concatenate((before[kept], packet["new"])).astype("f4")
    return hits(before[initial], SITE_KEY), hits(tri_after, SITE_KEY)


def evaluate(source, packet, changed, data):
    meta, native, names, nearby, roles = data
    after_parts = native[nearby]
    actual = Hits(after_parts, names[nearby])
    walking = hits(native[names == GATE], GATE)
    pre, post = baked_physical(source, packet, changed)
    layout = read(SOURCE)
    output = []
    details = []
    route = read(PROBE)["details"]
    for r in route:
        x, y, original_z = r[4:7]
        native_tread = walking.at(x, y, 18.)
        old = both(pre.at(x, y, 18.), actual.at(x, y, 18.))
        new = both(post.at(x, y, 18.), actual.at(x, y, 18.))
        details.append({"point": int(r[0]), "xyz": [x, y, original_z], "prior": old, "fixed": new,
                        "actual_native": native_tread, "passed": bool(new and native_tread and new["id"] == GATE
                        and abs(new["z"] - native_tread["z"]) < .009)})
    clear_width = [(v, u) for v in (-17.485, -17.195, -16.905, -16.615, -16.325, -16.035, -15.745, -15.42, -14.98, -14.52)
                   for u in np.linspace(8.56, 10.54, 11)]
    for v, u in clear_width:
        x, y = xy((u, v))
        native_surface = walking.at(x, y, 18.)
        public = post.at(x, y, 18.)
        visible = both(public, actual.at(x, y, 18.))
        okay = bool(native_surface and public and public["z"] < native_surface["z"] - .025
                    and visible and visible["id"] == GATE)
        output.append({"u_v": [float(u), float(v)], "tread_z": native_surface["z"] if native_surface else None,
                       "restored_first": visible, "passed": okay})
    guard = []
    for u, v in [(u, v) for u in (8.31, 10.79) for v in (-17.59, -16.5, -15.85, -14.48)] + [
                    (u, v) for u in np.linspace(8.56, 10.54, 7) for v in (-17.64, -17.70, -17.85, -18.2)]:
        x, y = xy((u, v))
        a, b = pre.at(x, y, 19.), post.at(x, y, 19.)
        guard.append({"u_v": [float(u), v], "prior": a, "new": b,
                      "passed": bool(a and b and abs(a["z"] - b["z"]) < .00011)})
    mouth = []
    for u in np.linspace(8.63, 10.47, 9):
        previous = pre.at(*xy((u, -17.640)), 18.)
        first = walking.at(*xy((u, -17.594)), 18.)
        if previous and first:
            mouth.append([float(u), previous["z"], first["z"], first["z"] - previous["z"]])
    # Existing side solids are present throughout the boundary, including the new cut edge within their thickness.
    side = native[names == SIDE]
    solid = sh.unary_union([p for tri in uv(side) if (p := Polygon(tri)).area > 1e-8], grid_size=.00005)
    side_controls = []
    for u in (8.470, 10.630):
        for v in np.linspace(-17.59, -14.41, 22):
            side_controls.append({"u_v": [u, float(v)], "within_signed_retainer": bool(solid.buffer(.001).covers(Point(u, v)))})
    pillars = []
    for name in sorted(set(names)):
        if roles[name] != "column" and not any(word in name for word in ("pier", "column", "column-base")):
            continue
        coords = uv(native[names == name].reshape(-1, 3))
        measure = sh.multipoints(coords).convex_hull
        pillars.append({"component": name, "outside_cropped_m": float(measure.distance(CLIP)),
                        "projected_change_m2": measure.intersection(CLIP).area})
    return {"reviewed_buried_controls": details, "full_width_checks": output, "uncut_approach_and_wall_checks": guard,
            "mouth_transition_samples": mouth, "b1_pathway_locked": [x["id"] for x in layout["paths"] if "alumni" in x["id"]],
            "native_side_checks": side_controls, "protected_actual_columns": pillars,
            "passed": all(r["passed"] for r in details + output + guard) and all(r["within_signed_retainer"] for r in side_controls)
            and all(r["projected_change_m2"] < .00001 for r in pillars)}


def main():
    field = read(FIELD / "场地索引.json")
    if field["parent"] != BASE_SHA or read(PROBE)["ground"] != BASE_SHA:
        raise ValueError("The protected 492 environment is not 216fc469…")
    name, old_fingerprint, source = land(field, SITE_KEY)
    _, _, road = land(field, ROAD_KEY)
    for r in np.flatnonzero(covered(uv(road["tri"]), CLIP.bounds)):
        polygon = Polygon(uv(road["tri"][r]))
        if polygon.area > 1e-8 and polygon.intersection(CLIP).area > 1e-8:
            raise ValueError("The separate original road reaches the documented courtyard")
    fixed, original_ids, area_changed = edits(source)
    if not len(fixed["ids"]):
        raise ValueError("No verified intrusion appeared on the signed 492 source tile")
    verified = evaluate(source, fixed, original_ids, selected_native())
    np.savez_compressed(TARGET, **fixed)
    world = Polygon(xy(np.asarray(CLIP.exterior.coords)))
    stats = {"source_scene_sha256": BASE_SHA, "source_tile": SITE_KEY, "source_tile_file": name,
             "source_tile_sha256": old_fingerprint, "candidate_sha256": sha(TARGET), "native_actor_sha256": sha(BUILDING),
             "candidate_source_triangle_count": len(fixed["raw"]), "candidate_replacement_triangle_count": len(fixed["new"]),
             "surface_codes": dict(Counter(map(str, source["code"][original_ids]))), "area_actual_lowered_m2": area_changed,
             "world_bounds": world.bounds, "local_cut_bounds_m": CLIP.bounds, "under_tread_z_m": BELOW,
             "x_axis_east": AXES[0].tolist(), "y_axis_north": AXES[1].tolist(), "local_origin": ORIGIN.tolist(),
             "reconstruction": "No return wall or artificial cap in the stair. The public skin is lowered below original stair and landing; existing solids close the edge.",
             **verified}
    save(META, stats)
    save(HERE / "怀士堂南侧下梯裁接界.geojson", {"type": "FeatureCollection", "coordinate_contract": "V01 XY metres",
         "features": [{"type": "Feature", "geometry": mapping(world),
                       "properties": {"kind": "areaway", "id": "R171/000129/ALUMNI-SOUTH-AREAWAY", "source": GATE + " + " + SIDE}}]})
    print("129_repaired", stats["passed"], len(fixed["raw"]), len(fixed["new"]), area_changed, stats["candidate_sha256"], flush=True)
    if not verified["passed"]:
        raise ValueError({k: [r for r in v if not r.get("passed", r.get("within_signed_retainer", True))] for k, v in verified.items()
                          if isinstance(v, list) and v and isinstance(v[0], dict)})


if __name__ == "__main__":
    main()

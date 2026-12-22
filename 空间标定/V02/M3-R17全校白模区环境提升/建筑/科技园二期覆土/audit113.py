"""Read-only local audit of the planned raw-to-new ground for Science Park B."""

import os

os.environ["OMP_NUM_THREADS"] = "2"
os.environ["OPENBLAS_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"

from collections import Counter, defaultdict
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, shape

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
SPACE = STAGE / "工作/精修/分栋查地"
SOURCE = STAGE.parent / "全校高精度白模/批次23/000113_中大科技园二期"
CODE = "000113"
PLAN = SPACE / "下部让位/逐面改动.json"
FRAME = SOURCE / "骨架尺度与坐标.json"
MODEL = SOURCE / "model.json"
ROLE = {"B2": "B2-STRUCTURAL-SLAB", "B1": "B1-STRUCTURAL-SLAB", "L01": "L01-STRUCTURAL-SLAB"}
Z = {"B2": 7.32, "B1": 10.72, "L01": 14.10}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def coords(values):
    return np.round(values, 6).tolist()


def polygons(geom):
    if geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    return [p for sub in getattr(geom, "geoms", []) for p in polygons(sub)]


def union_faces(tris):
    g = sh.polygons(tris[..., :2])
    g = g[sh.area(g) > 1e-8]
    return sh.make_valid(sh.union_all(g, grid_size=.0002)) if len(g) else Polygon()


def envelope(g):
    return sh.union_all([Polygon(p.exterior) for p in polygons(g)], grid_size=.0002)


class Coordinates:
    def __init__(self):
        cfg = read(FRAME)
        self.origin = np.asarray(cfg["world_origin_sw"], dtype=float)
        self.axes = np.asarray((cfg["east_u_dir"], cfg["north_v_dir"]), dtype=float)

    def uv(self, inputs):
        return (np.asarray(inputs)[..., :2] - self.origin) @ self.axes.T

    def xy(self, inputs):
        return self.origin + np.asarray(inputs) @ self.axes

    def xyz_uv(self, inputs):
        return np.concatenate((self.uv(inputs), np.asarray(inputs)[..., 2:3]), axis=-1)

    def geom_uv(self, g):
        return sh.transform(g, self.uv)


class Surface:
    """Barycentric heights for all saved triangles at a queried XY, including overlapping pavement."""
    def __init__(self, tri, tags):
        t = np.asarray(tri, dtype=float)
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        keep = normal[:, 2] > 1e-8
        self.tris = t[keep]
        self.tags = np.asarray(tags, dtype=object)[keep]
        self.normals = normal[keep]
        self.tree = sh.STRtree(sh.polygons(self.tris[..., :2]))

    def read(self, xy):
        samples = np.asarray(xy, dtype=float)
        a, b = self.tree.query(sh.points(samples), predicate="intersects")
        offset = samples[a] - self.tris[b, 0, :2]
        z = self.tris[b, 0, 2] - np.sum(offset * self.normals[b, :2], axis=1) / self.normals[b, 2]
        hits = [[] for _ in samples]
        for i, j, h in zip(a, b, z, strict=True):
            hits[i].append((float(h), self.tags[j]))
        for items in hits:
            items.sort(reverse=True)
        return hits


def collect_building():
    m = read(SPACE / (CODE + ".json"))
    with np.load(SPACE / (CODE + ".npz")) as z:
        tri = z["tri"].astype(float)
        ids = z["owner"]
    owners = np.array([q["id"] for q in m["parts"]], dtype=object)[ids]
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    levels = {}
    for label, ident in ROLE.items():
        mask = (owners == ident) & (normal[:, 2] > 1e-8) & (abs(tri[:, :, 2].mean(1) - Z[label]) < .025)
        levels[label] = union_faces(tri[mask])
    return m, tri, owners, levels


def affected_report():
    manifest = read(PLAN)
    named = [t for t in manifest["tiles"] if CODE in t["owners"]]
    if len(named) != 1:
        raise ValueError(f"Expected one 000113 plan tile, found {len(named)}")
    record = named[0]
    source = SPACE / "下部让位" / record["file"]
    assert sha(source) == record["digest"]
    return record, source


def collect_public(bounds, record, source):
    data = read(SPACE / "场地索引.json")
    x0, y0, x1, y1 = bounds
    sets = []
    signs = []
    local_public = {}
    changes = {}
    for item in data["objects"]:
        lo, hi = item["minimum"], item["maximum"]
        if lo[0] > x1 or hi[0] < x0 or lo[1] > y1 or hi[1] < y0:
            continue
        location = SPACE / (item["file"] + ".npz")
        with np.load(location) as f:
            t = f["tri"].astype(float)
            ids = f["face"]
            slots = f["mat"]
            categories = f["code"]
        a, b = t.min(1), t.max(1)
        scope = (a[:, 0] <= x1) & (b[:, 0] >= x0) & (a[:, 1] <= y1) & (b[:, 1] >= y0)
        if not scope.any():
            continue
        t, ids, slots, categories = t[scope], ids[scope], slots[scope], categories[scope]
        maps = {int(i): j for j, i in enumerate(ids)}
        local_public[item["key"]] = {"triangles": len(t), "substances": item["slots"], "file": location.name}
        tags = [f"{item['key']}#{int(i)} [{item['slots'][int(s)]}]" for i, s in zip(ids, slots, strict=True)]
        if item["key"] == record["key"]:
            with np.load(source) as plan:
                raw, created = plan["raw"], plan["new"]
                old_ids, new_ids, owner = plan["ids"], plan["indices"], plan["owners"]
                pmap = plan["source_triangle"]
            within = np.array([i in maps for i in old_ids], dtype=bool)
            assert np.array_equal(raw[within], np.array([t[maps[i]] for i in old_ids[within]]))
            by_source = np.array([int(s) for s in slots], dtype=int)
            kept = ~np.isin(ids, old_ids)
            select = np.array([i in maps for i in new_ids], dtype=bool)
            new_tags = [f"{item['key']}#{i} [{item['slots'][by_source[maps[int(i)]]]}]" for i in new_ids[select]]
            replacement = np.concatenate((t[kept], created[select]))
            replacement_tags = [v for v, keep in zip(tags, kept, strict=True) if keep] + new_tags
            assert np.all(within[pmap[owner == int(CODE)]])
            select_this = (owner == int(CODE)) & select
            source_refs = pmap[select_this]
            changes = {"raw": raw[source_refs], "new": created[select_this], "parent_face": new_ids[select_this],
                       "original_category": np.array([categories[maps[int(i)]] for i in new_ids[select_this]]),
                       "original_slot": np.array([item["slots"][slots[maps[int(i)]]] for i in new_ids[select_this]])}
        else:
            replacement, replacement_tags = t, tags
        sets.append((t, replacement))
        signs.append((tags, replacement_tags))
    assert changes
    return (Surface(np.concatenate([i[0] for i in sets]), [t for s in signs for t in s[0]]),
            Surface(np.concatenate([i[1] for i in sets]), [t for s in signs for t in s[1]]), local_public, changes)


def clip_below(tri, z):
    polygon = []
    for a, b in zip(tri, np.roll(tri, -1, axis=0), strict=True):
        if a[2] <= z:
            polygon.append(a[:2])
        if (a[2] <= z) != (b[2] <= z):
            w = (z - a[2]) / (b[2] - a[2])
            polygon.append(a[:2] + w * (b[:2] - a[:2]))
    return Polygon(polygon) if len(polygon) >= 3 else Polygon()


def areas(levels, change, frame):
    patch = union_faces(change["new"])
    deep = sh.union_all([clip_below(t, 7.35) for t in change["new"]], grid_size=.0002)
    l1 = envelope(levels["L01"])
    outside = sh.make_valid(deep.difference(l1))
    basement_plate = deep.intersection(levels["B1"])
    b1_void = deep.intersection(envelope(levels["B1"]).difference(levels["B1"]))
    intended = envelope(levels["B2"])
    regions = []
    for part in sorted(polygons(outside), key=lambda p: p.area, reverse=True):
        if part.area < .35:
            continue
        c = frame.geom_uv(part)
        regions.append({"area_m2": round(part.area, 6), "bounds_world_xy": coords(part.bounds),
                        "centroid_world_xy": coords(part.centroid.coords), "bounds_local_uv": coords(c.bounds),
                        "centroid_local_uv": coords(c.centroid.coords)})
    return {"top_slabs_m2": {k: round(v.area, 6) for k, v in levels.items()},
            "structural_L01_outline_m2": round(l1.area, 6),
            "changed_000113_m2": round(patch.area, 6),
            "B2_drive_to_7_35_m2": round(deep.area, 6),
            "deep_under_real_B1_slab_m2": round(basement_plate.area, 6),
            "deep_in_true_open_voids_in_B1_slab_m2": round(b1_void.area, 6),
            "deep_outside_L01_exterior_envelope_m2": round(outside.area, 6),
            "all_basement_outline_outside_L01_m2": round(intended.difference(l1).area, 6),
            "outside_deep_regions": regions}, (l1, deep, outside)


def take_paths(model, frame, tri, keys):
    signs = ("STAIR-E-B2-B1", "STAIR-W-B2-B1", "STAIR-E-B1-L01", "STAIR-W-B1-L01", "L01-CAMPUS-TO-MAIN-LOBBY",
             "L01-SOUTH-COURT-TO-TRANSFER", "L01-SIDE-ENTRY", "L01-NORTH-SERVICE-ENTRY")
    path = {k: [] for k in signs}
    for record in model["paths"]:
        if record["id"] not in path:
            continue
        points = np.asarray(record["points"], dtype=float)
        for a, b in zip(points[:-1], points[1:], strict=True):
            axis = b[:2] - a[:2]
            distance = np.linalg.norm(axis)
            if distance < .005:
                continue
            lateral = np.array((-axis[1], axis[0])) / distance
            step = max(2, int(np.ceil(distance / .15)))
            for t in np.linspace(.07, .93, step):
                center = a + t * (b - a)
                for f in (-.72, 0., .72):
                    position = center.copy()
                    position[:2] += lateral * record["clearance_m"] * f
                    path[record["id"]].append(position)
    garage = Surface(tri[keys == "SITE-INFERRED-GARAGE-RAMPS"], keys[keys == "SITE-INFERRED-GARAGE-RAMPS"])
    for key, uv in (
        ("vehicle_public_portal_to_B1", [(u, v) for v in np.linspace(-16.23, .11, 109) for u in (4.53, 5.37, 6.47, 7.67, 8.53)]),
        ("vehicle_between_B2_B1", [(u, v) for u in np.linspace(18.55,39.04,137) for v in (17.44,18.34,19.26,20.30,21.08)]),
    ):
        xy = frame.xy(uv)
        hit = garage.read(xy)
        assert all(v for v in hit)
        path[key] = [np.r_[p, top[0][0]] for p, top in zip(xy, hit, strict=True)]
    return {key: np.array(row) for key, row in path.items()}


def route_results(paths, before, after, frame, tri, owners):
    useful = np.array([any(term in k for term in ("STAIR", "SLAB", "SITE-INFERRED-GARAGE-RAMPS")) for k in owners])
    signed = Surface(tri[useful], owners[useful])
    out = {}
    for key,points in paths.items():
        xyz_local = frame.xyz_uv(points)
        candidate = signed.read(points[:, :2])
        h_in, h_out = before.read(points[:, :2]), after.read(points[:, :2])
        records = []
        for local_point, pos, real, raw, edit in zip(xyz_local,points,candidate,h_in,h_out,strict=True):
            fit = min(real, key=lambda p: abs(p[0]-pos[2])) if real else None
            fit = fit if fit and abs(fit[0] - pos[2]) < .30 else None
            floor = fit[0] if fit else pos[2]
            ceiling = floor + (2.40 if key.startswith("vehicle") else 2.06)
            old_hit = next(((z,tag) for z,tag in raw if floor+.035 < z < ceiling), None)
            new_hit = next(((z,tag) for z,tag in edit if floor+.035 < z < ceiling), None)
            highest_in, highest_out = (raw[0][0] if raw else None), (edit[0][0] if edit else None)
            records.append({"sample_local_uvz":coords(local_point),"sample_world_xyz":coords(pos),
                            "signed_walk_z":round(floor,6),"signed_walk_component":fit[1] if fit else None,
                            "old_ground_intrusion":old_hit,"new_ground_intrusion":new_hit,
                            "old_highest":highest_in,"new_highest":highest_out,
                            "new_ground_sources":edit[:3]})
        wet = [q for q in records if q["new_ground_intrusion"]]
        dropped = [q for q in records if q["old_highest"] is not None and q["new_highest"] is not None and q["old_highest"]-q["new_highest"]>.12]
        roof = [q for q in records if q["new_highest"] is not None and q["new_highest"]>q["signed_walk_z"]+2.06]
        pro = frame.uv([q["sample_world_xyz"] for q in wet]) if wet else np.array([])
        out[key] = {"samples":len(records),"actual_signed_walk_samples":sum(q["signed_walk_component"] is not None for q in records),
                    "old_intruding":sum(q["old_ground_intrusion"] is not None for q in records),
                    "retained_intruding":len(wet),"highest_plan_drop_gt_12cm":len(dropped),
                    "public_z_above_guard_interval":len(roof),
                    "residual_local_uv_bounds":coords([pro[:,0].min(),pro[:,1].min(),pro[:,0].max(),pro[:,1].max()]) if len(pro) else None,
                    "new_worst":sorted(wet,key=lambda q:q["new_ground_intrusion"][0]-q["signed_walk_z"],reverse=True)[:4],
                    "edge_drop_worst":sorted(dropped,key=lambda q:q["old_highest"]-q["new_highest"],reverse=True)[:2]}
    return out


def main():
    frame = Coordinates()
    model = read(MODEL)
    meta, tri, keys, levels = collect_building()
    sector, plan_source = affected_report()
    bounds = np.array(levels["B2"].bounds) + np.array([-21., -21., 21., 21.])
    raw, new, public, changes = collect_public(bounds, sector, plan_source)
    area, control = areas(levels, changes, frame)
    paths = take_paths(model, frame, tri, keys)
    routes = route_results(paths, raw, new, frame, tri, keys)
    report = {"code":CODE,"classification":"audit only","input_mesh_sha256":meta["input"],"plan_sha256":sha(PLAN),
              "changed_tile":sector,"local_public_inputs":public,"area_breakdown":area,"route_data":routes,
              "route_note":"Highest public sheet values above a checked 2.06 m or 2.40 m window remain separately visible. This is not a complete usable layer conclusion."}
    (HERE/"两层覆土与通行初查.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(area,ensure_ascii=False),flush=True)
    for key,q in routes.items():
        print(key,q["samples"],q["old_intruding"],q["retained_intruding"],q["highest_plan_drop_gt_12cm"],q["public_z_above_guard_interval"],flush=True)


if __name__ == "__main__":
    main()

"""Take the approved R16 paver pieces only where the current southern foreground lacks hardscape."""

import gzip
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, shape


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
OLD = STAGE.parent / "M3-R16北湖西岸岭南学院连续景观"
PACK = HERE / "读取"


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as f:
            return json.load(f)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def project(xyz):
    normal = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    keep = normal[:, 2] > 1.e-7
    return sh.polygons(xyz[keep, :, :2])


def clean(poly):
    if poly.geom_type == "Polygon":
        return [poly] if poly.area > .000001 else []
    if hasattr(poly, "geoms"):
        return [p for g in poly.geoms for p in clean(g)]
    return []


def ground_exclusions(window):
    meta = read(PACK / "south-实网格.json")
    source = np.load(PACK / "south-实网格.npz")
    covered = []
    for o in meta["objects"]:
        cid = o["id"]
        if not (cid.startswith(("CAMPUS/PAVE/", "CAMPUS/R05/")) or cid == "CAMPUS/TERRAIN/0/1/1"
                or cid.startswith("site.stair.S/")):
            continue
        p = project(source[o["key"]])
        inner = sh.intersects(p, window)
        if inner.any():
            covered.append(sh.union_all(sh.intersection(p[inner], window), grid_size=.00005))
    return sh.union_all(covered, grid_size=.00005)


def tree_holds():
    data = read(STAGE / "园林/北湖标志群落/北湖落位与旧植被修整.json.gz")["trees"]
    selected = [r for r in data if r["group"] == "lingnan_court_palms" or
                (94. < r["xyz_m"][0] < 144. and 318. < r["xyz_m"][1] < 431.)]
    roots = sh.union_all([Point(*r["xyz_m"][:2]).buffer(max(.48, r.get("width_m", .4) * 1.25)) for r in selected])
    return roots, selected


def select_tiles(clip):
    archive = np.load(OLD / "道路/完整场地与通廊.npz")
    res = {}
    store = {}
    for name in ("edge", "brick", "stone", "granite", "service"):
        triangles = archive[name + "_xyz"]
        labels = archive[name + "_ids"]
        footprint = sh.polygons(triangles[:, :, :2])
        mask = sh.intersects(footprint, clip)
        if not mask.any():
            continue
        triangles, labels, footprint = triangles[mask], labels[mask], footprint[mask]
        clipped = sh.intersection(footprint, clip, grid_size=.00005)
        cut = []
        ids = []
        for poly, child, label in zip(footprint, clipped, labels, strict=True):
            if child.is_empty or child.area < .000002:
                continue
            for face in clean(sh.constrained_delaunay_triangles(child)):
                pts = np.array(face.exterior.coords)[:3]
                a, b, c = pts
                if np.cross(np.r_[b-a,0.], np.r_[c-a,0.])[2] < 0.:
                    pts = pts[::-1]
                cut.append(pts)
                ids.append(int(label))
        if cut:
            xyz = np.asarray(cut)
            store[name + "_xy"] = xyz
            store[name + "_id"] = np.asarray(ids, np.int32)
            res[name] = {"faces": len(cut), "pieces": len(set(ids)), "plan_area_m2": round(float(sh.area(sh.polygons(xyz)).sum()), 5)}
    np.savez_compressed(PACK / "南庭旧砖板片.npz", **store)
    return res


def main():
    backdrop = read(OLD / "园林/R16园林实景参考分区.geojson")["features"]
    court = next(shape(r["geometry"]) for r in backdrop if r["properties"]["component_id"].endswith("LN-S-COURT"))
    routes = read(OLD / "复核/接续/补充通廊与广场.json")["routes"]
    axis = next(r for r in routes if r["key"] == "LN-S-AXIAL")
    pool = read(OLD / "建筑/超泉/接地与通行留白.geojson")["features"]
    fountain, apron = (shape(r["geometry"]) for r in pool[:2])
    candidate = court.union(LineString(axis["xy"]).buffer(axis["width"] / 2., cap_style="flat", join_style="round"))
    kept_public = ground_exclusions(candidate)
    roots, selected = tree_holds()
    restoration = candidate.difference(kept_public.buffer(.006)).difference(roots).difference(fountain.buffer(.023))
    tiles = select_tiles(restoration)
    report = {
        "frame": "V01 metres", "accepted_source_route": axis, "bounds_m": list(restoration.bounds),
        "source_court_plan_area_m2": round(candidate.area,5), "retained_current_hardscape_area_m2": round(kept_public.area,5),
        "tiles": tiles, "trees": [
            {"id": r["id"], "root_m": r["xyz_m"], "crown_radii_m": r["radii_m"], "support": r.get("support_id"),
             "distance_to_court_m": round(candidate.distance(Point(*r["xyz_m"][:2])),4),
             "distance_to_fountain_patch_m": round(apron.distance(Point(*r["xyz_m"][:2])),4)}
            for r in selected
        ],
        "water_boundary": list(fountain.bounds),
    }
    (PACK / "南庭砖板与树位.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    print(json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

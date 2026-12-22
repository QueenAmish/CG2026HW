"""Sample the actual R17.1 mass rims and the signed public triangular ground."""

from collections import Counter
from functools import lru_cache
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import shape


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
FIELD = STAGE / "工作/精修/分栋查地/总装前通路复核"
FROZEN = STAGE.parent / "M3-核心区步行接合R09/冻结空间索引.json"
ASSEMBLY = STAGE / "实景精修/复核/装配记录/full.json"
MASS = HERE / "198体量保存网格.json"
ROAD_EDGE = STAGE / "道路/校道实景层次/校道硬边与局部退让.geojson"
OUTPUT = HERE / "198体量接地预审.json"

SOFT, HARD, WATER, EDGE, SITE = range(5)
KINDS = ("dry_ground", "hard_route", "water", "shore", "local_site_or_uncertain")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def semantic(key, material):
    text = (material or "").casefold()
    lower = key.casefold()
    if any(s in text for s in ("临水石", "湿脚", "护岸", "湖岸")) or any(s in lower for s in ("shore", "lake/arch-bridge-feet")):
        return EDGE
    lakes = (" · 园西湖 ·", " · 园东湖 ·", " · 松园湖 ·", " · 北湖 ·", "静水", "真实水面", "池水", "water", "江面", "倒影水面")
    if any(s in text for s in lakes) or lower.endswith(("/static-water", "/frontage-water", "/north-lake", "/north-water", "/river-water")):
        return WATER
    hard = ("车道", "步行硬地", "铺面", "铺装", "路面", "车行", "齐平石边", "步道", "板缝", "道路", "围栏基础", "梯段", "运动场", "广场", "asphalt", "flagstone")
    if key.startswith("CAMPUS/PAVE/") or any(s in text for s in hard):
        return HARD
    if any(s in text for s in ("草", "地表过渡", "earth", "soil", "bare")):
        return SOFT
    if key.startswith("CAMPUS/TERRAIN/"):
        return HARD if key.endswith("/1") else SOFT
    return SITE


class TriangleField:
    def __init__(self, triangles, values=None):
        self.tri = np.asarray(triangles, dtype=float)
        self.values = values
        vectors = self.tri[:, 1:] - self.tri[:, :1]
        determinant = np.linalg.det(vectors[:, :, :2])
        keep = np.abs(determinant) > 2.e-8
        self.tri = self.tri[keep]
        vectors = vectors[keep]
        if values is not None:
            self.values = np.asarray(values)[keep]
        self.slopes = np.linalg.solve(vectors[:, :, :2], vectors[:, :, 2, None])[..., 0]
        self.polygons = sh.polygons(self.tri[:, :, :2])
        self.index = sh.STRtree(self.polygons)

    def hit(self, xy, highest=True):
        found, indices = self.index.query(sh.points(xy), predicate="covered_by")
        z = self.tri[indices, 0, 2] + ((xy[found] - self.tri[indices, 0, :2])*self.slopes[indices]).sum(1)
        result = np.full(len(xy), np.nan)
        owner = np.full(len(xy), -1, dtype=int)
        order = np.argsort(z if highest else -z, kind="stable")
        result[found[order]], owner[found[order]] = z[order], indices[order]
        return result, owner


class PublicField:
    def __init__(self):
        self.table = load(FIELD / "场地索引.json")
        self.objects = self.table["objects"]
        self.bounds = np.asarray([[r["minimum"][:2], r["maximum"][:2]] for r in self.objects])
        self.checked = set()

    @lru_cache(maxsize=8)
    def tile(self, index):
        record = self.objects[index]
        path = FIELD / (record["file"] + ".npz")
        if index not in self.checked:
            with path.open("rb") as stream:
                assert file_digest(stream, "sha256").hexdigest() == record["sha"]
            self.checked.add(index)
        with np.load(path) as npz:
            tris, mat, code, face = (npz[k] for k in ("tri", "mat", "code", "face"))
        labels = np.array([semantic(record["key"], x) for x in record["slots"]])
        kinds = np.full(len(mat), semantic(record["key"], ""), dtype=np.int32)
        valid = (mat >= 0) & (mat < len(labels))
        kinds[valid] = labels[mat[valid]]
        return tris, np.column_stack((np.full(len(tris), index), mat, code, face, kinds)), tris[:, :, :2].min(1), tris[:, :, :2].max(1)

    def near(self, bounds):
        lo, hi = np.asarray(bounds).reshape((2, 2))
        ids = np.flatnonzero((self.bounds[:, 0] <= hi).all(1) & (self.bounds[:, 1] >= lo).all(1))
        chosen_triangles, chosen_data = [], []
        for idx in ids:
            trs, refs, mins, maxs = self.tile(int(idx))
            want = (mins <= hi).all(1) & (maxs >= lo).all(1)
            chosen_triangles.append(trs[want])
            chosen_data.append(refs[want])
        return TriangleField(np.concatenate(chosen_triangles) if chosen_triangles else np.empty((0,3,3)),
                             np.concatenate(chosen_data) if chosen_data else np.empty((0,5),dtype=np.int32))


def mass_rim(record):
    vertices = np.asarray(record["vertices_world"])
    triangles = np.array(record["triangles"], dtype=int)
    vec = vertices[triangles]
    below = np.cross(vec[:,1]-vec[:,0], vec[:,2]-vec[:,0])[:,2] < -1e-7
    base = TriangleField(vec[below])
    outline = sh.union_all(base.polygons)
    lower = triangles[below]
    edges = Counter(tuple(sorted((int(a), int(b)))) for face in lower for a, b in zip(face, np.roll(face, -1), strict=True))
    segments = [vertices[[a,b]] for (a,b), count in edges.items() if count == 1]
    return base, outline, segments


def rims(segments):
    coords, weight = [], []
    for a,b in segments:
        span = np.linalg.norm(b[:2]-a[:2])
        if span <= .007:
            continue
        n = max(1, int(np.ceil(span/.55)))
        coords.extend(a + ((np.arange(n)+.5)/n)[:,None] * (b-a))
        weight.extend([span/n]*n)
    return np.asarray(coords), np.asarray(weight)


def interior(outline, base):
    x0,y0,x1,y1 = outline.bounds
    step = max(1.65, np.sqrt(outline.area/450.))
    grid = np.meshgrid(np.arange(x0+.25,x1,step), np.arange(y0+.25,y1,step))
    xy = np.column_stack([axis.ravel() for axis in grid])
    xy = xy[sh.covered_by(sh.points(xy),outline)]
    gt, _ = base.hit(xy, False)
    return np.column_stack((xy, gt))[np.isfinite(gt)]


def extended_priority(center):
    x,y = center.x,center.y
    if y >= 300:
        return "北门与双湖"
    if x >= 300 and y >= -95:
        return "东区"
    if x >= 170 and y < -95:
        return "东南"
    if y < -100 and x >= -380:
        return "南部"
    if -130 < x < 300 and y > -100:
        return "主轴和中心"
    return "西侧及其他"


def make_report(row, public, maps):
    base, outline, segments = mass_rim(row)
    if outline.is_empty or not segments:
        return {"part_id": row["part_id"], "decision": "no_reliable_closed_bottom"}
    rim, weights = rims(segments)
    inner = interior(outline,base)
    coords = np.concatenate((rim, inner))
    limit = outline.buffer(.2).bounds
    field = public.near(limit)
    site_z, owners = field.hit(coords[:,:2])
    nearest = np.full((len(coords),5),-1,dtype=int)
    flags = owners >= 0
    nearest[flags] = field.values[owners[flags]]
    gap = coords[:,2] - site_z
    rim_delta = gap[:len(rim)]
    nm = len(rim)
    near_kind = nearest[:nm,4]
    masked = (near_kind == WATER) | (near_kind == EDGE) | (near_kind == HARD)
    gap_over = rim_delta > .085
    frozen = maps["outlines"].get(row["part_id"])
    dx = 1. if frozen is None else outline.symmetric_difference(frozen).area / outline.area
    route_core = maps["road_core"].intersection(outline)
    water_original = maps["water"].intersection(outline).area
    hard = KINDS[HARD]
    active_hits = Counter(KINDS[k] if k >= 0 else "no_surface" for k in nearest[:,4])
    detail = maps["detailed"]
    distance = float(outline.distance(detail))
    dry_gap_length = float(weights[gap_over & ~masked].sum())
    decision = "within_contact_band"
    unsafe_reason = []
    if water_original > .025 or active_hits[KINDS[WATER]]:
        unsafe_reason.append("water_intersection")
    if (route_core.area > .022 and active_hits[hard]) or route_core.area > .30:
        unsafe_reason.append("route_intersection")
    if float(weights[~np.isfinite(rim_delta)].sum()) > .35:
        unsafe_reason.append("public_surface_unconfirmed")
    if dx > .015:
        unsafe_reason.append("footprint_differs_from_frozen")
    if distance < .16:
        unsafe_reason.append("detailed_building_footprint_contact")
    if np.count_nonzero(rim_delta > .85) > 2:
        unsafe_reason.append("large_level_discrepancy")
    if unsafe_reason:
        decision = "hold_for_location_review"
    elif dry_gap_length > .70:
        decision = "dry_rim_relief_candidate"
    elif np.count_nonzero(rim_delta < -.26) >= max(3,nm*.09):
        decision = "public_above_old_foot_possible_burial"
    elif float(weights[gap_over & masked].sum()) > .35:
        decision = "gap_at_existing_hard_or_wet_edge_hold"
    risk = []
    for ix in np.argsort(np.nan_to_num(np.abs(rim_delta)))[:-9:-1]:
        if not np.isfinite(rim_delta[ix]):
            continue
        oi, slot, code, face, kind = nearest[ix]
        meta = public.objects[oi]
        risk.append({"world_xyz_mass": np.round(rim[ix],4).tolist(), "grade_z": round(float(site_z[ix]),4),
                     "delta_m": round(float(rim_delta[ix]),4), "surface": meta["key"], "npz": meta["file"]+".npz",
                     "face": int(face), "source_code": int(code), "kind": KINDS[kind]})
    return {"part_id":row["part_id"],"name": maps["names"].get(row["part_id"]) or row["name"],"osm_id":row["source_properties"].get("osm_id"),
            "mass_fingerprint":row["geometry_fingerprint"], "priority_area":extended_priority(outline.centroid),"mass_method":row["source_properties"].get("base_mode"),
            "height_status":row["source_properties"].get("height_display_method"), "footprint_area_m2":round(outline.area,5),"footprint_delta_fraction":round(dx,6),
            "center_world_xy":[round(outline.centroid.x,4),round(outline.centroid.y,4)],"bbox_world_xy":list(outline.bounds),
            "min_dist_detailed_footprint_m":round(distance,4),"road_core_intersection_m2":round(route_core.area,5),
            "original_water_intersection_m2":round(water_original,5),"active_surfaces":dict(active_hits),"rim_check_count":nm,
            "deepest_public_over_base_m":round(float(max(0., -np.nanmin(rim_delta))),4) if np.isfinite(rim_delta).any() else None,
            "highest_gap_m":round(float(max(0., np.nanmax(rim_delta))),4) if np.isfinite(rim_delta).any() else None,
            "dry_open_rim_estimate_m":round(dry_gap_length,4),"rim_unknown_m":round(float(weights[~np.isfinite(rim_delta)].sum()),4),
            "hard_or_wet_gap_rim_m":round(float(weights[gap_over & masked].sum()),4),"decision":decision,"hold_causes":unsafe_reason,
            "representative_world_hits":risk}


def main():
    surface = PublicField()
    current = load(MASS)
    assert surface.table["parent"] == current["source_sha256"]
    frozen = load(FROZEN)
    detail = {key for key in load(ASSEMBLY)["exteriors"]}
    outlines = {row["part_id"]:shape(row["shape"]) for row in frozen["mass_outlines"]}
    maps = {"outlines":outlines, "names":{r["part_id"]:r["name"] for r in frozen["mass_outlines"]},
            "detailed":sh.union_all([geom for key,geom in outlines.items() if key[-6:] in detail]),
            "road_core":sh.union_all([shape(r["geometry_local"]).buffer(.63, cap_style="flat") for r in frozen["roads"]]),
            "water":sh.union_all([shape(r["geometry_local"]) for r in frozen["water"]])}
    reports = [make_report(row,surface,maps) for row in current["objects"]]
    summary = dict(Counter(r["decision"] for r in reports))
    OUTPUT.write_text(json.dumps({"massing_source_sha256":current["source_sha256"],"terrain_source_sha256":surface.table["parent"],
                      "checked_masses":len(reports),"review_totals":summary,"inspected_field_libraries":len(surface.checked),
                      "evidence_limit":"actual saved render geometry and frozen geometry; not construction approval",
                      "statuses":reports},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(summary)
    for r in reports:
        if r["decision"]!="within_contact_band":
            print(r["part_id"][-6:],r.get("name"),r.get("priority_area"),r.get("highest_gap_m"),r.get("dry_open_rim_estimate_m"),r.get("hold_causes"))


if __name__ == "__main__":
    main()

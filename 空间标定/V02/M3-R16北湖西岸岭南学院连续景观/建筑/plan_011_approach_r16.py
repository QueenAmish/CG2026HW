"""Measure and restore the approved 011 stair approaches around the archived R05 cut."""

import json
from pathlib import Path
import sys

import numpy as np
import shapely as shp
from shapely.geometry import Point, Polygon, box, mapping, shape
from shapely.strtree import STRtree


HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent.parent / "M3-园北路北门滨江衔接R15"))
from plan_common import footprint, surface_cut, triangles


SCOPE = box(56., 440., 120., 495.)
PART = "SYSU-SC-DRAFT-PART-000011"
GTIN = HERE.parent.parent / "M3-核心区步行接合R09/接地网格/精修后连续地表.npz"
SOURCE = HERE / "000011_自带地表三角.npz"
DISPLAY = HERE / "000011_R09显示替件三角.npz"
APPROACH = {"east": ("entry-east-steps", "main-east-road-and-lobby", 8),
            "west": ("entry-west-steps", "rear-west-service-and-hall", 6)}
TRANSITIONS = {
    # Approved clear stair widths in local u. Crossfall continues into soft shoulders.
    # Local v points west. Rear edges arrive just under the corresponding bearing wall.
    "east": {"walk": (-4.26, 4.26), "toe": -17.0, "join": -22.2, "rear": -12.145,
             "widths": ((-22.2, 1.75), (-19.55, 2.25), (-17., 3.05), (-12.145, 3.05)),
             "outward": -1, "join_blend": 1.55, "floor": 7.08, "step_soffit": 6.54},
    "west": {"walk": (-3.18, -.22), "toe": 13.88, "join": 20.75, "rear": 12.145,
             "widths": ((12.145, 7.55), (13.88, 7.55), (16., 6.9), (18., 5.2), (20.75, 3.1)),
             "outward": 1, "join_blend": 1.55, "floor": 7.86, "step_soffit": 7.32},
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf8")


def load_native():
    with np.load(GTIN) as ds:
        v, f = ds["vertices"], ds["faces"]
        area = (v[:,0] > 54) & (v[:,0] < 125) & (v[:,1] > 436) & (v[:,1] < 499)
        local = np.any(area[f[:,:3]], axis=1)
        p = v[f[local,:3]].astype(np.float64)
        nonvertical = abs(np.cross(p[:,1] - p[:,0], p[:,2] - p[:,0])[:,2]) > 1.e-8
        return p[nonvertical], f[local,3][nonvertical], np.flatnonzero(local)[nonvertical]


def source(path):
    with np.load(path) as ds:
        return ds["vertices"][ds["faces"]], ds["original_polygon_index"]


class Heights:
    def __init__(self, xyz):
        self.xyz = xyz
        self.areas = shp.polygons(xyz[:,:,:2])
        self.tree = STRtree(self.areas)
        lhs = np.concatenate((xyz[:,:,:2], np.ones((len(xyz),3,1))), axis=-1)
        self.planes = np.linalg.solve(lhs, xyz[:,:,2:]).squeeze(-1)

    def sample(self, xy):
        xy = np.asarray(xy, np.float64)
        z = np.full(len(xy), -np.inf)
        i, j = self.tree.query(shp.points(xy), predicate="intersects")
        if len(i):
            dz = np.einsum("ij,ij->i", self.planes[j,:2], xy[i]) + self.planes[j,2]
            np.maximum.at(z, i, dz)
        z[~np.isfinite(z)] = np.nan
        return z


def parameters():
    reg = read(HERE / "完模输入验签.json")["000011"]
    original = HERE.parent.parent / reg["manifest_path"]
    cfg = read(original.with_name("证据校准.json"))
    return (read(original), np.asarray(cfg["stable_origin_xy_m"]),
            np.array((cfg["v_basis_world"], -np.asarray(cfg["u_basis_world"]))))


def physical_features(file):
    return read(HERE / file)["features"]


def optional_shapes(path):
    return [shape(f["geometry"]) for f in read(path)["features"]] if path.is_file() else []


def public_footprint(native, codes):
    road = HERE.parent / "道路"
    # Keep the exact accepted stones, their bedding patches and the active west axis strips.
    active = optional_shapes(road / "R16道路独占补片.geojson")
    # The branches herein only cross the building's 152/153 approaches.
    # Protect the occupied public axis and other saved physical roadway assets by projection.
    codes_public = (2, 9, 144)
    active.append(footprint(native[np.isin(codes, codes_public)], SCOPE))
    pkg = read(road / "道路实体装配与控制.json")["objects"]
    with np.load(road / "道路首轮实体R16.npz") as npz:
        for group in pkg.values():
            for r in group:
                tag = r["prefix"]
                xyz = npz[tag + "_v"][npz[tag + "_f"]]
                active.append(footprint(xyz, SCOPE))
    return shp.union_all(active, grid_size=1.e-6)


def section_data():
    cfg, origin, axes = parameters()
    native, codes, n_faces = load_native()
    original, o_faces = source(SOURCE)
    prior, p_faces = source(DISPLAY)
    old_z, src_z = Heights(native), Heights(original)
    shapes = {f["properties"]["source_component"]: shape(f["geometry"])
              for f in physical_features("室外接地保留域.geojson") if f["properties"]["part_id"] == PART}
    rooms = shp.union_all([shape(f["geometry"]) for f in physical_features("室内地表保护域.geojson")
                           if f["properties"]["part_id"] == PART])
    roads = public_footprint(native, codes)
    return cfg, origin, axes, native, n_faces, original, o_faces, prior, old_z, src_z, shapes, rooms, roads


def diagnose():
    cfg, origin, axes, _, _, _, _, _, bed, approved, stairs, rooms, roads = section_data()
    native, codes, _ = load_native()
    hard = shp.polygons(native[:,:,:2])
    k = STRtree(hard)
    for name, (key, route, count) in APPROACH.items():
        path = next(p["points"] for p in cfg["paths"] if p["id"] == route)
        base = np.asarray(path[:count])
        stations = (base[:,:2] - origin) @ axes.T
        stair = (shp.get_coordinates(stairs[key]) - origin) @ axes.T
        print(name, "stair local range", stair.min(0), stair.max(0), flush=True)
        for uv, xyz, a, b, road in zip(stations, base, approved.sample(base[:,:2]), bed.sample(base[:,:2]),
                                       shp.intersects(roads, shp.points(base[:,:2])), strict=True):
            print(" path",np.round(uv,3),np.round(xyz,4),"source",round(a,4),"native",round(b,4),
                  "public",bool(road),"code",list(codes[k.query(Point(*xyz[:2]),predicate="intersects")]))
        for along in np.linspace(stations[0,1], stations[-1,1], 9):
            sample = np.column_stack((np.arange(-11., 11.1, 1.), np.repeat(along,23)))
            wxy = sample @ axes + origin
            diff = approved.sample(wxy) - bed.sample(wxy)
            print(" section",round(along,3), np.round(diff,2), "public",
                  sample[shp.intersects(roads,shp.points(wxy)),0].tolist())


def smooth(value):
    t = np.clip(value, 0., 1.)
    return t * t * (3. - 2. * t)


def region(shape_spec, origin, axes):
    u0, u1 = shape_spec["walk"]
    boundary = shape_spec["widths"]
    loop = [(u0 - width, v) for v, width in boundary]
    loop.extend((u1 + width, v) for v, width in reversed(boundary))
    return Polygon(np.asarray(loop) @ axes + origin)


def surface_triangles(boundary, old_xyz, parents):
    clipped, source = surface_cut(old_xyz, parents, boundary)
    results, transformed = [], []
    for tri, index in zip(clipped[:,:,:2], source, strict=True):
        # Subdivide each receiving triangle without moving either its boundary or its old survey vertices.
        face = Polygon(tri)
        left, bottom, right, top = face.bounds
        for i in np.arange(np.floor(left / .48) * .48, right, .48):
            for j in np.arange(np.floor(bottom / .48) * .48, top, .48):
                pieces = list(triangles(face.intersection(box(i, j, i + .48, j + .48))))
                results.extend(pieces)
                transformed.extend([index] * len(pieces))
    return np.asarray(results), np.asarray(transformed, np.int32)


def revised_points(xy, origin, axes, spec, native, source_z, fixed):
    raw = native.sample(xy)
    if np.isnan(raw).any():
        # Mesh clipping may put float64 vertices a few nanometres beyond a raw face.
        for i in np.flatnonzero(np.isnan(raw)):
            p = Point(*xy[i])
            j = native.tree.nearest(p)
            raw[i] = xy[i] @ native.planes[j,:2] + native.planes[j,2]
    local = (xy - origin) @ axes.T
    u, v = local.T
    lo, hi = spec["walk"]
    v_stops, widths = np.asarray(spec["widths"]).T
    half_width = np.interp(v, v_stops, widths)
    side = np.maximum(np.maximum(lo - u, u - hi), 0.)
    fraction = 1. - smooth(side / half_width)
    fraction *= smooth((spec["join"] - v) * spec["outward"] / spec["join_blend"])
    if not fixed.is_empty:
        distance = shp.distance(fixed, shp.points(xy))
        fraction *= smooth(distance / .45)
    authored = source_z.sample(xy)
    under_step = (v - spec["toe"]) * spec["outward"] <= 0.
    base_line = local.copy()
    base_line[:,1] = spec["toe"] + .026 * spec["outward"]
    toe_surface = source_z.sample(base_line @ axes + origin)
    cap = np.where(np.isfinite(toe_surface), toe_surface, spec["floor"])
    substitute = np.maximum(cap, spec["step_soffit"] + .025)
    # Original site mesh deliberately had holes under the separate stair solids.
    # Continue the actual forecourt grade through those holes below the lowest tread.
    authored = np.where(np.isfinite(authored), authored, np.where(under_step, substitute, raw))
    adjusted = raw + fraction * (authored - raw)
    # A broad support band lies beneath the separate stone solid. Firmly couple to its true
    # flat underside while leaving the lowest step visible across the full stair width.
    beyond_toe = (v - spec["toe"]) * spec["outward"]
    bearing = (1. - smooth((side - .29) / .57)) * (1. - smooth((beyond_toe - .16) / .61))
    base = np.clip(adjusted, spec["step_soffit"] + .11, spec["floor"] + .055)
    return adjusted + bearing * (base - adjusted), raw, fraction


def fin(value):
    return float(value) if np.isfinite(value) else None


def rebuild():
    (cfg, origin, axes, native, native_ids, original, source_ids, old_revision, base, approved,
     stair_shapes, rooms, roads) = section_data()
    historic = footprint(old_revision)
    constrained = shp.union_all([rooms, roads, historic], grid_size=1.e-6)
    actual_repair, checks = [], {}
    for side, (stair, route, count) in APPROACH.items():
        spec = TRANSITIONS[side]
        full = region(spec, origin, axes)
        active = shp.difference(full, constrained, grid_size=1.e-6)
        if active.is_empty:
            raise ValueError(f"The {side} historic stair has no independent actual restoring area")
        xy, parent_indices = surface_triangles(active, native, native_ids)
        h, native_h, blend = revised_points(xy.reshape(-1,2), origin, axes, spec, base, approved,
                                            shp.union_all((roads, historic), grid_size=1.e-6))
        tri = np.dstack((xy, h.reshape(-1,3)))
        geometry = footprint(tri)
        core_overlay = geometry.intersection(roads).area
        if core_overlay > .001 or geometry.intersection(rooms).area > .001:
            raise ValueError(f"{side} grading conflicts with kept paving or indoor protection")
        # Reference exact original polygon IDs wherever a triangle centroid has a source counterpart.
        center = np.mean(xy, axis=1)
        point_idx, hits = approved.tree.query(shp.points(center), predicate="intersects")
        source_faces = np.full(len(tri), -1, np.int32)
        source_faces[point_idx] = source_ids[hits]
        local = (center - origin) @ axes.T
        u0, u1 = spec["walk"]
        toeward = (local[:,1] - spec["toe"]) * spec["outward"]
        on_walk = (local[:,0] >= u0) & (local[:,0] <= u1) & (toeward > 0.)
        data = f"011_{side}_入口承托.npz"
        np.savez_compressed(HERE / data, triangles=tri, original_polygon_index=source_faces,
                            native_source_face=parent_indices, walk_surface=on_walk,
                            original_base_z=native_h.reshape(-1,3), original_grade_weight=blend.reshape(-1,3))
        stable_id = f"R16/BUILDING/000011/ENTRY/SUPPORT-{side.upper()}"
        props = {"part_id": PART, "source_component": "site-ground", "component_id": stable_id, "npz": data,
                 "direction": side, "projection_area_m2": geometry.area,
                 "source_mesh": SOURCE.name, "source_stair": stair,
                 "description": "archived walking grade kept at the stair, blending to actual R09 grade across the sides",
                 "evidence_state": "inferred", "source_plane_state": "documented"}
        actual_repair.append({"type":"Feature", "properties":props,
                              "geometry":mapping(shp.orient_polygons(geometry))})
        new = Heights(tri)
        coords = np.asarray(next(p["points"] for p in cfg["paths"] if p["id"] == route)[:count])
        target = new.sample(coords[:,:2])
        approved_h = approved.sample(coords[:,:2])
        previous = base.sample(coords[:,:2])
        check = [{"station": n, "xy_m": p[:2].tolist(), "authored_route_z": float(p[2]),
                  "source_mesh_z": fin(old), "R09_current_before_z": fin(raw), "repair_z": fin(z)}
                 for n, (p, old, raw, z) in enumerate(zip(coords, approved_h, previous, target, strict=True), start=1)]
        v_seed = np.linspace(spec["toe"] + spec["outward"] * .025, spec["join"], 190)
        u_seed = np.repeat(np.mean(spec["walk"]), len(v_seed))
        axis = np.column_stack((u_seed, v_seed)) @ axes + origin
        h_trace = new.sample(axis)
        raw_trace = base.sample(axis)
        h_trace = np.where(np.isfinite(h_trace), h_trace, raw_trace)
        contact_gap = abs(np.diff(h_trace))
        ready = geometry.intersection(stair_shapes[stair]).area
        check_view = {"repair_id": stable_id, "direction": side, "stairs": stair, "local_domain": spec,
                      "bounds_xy_m": geometry.bounds, "projected_area_m2": geometry.area,
                      "protected_road_overlap_m2": core_overlay, "true_stair_contact_area_m2": ready,
                      "difference_from_unrevised_r09_range_m": [float((h-native_h).min()), float((h-native_h).max())],
                      "raster_surface_triangle_count": len(tri), "source_planes_available": int((source_faces>=0).sum()),
                      "max_centerline_slope_ratio": float((contact_gap / abs(v_seed[1] - v_seed[0])).max()),
                      "verified_station_samples": check}
        checks[side] = check_view
        print(side, geometry.area, geometry.bounds, "stair contact area", ready, "max centerline link grade",
              check_view["max_centerline_slope_ratio"], "before/after", [(s["R09_current_before_z"],s["repair_z"]) for s in check], flush=True)
    write("011入口承托投影.geojson", {"type":"FeatureCollection", "crs":{"type":"name","properties":{"name":"V01 local metres"}},
                                     "features":actual_repair})
    write("011入口承托几何与断面.json", {"part_id":PART,"scope":"saved geometry for analysis, approved 011 grades central",
                                     "source_r09_tin": GTIN.name, "repair": checks})
    sandbox = box(59., 453., 112., 482.)
    repair_footprint = shp.union_all([shape(f["geometry"]) for f in actual_repair], grid_size=1.e-6)
    bare = sandbox.difference(historic)
    raw_before, _ = surface_cut(native, native_ids, bare)
    raw_after, _ = surface_cut(native, native_ids, bare.difference(repair_footprint))
    np.savez_compressed(HERE / "取证暂存/011入口实射母地.npz", prior=raw_before, cut=raw_after,
                        origin=origin, axes=axes)


if __name__ == "__main__":
    if "--diagnose" in sys.argv:
        diagnose()
    else:
        rebuild()

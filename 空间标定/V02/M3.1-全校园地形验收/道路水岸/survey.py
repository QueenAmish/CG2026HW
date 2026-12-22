"""Screen the frozen campus network against the R06 display surface."""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import file_digest
import json
from math import ceil
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box, shape


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R06 = V02 / "M3-入口与场地精修R06"
R05 = V02 / "M3-中轴景观道精修R05"
R04 = V02 / "M3-全校园环境精修"
R07 = V02 / "M3-北门广场精修R07"
INTEGRATION = V02 / "M3-全校园环境集成"
M2 = V02 / "M2-全校园体量"

TIN = R06 / "精修后连续地表.npz"
FROZEN = R05 / "冻结空间索引.json"
FEATURES = INTEGRATION / "全校园空间要素.json"
ENTRIES = R06 / "入口装配数据.json.gz"
SITES = R07 / "R06场地保存网格.json.gz"
TILE = 250.0
WATER_MATERIALS = (3, 129, 141)
ROAD_GRADES = {"footway": .18, "pedestrian": .16, "service": .15, "residential": .15}
ROAD_CROSSFALL = .13
SURFACE_SPREAD = .03
BOUNDARY_JUMP = .03


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as handle:
        return json.load(handle)


def write_gzip(path, value):
    content = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    path.write_bytes(gzip.compress(content.encode("utf-8"), compresslevel=7, mtime=0))


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def to_json(value, places=5):
    if not np.isfinite(value):
        return None
    return round(float(value), places)


def line_parts(geometry):
    if geometry.geom_type in ("LineString", "LinearRing") and geometry.length > 0:
        yield geometry
    else:
        for part in getattr(geometry, "geoms", ()):
            yield from line_parts(part)


def polygon_parts(geometry):
    if geometry.geom_type == "Polygon" and not geometry.is_empty:
        yield geometry
    else:
        for part in getattr(geometry, "geoms", ()):
            yield from polygon_parts(part)


class MeshProbe:
    def __init__(self, vertices, faces):
        coords = np.asarray(vertices, dtype=float)[np.asarray(faces, dtype=int)[:, :3]]
        d = coords[:, 1:] - coords[:, :1]
        det = d[:, 0, 0] * d[:, 1, 1] - d[:, 0, 1] * d[:, 1, 0]
        valid = np.abs(det) > 1.e-10
        self.anchors = coords[valid, 0]
        self.edges = d[valid]
        self.det = det[valid]
        self.material = np.asarray(faces, dtype=int)[valid, 3]
        self.indices = np.flatnonzero(valid)
        self.geometry = sh.polygons(coords[valid, :, :2])
        self.tree = sh.STRtree(self.geometry)

    def matches(self, xy):
        probe, tri = self.tree.query(sh.points(xy), predicate="intersects")
        if not len(probe):
            return probe, tri, np.empty(0, dtype=float)
        edge_a, edge_b = self.edges[tri].transpose(1, 0, 2)
        anchor = self.anchors[tri]
        x, y = (xy[probe] - anchor[:, :2]).T
        a = (x * edge_b[:, 1] - y * edge_b[:, 0]) / self.det[tri]
        b = (edge_a[:, 0] * y - edge_a[:, 1] * x) / self.det[tri]
        return probe, tri, anchor[:, 2] + a * edge_a[:, 2] + b * edge_b[:, 2]

    def top(self, xy):
        points, _, z = self.matches(xy)
        result = np.full(len(xy), -np.inf)
        np.maximum.at(result, points, z)
        return result


class TiledTin:
    def __init__(self, path):
        with np.load(path) as data:
            self.vertices, self.faces = data["vertices"], data["faces"]
        corners = self.vertices[self.faces[:, :3], :2]
        centers = corners.mean(axis=1)
        tiles, index, counts = np.unique(np.floor(centers / TILE).astype(int), axis=0,
                                         return_inverse=True, return_counts=True)
        sort = index.argsort(kind="stable")
        self.groups = {}
        self.bounds = {}
        tile_keys = [tuple(map(int, tile)) for tile in tiles]
        for key, selected in zip(tile_keys, np.split(sort, np.cumsum(counts)[:-1]), strict=True):
            self.groups[key] = selected
            corners_tile = corners[selected]
            self.bounds[key] = (*corners_tile.min(axis=(0, 1)), *corners_tile.max(axis=(0, 1)))

    def sample(self, xy, full=False):
        xy = np.asarray(xy, dtype=float)
        n = len(xy)
        hi, lo = np.full(n, -np.inf), np.full(n, np.inf)
        wet, dry = np.full(n, -np.inf), np.full(n, -np.inf)
        material = np.full(n, -1, dtype=int)
        hits, tile_hits = np.zeros(n, dtype=int), np.zeros(n, dtype=int)
        for key, idx in self.groups.items():
            west, south, east, north = self.bounds[key]
            select = np.flatnonzero((xy[:, 0] >= west) & (xy[:, 0] <= east) &
                                    (xy[:, 1] >= south) & (xy[:, 1] <= north))
            if not len(select):
                continue
            mesh = MeshProbe(self.vertices, self.faces[idx])
            p, f, z = mesh.matches(xy[select])
            u = select[p]
            tile_hits[np.unique(u)] += 1
            np.add.at(hits, u, 1)
            np.maximum.at(hi, u, z)
            np.minimum.at(lo, u, z)
            top = z == hi[u]
            material[u[top]] = mesh.material[f[top]]
            if full:
                on_water = np.isin(mesh.material[f], WATER_MATERIALS)
                np.maximum.at(wet, u[on_water], z[on_water])
                np.maximum.at(dry, u[~on_water], z[~on_water])
        spread = np.full(n, np.nan)
        good = hits > 0
        spread[good] = hi[good] - lo[good]
        hi[~good] = np.nan
        wet[~np.isfinite(wet)], dry[~np.isfinite(dry)] = np.nan, np.nan
        return {"z": hi, "z_spread": spread, "hits": hits, "material": material,
                "tiles": tile_hits, "water_z": wet, "dry_z": dry}


class Probes:
    def __init__(self):
        self.groups = {}
        self.length = 0

    def add(self, key, values):
        xy = np.asarray(values, dtype=float).reshape((-1, 2))
        part = slice(self.length, self.length + len(xy))
        self.groups[key] = (part, xy)
        self.length += len(xy)

    def run(self, tin):
        xy = np.concatenate([coords for _, coords in self.groups.values()])
        sample = tin.sample(xy, full=True)
        return {k: {"xy": coords, **{f: x[part] for f, x in sample.items()}}
                for k, (part, coords) in self.groups.items()}


def width_at(row, point, nominal, axis):
    tags = row["source_tags"]
    for region, width in axis.get(row["osm_id"], ()):
        if region.buffer(.05).covers(point):
            return width, "r05_display_width"
    for update in row["changed_segments"]:
        if update["area"].buffer(.05).covers(point):
            return update["width_m"], update["width_status"]
    try:
        width = float(str(tags.get("width")).strip().removesuffix("m"))
    except ValueError:
        width = nominal.get(tags.get("highway"), 3.5)
        return width, "nominal_screen_width"
    return width, "osm_width_tag"


def road_samples(probes, frozen, info, nominal, axis):
    roads = {r["osm_id"]: shape(r["geometry_local"]) for r in frozen["roads"]}
    plus = {}
    for source in info["roads"]:
        key = source["osm_id"]
        row = {**source, "changed_segments": [{**u, "area": shape(u["shape"])}
                                               for u in source["changed_segments"]]}
        parts = []
        for index, line in enumerate(line_parts(roads[key])):
            count = 1 + max(2, ceil(line.length))
            span = np.linspace(0, line.length, count)
            points = [line.interpolate(s) for s in span]
            centers = sh.get_coordinates(points)
            tangents = (sh.get_coordinates(sh.line_interpolate_point(line, np.minimum(span + .25, line.length))) -
                        sh.get_coordinates(sh.line_interpolate_point(line, np.maximum(span - .25, 0))))
            normals = tangents[:, ::-1] * np.array([-1., 1.])
            normals /= np.linalg.norm(normals, axis=1)[:, None]
            widths, statuses = zip(*(width_at(row, p, nominal, axis) for p in points), strict=True)
            offset = normals * np.asarray(widths)[:, None] * .38
            pkey = ("road", key, index)
            probes.add(pkey, np.stack([centers, centers + offset, centers - offset], axis=1))
            parts.append((pkey, span, np.asarray(widths), statuses))
        plus[key] = (row, parts)
    return roads, plus


def endpoint_xy(line):
    return [(float(x), float(y)) for x, y in line.coords]


def junction_samples(probes, roads, info):
    route = {r["osm_id"]: r["treatment"] for r in info["roads"]}
    ign = {"polygon_boundary_reference", "underground_reference"}
    nodes = defaultdict(set)
    entries = defaultdict(list)
    for key, line in roads.items():
        if route[key] in ign:
            continue
        for part in line_parts(line):
            for i, xy in enumerate(endpoint_xy(part)):
                token = tuple(round(x, 4) for x in xy)
                nodes[token].add(key)
                entries[token].append((key, part, i, xy))
    checks = []
    distances = np.array([.04, .10, .30, 1.0, 2.0])
    for node in sorted(k for k, ids in nodes.items() if len(ids) > 1):
        directions = []
        xy = np.array(entries[node][0][3])
        for road, line, index, _ in entries[node]:
            coords = endpoint_xy(line)
            for j in (index - 1, index + 1):
                if not 0 <= j < len(coords):
                    continue
                direction = np.array(coords[j]) - xy
                length = np.linalg.norm(direction)
                if length >= .24:
                    directions.append((road, xy + np.minimum(distances, .85 * length)[:, None] * direction / length))
        tag = ("junction", node)
        probes.add(tag, [xy, *[p for _, run in directions for p in run]])
        checks.append({"tag": tag, "routes": sorted(nodes[node]), "xy": list(xy),
                       "arms": [key for key, _ in directions], "mode": [route[k] for k in sorted(nodes[node])]})
    return checks


def tile_samples(probes, tin, scope):
    tile_counts = {}
    for (i, j), ids in tin.groups.items():
        region = sh.intersection(scope, box(TILE*i, TILE*j, TILE*(i+1), TILE*(j+1)))
        grid = np.arange(6.25, TILE, 12.5)
        x, y = np.meshgrid(grid + TILE*i, grid + TILE*j)
        xy = np.column_stack([x.ravel(), y.ravel()])
        xy = xy[sh.contains_xy(region, xy[:, 0], xy[:, 1])]
        if not len(xy) and not region.is_empty:
            xy = sh.get_coordinates(region.representative_point())
        key = ("tile", i, j)
        if len(xy):
            probes.add(key, xy)
        tile_counts[key] = (len(ids), region.area, len(xy))
    seams = []
    for i, j in sorted(tin.groups):
        for axis in (0, 1):
            other = (i + (axis == 0), j + (axis == 1))
            if other not in tin.groups:
                continue
            if axis == 0:
                segment = [(TILE*(i+1), TILE*j), (TILE*(i+1), TILE*(j+1))]
            else:
                segment = [(TILE*i, TILE*(j+1)), (TILE*(i+1), TILE*(j+1))]
            region = LineString(segment).intersection(scope.buffer(-.25))
            areas = list(line_parts(region))
            if not areas:
                continue
            pts = [c for line in areas for c in sh.get_coordinates(sh.line_interpolate_point(
                line, np.linspace(.01, line.length - .01, max(2, ceil(line.length / 2.0)))))]
            offsets = np.zeros((5, 2))
            offsets[:, axis] = [-.10, -.04, 0, .04, .10]
            tag = ("seam", i, j, axis)
            probes.add(tag, np.asarray(pts)[:, None, :] + offsets)
            seams.append((tag, [i, j], list(other)))
    return tile_counts, seams


def water_samples(probes, frozen, info, latest):
    water_reference = {w["osm_id"]: shape(w["geometry_local"]) for w in frozen["water"]}
    revised = {r["id"]: r for r in latest["lakes"]}
    regions = []
    for row in info["water"]:
        key = row["id"]
        source = revised.get(key, row)
        wet = shape(source["water_outline_display"]) if "water_outline_display" in source else water_reference[key]
        regular = "water_outline_display" in source
        if not regular:
            wet = wet.buffer(-1.15)
        a,b,c,d = wet.bounds
        x,y = np.meshgrid(np.arange(a+.9,c,1.7), np.arange(b+.9,d,1.7))
        xy = np.column_stack([x.ravel(),y.ravel()])
        xy = xy[sh.contains_xy(wet, xy[:, 0], xy[:, 1])]
        interior = ("water", key)
        probes.add(interior, xy)
        slices = []
        for polygon in polygon_parts(wet):
            for ring in (polygon.exterior, *polygon.interiors):
                span = np.linspace(0, ring.length, max(10, ceil(ring.length/1.5)), endpoint=False)
                center = sh.get_coordinates(sh.line_interpolate_point(ring, span))
                dxy = (sh.get_coordinates(sh.line_interpolate_point(ring, (span+.12) % ring.length)) -
                       sh.get_coordinates(sh.line_interpolate_point(ring, (span-.12) % ring.length)))
                normal = dxy[:, ::-1] * np.array([-1., 1.])
                normal /= np.linalg.norm(normal, axis=1)[:, None]
                test = center + normal * .025
                normal[sh.contains_xy(wet, test[:, 0], test[:, 1])] *= -1
                slices.extend(center[:, None, :] + normal[:, None, :] *
                              np.array([-.20, -.05, 0., .05, .25, .75])[None, :, None])
        shore = ("shore", key)
        probes.add(shore, slices)
        regions.append((row, interior, shore, regular, wet))
    return regions


def array_rows(values, labels=None):
    rows = [[to_json(v) for v in row] for row in values]
    return [dict(zip(labels, row, strict=True)) for row in rows] if labels else rows


def max_value(array):
    finite = np.asarray(array)[np.isfinite(array)]
    return float(np.max(finite)) if len(finite) else None


def compare_roads(result, sources, scope, outlines, water):
    comparison = []
    for key, (row, parts) in sources.items():
        treatment = row["treatment"]
        use_tin = treatment in {"road_finish_updated_from_documented_context", "existing_grade_display_surface"}
        scans = []
        for _, (pkey, span, width, statuses) in enumerate(parts):
            r = result[pkey]
            x, y = r["xy"].reshape((-1, 3, 2))[:,0].T
            xy = np.column_stack([x,y])
            zs, materials = r["z"].reshape((-1,3)), r["material"].reshape((-1,3))
            covers = sh.intersects_xy(scope,x,y)
            building = sh.contains_xy(outlines,x,y)
            wet = sh.contains_xy(water,x,y)
            ground = covers & ~building & ~wet & use_tin
            grade = np.diff(zs[:,0]) / np.diff(span)
            cross = (zs[:,1]-zs[:,2]) / (width * .76)
            valid_seg = ground[1:] & ground[:-1]
            steep = valid_seg & (np.abs(grade) > ROAD_GRADES.get(row["source_tags"].get("highway"), .18))
            high_x = ground & (np.abs(cross) > ROAD_CROSSFALL)
            gaps = ground & ~np.isfinite(zs[:,0])
            stacked = ground & (r["z_spread"].reshape((-1,3))[:,0] > SURFACE_SPREAD)
            scans.append({"station_count": len(span), "in_scope": int(sum(covers)),
                          "filtered_footprint": int(sum(covers & building)),
                          "filtered_water": int(sum(covers & ~building & wet)),
                          "grade_probes": int(sum(ground & np.isfinite(zs[:,0]))),
                          "center_gap_count": int(sum(gaps)), "center_stacked_count": int(sum(stacked)),
                          "grade_alert_count": int(sum(steep)), "crossfall_alert_count": int(sum(high_x)),
                          "maximum_abs_grade": max_value(np.where(valid_seg, np.abs(grade), np.nan)),
                          "maximum_abs_crossfall": max_value(np.where(ground, np.abs(cross), np.nan)),
                          "station_fields": ["s_m","x","y","z_center","z_left","z_right",
                                             "material_center","material_left","material_right","width_m",
                                             "on_grade_screen","crossfall","signed_grade_to_next"],
                          "stations": array_rows(np.column_stack([span, xy, zs, materials, width, ground, cross,
                                                                  np.r_[grade,np.nan]])),
                          "width_sources": dict(Counter(statuses)),
                          "center_gaps_xy": xy[gaps].round(5).tolist(),
                          "center_stacks_xy": xy[stacked].round(5).tolist(),
                          "first_grade_alert_station_m": span[:-1][steep].round(3).tolist(),
                          "crossfall_alert_station_m": span[high_x].round(3).tolist()})
        comparison.append({"id":key,"name":row["name"],"highway":row["source_tags"].get("highway"),
                           "mode":treatment,"source_tags":row["source_tags"],"paths":scans})
    return comparison


def compare_junctions(result, checks):
    rows = []
    for ref in checks:
        r = result[ref["tag"]]
        z = r["z"][0]
        profile = r["z"][1:].reshape((-1,5))
        difference = (profile[:,0] - z) - (profile[:,1] - profile[:,0]) * (.04/.06)
        special = any(mode not in {"road_finish_updated_from_documented_context", "existing_grade_display_surface"}
                      for mode in ref["mode"])
        rows.append({k:v for k,v in ref.items() if k != "tag"} | {
            "special_structure":special,"center_z":to_json(z),"arm_z":array_rows(profile),
            "max_extrapolated_jump_m":max_value(abs(difference)),
            "missing_center_or_inner_arm":bool(not np.isfinite(z) or (~np.isfinite(profile[:,:2])).any()),
            "jump_above_screen":bool(np.any(abs(difference)>BOUNDARY_JUMP))})
    return rows


def compare_tiles(result, tiles, seams):
    records = []
    for key, (nface, area, count) in tiles.items():
        r = result.get(key)
        gap = r["hits"] == 0 if r is not None else np.empty(0,dtype=bool)
        stacked = r["z_spread"] > SURFACE_SPREAD if r is not None else np.empty(0,dtype=bool)
        records.append({"tile":list(key[1:]),"faces":nface,"inside_scope_m2":round(area,3),
                        "probes":count,"gaps":int(sum(gap)),"stacked":int(sum(stacked)),
                        "gap_xy":r["xy"][gap].tolist() if r is not None else [],
                        "stacked_xy":r["xy"][stacked].tolist() if r is not None else []})
    lines = []
    for key, a, b in seams:
        r = result[key]
        xy,z = r["xy"].reshape((-1,5,2)), r["z"].reshape((-1,5))
        zl = z[:,1] + (z[:,1]-z[:,0])*(.04/.06)
        zr = z[:,3] + (z[:,3]-z[:,4])*(.04/.06)
        jump = abs(zl-zr)
        flags = (~np.isfinite(z)).any(axis=1) | (jump > BOUNDARY_JUMP)
        lines.append({"tiles":[a,b],"transects":len(z),"max_extrapolated_jump_m":max_value(jump),
                      "flags":[{"xy":xy[i,2].round(5).tolist(),"z":array_rows([z[i]])[0],
                                "jump_m":to_json(jump[i])} for i in np.flatnonzero(flags)]})
    return records, lines


def compare_water(result, regions):
    records = []
    for row, inside, shore, regular, wet in regions:
        r, q = result[inside], result[shore]
        xy = q["xy"].reshape((-1,6,2))
        z, wz, dz = (q[key].reshape((-1,6)) for key in ("z","water_z","dry_z"))
        level = row["display_z_m"]
        supported = np.isfinite(r["water_z"])
        err = abs(r["water_z"]-level)
        dry_cover = r["dry_z"] > r["water_z"] + .03
        shore_flags = (dz[:,3] < level-.03) | (dz[:,3] > level+.08) | (~np.isfinite(wz[:,1])) | (~np.isfinite(dz[:,4]))
        records.append({"id":row["id"],"name":row["name"],"mode":row["mode"],"water_level_m":level,
                        "outline_role":"display_water_limit" if regular else "frozen_outline_minus_1_15_m_reference",
                        "probe_area_m2":round(wet.area,3),"interior_probes":len(r["xy"]),
                        "water_material_hits":int(sum(supported)),"dry_cover_over_water_count":int(sum(dry_cover)),
                        "max_water_level_error_m":max_value(err),
                        "no_water_xy":r["xy"][~supported].round(5).tolist(),
                        "dry_cover_xy":r["xy"][dry_cover].round(5).tolist(),"shore_transects":len(xy),
                        "shore_flags_count":int(sum(shore_flags)) if regular else None,
                        "shore_fields":["x","y","z_wet_20cm","z_wet_5cm","z_edge","z_dry_5cm",
                                        "z_dry_25cm","z_dry_75cm","base_water_z_wet_5cm","base_dry_z_dry_5cm"],
                        "shore_profiles":array_rows(np.column_stack([xy[:,2],z,wz[:,1],dz[:,3]])),
                        "shore_flag_indices":np.flatnonzero(shore_flags).tolist() if regular else []})
    return records


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--terrain",type=Path,default=TIN,help="TIN input in R06 NPZ shape")
    cli.add_argument("--output",type=Path,default=HERE/"道路水岸量化筛查.json.gz")
    args=cli.parse_args()
    frozen, info, lake_prior = read(FROZEN), read(FEATURES), read(R04/"精修几何指标.json")
    scope = shape(frozen["terrain_clip_local_xy"])
    outlines = sh.union_all([shape(row["shape"]) for row in frozen["mass_outlines"]])
    water = sh.union_all([shape(row["geometry_local"]) for row in frozen["water"]])
    nominal = read(M2/"体量参数.json")["nominal_road_widths_m"]
    tin = TiledTin(args.terrain)
    probes = Probes()
    axis = defaultdict(list)
    axis_record = read(R05/"中轴接地与通行记录.json")
    for item in axis_record["treated_junctions"]:
        axis[item["osm_id"]].append((shape(item["apron_local"]), item["width_m"]))
    roads, road_source = road_samples(probes,frozen,info,nominal,axis)
    junctions = junction_samples(probes,roads,info)
    tiles, seams = tile_samples(probes,tin,scope)
    water_sections = water_samples(probes,frozen,info,lake_prior)
    print(f"TIN {len(tin.faces):,} faces, {len(tin.groups)} tiles, {probes.length:,} coordinate probes", flush=True)
    result = probes.run(tin)
    tile_data, boundaries = compare_tiles(result,tiles,seams)
    report = {"sources":[{"file":p.relative_to(V02).as_posix() if p.is_relative_to(V02) else p.name,
                           "sha256":digest(p)} for p in [args.terrain,FROZEN,FEATURES,ENTRIES,
                                                        R04/"精修几何指标.json",R05/"中轴接地与通行记录.json"]],
              "coordinate_contract":info["contract"],"input_faces":len(tin.faces),
              "input_vertices":len(tin.vertices),"probes":probes.length,
              "screen_thresholds":{"abs_grade_fraction_by_highway":ROAD_GRADES,"abs_crossfall_fraction":ROAD_CROSSFALL,
                                   "same_xy_surface_spread_m":SURFACE_SPREAD,"extrapolated_seam_jump_m":BOUNDARY_JUMP},
              "roads":compare_roads(result,road_source,scope,outlines,water),
              "shared_osm_node_junctions":compare_junctions(result,junctions),"tile_coverage":tile_data,
              "tile_boundaries":boundaries,"water_bodies":compare_water(result,water_sections)}
    write_gzip(args.output,report)
    print("SAVED",args.output,flush=True)


if __name__ == "__main__":
    main()

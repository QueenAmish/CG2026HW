"""Refit the display surface along four surveyed-in-plan campus walkway sections."""

from functools import lru_cache
from math import ceil, floor
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import shapely as sh
from shapely.geometry import GeometryCollection, LineString, Point, Polygon, box, mapping, shape
from shapely.ops import nearest_points, substring


ROOT = Path(__file__).resolve().parent
R04 = ROOT.parent / "M3-全校园环境精修"
INTEGRATION = ROOT.parent / "M3-全校园环境集成"
MASS = ROOT.parent / "M2-全校园体量"
SOURCE_BLEND = R04 / "中山大学南校园_全校园环境R04.blend"
sys.path[:0] = [str(R04), str(INTEGRATION)]
from fit_campus import accepted_width, road_nodes, zip_compact
from mesh_fields import (
    CampusTIN, GRID, Output, Terrain, append_arrays, digest, height_at, load, polygons,
    put_gzip, shape2d, topo, triangles, write, xy_content,
)
from polish_fields import add_buffer, area_m2, ease, prism, road_domains, row


def highest(field, xy, nearest=0.0):
    point = Point(xy)
    ids = field.index.query(point, predicate="intersects")
    if len(ids):
        j = max(ids, key=lambda i: field.z(xy, int(i)))
        return field.z(xy, int(j)), int(field.faces[j, 3])
    if nearest:
        ids = field.index.query(point, predicate="dwithin", distance=nearest)
        if len(ids):
            j = min(ids, key=lambda i: field.xy[i].distance(point))
            matched = nearest_points(point, field.xy[j])[1]
            return field.z(matched.coords[0], int(j)), int(field.faces[j, 3])
    return None, None


def ground_source(item):
    vertices, faces = topo(item["vertices"], item["faces"])
    return Terrain(vertices, faces[np.asarray(item["normal_z"]) > .015], item["materials"])


def point_hits(g):
    if g.geom_type == "Point":
        return [] if g.is_empty else [g]
    return [p for item in getattr(g, "geoms", ()) for p in point_hits(item)]


def without_sliver_holes(geometry):
    return shape2d(sh.union_all([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > .01])
                                for p in polygons(geometry)], grid_size=GRID))


def patches(domain, spacing):
    # Every adjacent material domain meets on the same grid, keeping their shared
    # edges at the same subdivision points as well as the same world locations.
    if domain.is_empty:
        return
    a, b, c, d = domain.bounds
    ix, iy = np.meshgrid(np.arange(floor(a / spacing), ceil(c / spacing)),
                         np.arange(floor(b / spacing), ceil(d / spacing)))
    x = ix.ravel() * spacing
    y = iy.ravel() * spacing
    grid = sh.box(x, y, x + spacing, y + spacing)
    sh.prepare(domain)
    good = sh.intersects(domain, grid)
    for cell in sh.intersection(domain, grid[good], grid_size=GRID):
        yield from triangles(cell)


class District:
    def __init__(self, spec, cfg, centreline, shapes):
        self.id, self.label = spec["id"], spec["name"]
        self.spec = spec
        self.cfg = cfg
        self.sources = [(cfg["road_source"], spec["chunks"])]
        if spec.get("northwest_chunks"):
            self.sources.append((cfg["northwest_source"], spec["northwest_chunks"]))
        endpoints, areas, lines = [], [], []
        for source_id, chunks in self.sources:
            line = centreline[source_id]
            ranges = list(road_nodes(line, cfg["segment_chunk_m"]))
            start, end = ranges[min(chunks) - 1][0], ranges[max(chunks) - 1][1]
            subline = substring(line, line.project(Point(start)), line.project(Point(end)))
            lines.append(subline)
            endpoints.extend([start, end])
            areas.append(road_domains(line, shapes[source_id], cfg["display_width_m"], chunks))
        endpoints.sort(key=lambda xy: xy[1])
        self.origin = endpoints[0]
        direction = endpoints[-1] - self.origin
        self.length = float(np.linalg.norm(direction))
        self.axis = direction / self.length
        self.normal = np.array([-self.axis[1], self.axis[0]])
        self.basis = np.column_stack([self.axis, self.normal])
        self.core = without_sliver_holes(sh.union_all(areas, grid_size=GRID))
        self.lines = sh.union_all(lines, grid_size=GRID)
        self.stones = self.core
        self.junctions = []

    def uv(self, xy):
        a, b = (np.asarray(xy) - self.origin) @ self.basis
        return float(a), float(b)

    def xy(self, station, offset):
        return self.origin + station * self.axis + offset * self.normal

    def fit(self, ground):
        station = np.linspace(0, self.length, ceil(self.length / .55) + 1)
        offsets = np.linspace(-1.75, 1.75, 7)
        centres = np.zeros((len(station), 2))
        cross = np.zeros(len(station))
        for i, s in enumerate(station):
            sample_xy = [self.xy(s, t) for t in offsets]
            values = np.array([ground.reference(tuple(xy)) for xy in sample_xy])
            centres[i] = np.median(values), sample_xy[3][1]
            cross[i] = (np.median(values[-2:]) - np.median(values[:2])) / (offsets[-2] - offsets[1])
            if lo_hi := self.spec.get("reference_grade_mix"):
                lo, hi = lo_hi
                weight = float(ease((centres[i, 1] - lo) / 13.) * ease((hi - centres[i, 1]) / 13.))
                if weight:
                    aligned = np.array([ground.original_display(tuple(xy)) for xy in sample_xy])
                    centres[i, 0] += weight * .67 * (float(np.median(aligned)) - centres[i, 0])
        step = station[1] - station[0]
        softened = gaussian_filter1d(centres[:, 0], self.spec["grade_smooth_m"] / step, mode="nearest")
        self.center = PchipInterpolator(station, softened)
        cap = self.cfg["road_max_design_crossfall"]
        self.cross = PchipInterpolator(station, np.clip(gaussian_filter1d(cross, 3.3 / step), -cap, cap))

    def design(self, xy, reference):
        s, v = self.uv(xy)
        s = float(np.clip(s, 0., self.length))
        weight = float(ease(min(s, self.length - s) / self.cfg["seam_blend_m"]))
        v = float(np.clip(v, -2.4, 2.4))
        target = float(self.center(s) + self.cross(s) * v)
        # The gently blended target keeps larger native grades, including the descent at 348.
        delta = float(np.clip(target - reference, -.48, .58))
        return reference + weight * delta

    def set_junctions(self, proposed, other, masks, nominal):
        for spec in proposed:
            src = spec["osm_id"]
            axis, info, accepted = other[src]
            tags = info["source_tags"]
            if (axis.geom_type != "LineString" or tags.get("layer", "0") != "0"
                    or tags.get("bridge") == "yes" or tags.get("tunnel") == "yes"
                    or tags.get("highway") == "steps"):
                raise ValueError(f"交叉校道属性不支持同层连续接合 {src}")
            # Use complete, original OSM node locations. The road body remains the
            # precise previously accepted footprint, including its junction flare.
            crossing = [p for p in point_hits(axis.intersection(self.lines)) if p.distance(self.core) < .04]
            if not crossing and axis.distance(self.lines) < .04:
                crossing = [nearest_points(axis, self.lines)[0]]
            for pt in crossing:
                station = axis.project(pt)
                arm = spec["arm_m"]
                route = substring(axis, max(0., station - arm), min(axis.length, station + arm))
                width = spec.get("width_m") or accepted_width(tags.get("width")) or nominal[tags["highway"]]
                apron = shape2d(route.buffer(width / 2, cap_style="flat").difference(self.core).difference(masks))
                if apron.area < .05:
                    continue
                flush_stone = shape2d(apron.difference(accepted))
                self.stones = shape2d(self.stones.union(flush_stone))
                self.junctions.append({
                    "osm_id": src, "registered_xy": list(pt.coords[0]), "width_m": width,
                    "width_status": "documented" if spec.get("width_m") else "display",
                    "arm_m": arm, "grade_arm_m": spec.get("grade_arm_m", arm),
                    "branch": route, "apron": apron, "new_paving": flush_stone,
                })
            if not any(item["osm_id"] == src for item in self.junctions):
                raise ValueError(f"校道交叉口无法定位 {self.id} {src}")
        apron_extent = sh.union_all([item["apron"] for item in self.junctions], grid_size=GRID)
        self.zone = shape2d(self.core.union(apron_extent).buffer(self.cfg["verge_transition_m"]).difference(masks))
        self.zone_boundary = self.zone.boundary
        self.stones = without_sliver_holes(self.stones)
        for geometry in (self.core, self.zone, self.stones):
            sh.prepare(geometry)

    def change(self, xy, p, ground):
        base = ground.reference(xy)
        if self.core.covers(p):
            return self.design(xy, base) - base
        # Evaluate the difference on the physical corridor edge. Apply it through a
        # smooth shoulder, or travel a little further along an existing branch.
        edge = nearest_points(self.core, p)[0].coords[0]
        edge_ref = ground.reference(edge)
        delta = self.design(edge, edge_ref) - edge_ref
        distance = p.distance(self.core)
        spread = self.cfg["verge_transition_m"]
        for branch in self.junctions:
            if branch["apron"].covers(p):
                spread = max(spread, branch["grade_arm_m"] - 1.2)
                break
        else:
            # Widen the influence gradually near a real approach, so the flank
            # of that approach has the same grade as neighbouring soil.
            for branch in self.junctions:
                off = p.distance(branch["apron"])
                if off < 3.0:
                    spread = max(spread, (1 - float(ease(off / 3.0))) * (branch["grade_arm_m"] - 1.2 - spread) + spread)
        fade = float(ease(p.distance(self.zone_boundary) / .85))
        return delta * float(ease(1 - distance / spread)) * fade


class Ground:
    def __init__(self, existing, underlying, sites, settings, protect, campus):
        self.old = existing
        self.underlying = underlying
        self.sites = sites
        repair = settings["recovered_ground"]
        site = sites[repair["component"]]
        footprint = site.outline()
        self.repair = shape2d(footprint.buffer(repair["positive_height_surface_margin_m"]).intersection(
            box(*repair["window_local_m"])).intersection(campus).difference(protect))
        self.feather = repair["boundary_feather_m"]
        self.repaired_site = site
        self.repaired_site_boundary = footprint.boundary
        self.repair_boundary = self.repair.boundary
        self.site_outlines = [s.outline() for s in self.sites.values()]
        self.east_settings = settings["east_site_trim"]
        self.east = None
        self.north_settings = settings["north_crossing_recovery"]
        self.north_crossing = None
        sh.prepare(self.repair)
        self.districts = []
        self.mask = GeometryCollection()

    @lru_cache(maxsize=250000)
    def old_state(self, xy):
        h, material = highest(self.old, xy, .029)
        if h is None:
            raise ValueError(f"找不到 R04 地表 {xy}")
        return h, material

    @lru_cache(maxsize=200000)
    def original_display(self, xy):
        h, _ = highest(self.underlying, xy, .1)
        return self.old_state(xy)[0] if h is None else h

    def visible_r04(self, xy):
        alt = [highest(s, xy)[0] for s, boundary in zip(self.sites.values(), self.site_outlines, strict=True)
               if boundary.covers(Point(xy))]
        return max([self.old_state(xy)[0], *[z for z in alt if z is not None]])

    @lru_cache(maxsize=250000)
    def reference(self, xy):
        old, _ = self.old_state(xy)
        p = Point(xy)
        height = self.site_reference(xy, p, old)
        if self.north_crossing is None or xy[0] < 115. or not 480. < xy[1] < 494.:
            return height
        route, district = self.north_crossing
        if not district.zone.covers(p):
            return height
        cfg = self.north_settings
        station = route.project(p)
        reach = cfg["length_m"]
        shoulder = max(0., p.distance(route) - cfg["core_half_width_m"])
        if station >= reach or shoulder >= cfg["transition_m"]:
            return height
        length_weight = ease((reach - station) / cfg["end_feather_m"])
        width_weight = ease(1. - shoulder / cfg["transition_m"])
        rim = ease(p.distance(district.zone_boundary) / 1.15)
        axis_point = np.array(route.interpolate(station).coords[0])
        dx, dy = np.asarray(route.coords[-1]) - np.asarray(route.coords[0])
        normal = np.array([-dy, dx]) / route.length
        offset = float((np.asarray(xy) - axis_point) @ normal)
        target = self.original_display(tuple(axis_point)) - cfg["display_crossfall"] * offset
        return height + float(length_weight * width_weight * rim) * (target - height)

    def site_reference(self, xy, p, old):
        if not self.repair.covers(p):
            lo, hi = self.east_settings["northing_range_m"]
            if self.east is not None and lo < xy[1] < hi:
                cross = p.distance(self.east.core)
                taper = self.east_settings["cross_feather_m"]
                if cross < taper:
                    w = float(ease(min(xy[1] - lo, hi - xy[1]) / self.east_settings["feather_m"])
                              * ease(1. - cross / taper))
                    surface = self.original_display(xy)
                    return old - w * max(0., old - surface)
            return old
        # The local site's actual walkable upper sheet is retained as a grade
        # constraint. Its old capped underside is not used as a walkable sample.
        natural = self.original_display(xy)
        site, _ = highest(self.repaired_site, xy)
        if site is not None:
            w = float(ease(p.distance(self.repaired_site_boundary) / 2.1))
            natural += w * (site - natural)
        weight = float(ease(p.distance(self.repair_boundary) / self.feather))
        return old + weight * (natural - old)

    @lru_cache(maxsize=250000)
    def height(self, xy):
        p = Point(xy)
        h = self.reference(xy)
        corrections = [d.change(xy, p, self) for d in self.districts if d.zone.covers(p)]
        return h + (max(corrections, key=abs) if corrections else 0.)


def build_stones(district, zone, surface_mesh, palette, edge, types):
    cfg = district.cfg
    width = cfg["flush_edge_width_m"]
    # Place a flush, integral narrow edge along the corridor's supported outside limits.
    # Leave the crossing entries open, with the same paving through the junction.
    opens = sh.union_all([j["apron"].buffer(.25) for j in district.junctions], grid_size=GRID)
    outside = shape2d(district.core.difference(district.core.buffer(-width)).difference(opens))
    tile_zone = shape2d(zone.difference(outside))
    axis_grid = lambda geo: sh.transform(geo, lambda v: (v - district.origin) @ district.basis)
    from_grid = lambda geo: sh.transform(geo, lambda v: v @ district.basis.T + district.origin)
    output = Output()
    checks = []
    counts = {"stones": 0, "flush_edge_blocks": 0}
    coverage = []
    reliefs = []

    def stamp(piece, xy, plane, lift, kind, material, top_reveal):
        def level(p):
            return float(plane[:2] @ (np.asarray(p) - xy) + plane[2] + lift)

        prism(output, piece, level, .073, material)
        counts[kind] += 1
        coverage.append(piece.area)
        reliefs.append(top_reveal)
        if (counts[kind] % (47 if kind == "stones" else 19)) == 1:
            checks.append({"district": district.id, "kind": kind, "xyz": [*xy, level(xy)],
                           "paver_max_reveal_m": top_reveal})

    def emit(piece, kind, material, depth=0):
        cxy = np.array(piece.representative_point().coords[0])
        samples = np.asarray([*list(piece.exterior.coords)[:-1], cxy])
        centered = np.column_stack([samples - cxy, np.ones(len(samples))])
        z = np.array([highest(surface_mesh, p, .028)[0] for p in samples])
        plane, *_ = np.linalg.lstsq(centered, z, rcond=None)
        ids = surface_mesh.index.query(piece, predicate="intersects")
        cuts = sh.intersection(surface_mesh.xy[ids], piece, grid_size=GRID)
        residual = []
        for face, clipped in zip(ids, cuts, strict=True):
            for part in polygons(clipped):
                pos = np.asarray(part.exterior.coords)
                supports = np.array([surface_mesh.z(q, int(face)) for q in pos])
                residual.extend((supports - (pos - cxy) @ plane[:2] - plane[2]).tolist())
        relief = max(0., max(residual, default=0.))
        reveal = relief - min(0., min(residual, default=0.)) + .0035
        if reveal > .014 and piece.area > .024 and depth < 3:
            q0, q1, q2, q3 = axis_grid(piece).bounds
            if q2 - q0 >= q3 - q1:
                hinge = (q0 + q2) / 2.
                halves = [box(q0 - .1, q1 - .1, hinge - .0025, q3 + .1),
                          box(hinge + .0025, q1 - .1, q2 + .1, q3 + .1)]
            else:
                hinge = (q1 + q3) / 2.
                halves = [box(q0 - .1, q1 - .1, q2 + .1, hinge - .0025),
                          box(q0 - .1, hinge + .0025, q2 + .1, q3 + .1)]
            for client in halves:
                for fragment in polygons(piece.intersection(from_grid(client))):
                    if fragment.area > .005:
                        emit(fragment, kind, material, depth + 1)
            return
        if reveal > .022:
            for face, patch in zip(ids, cuts, strict=True):
                for fragment in polygons(patch):
                    if fragment.area > .0015:
                        pivot = np.asarray(fragment.representative_point().coords[0])
                        slope = np.r_[surface_mesh.gradient[face], surface_mesh.z(pivot, int(face))]
                        stamp(fragment, pivot, slope, .0035, kind, material, .0035)
            return
        stamp(piece, cxy, plane, relief + .0035, kind, material, reveal)

    for surface, kind, size in [(tile_zone, "stones", cfg["stone_dimensions_m"]),
                                (outside, "flush_edge_blocks", (1.05, .27))]:
        surface = axis_grid(surface)
        if surface.is_empty:
            continue
        a, b, c, d = surface.bounds
        u, v = size
        joint = cfg["joint_m"]
        ii, jj = np.meshgrid(np.arange(floor(a / u) - 1, ceil(c / u) + 1), np.arange(floor(b / v), ceil(d / v)))
        ii, jj = ii.ravel(), jj.ravel()
        ss = (ii + .5 * (jj % 2)) * u
        tt = jj * v
        cells = sh.box(ss + joint / 2., tt + joint / 2., ss + u - joint / 2., tt + v - joint / 2.)
        sh.prepare(surface)
        mask = sh.intersects(surface, cells)
        clipped = sh.intersection(cells[mask], surface, grid_size=GRID)
        # The course offsets are deterministic in the common project coordinate grid.
        mat_codes = (ii[mask] * 3 + jj[mask] * 7) % len(types)
        for patch, code in zip(clipped, mat_codes, strict=True):
            for piece in polygons(from_grid(patch)):
                if piece.area < .006:
                    continue
                emit(piece, kind, edge if kind == "flush_edge_blocks" else types[code])
    counts["paver_max_reveal_95pct_m"] = float(np.quantile(reliefs, .95))
    counts["paver_max_reveal_m"] = float(max(reliefs))
    return row(f"CAMPUS/R05/PAVING/{district.id}", district.label + " · 花岗岩与平接边石", "axis_granite_units",
               output, palette, [*dict(district.sources), "SYSU-2022-YIXIAN"]), counts, checks, sum(coverage)


def resample_corner(ground, path_patch, restoration, materials, dists, spacing, shoulder):
    centre = Output()
    metrics = {d.id: {"cut_m3": 0., "fill_m3": 0., "max_cut_m": 0., "max_fill_m": 0.} for d in dists}
    restored_area, old_difference = 0., 0.
    verge = shape2d(path_patch.buffer(.68).difference(path_patch).intersection(restoration))
    for polygon, kind in [(path_patch, "paved"), (verge, "shoulder"),
                          (shape2d(restoration.difference(verge)), "field")]:
        for tri in patches(polygon, spacing):
            xy = np.asarray(tri, dtype=float)
            mid = tuple(xy.mean(axis=0))
            a = area_m2(tri)
            old_z, code = ground.old_state(mid)
            point = Point(mid)
            height = [ground.height(tuple(p)) for p in tri]
            if kind == "paved":
                code = materials["bed"]
            elif kind == "shoulder" and code in (0, 1, 6, materials["old_closure"]):
                code = shoulder
            elif ground.repair.covers(point) and code == materials["old_closure"]:
                site_height, site_material = highest(ground.repaired_site, mid)
                code = shoulder if site_height is None else materials["site_grade"][site_material]
            centre.add([(*p, z) for p, z in zip(tri, height, strict=True)], code)
            reference = ground.reference(mid)
            increment = float(np.mean([h - ground.reference(tuple(p)) for h, p in zip(height, tri, strict=True)]))
            for d in dists:
                if d.zone.covers(point):
                    m = metrics[d.id]
                    for name, sig in (("cut", -1), ("fill", 1)):
                        change = max(0., increment * sig)
                        m[f"{name}_m3"] += change * a
                        m[f"max_{name}_m"] = max(m[f"max_{name}_m"], change)
                    break
            if ground.repair.covers(point) and abs(reference - old_z) > .18:
                restored_area += a
                old_difference = max(old_difference, abs(reference - old_z))
    return centre, metrics, {"area_with_reference_change_over_0_18_m2": restored_area,
                              "max_reference_change_from_old_embedded_surface_m": old_difference}


def clip_saved_site(item, mask):
    # Preserve triangles and all wall/top material assignments outside the replaced
    # display area. The archived link is still available as the original building library.
    v, f = topo(item["vertices"], item["faces"])
    zdir = np.asarray(item["normal_z"])
    target = Output()
    near = sh.polygons(v[f[:, :3], :2])
    hit = sh.intersects(mask, near)
    for j in np.flatnonzero(~hit):
        target.add(v[f[j, :3]], int(f[j, 3]))
    top = Terrain(v, f[hit & (np.abs(zdir) >= .015)], [])
    for j, polygon in enumerate(top.xy):
        if not polygon.intersects(mask):
            clipped = polygon
        else:
            clipped = shape2d(sh.difference(polygon, mask, grid_size=GRID))
        for tri in triangles(clipped):
            target.add([(*p, top.z(p, j)) for p in tri], int(top.faces[j, 3]))
    return {"vertices": target.vertices, "faces": target.faces, "materials": item["materials"]}


def compile_controls(ground, districts, checks):
    sections = []
    for district in districts:
        station = np.linspace(.26, district.length - .26, ceil(district.length / 1.1) + 1)
        coverage = district.core.buffer(.025)
        cuts = []
        for s in station:
            values = []
            for v in (-1.85, -.93, 0., .93, 1.85):
                xy = tuple(district.xy(s, v))
                if not coverage.covers(Point(xy)):
                    continue
                values.append([v, *xy, ground.old_state(xy)[0], ground.visible_r04(xy), ground.height(xy)])
            if len(values) == 5:
                cuts.append([float(s), values])
        sections.append({"district": district.id, "name": district.label, "length_m": district.length,
                         "cuts": cuts})
        for join in district.junctions:
            for offset in (.75, 2.7, 4.9):
                route = join["branch"]
                a = route.project(Point(join["registered_xy"]))
                for bearing in (-1, 1):
                    pos = a + bearing * offset
                    if not 0 < pos < route.length:
                        continue
                    xy = route.interpolate(pos).coords[0]
                    checks.append({"district": district.id, "kind": "junction_path", "source": join["osm_id"],
                                   "xyz": [*xy, ground.height(xy)]})
            if join["osm_id"] == ground.north_settings["osm_id"]:
                distance = join["branch"].length
                aligned = join["branch"]
                x, y = np.asarray(aligned.coords[-1]) - np.asarray(aligned.coords[0])
                side = np.array([-y, x]) / aligned.length
                for station in np.linspace(.1, distance - .1, 23):
                    xy = aligned.interpolate(station).coords[0]
                    checks.append({"district": district.id, "kind": "north_crossing_grade", "station": float(station),
                                   "xyz": [*xy, ground.height(xy)]})
                for station in np.linspace(2.6, distance - 3.7, 17):
                    xy = np.array(aligned.interpolate(station).coords[0])
                    for across in (-1.55, 1.55):
                        q = tuple(xy + across * side)
                        checks.append({"district": district.id, "kind": "north_crossing_width",
                                       "station": float(station), "offset": across, "xyz": [*q, ground.height(q)]})
    return sections


def main():
    cfg = load(ROOT / "中轴参数.json")
    frozen = load(R04 / "冻结空间索引.json")
    road_index = load(INTEGRATION / "全校园空间要素.json")["roads"]
    geo = {r["osm_id"]: shape(r["geometry_local"]) for r in frozen["roads"]}
    adopted = {r["osm_id"]: shape(r["changed_segments"][0]["shape"])
               for r in road_index if r["changed_segments"]}
    road_info = {r["osm_id"]: (geo[r["osm_id"]], r, adopted.get(r["osm_id"], GeometryCollection()))
                 for r in road_index}
    previous = load(R04 / "精修场地网格.json.gz")
    palette = previous["palette"].copy()
    bed = add_buffer(palette, "文献支持 · R05 景观道缝底", "#ada796")
    edge = add_buffer(palette, "R05 · 齐平切石边", "#bdb9ab")
    slabs = [add_buffer(palette, f"R05 · 花岗岩 {i + 1}", c) for i, c in
             enumerate(("#c9c6b9", "#c5c2b7", "#cecabf", "#c7c5bd", "#c5c1b1"))]
    shoulder = add_buffer(palette, "R05 · 湖前草坡", "#a4ac92")
    protection = shape2d(sh.union_all([
        *[shape(a["shape"]).buffer(.28) for a in frozen["mass_outlines"]],
        *[shape(a["geometry_local"]).buffer(2.6) for a in frozen["water"]],
    ], grid_size=GRID))
    nominal = load(MASS / "体量参数.json")["nominal_road_widths_m"]
    districts = [District(spec, cfg, geo, adopted) for spec in cfg["districts"]]
    for d in districts:
        d.set_junctions([j for j in cfg["junctions"] if j["district"] == d.id], road_info, protection, nominal)
    north = cfg["north_crossing_recovery"]
    branch = geo[north["osm_id"]]
    west = next(d for d in districts if d.id == north["district"])
    dry = shape(frozen["terrain_clip_local_xy"]).difference(sh.union_all([
        *[shape(a["shape"]).buffer(.28) for a in frozen["mass_outlines"]],
        *[shape(a["geometry_local"]).buffer(north["shore_clearance_m"]) for a in frozen["water"]],
    ], grid_size=GRID))
    north_approach = substring(branch, 0., north["length_m"]).buffer(
        north["core_half_width_m"] + north["transition_m"] + .3, cap_style="flat")
    west.zone = shape2d(west.zone.union(north_approach.intersection(dry)))
    west.zone_boundary = west.zone.boundary
    sh.prepare(west.zone)
    site_data = load(ROOT / "邻楼场地保存网格.json.gz")
    sites = {k: ground_source(row) for k, row in site_data.items()}
    rough_extent = sh.union_all([d.zone for d in districts] + [box(*cfg["recovered_ground"]["window_local_m"])])
    terrain = np.load(R04 / "精修后连续地表.npz")
    prior = CampusTIN(dict(vertices=terrain["vertices"], faces=terrain["faces"], materials=palette))
    terrain.close()
    original = load(MASS / "校园场景数据.json.gz")
    source = original["terrain_mesh"]
    ref = CampusTIN(dict(vertices=source["vertices"], faces=np.column_stack([source["faces"], source["face_material"]]),
                         materials=original["palette"]))
    ground = Ground(prior.surface(rough_extent, 9.), ref.surface(rough_extent, 9.), sites,
                    cfg, protection, shape(frozen["terrain_clip_local_xy"]))
    ground.east = next(d for d in districts if d.id == ground.east_settings["district"])
    ground.north_crossing = (branch, west)
    for d in districts:
        d.fit(ground)
    ground.districts = districts
    mask = shape2d(sh.union_all([d.zone for d in districts] + [ground.repair], grid_size=GRID))
    painted = shape2d(sh.union_all([d.stones for d in districts], grid_size=GRID))
    ground.mask = mask
    materials = {
        "bed": bed, "old_closure": 66,
        "site_grade": [shoulder, shoulder, add_buffer(palette, "R05 · 伍沾德堂前场石面", "#b7b4a7"),
                       add_buffer(palette, "R05 · 伍沾德堂前场石缝", "#aba89c")],
    }
    if previous["palette"][materials["old_closure"]]["name"] != "grade_edge":
        raise ValueError("上轮场地封底材质标识发生变化")
    print("R05 domains", {d.id: (round(d.length, 1), round(d.core.area, 1), len(d.junctions)) for d in districts},
          "total mask", round(mask.area, 1), flush=True)
    rebuilt, earthwork, restoration = resample_corner(
        ground, painted, shape2d(mask.difference(painted)), materials, districts,
        cfg["area_max_cell_m"], shoulder,
    )
    print("R05 continuous patch", len(rebuilt.faces), "recovered", restoration, flush=True)
    p, f, outside = prior.outside([d.zone for d in districts] + [ground.repair])
    tile_centroids = np.asarray(rebuilt.vertices)[np.asarray(rebuilt.faces)[:, :3], :2].mean(axis=1)
    affected = np.unique(np.floor(tile_centroids / 250.).astype(int), axis=0).tolist()
    for layer in (outside, rebuilt):
        p, f = append_arrays(p, f, layer.vertices, layer.faces)
    p, f = zip_compact(p, f)
    np.savez_compressed(ROOT / "精修后连续地表.npz", vertices=p, faces=f)
    new_surface = Terrain(rebuilt.vertices, rebuilt.faces, palette)
    all_units, probes, geometries, omit = {}, [], [], []
    for d in districts:
        feature, counts, pts, area = build_stones(d, d.stones, new_surface, palette, edge, slabs)
        geometries.append(feature)
        probes.extend(pts)
        for road_id, chunks in d.sources:
            label = "逸仙路东西景观道" if road_id == cfg["road_source"] else "逸仙路北湖西侧"
            omit.extend(f"CAMPUS/PAVE/{road_id}/{label}/{i:03d}" for i in chunks)
        all_units[d.id] = {"name": d.label, "axis_length_m": d.length,
                           "display_area_m2": d.stones.area, "stone_coverage_m2": area, **counts,
                           "earthwork_relative_to_recovered_reference": earthwork[d.id]}
        print("R05 slabs", d.id, counts, flush=True)
    # Existing perpendicular priority paving is re-seated where the terrain changes.
    # Its exact plan and unit cuts remain intact. Selected longitudinal oblique
    # blocks are instanced above as new closed slabs.
    adjusted = {}
    for obj in load(INTEGRATION / "全校园环境构件.json.gz"):
        if obj["role"] != "granite_slabs" or obj["id"] in omit:
            continue
        if any(part in obj["id"] for part in (cfg["road_source"], cfg["northwest_source"])):
            continue
        v = np.asarray(obj["vertices"])
        bounds = box(*v[:, :2].min(axis=0), *v[:, :2].max(axis=0))
        if not mask.intersects(bounds):
            continue
        group = np.flatnonzero(sh.covers(mask, sh.points(v[:, :2])))
        for j in group:
            xy = tuple(v[j, :2])
            v[j, 2] += ground.height(xy) - ground.old_state(xy)[0]
        if len(group):
            adjusted[obj["id"]] = {**obj, "vertices": v.tolist(), "changed_vertex_count": len(group)}
    display_copies = {}
    for record in site_data.values():
        live = sites[f"{record['part']}/{record['component']}"]
        site_mask = mask
        if record["part"] == "000049":
            near = live.outline().intersection(box(75., 496., 147., 540.))
            codes = [i for i, x in enumerate(palette) if x["name"] == "SYSU Kaifeng /site"]
            overlaps_own_surface = xy_content(ground.old, near, lambda code: np.isin(code, codes))
            site_mask = shape2d(mask.union(overlaps_own_surface))
        if live.outline().intersection(site_mask).area > .05:
            display_copies.setdefault(record["part"], {})[record["component"]] = clip_saved_site(record, site_mask)
    sections = compile_controls(ground, districts, probes)
    tree_changes = {}
    for tree in load(R04 / "树冠试配点位与来源.json")["points"]:
        xyz = tree["xy_z_m"]
        pt = Point(xyz[:2])
        if mask.covers(pt):
            tree_changes[tree["id"]] = None if painted.covers(pt) else ground.height(tuple(xyz[:2]))
    joins = [{"district": d.id, **{key: val for key, val in j.items() if key not in ("branch", "apron", "new_paving")},
              "apron_local": mapping(j["apron"]), "new_stone_area_m2": j["new_paving"].area}
             for d in districts for j in d.junctions]
    put_gzip(ROOT / "中轴精修装配数据.json.gz", {
        "source_sha256": digest(SOURCE_BLEND), "affected_tiles": affected, "palette": palette,
        "new_objects": geometries, "omit_environment_ids": omit, "paving_grade_updates": adjusted,
        "site_display_copies": display_copies, "reference_checks": probes,
        "mask": mapping(mask), "districts": {"total": mapping(painted), **{d.id: mapping(d.core) for d in districts}},
        "tree_ground_changes": tree_changes,
    })
    controls_outside = [row for row in previous["retained_controls"] if not mask.covers(Point(row["xyz"][:2]))]
    carry = {**previous, "retained_controls": controls_outside}
    # Keep source ground and lake tests intact. Only the obsolete stone elevations
    # of the rebuild are replaced by the complete longitudinal and cross-section readout.
    allowed_sites = {**carry["building_site_changes"], **display_copies}
    put_gzip(ROOT / "精修场地网格.json.gz", {
        "source_sha256": carry["source_sha256"],
        "road_checks": carry["road_checks"], "water_checks": carry["water_checks"],
        "retained_controls": carry["retained_controls"], "building_site_changes": {
            code: {name: None if item is None else True for name, item in change.items()}
            for code, change in allowed_sites.items()
        },
    })
    write(ROOT / "中轴接地与通行记录.json", {
        "districts": all_units, "recovered_ground": restoration,
        "preserved_R04_controls": len(controls_outside),
        "superseded_R04_controls": len(previous["retained_controls"]) - len(controls_outside),
        "paving_choreography": "flush_granite_blocks_inferred_unit_size",
        "treated_junctions": joins, "sections": sections,
    })


if __name__ == "__main__":
    main()

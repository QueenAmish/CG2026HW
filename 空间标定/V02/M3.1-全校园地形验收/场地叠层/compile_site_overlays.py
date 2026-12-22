"""Compile local display-only mesh replacements against the audited R06 terrain."""

import argparse
import gzip
import io
import json
from pathlib import Path
import runpy

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, mapping, shape
from shapely.strtree import STRtree

from audit_site_overlays import (
    AREA_EPS, ASSEMBLY, FOOTPRINTS, INVENTORY, NEAR, ROOT, R07, SURFACE, V02,
    Comparison, Footprints, Planes, Terrain, clip_height, file_sha, part_key,
    polygon_parts, read, top_planes,
)


GRID = .00001  # same XY snap as M3-全校园环境集成/mesh_fields.py
RESULT = ROOT / "场地叠层措施.json.gz"
AUDIT = ROOT / "场地叠层审计.json"
KAIFENG = V02 / "全校高精度白模/批次18/000049_中大学人馆"
KAIFENG_GRADE = ("000049", "local-frozen-land-display-contact-and-entry-transition")
KAIFENG_PAVING = ("000049", "entry-gridded-stone-paving")
REPAINT_OPEN = {
    ("000010", "site/world_display_surface/paving"), ("000292", "FL-SITE_PAVING"),
    ("000024", "D117-site-paving"), ("000064", "D116-site-paving"),
}
CLIP_OPEN = (("000040", "site-native-cut"), ("000271", "COURTYARD-DISPLAY"))
CLOSED_APRONS = (("000130", "entrance_stone_forecourt_plane"), ("000223", "entrance_stone_forecourt_plane"))
ZHONGSHAN = tuple(("000220", name) for name in (
    "site.road.300949478", "site.road.300949481", "site.road.301016492",
    "site.east.drafted_paving_and_approach_plaza", "site.west.open_courtyard_paving",
    "site.south.outdoor_ecological_bays",
))
DECKS = (
    (("000289", "SITE-west-approach-decks"),),
    (("000290", "site_south_upper_and_lower_landings"), ("000290", "site_east_upper_and_lower_landings")),
)
SAFE_OPEN_REVEAL = .008


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.indices = {}

    def triangle(self, xyz, code):
        area2 = float(np.linalg.det(xyz[1:, :2] - xyz[0, :2]))
        if abs(area2) <= 2 * AREA_EPS:
            return
        xyz = xyz if area2 > 0 else xyz[::-1]
        indices = []
        for point in xyz:
            key = tuple(round(float(c), 8) for c in point)
            if key not in self.indices:
                self.indices[key] = len(self.vertices)
                self.vertices.append(key)
            indices.append(self.indices[key])
        if len(set(indices)) == 3:
            self.faces.append([*indices, int(code)])

    def add(self, geometry, base, offset, code):
        for part in polygon_parts(geometry):
            if len(part.exterior.coords) == 4 and not part.interiors:
                faces = [part]
            else:
                faces = sh.constrained_delaunay_triangles(part).geoms
            for face in faces:
                xy = np.asarray(face.exterior.coords)[:3]
                self.triangle(np.column_stack((xy, base(xy) + offset(xy))), code)

    def planes(self):
        vertices, faces = np.asarray(self.vertices), np.asarray(self.faces)
        return Planes(vertices[faces[:, :3]], faces[:, 3])


def affine_clip(polygon, pivot, gradient, at_pivot):
    if polygon.is_empty:
        return polygon
    return clip_height(polygon, pivot, gradient, at_pivot, 0.)


def add_graded_cell(mesh, geometry, field, fid, site, sid, caps):
    """Height is terrain + max(0, min(original lift, planar limits at the patch edges))."""
    code = field.material[fid]
    base = lambda xy: field.height(fid, xy)
    for polygon in polygon_parts(geometry):
        pivot = np.asarray(polygon.exterior.coords[0])
        gradients = np.asarray([site.gradient[sid] - field.gradient[fid], *[c[0] for c in caps]])
        dz = np.asarray([site.height(sid, pivot) - base(pivot), *[c[1](pivot) for c in caps]])
        mesh.add(affine_clip(polygon, pivot, gradients[0], dz[0]), base, zero, code)
        for i, (gradient, start) in enumerate(zip(gradients, dz, strict=True)):
            region = affine_clip(polygon, pivot, -gradient, -start)
            for j, (other, value) in enumerate(zip(gradients, dz, strict=True)):
                if j == i:
                    continue
                slope, delta = gradient - other, start - value
                if np.linalg.norm(slope) < 1e-12 and abs(delta) < 1e-12:
                    if j < i:
                        region = sh.GeometryCollection()
                    continue
                region = affine_clip(region, pivot, slope, delta)
            mesh.add(region, base, lambda xy: (xy - pivot) @ gradient + start, code)


def zero(xy):
    return np.zeros(len(xy))


def build_grade_patch(terrain, domain, source, caps):
    field, tree = terrain.window(domain.bounds)
    site_tree = STRtree(source.poly)
    mesh = Mesh()
    for fid in tree.query(domain, predicate="intersects"):
        polygon = sh.intersection(field.poly[fid], domain, grid_size=GRID).buffer(0)
        if polygon.area <= AREA_EPS:
            continue
        candidates = site_tree.query(polygon, predicate="intersects")
        intersections = sh.intersection(source.poly[candidates], polygon, grid_size=GRID)
        occupied_pieces = []
        for sid, fragments in zip(candidates, intersections, strict=True):
            for piece in polygon_parts(fragments):
                add_graded_cell(mesh, piece, field, fid, source, sid, caps)
                occupied_pieces.append(piece)
        occupied = sh.union_all(occupied_pieces, grid_size=GRID).buffer(0)
        remaining = sh.difference(polygon, occupied, grid_size=GRID)
        mesh.add(remaining, lambda xy: field.height(fid, xy), zero, field.material[fid])
    return mesh, field, tree


def complete_kaifeng_site(row, project, origin, east, wall_u, west, south, north):
    site = top_planes(row)
    raw = np.asarray(row["vertices"])
    local = project(raw[:, :2])
    ids = np.flatnonzero((abs(local[:, 0] - wall_u) < .00015)
                         & (local[:, 1] > south - 3) & (local[:, 1] < north + 3))
    if len(ids) < 10 or local[ids, 1].min() > south or local[ids, 1].max() < north:
        raise ValueError("学人馆保存网格东墙边界的采样不完整")
    ordered = raw[ids[np.argsort(local[ids, 1])]]
    start, end = ordered[:-1], ordered[1:]
    a = start.copy()
    b = end.copy()
    a[:, :2] = origin + (a[:, :2] - origin) - (project(a[:, :2])[:, 0] - west)[:, None] * east
    b[:, :2] = origin + (b[:, :2] - origin) - (project(b[:, :2])[:, 0] - west)[:, None] * east
    skirt = np.concatenate((np.stack((a, start, end), axis=1), np.stack((a, end, b), axis=1)))
    return Planes(np.concatenate((site.tri, skirt)),
                  np.concatenate((site.material, np.zeros(len(skirt), dtype=int))))


def has_height(planes, tree, xy, label, snap_tolerance=0.):
    result = planes.height_at(xy, tree)
    if result is None and snap_tolerance > 0.:
        matches = tree.query(sh.Point(xy), predicate="dwithin", distance=snap_tolerance)
        if len(matches):
            result = float(planes.heights(matches, np.broadcast_to(xy, (len(matches), 2))).max())
    if result is None:
        raise ValueError(f"{label} 缺失独立高程控制点 {tuple(xy)}")
    return result


def verify_patch(mesh, domain, original):
    patch = mesh.planes()
    coverage = sh.union_all(patch.poly, grid_size=GRID)
    missing = float(domain.difference(coverage).area)
    extra = float(coverage.difference(domain).area)
    multiple = float(sh.area(patch.poly).sum() - coverage.area)
    if max(missing, extra, multiple) > .001:
        raise ValueError(f"连续地表补片不符合投影所有权 {(missing, extra, multiple)}")
    old_tree = STRtree(original.poly)
    boundary = coverage.boundary
    public_seam = sh.distance(sh.points(mesh.vertices), domain.boundary) <= GRID * 2
    seam_supports = [v for v, keep in zip(mesh.vertices, public_seam, strict=True) if keep]
    max_error = max((abs(z - has_height(original, old_tree, (x, y), "原连续地表", GRID * 2))
                     for x, y, z in seam_supports), default=0.)
    if max_error > .0001:
        raise ValueError(f"连续地表补片外边界高程差 {max_error}")
    return patch, {
        "domain_projected_area_m2": float(domain.area), "mesh_projected_union_area_m2": float(coverage.area),
        "uncovered_area_m2": missing, "outside_area_m2": extra, "multiple_coverage_area_m2": max(0., multiple),
        "outer_seam_control_count": len(seam_supports), "outer_seam_max_height_difference_m": max_error,
        "projected_exterior_ring_length_m": float(boundary.length),
    }


def make_domain(polygons):
    pieces = [piece for g in polygons for piece in polygon_parts(g)]
    return sh.set_precision(sh.union_all(pieces, grid_size=GRID).buffer(0), GRID)


def region_controls(domain, original, mesh, sample_polygons, code, component=None):
    patch = mesh.planes()
    old_index, new_index = STRtree(original.poly), STRtree(patch.poly)
    controls = []
    for index, polygon in enumerate(sample_polygons):
        xy = np.asarray(polygon.representative_point().coords[0])
        point = sh.Point(xy)
        before = has_height(original, old_index, xy, code)
        after = has_height(patch, new_index, xy, code)
        controls.append({"id": f"{code}-{index+1:02d}", "kind": "local_tin_support",
                         "xyz": [*xy, after], "expected_tin_z": after, "r06_tin_z": before,
                         "domain_edge_distance_m": float(domain.boundary.distance(point)),
                         "component": component})
    return controls


def patch_record(part, code, terrain, domain, palette, convert, sample_domains, component=None):
    field, tree = terrain.window(domain.bounds)
    mesh = Mesh()
    for fid in tree.query(domain, predicate="intersects"):
        triangle = sh.intersection(field.poly[fid], domain, grid_size=GRID).buffer(0)
        for geometry, offset, material in convert(triangle, int(field.material[fid])):
            mesh.add(geometry, lambda xy: field.height(fid, xy), offset, material)
    _, qa = verify_patch(mesh, domain, field)
    controls = region_controls(domain, field, mesh, sample_domains, code, component)
    return {"id": f"M3.1/{part}/{code}", "part": part, "domain": mapping(domain),
            "vertices": mesh.vertices, "faces": mesh.faces, "palette": palette, "controls": controls,
            "qa": qa, "terrain_source": SURFACE.name}


def clip_open_surface(row, terrain, footprints):
    site = top_planes(row)
    bounds = sh.total_bounds(site.poly)
    field, tree = terrain.window(bounds)
    cmp = Comparison(site, field, tree, footprints.at(bounds))
    supported = np.bincount(cmp.si, weights=cmp.area, minlength=len(site.tri))
    if np.maximum(0., sh.area(site.poly) - supported).sum() > .001:
        raise ValueError(f"旧显示面有尚未证实支承的范围 {part_key(row)}")
    lower, upper = cmp.extrema(cmp.xy)
    mesh = Mesh()
    for i in np.flatnonzero(upper > SAFE_OPEN_REVEAL):
        s, t = cmp.si[i], cmp.ti[i]
        hot = cmp.xy[i]
        if lower[i] < SAFE_OPEN_REVEAL:
            hot = hot.difference(cmp.height_clip(i, SAFE_OPEN_REVEAL))
        mesh.add(hot, lambda q: site.height(s, q), zero, site.material[s])
    vertices = np.asarray(row["vertices"])
    faces = np.asarray(row["faces"])
    tris = vertices[faces[:, :3]]
    normal = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    other_ids = np.setdiff1d(np.arange(len(faces)), row["top_ids"])
    for index in other_ids:
        if np.linalg.norm(normal[index]) > .00005:
            raise ValueError(f"候选老地表包含需要专项核对的非水平构件 {part_key(row)} face {index}")
    retained = mesh.planes()
    after = Comparison(retained, field, tree, footprints.at(bounds))
    least, greatest = after.extrema(after.exterior)
    visible = after.exterior_area > AREA_EPS
    residual_near = float(after.exterior_area[visible & (least < NEAR)].sum())
    if residual_near > .0001:
        raise ValueError(f"场地显示剪裁后仍有近共面保留三角形 {part_key(row)}")
    before_area = float(sh.area(site.poly).sum())
    after_area = float(sh.area(retained.poly).sum())
    controls = []
    for index, polygon in enumerate(sorted(polygon_parts(make_domain(retained.poly)),
                                          key=lambda g: -g.area)[:8]):
        xy = list(polygon.representative_point().coords[0])
        z = has_height(retained, STRtree(retained.poly), xy, row["component"])
        base = has_height(field, tree, xy, row["component"])
        controls.append({"id": f"{row['part']}-RETAIN-{index+1:02d}", "kind": "retained_local_grade",
                         "xyz": [*xy, z], "expected_tin_z": base, "component": row["component"]})
    return {"part": row["part"], "component": row["component"], "name": row["name"],
            "action": "replace", "reason": "覆盖区保留至少 8 毫米独立标高的旧显示面，交叠由连续 TIN 承托。",
            "vertices": mesh.vertices, "faces": mesh.faces, "materials": row["materials"], "controls": controls,
            "qa": {"before_projected_area_m2": before_area, "removed_projected_area_m2": before_area - after_area,
                   "retained_projected_area_m2": after_area, "max_height_loss_at_visible_clip_m": SAFE_OPEN_REVEAL,
                   "min_remaining_exterior_clearance_m": float(least[visible].min()),
                   "max_remaining_exterior_clearance_m": float(greatest[visible].max()),
                   "remaining_near_exterior_area_m2_high_bound": residual_near}}


def repaint_patch(row, terrain, palette, material_domains, method):
    domain = make_domain([x[0] for x in material_domains])
    protected = {code for code, m in enumerate(palette) if m.get("name", "").startswith(
        ("文献支持", "R05 ·", "R06 ·", "R07 ·"))}

    def convert(geometry, material):
        if material in protected:
            yield geometry, zero, material
            return
        remaining = geometry
        for projection, code in material_domains:
            target = sh.intersection(remaining, projection, grid_size=GRID).buffer(0)
            remaining = sh.difference(remaining, projection, grid_size=GRID).buffer(0)
            yield target, zero, code
        yield remaining, zero, material

    controls = sorted(polygon_parts(domain), key=lambda g: -g.area)[:8]
    patch = patch_record(row["part"], method, terrain, domain, palette, convert, controls, row["component"])
    patch["method"] = "original_tin_z_with_preserved_local_paving_color"
    return patch


def recess_terrain(footprints, terrain, palette, code):
    collar = .10
    domain = make_domain([g.buffer(collar, join_style=2) for _, g, _ in footprints])
    boundaries = sorted(footprints, key=lambda r: -r[2])

    def offset(xy):
        points = sh.points(xy)
        return -np.maximum.reduce([depth * np.maximum(0., 1. - sh.distance(points, g) / collar)
                                   for _, g, depth in footprints])

    def convert(geometry, material):
        remaining = geometry
        for _, footprint, _ in boundaries:
            inside = sh.intersection(remaining, footprint, grid_size=GRID).buffer(0)
            remaining = sh.difference(remaining, footprint, grid_size=GRID).buffer(0)
            yield inside, offset, material
        yield remaining, offset, material

    sample = [max(polygon_parts(g), key=lambda p: p.area) for _, g, _ in footprints]
    return patch_record(footprints[0][0]["part"], code, terrain, domain, palette, convert, sample)


def recess_solids(rows, terrain, palette):
    footprints = []
    for row, depth in rows:
        planes = top_planes(row)
        if depth > .015:
            # The full bearing bed, below the laid pavers and visible through their joints.
            bed = next(i for i, material in enumerate(row["materials"]) if material["name"] == "stone")
            polys = planes.poly[planes.material == bed]
        else:
            polys = planes.poly
        footprints.append((row, make_domain(polys), depth))
    patch = recess_terrain(footprints, terrain, palette, "SOLID-BEARING")
    adjusted = Planes(np.asarray(patch["vertices"])[np.asarray(patch["faces"])[:, :3]],
                      np.asarray(patch["faces"])[:, 3])
    after_tree = STRtree(adjusted.poly)
    records = []
    for (row, polygon, depth), control in zip(footprints, patch["controls"], strict=True):
        solid = top_planes(row)
        cmp = Comparison(solid, adjusted, after_tree, sh.GeometryCollection())
        zlow, _ = cmp.extrema(cmp.xy)
        covered = np.bincount(cmp.si, weights=cmp.area, minlength=len(solid.tri))
        missing = float(np.maximum(sh.area(solid.poly) - covered, 0.).sum())
        if missing > .001 or float(zlow.min()) < .006:
            raise ValueError(f"独立铺装承托不稳定 {part_key(row)}: missing={missing} min_roof={zlow.min()}")
        xy = control["xyz"][:2]
        surface = has_height(solid, STRtree(solid.poly), xy, row["component"])
        control.update({"kind": "retained_closed_paving", "component": row["component"], "xyz": [*xy, surface]})
        records.append({"component": row["component"], "projected_footprint_m2": float(polygon.area),
                        "recess_m": depth, "min_top_clearance_m": float(zlow.min()),
                        "uncovered_top_area_m2": missing, "preserved_source_faces": len(row["faces"])})
    patch.update({"method": "recess_tin_below_closed_paving", "retained_solid_components": records})
    return patch


def near_fragments(comparison, exterior, limit, mask=None):
    source = comparison.exterior if exterior else comparison.xy
    if mask is not None:
        source = sh.difference(source, mask)
    low, high = comparison.extrema(source)
    possible = (low < limit) & (high > -limit) & (sh.area(source) > AREA_EPS)
    for i in np.flatnonzero(possible):
        piece = source[i]
        if high[i] > limit:
            piece = piece.intersection(comparison.height_clip(i, limit))
        if low[i] < -limit:
            piece = piece.difference(comparison.height_clip(i, -limit))
        yield from polygon_parts(piece)


def recess_exact_decks(rows, terrain, palette, footprints):
    target = []
    contexts = []
    for row in rows:
        solid = top_planes(row)
        bounds = sh.total_bounds(solid.poly)
        original, index = terrain.window(bounds)
        buildings = footprints.at(bounds)
        before = Comparison(solid, original, index, buildings)
        low, high = before.extrema(before.exterior)
        all_near = make_domain(list(near_fragments(before, True, NEAR)))
        strict = make_domain(before.exterior[(low >= -.0002) & (high <= .0002)])
        core = make_domain(g for g in polygon_parts(all_near)
                           if g.area > .12 and g.intersection(strict).area > .6 * g.area)
        if core.area <= .5:
            raise ValueError(f"没有找到可确认的实体平台共面接触 {part_key(row)}")
        target.append((row, core, .011))
        contexts.append((solid, buildings, before, all_near, strict))
    patch = recess_terrain(target, terrain, palette, "DECK-CONTACT")
    f = np.asarray(patch["faces"])
    adjusted = Planes(np.asarray(patch["vertices"])[f[:, :3]], f[:, 3])
    after_tree = STRtree(adjusted.poly)
    domain = shape(patch["domain"])
    findings = []
    for (row, core, depth), context, control in zip(target, contexts, patch["controls"], strict=True):
        solid, buildings, before, all_near, strict = context
        after = Comparison(solid, adjusted, after_tree, buildings)
        remaining = make_domain([*near_fragments(before, True, NEAR, domain), *near_fragments(after, True, NEAR)])
        if remaining.area >= all_near.area * .25:
            raise ValueError(f"实体平台重新承托后近共面覆盖未充分消除 {part_key(row)}")
        xy = control["xyz"][:2]
        finished = has_height(solid, STRtree(solid.poly), xy, row["component"])
        control.update({"kind": "retained_approach_deck", "component": row["component"], "xyz": [*xy, finished]})
        findings.append({"component": row["component"], "preserved_source_faces": len(row["faces"]),
                         "terrain_recess_m": depth, "confirmed_contact_core_m2": float(core.area),
                         "wholly_within_0_2mm_before_m2": float(strict.area), "near_before_m2": float(all_near.area),
                         "near_after_m2": float(remaining.area)})
    patch.update({"method": "recess_tin_under_confirmed_deck_contact", "retained_solid_components": findings})
    return patch


def triangle_records(terrain, bounds):
    window, _ = terrain.window(bounds)
    return {(int(code), tuple(sorted(map(tuple, triangle))))
            for code, triangle in zip(window.material, window.tri, strict=True)}


def kaifeng_patch(rows, terrain, palette, footprints):
    old_row, paver_row = rows[KAIFENG_GRADE], rows[KAIFENG_PAVING]
    axes = runpy.run_path(str(KAIFENG / "plan_049.py"))
    origin, east, north = [np.asarray(axes[name]) for name in ("ORIGIN", "EAST", "NORTH")]
    rotation = np.column_stack((east, north))
    project = lambda xy: (np.asarray(xy) - origin) @ rotation
    world = lambda u, v: origin + east * u + north * v
    entry = axes["ENTRY"]
    bound_w, bound_s, bound_n = 19.3, entry - 18., entry + 18.
    east_edge = lambda v: 33.8 + .017 * (v - bound_s)
    wall_u = 20.96
    domain = sh.set_precision(Polygon([world(u, v) for u, v in (
        (bound_w, bound_s), (east_edge(bound_s), bound_s), (east_edge(bound_n), bound_n), (bound_w, bound_n))]), GRID)
    caps = [(gradient * .9, lambda xy, g=gradient, q=reference: (xy - q) @ g * .9)
            for gradient, reference in ((east, world(bound_w, entry)),
                                        (-east + .017 * north, world(east_edge(entry), entry)),
                                        (north, world(wall_u, bound_s)), (-north, world(wall_u, bound_n)))]
    combined = complete_kaifeng_site(old_row, project, origin, east, wall_u, bound_w, bound_s, bound_n)
    mesh, original, original_tree = build_grade_patch(terrain, domain, combined, caps)
    patch, quality = verify_patch(mesh, domain, original)
    if any(palette[code]["name"] == "文献支持 · 花岗岩承托与缝面" for code in set(patch.material)):
        raise ValueError("学人馆入口补片侵入逸仙路石板基础范围")
    site, pavers = top_planes(old_row), top_planes(paver_row)
    site_tree, paver_tree, patch_tree = STRtree(site.poly), STRtree(pavers.poly), STRtree(patch.poly)
    vertex_xy = patch.tri[:, :, :2].reshape(-1, 2)
    old_z = np.array([has_height(original, original_tree, q, "原地表") for q in vertex_xy]).reshape(-1, 3)
    differences = patch.tri[:, :, 2] - old_z
    areas = sh.area(patch.poly)
    quality.update({"display_fill_m3": float(np.sum(areas * np.maximum(differences.mean(axis=1), 0))),
                    "max_display_lift_m": float(differences.max()),
                    "palette_codes": sorted(int(x) for x in set(patch.material))})
    bounds = sh.total_bounds(site.poly) + np.array([-2., -2., 2., 2.])
    all_original, all_tree = terrain.window(bounds)
    buildings = footprints.at(bounds)
    before = Comparison(site, all_original, all_tree, buildings)
    outside = sh.difference(before.exterior, domain)
    _, outside_upper = before.extrema(outside)
    after = Comparison(site, patch, patch_tree, buildings)
    _, inside_upper = after.extrema(after.exterior)
    outside_loss = float(outside_upper[sh.area(outside) > AREA_EPS].max())
    inside_loss = float(inside_upper[after.exterior_area > AREA_EPS].max())
    if max(inside_loss, outside_loss) > .03:
        raise ValueError(f"东入口与旧可见标高偏差超过 0.03 m {inside_loss=}, {outside_loss=}")
    paver_support = Comparison(pavers, patch, patch_tree, sh.GeometryCollection())
    paving_lo, paving_hi = paver_support.extrema(paver_support.xy)
    covered = np.bincount(paver_support.si, weights=paver_support.area, minlength=len(pavers.tri))
    paving_missing = float(np.maximum(0., sh.area(pavers.poly) - covered).sum())
    if paving_missing > .001 or paving_lo.min() < .007 or paving_hi.max() > .024:
        raise ValueError(f"完整入口石板投影承托验证失败 {paving_missing=}")
    quality.update({"max_old_visible_grade_loss_outside_m": outside_loss,
                    "max_old_visible_grade_loss_inside_m": inside_loss,
                    "whole_paving_min_max_clearance_m": [float(paving_lo.min()), float(paving_hi.max())],
                    "paving_plan_area_without_underlying_tin_m2": paving_missing})
    controls = []

    def control(label, kind, xy, expect_paver=False):
        baseline = has_height(all_original, all_tree, xy, "学人馆原地表")
        old_site = site.height_at(xy, site_tree)
        new = patch.height_at(xy, patch_tree)
        paver = pavers.height_at(xy, paver_tree) if expect_paver else None
        visible = new if new is not None else baseline
        if expect_paver and (paver is None or not .008 < paver - visible < .024):
            raise ValueError(f"石板下支承失配 {label}: paver={paver} grade={visible}")
        controls.append({"id": label, "kind": kind, "xyz": [float(xy[0]), float(xy[1]),
                         paver if expect_paver else visible], "expected_tin_z": visible,
                         "r06_tin_z": baseline, "r06_old_site_z": old_site,
                         "component": paver_row["component"] if expect_paver else None})

    for i, u in enumerate((21.15, 21.88, 23.08, 24.18, 25.46, 27.32, 28.91, 30.18, 31.62, 33.1, 33.75, 34.8)):
        control(f"KAIFENG-ENTRY-GRADE-{i+1:02d}", "eastern_entrance_grade", world(u, entry + .1))
    for j in range(20):
        u = 24.05 + .48 * j + .2345
        for k in (3, 7, 11):
            v = entry - 5.43 + .72 * k + .3555
            control(f"KAIFENG-ENTRY-PAVER-{j+1:02d}-{k+1:02d}", "stone_paver_support", world(u, v), True)
    for v in (52.6, 58.6, 65.0, 72.0, 79.0, 84.6):
        control(f"KAIFENG-WALL-{v:.1f}", "wall_grade", world(wall_u + .16, v))
        control(f"KAIFENG-DRIVE-{v:.1f}", "existing_drive_profile", world(26.72, v))
    for name, u, v in (("west", bound_w, entry), ("east", east_edge(entry), entry),
                       ("south", 27.04, bound_s), ("north", 27.04, bound_n)):
        control(f"KAIFENG-SEAM-{name}", "patch_seam", world(u, v))
    for j, (x, y) in enumerate(((125.8, 515.), (120., 514.), (132., 523.5), (135., 607.),
                                (122., 499.9), (122., 500.1), (135., 499.9), (135., 500.1))):
        control(f"KAIFENG-ROAD-{j+1:02d}", "retained_campus_surface", (x, y))
    for item in read(KAIFENG / "model.json")["site_contacts"][:7]:
        control(f"KAIFENG-SAVED-{item['id']}", "original_site_contact", item["xyz"][:2])
    return {
        "id": "M3.1/000049/ENTRANCE-GRADE", "part": "000049", "domain": mapping(domain),
        "vertices": mesh.vertices, "faces": mesh.faces, "palette": palette, "controls": controls,
        "qa": quality, "terrain_source": SURFACE.name, "method": "existing_display_grade_to_continuous_tin",
    }


def remove(row, reason):
    return {"part": row["part"], "component": row["component"], "name": row["name"],
            "action": "remove", "reason": reason}


def color_for_component(palette, row, slot):
    material = row["materials"][slot]
    palette.append({"name": f"M3.1 · {row['part']} · {material['name']}", "rgba_linear": material["rgba_linear"]})
    return len(palette) - 1


def write_gzip(path, data):
    with path.open("wb") as target:
        with gzip.GzipFile(filename="", fileobj=target, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULT)
    parser.add_argument("--kaifeng-only", action="store_true")
    args = parser.parse_args()
    inventory = read(INVENTORY)
    rows = {part_key(item): item for item in inventory["ground_candidates"]}
    palette = read(ASSEMBLY)["palette"]
    terrain = Terrain(SURFACE)
    footprints = Footprints(read(FOOTPRINTS)["mass_outlines"])
    statistics = {part_key(r): r for r in read(AUDIT)["candidates"]}
    patches = [kaifeng_patch(rows, terrain, palette, footprints)]
    actions = [remove(rows[KAIFENG_GRADE], "独立保留东入口标高和石板，重复试显土皮交由连续地表。")]
    retained = [KAIFENG_PAVING]
    if not args.kaifeng_only:
        for key in sorted(REPAINT_OPEN):
            row = rows[key]
            stat = statistics[key]
            if max(abs(z) for z in stat["exterior_signed_z_min_max_m"]) >= .03:
                raise ValueError(f"纯铺面接地替换超出 0.03 m {key}")
            site = top_planes(row)
            patch = repaint_patch(row, terrain, palette, [(make_domain(site.poly), color_for_component(palette, row, 0))],
                                  "PAVING-TIN")
            patch["qa"].update({"old_top_max_abs_exterior_grade_difference_m":
                                max(abs(z) for z in stat["exterior_signed_z_min_max_m"])})
            patches.append(patch)
            actions.append(remove(row, "开口薄面标高交由连续 TIN，保留原铺装的空间范围与颜色。"))
            print("repainted", key, flush=True)
        for key in CLIP_OPEN:
            row = rows[key]
            actions.append(clip_open_surface(row, terrain, footprints))
            print("clipped", key, flush=True)
            if key[0] == "000271":
                site = top_planes(row)
                domains = [(make_domain(site.poly[site.material == slot]), color_for_component(palette, row, slot))
                           for slot in (1, 2)]
                patches.append(repaint_patch(row, terrain, palette, domains, "COURTYARD-PAVING-TIN"))
        for key in CLOSED_APRONS:
            patches.append(recess_solids([(rows[key], .011)], terrain, palette))
            retained.append(key)
            print("preserved", key, flush=True)
        patches.append(recess_solids([(rows[key], .011 if ".road." in key[1] else .021) for key in ZHONGSHAN],
                                     terrain, palette))
        retained.extend(ZHONGSHAN)
        print("preserved 000220 dedicated site solids", flush=True)
        for keys in DECKS:
            patches.append(recess_exact_decks([rows[key] for key in keys], terrain, palette, footprints))
            retained.extend(keys)
            print("preserved confirmed deck cap contacts", keys, flush=True)
    r07_surface = R07 / SURFACE.name
    check_terrain = Terrain(r07_surface)
    for patch in patches:
        bounds = shape(patch["domain"]).bounds
        reference = triangle_records(terrain, bounds)
        if reference != triangle_records(check_terrain, bounds):
            raise ValueError(f"R07 地表与 R06 补片原地表范围有改变 {patch['id']}")
        patch["qa"]["r06_r07_exact_matching_source_triangles"] = len(reference)
    sources = (INVENTORY, SURFACE, ASSEMBLY, FOOTPRINTS, AUDIT, KAIFENG / "plan_049.py",
               KAIFENG / "build_049.py", KAIFENG / "model.json", r07_surface)
    reviewed = {part_key(row) for row in actions} | set(retained)
    residual = sorted((r for key, r in statistics.items() if key not in reviewed and r["near_area_m2"] >= 2),
                      key=lambda r: -r["near_area_m2"])
    data = {"r06_scene_sha256": inventory["scene_sha256"], "actions": actions, "patches": patches,
            "inputs": {f.relative_to(V02).as_posix(): file_sha(f) for f in sources},
            "near_distance_m": NEAR, "audit_candidate_count": len(statistics),
            "treated_baseline_comparisons": [statistics[key] for key in sorted(reviewed)],
            "retained_site_components": [dict(zip(("part", "component"), key)) for key in retained],
            "remaining_local_contacts_minimum_area_m2": 2., "remaining_local_contacts": residual}
    write_gzip(args.output, data)
    print("generated", len(actions), "scene actions", [(p["id"], len(p["faces"]), p["qa"]) for p in patches])


if __name__ == "__main__":
    main()

"""Fit the campus terrain below retained entrance paving, with local edge transitions."""

from collections import defaultdict
from math import ceil
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Point, mapping
from shapely.strtree import STRtree

from 准备基线 import BASE, ROOT, V02, read, sha, write

sys.path[:0] = [str(BASE / "场地叠层"), str(V02 / "M3-全校园环境集成")]
from compile_site_overlays import Mesh, make_domain, verify_patch, has_height
from audit_site_overlays import Comparison, Planes, Terrain, clip_height, orient, read as load, statistics
from mesh_fields import GRID, CampusTIN, append_arrays, compact, polygons, put_gzip, trim_surface


NEAR = .002
DECK_GAP_LIMIT = .032


class Paving:
    def __init__(self, row, config, palette):
        self.row, self.config = row, config
        vertices, faces = np.asarray(row["vertices"]), np.asarray(row["faces"], dtype=int)
        xyz = vertices[faces[:, :3]]
        up = orient(xyz[:, :, :2]) > 1e-9
        self.action = None
        self.bed_code = None
        if config.get("transfer_bed_material"):
            names = [material["name"] for material in row["materials"]]
            bed_index = names.index(config["transfer_bed_material"])
            retain = faces[:, 3] != bed_index
            self.bed_code = len(palette)
            palette.append({**row["materials"][bed_index], "name": "R09 · 梁銶琚堂石铺装缝底"})
            self.action = {"part": row["part"], "component": row["component"], "vertices": row["vertices"],
                           "faces": faces[retain].tolist(), "removed_bed_faces": int((~retain).sum()),
                           "retained_source_faces": int(retain.sum()), "materials": row["materials"],
                           "reason": "宽缝底跨过逐块铺石标高并与庭前地面重复。石缝底随连续地表，石块几何逐顶点保留。"}
            up &= retain
        if not np.any(up):
            raise ValueError(f"找不到水平投影可读的铺面 {row['name']}")
        self.row["top_ids"] = np.flatnonzero(up).tolist()
        self.row["role"] = "retained_walk_surface"
        self.top = Planes(xyz[up], faces[up, 3])
        self.cap = self.top
        self.tree = STRtree(self.cap.poly)
        self.clearance = config["surface_clearance_m"]
        self.edge = config["edge_buffer_m"]
        exact = make_domain(self.cap.poly)
        # Bridge only the construction joints between adjacent pavers for the support below them.
        self.core = make_domain([exact.buffer(.035, join_style="mitre").buffer(-.035, join_style="mitre"), exact])
        self.domain = make_domain([self.core.buffer(self.edge, quad_segs=5)])

    def nearest_support(self, point):
        index = self.tree.nearest(point)
        position = sh.get_point(sh.shortest_line(point, self.cap.poly[index]), 1)
        xy = np.asarray(position.coords[0])
        return xy, float(self.cap.height(index, xy) - self.clearance)


def positive_volume(poly, center, slope, value):
    positive = clip_height(poly, center, -slope, -value, 0.)
    if positive.is_empty:
        return 0.
    point = np.asarray(positive.centroid.coords[0])
    return positive.area * (value + (point-center) @ slope)


def earthwork(patch, old, old_tree):
    pair = Comparison(patch, old, old_tree, sh.GeometryCollection())
    lo, hi = pair.extrema(pair.xy)
    cut = fill = 0.
    for geom, cap, delta, slope in zip(pair.xy, pair.pivot, pair.dz, pair.gradient, strict=True):
        for poly in polygons(geom):
            fill += positive_volume(poly, cap, slope, delta)
            cut += positive_volume(poly, cap, -slope, -delta)
    return {"cut_m3": float(cut), "fill_m3": float(fill),
            "max_cut_m": float(max(0., -min(lo))), "max_fill_m": float(max(0., max(hi)))}


def fit_patch(values, field):
    domain = make_domain([p.domain for p in values])
    ground, index = field.window(domain.bounds)
    texture = make_domain([p.core for p in values])
    feather = sorted({p.edge / 3 for p in values} | {2 * p.edge / 3 for p in values})
    bands = [texture]
    for radius in feather:
        inner = make_domain([p.core.buffer(radius, quad_segs=5) for p in values])
        bands.append(sh.difference(inner, make_domain(bands), grid_size=GRID))
    bands.append(sh.difference(domain, make_domain(bands), grid_size=GRID))
    edge = domain.boundary
    output = Mesh()
    for fid in index.query(domain, predicate="intersects"):
        cell = sh.intersection(ground.poly[fid], domain, grid_size=GRID).buffer(0)
        if cell.area <= 1e-10:
            continue

        def old(xy):
            return ground.height(fid, xy)

        def offset(xy):
            nearby = sh.points(xy)
            baseline = old(xy)
            distances = np.array([sh.distance(nearby, piece.core) / piece.edge for piece in values])
            nearest = distances.argmin(axis=0)
            delta = np.zeros(len(xy))
            for i, j in enumerate(nearest):
                t = max(0., 1. - distances[j, i])
                if t > 1e-5:
                    border, supported = values[j].nearest_support(nearby[i])
                    origin = has_height(ground, index, border, "原铺装下地表", GRID * 2)
                    delta[i] = (t*t*(3.-2.*t)) * (supported - origin)
            for i in np.flatnonzero(sh.distance(nearby, edge) <= GRID * 2):
                canonical = has_height(ground, index, np.round(xy[i], 8), "R08 衔接边缘", GRID * 2)
                delta[i] = canonical - baseline[i]
            return delta

        away = cell
        material = int(ground.material[fid])
        for piece in values:
            for pid in piece.tree.query(cell, predicate="intersects"):
                face = sh.intersection(away, piece.cap.poly[pid], grid_size=GRID).buffer(0)
                if face.area <= 1e-10:
                    continue
                output.add(face, lambda xy: piece.cap.height(pid, xy) - piece.clearance,
                           lambda xy: np.zeros(len(xy)), material if piece.bed_code is None else piece.bed_code)
                away = sh.difference(away, face, grid_size=GRID).buffer(0)
            if piece.bed_code is not None:
                joints = sh.intersection(away, piece.core, grid_size=GRID).buffer(0)
                output.add(joints, old, offset, piece.bed_code)
                away = sh.difference(away, joints, grid_size=GRID).buffer(0)
        for band in bands:
            interval = sh.intersection(away, band, grid_size=GRID).buffer(0)
            output.add(interval, old, offset, material)
    patch, qa = verify_patch(output, domain, ground)
    work = earthwork(patch, ground, index)
    if max(work["max_cut_m"], work["max_fill_m"]) > .35:
        raise ValueError(f"小范围铺装接地的最大挖填超过 0.35 m {work} {values[0].row['part']}")
    return domain, patch, output, ground, index, qa, work


def audit_grade(paving, domain, patch, ground, old_tree, palette):
    tree = STRtree(patch.poly)
    baseline = statistics(paving.row, Comparison(paving.top, ground, old_tree, sh.GeometryCollection()), palette)
    revised = Comparison(paving.top, patch, tree, sh.GeometryCollection())
    lo, hi = revised.extrema(revised.xy)
    covered = np.bincount(revised.si, weights=revised.area, minlength=len(paving.top.tri))
    missing = float(np.maximum(0., sh.area(paving.top.poly) - covered).sum())
    limits, _, _ = revised.at_most(False, [.005, DECK_GAP_LIMIT])
    out_of_band = float(limits[0].sum() + (revised.area - limits[1]).sum())
    significant = revised.area >= 4e-5
    if missing > .003 or out_of_band > .001 or min(lo[significant]) < .005 or max(hi[significant]) > DECK_GAP_LIMIT:
        raise ValueError(f"保存铺装需要逐面调整 {paving.row['component']} 缺失={missing} 高差={min(lo),max(hi)} 越界面积={out_of_band}")

    controls = []
    visual = STRtree(paving.top.poly)
    for px in paving.top.tri[:, :, :2].mean(axis=1):
        before = has_height(ground, old_tree, px, paving.row["name"], GRID * 2)
        support = has_height(patch, tree, px, paving.row["name"], GRID * 2)
        top = has_height(paving.top, visual, px, paving.row["name"], GRID * 2)
        if not .005 <= top-support <= DECK_GAP_LIMIT:
            raise ValueError(f"铺装三角面中心越过承托容限 {paving.row['name']} {list(px)} {top-support:.5f}")
        controls.append({"xyz": [*px, top], "prior_tin_z": before, "support_z": support,
                         "component": paving.row["component"], "part": paving.row["part"]})
    return {"name": paving.row["name"], "component": paving.row["component"], "part": paving.row["part"],
            "baseline": baseline, "minimum_clearance_m": float(min(lo[significant])),
            "maximum_clearance_m": float(max(hi[significant])), "snap_border_unfiltered_range_m": [float(min(lo)), float(max(hi))],
            "remaining_uncovered_top_m2": missing, "out_of_band_snap_area_m2": out_of_band,
            "source_faces": len(paving.row["faces"]), "support_controls": controls}


def seam_controls(domain, old, tree):
    checks = []
    for polygon in polygons(domain):
        for ring in (polygon.exterior, *polygon.interiors):
            for s in np.linspace(0., ring.length, max(2, ceil(ring.length/.55)), endpoint=False):
                xy = list(ring.interpolate(float(s)).coords[0])
                checks.append([*xy, has_height(old, tree, xy, "外缘连续地表", GRID * 2)])
    return checks


def resolve_publisher_sheet(sheet, entrance, final_surface):
    """Retire the open display sheet only after verifying all its triangles have ground beneath."""
    remainder = trim_surface(sheet, entrance, inverse=True)
    faces = np.asarray(sheet["faces"])
    full = Planes(np.asarray(sheet["vertices"])[faces[:, :3]], faces[:, 3])
    cut = np.asarray(remainder["faces"])
    residual = Planes(np.asarray(remainder["vertices"])[cut[:, :3]], cut[:, 3])
    field, tree = final_surface.window(sh.total_bounds(full.poly))
    overlap = Comparison(full, field, tree, sh.GeometryCollection())
    covered = np.bincount(overlap.si, weights=overlap.area, minlength=len(full.tri))
    missing = float(np.maximum(0., sh.area(full.poly) - covered).sum())
    if missing > .001:
        raise ValueError(f"出版社旧显示面下有缺面 {missing} m²")
    residual_cmp = Comparison(residual, field, tree, sh.GeometryCollection())
    low, high = residual_cmp.extrema(residual_cmp.xy)
    raw_area = float(sh.area(full.poly).sum())
    residual_area = float(sh.area(residual.poly).sum())
    checks = []
    for xy in full.tri[:,:,:2].mean(axis=1):
        checks.append([*xy,has_height(field, tree, xy, "出版社旧面下方地表", GRID * 2)])
    original = read(ROOT / "原R08_R08补片与控制点.json")
    replaced = [p for p in original["probes"] if p.get("part") == sheet["part"] and p.get("component") == sheet["component"]]
    return {"part":sheet["part"], "component":sheet["component"], "kind":"retired_display_surface",
            "source_faces":len(faces), "removed_projected_area_m2":raw_area,
            "inside_approach_m2":raw_area-residual_area, "detached_remnant_m2":residual_area,
            "remnant_gap_m":[float(min(low)),float(max(high))], "uncovered_area_m2":missing,
            "replacement_tin_probes":checks, "replaced_R08_probes":replaced,
            "reason":"原场地薄面越过一教入口，初次裁接后剩余悬空薄片。现由已核实覆盖的连续地表承托。"}


def library_paving_conflicts(assembly, trees):
    paving = next(row for row in assembly["environment_actions"]
                  if row["feature_id"] == "CAMPUS/R05/PAVING/east_lawn")
    codes = [i for i,material in enumerate(paving["materials"]) if "图书馆西引道铺砖" in material["name"]]
    if not codes:
        raise ValueError("图书馆西门铺装分区缺失")
    faces = np.asarray(paving["faces"])
    tri = np.asarray(paving["vertices"])[faces[np.isin(faces[:,3],codes),:3]]
    surface = sh.polygons(tri[orient(tri[:,:,:2])>1e-8,:,:2])
    index = STRtree(surface)
    for tree in trees:
        point = Point(tree["xy_z_m"][:2])
        if len(index.query(point,predicate="intersects")):
            yield {"id":tree["id"],"prior_xyz":tree["xy_z_m"], "display_z_m":None,
                   "surface":paving["feature_id"], "reason":"推定树脚落在图书馆西引道实体铺砖上"}


def main():
    field_path = ROOT / "精修后连续地表.npz"
    extracted = ROOT / "R08目标场地保存网格.json.gz"
    reference = read(ROOT / "R09基线引用.json")
    inventory = load(extracted)
    if sha(field_path) != reference["r08_terrain_sha256"] or inventory["r08_scene_sha256"] != reference["r08_scene_sha256"]:
        raise ValueError("承托面原始几何偏离锁定 R08")
    baseline_assembly = load(ROOT / "原R08_R08场地装配.json.gz")
    palette = baseline_assembly["palette"].copy()
    ground = Terrain(field_path)
    tin = CampusTIN({"vertices": ground.vertices, "faces": ground.faces, "materials": palette})
    by_component = {r["component"]: r for r in read(ROOT / "接合对象.json")}
    trees = read(ROOT / "R08树冠试配点位与来源.json")["points"]
    root_updates = list(library_paving_conflicts(baseline_assembly,trees))
    teaching_domain = None
    scopes = defaultdict(list)
    for row in inventory["mesh"]:
        scopes[row["part"]].append(Paving(row, by_component[row["component"]], palette))
    domains, tiles, findings, patches = [], set(), [], []
    for part, group in scopes.items():
        domain, patch, output, old, tree, qa, work = fit_patch(group, ground)
        if any(domain.intersection(item).area > .001 for item in domains):
            raise ValueError("两处独立范围发生叠层")
        domains.append(domain)
        checks = [audit_grade(paving, domain, patch, old, tree, palette) for paving in group]
        seams = seam_controls(domain, old, tree)
        patch_tree = STRtree(patch.poly)
        for candidate in trees:
            x, y, z = candidate["xy_z_m"]
            point = Point(x,y)
            if not domain.covers(point):
                continue
            if any(piece.core.covers(point) for piece in group):
                root_updates.append({"id": candidate["id"], "prior_xyz": [x,y,z], "display_z_m": None,
                                     "reason": "树冠试配位置落在保留的石铺装上"})
                continue
            ground_z = has_height(patch, patch_tree, (x,y), "现有树脚" , GRID*2)
            if abs(ground_z-z) > .005:
                root_updates.append({"id": candidate["id"], "prior_xyz": [x,y,z], "display_z_m": ground_z,
                                     "reason": "现有试配对象随显示地表调低树脚"})
        findings.append({"part": part, "domain": mapping(domain), **qa, **work,
                         "components": checks, "seam_controls": seams})
        if part == "000291":
            teaching_domain = domain
        samples = ground.vertices[ground.faces[tin.index(domain.bounds), :3], :2].mean(axis=1)
        tiles.update(map(tuple, np.floor(samples / 250.).astype(int).tolist()))
        patches.append(output)
        print("CONTACT", part, work, [(r["minimum_clearance_m"], r["maximum_clearance_m"]) for r in checks], flush=True)
    points, faces, outer = tin.outside(domains)
    points, faces = append_arrays(points, faces, outer.vertices, outer.faces)
    for output in patches:
        points, faces = append_arrays(points, faces, output.vertices, output.faces)
    points, faces = compact(points, faces)
    result = ROOT / "接地网格"
    result.mkdir(exist_ok=True)
    np.savez_compressed(result / "精修后连续地表.npz", vertices=points, faces=faces)
    neighbor = resolve_publisher_sheet(inventory["adjacent_display_surface"], teaching_domain,
                                       Terrain(result / "精修后连续地表.npz"))
    changes = {"revision": "M3-R09", "baseline_sha256": reference["r08_scene_sha256"],
               "terrain_sha256": sha(result / "精修后连续地表.npz"), "input_mesh_sha256": sha(extracted),
               "input_config_sha256": sha(ROOT / "接合对象.json"), "affected_tiles": sorted(tiles),
               "palette": palette, "patches": findings,
               "site_actions": [paving.action for group in scopes.values() for paving in group if paving.action],
               "neighboring_cuts": [neighbor], "tree_root_updates": root_updates}
    put_gzip(ROOT / "R09接地措施.json.gz", changes)
    print("TERRAIN", len(faces), "triangles", len(tiles), "tiles", flush=True)


if __name__ == "__main__":
    main()

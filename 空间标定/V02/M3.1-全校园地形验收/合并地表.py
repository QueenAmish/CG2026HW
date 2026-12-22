"""Merge independently fitted ground patches on the frozen R06 world grid."""

from collections import Counter
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, mapping, shape


ROOT = Path(__file__).resolve().parent
R06 = ROOT.parent / "M3-入口与场地精修R06"
REFERENCE = ROOT / "取证暂存" / "R06承接原件"
INTEGRATION = ROOT.parent / "M3-全校园环境集成"
sys.path.insert(0, str(INTEGRATION))
from fit_campus import zip_compact
from mesh_fields import GRID, CampusTIN, Terrain, append_arrays, digest, height_at, load, polygons, put_gzip, topo, write


INPUTS = (
    ROOT / "图书馆/图书馆补片.json.gz",
    ROOT / "场地叠层/场地叠层措施.json.gz",
    ROOT / "道路水岸/道路水岸措施.json.gz",
)


def domain(record):
    geom = shape(record["domain"])
    if not geom.is_valid:
        geom = sh.make_valid(geom)
    pieces = list(polygons(geom))
    if not pieces:
        raise ValueError("地表补片缺少有效边界")
    return sh.union_all(pieces, grid_size=GRID)


class GroundPatch:
    def __init__(self, row, palette):
        self.key = row.get("id", "CAMPUS/M3.1/LIBRARY/WEST-FORECOURT")
        self.part = row.get("part") or (str(row["part_id"])[-6:] if row.get("part_id") else None)
        self.area = domain(row)
        self.v, self.f = topo(row["vertices"], row["faces"])
        if not np.isfinite(self.v).all():
            raise ValueError(f"补片坐标非有限 {self.key}")
        mapping_ = self.merge_palette(palette, row["palette"])
        self.f[:, 3] = np.asarray(mapping_)[self.f[:, 3]]
        self.mapping = mapping_
        xy = self.v[self.f[:, :3], :2]
        z = ((xy[:, 1, 0] - xy[:, 0, 0]) * (xy[:, 2, 1] - xy[:, 0, 1])
             - (xy[:, 1, 1] - xy[:, 0, 1]) * (xy[:, 2, 0] - xy[:, 0, 0]))
        flipped = np.flatnonzero(z < 0.)
        self.f[flipped, 1:3] = self.f[flipped, 1:3][:, ::-1]
        self.field = Terrain(self.v, self.f, palette)
        self.cover = sh.union_all(self.field.xy, grid_size=GRID)
        self.gap = self.area.difference(self.cover).area
        self.extra = self.cover.difference(self.area).area
        if max(self.gap, self.extra) > max(.008, self.area.area * .00004):
            raise ValueError(f"补片与边界不符 {self.key} 缺 {self.gap:.6f}㎡ 溢出 {self.extra:.6f}㎡")
        repeated = float(np.sum(sh.area(self.field.xy))) - self.cover.area
        if repeated > max(.02, self.area.area * .00005):
            raise ValueError(f"补片投影重复 {self.key} {repeated:.6f}㎡")
        self.controls = []
        for check in row.get("controls", []):
            control = {**check, "patch": self.key}
            if self.part:
                control.setdefault("part", self.part)
            if "material_index" in control:
                control["material_name"] = palette[mapping_[control["material_index"]]]["name"]
            self.controls.append(control)
        self.metadata = {k: row[k] for k in ("name", "source_road_id", "statistics", "qa", "method", "source_status")
                         if k in row}
        sh.prepare(self.area)

    @staticmethod
    def merge_palette(palette, incoming):
        known = {}
        for i, row in enumerate(palette):
            known.setdefault(row["name"], []).append(i)
        positions = []
        for slot, item in enumerate(incoming):
            name = item["name"]
            matches = known.get(name, [])
            if slot in matches and palette[slot] == item:
                i = slot
            elif matches:
                i = next((candidate for candidate in matches if palette[candidate] == item), None)
                if i is None:
                    raise ValueError(f"同名场地材料有不同定义 {name}")
            else:
                i = len(palette)
                palette.append(item)
                known[name] = [i]
            positions.append(i)
        return positions

    def audit_boundary(self, old, step=.36):
        field = old.surface(self.area, .7)
        samples, missing, err = [], 0, []
        for poly in polygons(self.area):
            for ring in (poly.exterior, *poly.interiors):
                trace = LineString(ring.coords)
                count = max(8, int(np.ceil(trace.length / step)))
                for s in np.linspace(0., trace.length, count, endpoint=False):
                    xy = trace.interpolate(float(s)).coords[0]
                    a, b = height_at(field, xy), height_at(self.field, xy)
                    if a is None or b is None:
                        # Intersections at a fractured input border may land on a
                        # snapped micron-wide sliver. Preserve the missing count.
                        missing += 1
                        continue
                    err.append(abs(a - b))
                    if len(err) == 1 or (len(err) - 1) % 11 == 0:
                        samples.append({"kind": "patch_seam", "patch": self.key, "xyz": [*xy, a]})
        maximum = max(err, default=0.)
        if not err or missing > max(10, .025 * (len(err) + missing)) or maximum > .03:
            raise ValueError(f"外缘接合复核失败 {self.key} {len(err)} 有效 / {missing} 缺测，峰值 {maximum:.6f} m")
        return {"boundary_probes": len(err), "boundary_missing": missing, "max_boundary_delta_m": maximum}, samples


def unique_actions(rows, key):
    ordered = {}
    for row in rows:
        identifier = key(row)
        if identifier in ordered:
            raise ValueError(f"同一显示构件存在两个修改 {identifier}")
        if row["action"] not in {"remove", "replace"}:
            raise ValueError(f"未知场地操作 {row['action']}")
        ordered[identifier] = row
    return list(ordered.values())


def read_patches(reference):
    inputs = [load(p) for p in INPUTS]
    shapes, sites, env = [], [], []
    manual = []
    for package in inputs:
        if "r06_scene_sha256" in package and package["r06_scene_sha256"] != reference["source_scene_sha256"]:
            raise ValueError("场地叠层补片来源和 R06 基准不同")
        if "baseline_sha256" in package and package["baseline_sha256"] != reference["source_terrain_sha256"]:
            raise ValueError("图书馆补片来源和 R06 地表不同")
        for source in package.get("source_fingerprints", []):
            if digest(ROOT.parent / source["file"]) != source["sha256"]:
                raise ValueError(f"道路证据源文件指纹不同 {source['file']}")
        if "domain" in package:
            shapes.append(package)
        shapes.extend(package.get("patches", []))
        sites.extend(package.get("site_actions", package.get("actions", [])))
        env.extend(package.get("environment_actions", []))
        manual.extend(package.get("superseded_r05_reference_checks", []))
    return shapes, unique_actions(sites, lambda p: (p["part"], p["component"])), unique_actions(
        env, lambda p: p["feature_id"]), manual


def old_controls(patches, env, explicit):
    patch_areas = sh.union_all([p.area for p in patches], grid_size=GRID)
    env_areas = [domain(row) for row in env if row.get("domain")]
    joined = sh.union_all([patch_areas, *env_areas], grid_size=GRID)
    sh.prepare(joined)
    explicit_xyz = {tuple(round(float(t), 4) for t in q["xyz"]) for q in explicit
                    if isinstance(q, dict) and "xyz" in q}
    before = np.load(R06 / "精修后连续地表.npz")
    original = CampusTIN(dict(vertices=before["vertices"], faces=before["faces"], materials=[]))
    near = {p.key: original.surface(p.area, .6) for p in patches}

    def changed(xyz, check_env=True):
        xy = tuple(xyz[:2])
        pt = Point(xy)
        if check_env and tuple(round(float(x), 4) for x in xyz) in explicit_xyz:
            return "旧引道检查点由新铺面复验接替"
        if not joined.covers(pt):
            return ""
        if check_env and any(g.covers(pt) for g in env_areas):
            return "该处铺面几何已替换"
        for p in patches:
            if p.area.covers(pt):
                a, b = height_at(near[p.key], xy), height_at(p.field, xy)
                if a is None or b is None or abs(a - b) > .008:
                    return f"采用 {p.key} 场地剖面"
        return ""

    superseded = []
    r04 = load(REFERENCE / "精修场地网格.json.gz")
    r05 = load(REFERENCE / "中轴精修装配数据.json.gz")
    sections = load(REFERENCE / "中轴接地与通行记录.json")

    def select(group, source, use_environment=True):
        kept = []
        for row in group:
            reason = changed(row["xyz"], check_env=use_environment)
            if reason:
                superseded.append({"source": source, "kind": row["kind"], "xyz": row["xyz"], "reason": reason})
            else:
                kept.append(row)
        return kept

    r04["retained_controls"] = select(r04["retained_controls"], "R04 retained")
    r04["road_checks"] = select(r04["road_checks"], "R04 south road")
    old_checks = r05["reference_checks"]
    r05["reference_checks"] = select(old_checks, "R05 paving")
    for section in sections["sections"]:
        positions = []
        for station, points in section["cuts"]:
            shifted = [(xyz, changed(xyz, check_env=False)) for xyz in
                       ([p[1], p[2], p[-1]] for p in points)]
            reasons = [why for _, why in shifted if why]
            if reasons:
                for xyz, why in shifted:
                    superseded.append({"source": "R05 route section", "kind": section["district"],
                                       "xyz": xyz, "reason": why or reasons[0]})
            else:
                positions.append((station, points))
        section["cuts"] = positions
    return r04, r05, sections, superseded


def main():
    reference = load(ROOT / "基线引用.json")
    source = R06 / "精修后连续地表.npz"
    if digest(source) != reference["source_terrain_sha256"]:
        raise ValueError("R06 基线 TIN 指纹不符")
    fragments, site_actions, env_actions, manual = read_patches(reference)
    palette = load(R06 / "入口装配数据.json.gz")["palette"].copy()
    initial = np.load(source)
    tin = CampusTIN(dict(vertices=initial["vertices"], faces=initial["faces"], materials=palette))
    patches = [GroundPatch(row, palette) for row in fragments]
    report, controls = [], []
    affected = set()
    for i, p in enumerate(patches):
        for q in patches[:i]:
            a = p.area.intersection(q.area).area
            if a > .002:
                raise ValueError(f"两项修改争用同一地表 {p.key} / {q.key}，重叠 {a:.4f}㎡")
        seam, sample = p.audit_boundary(tin)
        report.append({"id": p.key, "area_m2": p.area.area, "faces": len(p.f),
                       "gap_m2": p.gap, "extra_m2": p.extra, **seam, **p.metadata})
        controls.extend(p.controls + sample)
        lo, hi = (np.floor(np.asarray(p.area.bounds)[i:i+2] / 250.).astype(int) for i in (0, 2))
        affected.update((x, y) for x in range(lo[0], hi[0]+1) for y in range(lo[1], hi[1]+1))
        print("SEAM", p.key, seam, flush=True)
    for action in site_actions:
        for control in action.get("controls", []):
            controls.append({**control, "part": action["part"], "patch": action["component"]})
    v, f, survivors = tin.outside([p.area for p in patches])
    v, f = append_arrays(v, f, survivors.vertices, survivors.faces)
    for p in patches:
        v, f = append_arrays(v, f, p.v, p.f)
    v, f = zip_compact(v, f)
    np.savez_compressed(ROOT / "精修后连续地表.npz", vertices=v, faces=f)
    original = load(REFERENCE / "树冠试配点位与来源.json")
    roots = []
    for tree in original["points"]:
        x, y, z = tree["xy_z_m"]
        for p in patches:
            if p.area.covers(Point(x, y)):
                new = height_at(p.field, (x, y))
                if new is None:
                    raise ValueError(f"林荫实例失去场地支承 {tree['id']}")
                if abs(new - z) > .004:
                    roots.append({"id": tree["id"], "xy_z_m": [x, y, new], "old_z_m": z, "patch": p.key})
                break
    r04, r05, sections, superseded = old_controls(patches, env_actions, manual)
    for row in site_actions:
        affected_parts = r04["building_site_changes"].setdefault(row["part"], {})
        affected_parts[row["component"]] = None if row["action"] == "remove" else True
    put_gzip(ROOT / "精修场地网格.json.gz", r04)
    put_gzip(ROOT / "中轴精修装配数据.json.gz", r05)
    write(ROOT / "中轴接地与通行记录.json", sections)
    write(ROOT / "R08补片与控制点.json", {
        "baseline_sha256": reference["source_scene_sha256"], "patches": [
            {**r, "domain": mapping(p.area)} for r, p in zip(report, patches, strict=True)],
        "probes": controls, "superseded_prior_checks": superseded,
        "tree_support_reseats": roots,
        "input_fingerprints": [{"file": str(s.relative_to(ROOT)), "sha256": digest(s)} for s in INPUTS],
    })
    put_gzip(ROOT / "R08场地装配.json.gz", {
        "source_sha256": reference["source_scene_sha256"], "affected_tiles": sorted(affected),
        "palette": palette, "site_actions": site_actions, "environment_actions": env_actions,
        "tree_moves": roots,
    })
    print("MERGED", len(patches), len(f), len(controls), Counter(x["source"] for x in superseded), flush=True)


if __name__ == "__main__":
    main()

"""Fit two connected building entries against the surveyed-in-plan campus display mesh."""

from functools import lru_cache
from math import ceil
from pathlib import Path
from types import SimpleNamespace
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box, mapping, shape


ROOT = Path(__file__).resolve().parent
R05 = ROOT.parent / "M3-中轴景观道精修R05"
INTEGRATION = ROOT.parent / "M3-全校园环境集成"
sys.path[:0] = [str(R05), str(INTEGRATION)]
from fit_axis import build_stones, highest, patches, without_sliver_holes
from fit_campus import zip_compact
from mesh_fields import (CampusTIN, GRID, Output, Terrain, append_arrays, compact, curve_parts, digest, load, polygons,
                         put_gzip, shape2d, triangles, write)
from polish_fields import add_buffer, area_m2, ease, prism, row


BLEND05 = R05 / "中山大学南校园_全校园环境R05.blend"


class StepFrame:
    def __init__(self, spec, saved):
        self.component = spec["component"]
        p = np.array(saved["vertices"])
        faces = np.array(saved["faces"])[:, :3]
        xyz = p[faces]
        upward = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])[:, 2]
        horizontal = (np.ptp(xyz[:, :, 2], axis=1) < .0001) & (upward > .025)
        heights = np.sort(np.unique(np.round(xyz[horizontal, 0, 2], 4)))
        if len(heights) < 4:
            raise ValueError(f"保存踏步缺少可识别的水平踏面 {self.component}")
        # Use the full-width top surfaces rather than the narrow chamfer nose.
        used = [level for level in heights if np.sum(upward[horizontal & (abs(xyz[:, 0, 2] - level) < .00006)]) > .40]
        self.rise = float(np.median(np.diff(used[:5])))
        self.first_tread = float(used[0])
        self.stone_top_at_toe = self.first_tread - self.rise
        group = xyz[horizontal & (abs(xyz[:, 0, 2] - self.first_tread) < .00006)][:, :, :2].reshape(-1, 2)
        border = np.array(MultiPoint(group).minimum_rotated_rectangle.exterior.coords)
        edges = [(a, b, float(np.linalg.norm(b - a))) for a, b in zip(border[:-1], border[1:], strict=True)]
        full = max(e[2] for e in edges)
        a, b, self.width = max((e for e in edges if e[2] > full * .75),
                               key=lambda e: (e[0] + e[1]) @ np.asarray(spec["outward"]))
        self.origin = (a + b) / 2
        self.cross = (b - a) / self.width
        if self.cross @ np.asarray(spec["across"]) < 0.:
            self.cross *= -1.
        normal = np.array([-self.cross[1], self.cross[0]])
        self.out = normal if normal @ np.asarray(spec["outward"]) > 0. else -normal
        self.basis = np.column_stack([self.out, self.cross])
        inner = min(float((r - self.origin) @ self.out) for r in group)
        self.tread_probe_s = inner / 2
        if self.width < 3.8 or not .06 < self.rise < .24:
            raise ValueError(f"踏步宽度或高度不符合保存版几何 {self.component} {self.width:.3f} {self.rise:.3f}")

    def xy(self, s, u):
        return tuple(self.origin + self.out * s + self.cross * u)

    def local(self, xy):
        s, u = (np.asarray(xy) - self.origin) @ self.basis
        return float(s), float(u)

    def world(self, polygon):
        return sh.transform(polygon, lambda xy: xy @ self.basis.T + self.origin)

    def plane(self, polygon):
        return sh.transform(polygon, lambda xy: (xy - self.origin) @ self.basis)


class Entry:
    def __init__(self, key, spec, saved, tin, district, frozen):
        self.id = key
        self.spec = spec
        self.part = spec["part"]
        self.name = "一教西门" if key == "first_teaching" else "怀士堂北门"
        self.frame = StepFrame(spec, saved)
        self.component = self.frame.component
        self.face = tin.surface(self.frame.world(box(-9., -18., 13., 18.)), 2.)
        self.district = district
        self.stone_size = spec["nominal_stones_m"]
        self.toe = self.frame.stone_top_at_toe - .0045
        self.kerbs = Polygon()
        if self.id == "first_teaching":
            self.set_teaching()
        else:
            self.set_huaishi()
        footprint = shape(next(r["shape"] for r in frozen["mass_outlines"] if r["part_id"].endswith(self.part)))
        self.mask = shape2d(self.mask.difference(footprint.buffer(.018)))
        self.paved = shape2d(self.paved.intersection(self.mask))
        self.kerbs = shape2d(self.kerbs.intersection(self.mask).difference(footprint))
        self.paved = shape2d(self.paved.difference(self.kerbs))
        self.vegetated = shape2d(self.vegetated.intersection(self.mask).difference(self.paved.union(self.kerbs)))
        self.hardside = Polygon()
        if self.id=="first_teaching":
            south = self.spec["entrance_link_lateral_limits_m"][1]
            self.hardside = shape2d(self.mask.intersection(self.frame.world(box(-.1,-15.,5.,south+.41)))
                                    .difference(self.paved.union(self.vegetated)))
            reference_xy = self.frame.xy(1.4,-10.68)
            self.hardside_code = self.old(reference_xy)[1]
        self.boundary = self.mask.boundary
        for geo in (self.mask, self.paved, self.vegetated):
            sh.prepare(geo)

    @lru_cache(maxsize=50000)
    def old(self, xy):
        z, c = highest(self.face, xy, .035)
        if z is None:
            raise ValueError(f"保存版地面缺少样本 {self.name} {xy}")
        return z, c

    def set_teaching(self):
        f = self.frame
        half = f.width / 2 + self.spec["landing_side_extension_m"]
        depth = self.spec["landing_depth_m"]
        padding = self.spec["transition_on_each_end_m"]
        reach = self.spec["entrance_link_draw_m"]
        umin, umax = self.spec["entrance_link_lateral_limits_m"]
        toe_strip = f.world(box(-.032, -half, depth, half))
        # The south half meets the tagged cross-route near an already matched height.
        lead = Polygon([(-.020, umin), (reach, umin), (reach, umax - .28), (2.36, umax),
                        (depth, umax + .79), (-.020, umax + .79)])
        link = shape2d(f.world(lead).difference(self.district))
        self.paved = without_sliver_holes(shape2d(toe_strip.union(link)))
        self.mask = shape2d(f.world(box(-.055, -half-padding, 4.60, half+padding)).difference(self.district))
        # The planted return follows the north bank. The south side remains
        # continuous with the earlier forecourt surface.
        bank = Polygon([(depth-.02,-.85),(2.35,-1.02),(3.63,-1.18),(4.48,-1.04),
                        (4.48,half+padding),(depth-.02,half+padding)])
        self.vegetated = f.world(bank).intersection(self.mask).difference(self.paved)
        offsets = np.linspace(-half-padding-.15, half+padding+.15, 107)
        z_at_road, s_at_road = [], []
        for u in offsets:
            r = LineString([f.xy(0., u), f.xy(13., u)])
            crossing = [r.project(Point(c)) for v in curve_parts(r.intersection(self.district)) for c in v.coords]
            if not crossing:
                raise ValueError(f"西门横向断面无法连接景观道 {float(u):.2f}")
            s = min(crossing)
            s_at_road.append(s)
            z_at_road.append(self.old(f.xy(s, u))[0])
        self.offsets, self.road_s, self.road_z = offsets, np.array(s_at_road), np.array(z_at_road)

    def set_huaishi(self):
        f, cfg = self.frame, self.spec
        half, run = cfg["forecourt_half_width_m"], cfg["forecourt_run_m"]
        lo, hi = cfg["front_walk_lateral_limits_m"]
        near, far = cfg["front_walk_depth_limits_m"]
        forward = Polygon([(-.029, -half), (run - .24, -half), (run, -half + .20),
                           (run, half - .20), (run - .24, half), (-.029, half)])
        lateral = box(near, lo, far, hi)
        returns = sh.union_all([box(far-.05, -half-.13, .17, -2.60), box(far-.05, 2.60, .17, half+.13)])
        self.paved = shape2d(f.world(forward.union(lateral).union(returns)))
        self.mask = f.world(box(-3.30, lo-.95, run+.58, hi+.95))
        beds = sh.union_all([box(-3.18, a, near+.03, b) for a, b in cfg["side_planting"]])
        # Keep the documented narrow wall-side beds and the open forecourt end.
        self.vegetated = f.world(beds)
        k = cfg["stone_edge_width_m"]
        bed_edges = [box(near-k, a, near, b) for a, b in cfg["side_planting"]]
        pad_edges = [box(.55, u-k*.5, run-.34, u+k*.5) for u in (-half, half)]
        self.kerbs = f.world(sh.union_all([*bed_edges, *pad_edges]))

    @lru_cache(maxsize=100000)
    def elevation(self, xy):
        z, _ = self.old(xy)
        s, u = self.frame.local(xy)
        if self.id == "first_teaching":
            depth = self.spec["landing_depth_m"]
            half = self.frame.width/2 + self.spec["landing_side_extension_m"]
            road_s = float(np.interp(u, self.offsets, self.road_s))
            road_z = float(np.interp(u, self.offsets, self.road_z))
            blend = float(ease((s-depth*.86)/max(.4, road_s-depth*.86)))
            top = self.toe - .008 * max(0., min(s, depth))
            target = (1-blend)*top + blend*road_z
            width = float(ease((half+self.spec["transition_on_each_end_m"]-abs(u)) /
                               self.spec["transition_on_each_end_m"]))
            if s >= road_s-.031:
                return z
            start = float(ease((s+.060)/.035))
            fade = float(ease((road_s-s)/.32))
            return z + start*width*fade*(target-z)
        footing = float(ease(1.-abs(s)/1.95))
        across = float(ease((3.95-abs(u))/1.08))
        return z + footing*across*(self.toe-z)

    def zones(self):
        return ((self.paved, "paving"), (self.vegetated, "lawn"),
                (self.hardside, "adjacent_paving"),
                (shape2d(self.mask.difference(self.paved.union(self.vegetated).union(self.hardside))), "terrain"))


def kerb_units(entry, support, palette, code):
    mesh = Output()
    local = entry.frame.plane(entry.kerbs)
    for strip in polygons(local):
        a, b, c, d = strip.bounds
        axis = 0 if c-a > d-b else 1
        start, end = (a, c) if axis == 0 else (b, d)
        bands = np.linspace(start, end, ceil((end-start)/.64)+1)
        for lo, hi in zip(bands[:-1], bands[1:], strict=True):
            window = box(lo+.004, b-.02, hi-.004, d+.02) if axis == 0 else box(a-.02, lo+.004, c+.02, hi-.004)
            for p in polygons(entry.frame.world(strip.intersection(window))):
                cx = p.representative_point().coords[0]
                base, _ = highest(support, cx, .04)
                if base is None:
                    raise ValueError("石边座底无法回读")
                high = entry.spec["stone_edge_reveal_m"]
                # Bevel the upper rim of each small block while following the real
                # approach's slope along both of its visible contact edges.
                cap = next(polygons(p.buffer(-.013)), None)

                def field(xy, lift):
                    z, _ = highest(support, xy, .04)
                    return (base if z is None else z) + lift

                if cap is None or len(p.exterior.coords) != len(cap.exterior.coords):
                    prism(mesh, p, lambda q: field(q, high-.013), .105, code)
                    continue
                outer = list(p.exterior.coords)[:-1]
                inner = list(cap.exterior.coords)[:-1]
                first = min(range(len(inner)), key=lambda i: np.linalg.norm(np.subtract(outer[0],inner[i])))
                inner = inner[first:] + inner[:first]
                for j in range(len(outer)):
                    k = (j+1)%len(outer)
                    a0, b0 = outer[j], outer[k]
                    c0, d0 = inner[k], inner[j]
                    bevel = [(*a0, field(a0, high-.013)), (*b0, field(b0, high-.013)),
                             (*c0, field(c0, high)), (*d0, field(d0, high))]
                    mesh.add(bevel[:3], code)
                    mesh.add([bevel[i] for i in (0, 2, 3)], code)
                    wall = [(*a0, field(a0, -.062)), (*b0, field(b0, -.062)), bevel[1], bevel[0]]
                    mesh.add(wall[:3], code)
                    mesh.add([wall[i] for i in (0, 2, 3)], code)
                for tri in triangles(cap):
                    mesh.add([(*q, field(q, high)) for q in tri], code)
                for tri in triangles(p):
                    mesh.add([(*q, field(q, -.062)) for q in reversed(tri)], code)
    return row("CAMPUS/R06/HUAISHI/CURB", "怀士堂 · 草带石缘", "entry_curb", mesh, palette, ["HS-03", "R06-INFERRED"])


def make_units(entry, support, palette, edge, mats):
    frame = entry.frame
    # Use the previously checked slab fitter on the new entry TIN. These forecourts
    # are expressed in their own stair-aligned axes.
    adapter = SimpleNamespace(
        id=entry.id, label=entry.name,
        cfg={"flush_edge_width_m": .11, "stone_dimensions_m": entry.stone_size, "joint_m": .0065},
        origin=frame.origin, basis=frame.basis, core=entry.paved, junctions=[],
        sources=[("R05-SCENE", []), (entry.component, [])],
    )
    feature, counts, control, area = build_stones(adapter, entry.paved, support, palette, edge, mats)
    feature["id"] = f"CAMPUS/R06/ENTRY/{entry.part}"
    feature["name"] = entry.name+" · 找平平台与实体石铺地"
    feature["role"] = "entry_stone_paving"
    feature["source_ids"] = ["R05-SCENE", entry.component,
                             "SYSU-CE-348" if entry.id == "first_teaching" else "HS-03", "R06-INFERRED"]
    for sample in control:
        sample["case"] = entry.id
    return feature, counts, control, area


def topo_controls(entry):
    f = entry.frame
    checks = []
    offsets = np.linspace(-f.width*.38, f.width*.38, 9)
    for u in offsets:
        foot = f.xy(.115, u)
        tread = f.xy(f.tread_probe_s, u)
        checks.append({"u_m": float(u), "foot": list(foot), "tread": list(tread),
                       "first_tread_z_m": f.first_tread,
                       "desired_first_rise_m": f.rise, "foot_target_z_m": f.stone_top_at_toe})
    traces = []
    if entry.id == "first_teaching":
        courses = [-6.65, -4.62, -2.68]
    else:
        courses = [-1.52, 0., 1.52]
    for u in courses:
        end = float(np.interp(u, entry.offsets, entry.road_s)) if entry.id=="first_teaching" else 7.14
        samples = []
        for s in np.linspace(.055, end+.09, ceil(end/.13)+1):
            xy = f.xy(float(s), u)
            samples.append({"station_m": float(s), "xy": list(xy), "old_ground_z_m": entry.old(xy)[0],
                            "desired_ground_z_m": entry.elevation(xy)})
        traces.append({"u_m": u, "end_m": end, "samples": samples})
    return checks, traces


def retain_east_apron(entry, original):
    # The exported library component contains two separate prisms. Keep the east
    # entrance's vertices and faces verbatim in the R06 display copy.
    vertices = np.array(original["vertices"])
    faces = np.array(original["faces"])
    station = (vertices[:, :2] - entry.frame.origin) @ entry.frame.out
    near = station[faces[:, :3]] > -10.
    if np.any(np.any(near,axis=1) != np.all(near,axis=1)) or len(near)!=24 or np.count_nonzero(near[:,0])!=12:
        raise ValueError("一教原入口铺地未形成可独立保留的东西两块")
    v, f = compact(vertices,faces[~near[:,0]])
    return {"vertices":v.tolist(),"faces":f.tolist(),"materials":original["materials"]}


def main():
    cfg = load(ROOT / "入口参数.json")
    extracted = load(ROOT / "R05入口保存网格.json.gz")
    if extracted["source_blend_sha256"] != digest(BLEND05):
        raise ValueError("入口网格来源与冻结 R05 不符")
    frozen = load(R05 / "冻结空间索引.json")
    prior = load(R05 / "中轴精修装配数据.json.gz")
    palette = prior["palette"].copy()
    spec_codes = {
        "first_teaching": ("#b7b7aa", "#b9b6a8", ["#c9c9be", "#c5c5b8", "#cbcbc0"], "#a4ad95"),
        "huaishi": ("#a5a397", "#b4b2a4", ["#bfbdad", "#c4c1b4", "#b9b6a8", "#c6c4b7"], "#a2ad94"),
    }
    old_data = np.load(R05 / "精修后连续地表.npz")
    tin = CampusTIN(dict(vertices=old_data["vertices"], faces=old_data["faces"], materials=palette))
    old_data.close()
    frontages = {}
    for key in ("first_teaching", "huaishi"):
        spec = cfg[key]
        items = extracted["cases"][spec["part"]]["site_and_entries"]
        step = next(o for o in items if o["component"] == spec["component"])
        edge = shape(prior["districts"][spec["existing_road"]]) if "existing_road" in spec else Polygon()
        frontages[key] = Entry(key, spec, step, tin, edge, frozen)
    meshes, results, controls, traces, terrain_parts, changed_tiles, earthwork = [], {}, {}, {}, [], set(), {}
    for key, entry in frontages.items():
        mortar, curb, tones, green = spec_codes[key]
        joints = add_buffer(palette, f"文献支持 · R06 {entry.name} 铺缝", mortar)
        cutstone = add_buffer(palette, f"R06 {entry.name} · 平接切石边", curb)
        stones = [add_buffer(palette, f"R06 {entry.name} · 石材 {i+1}", c) for i, c in enumerate(tones)]
        grass = add_buffer(palette, f"R06 {entry.name} · 草坡", green)
        colors = {"paving":joints,"lawn":grass}
        grades = Output()
        cut, fill, span = 0., 0., []
        for region, kind in entry.zones():
            for tri in patches(region, cfg["grid_m"]):
                vertices = [(*q, entry.elevation(tuple(q))) for q in tri]
                center = tuple(np.mean(tri, axis=0))
                if kind=="adjacent_paving":
                    color = entry.hardside_code
                elif kind in colors:
                    color = colors[kind]
                else:
                    color = entry.old(center)[1]
                grades.add(vertices, color)
                a = area_m2(tri)
                span.extend(p[2]-entry.old(tuple(p[:2]))[0] for p in vertices)
                delta = float(np.mean(span[-3:]))
                fill += a*max(0., delta)
                cut += a*max(0., -delta)
                changed_tiles.add(tuple(int(np.floor(x/250.)) for x in center))
        terrain_parts.append(grades)
        support = Terrain(grades.vertices, grades.faces, palette)
        feature, counts, material_checks, area = make_units(entry, support, palette, cutstone, stones)
        meshes.append(feature)
        if not entry.kerbs.is_empty:
            meshes.append(kerb_units(entry, support, palette, cutstone))
        foot, path = topo_controls(entry)
        results[key] = {
            "part": entry.part, "name": entry.name, "foot_component": entry.component,
            "toe_xyz_m": [*entry.frame.origin, entry.frame.stone_top_at_toe],
            "first_tread_z_m": entry.frame.first_tread, "original_display_rise_m": entry.frame.rise,
            "first_tread_run_m": -2.*entry.frame.tread_probe_s,
            "width_m": entry.frame.width, "edited_ground_area_m2": entry.mask.area,
            "paving_top_area_m2": area, "projected_new_paved_area_m2": entry.paved.area,
            "cut_display_m3": cut, "fill_display_m3": fill, "max_cut_m": -min(span), "max_fill_m": max(span),
            "unit_count": counts,
        }
        print("FIT", key, results[key], flush=True)
        controls[key] = {"stairs": foot, "stones": material_checks}
        traces[key] = path
        earthwork[key] = {"mask": mapping(entry.mask), "paving": mapping(entry.paved)}
    key = "continuous_stone_paving_at_both_stair_toes"
    original = next(o for o in extracted["cases"]["000291"]["site_and_entries"] if o["component"] == key)
    retained = retain_east_apron(frontages["first_teaching"], original)
    site_display_copies = {"000291": {key: retained}}
    v, f, leftovers = tin.outside([q.mask for q in frontages.values()])
    for patch in (leftovers, *terrain_parts):
        v, f = append_arrays(v, f, patch.vertices, patch.faces)
    v, f = zip_compact(v, f)
    np.savez_compressed(ROOT / "精修后连续地表.npz", vertices=v, faces=f)
    tree_moves = {}
    for item in load(R05 / "树冠试配点位与来源.json")["points"]:
        x,y,_ = item["xy_z_m"]
        p = Point(x,y)
        for entry in frontages.values():
            if entry.mask.covers(p):
                tree_moves[item["id"]] = None if entry.paved.covers(p) else entry.elevation((x,y))
    put_gzip(ROOT / "入口装配数据.json.gz", {
        "source_sha256": extracted["source_blend_sha256"], "affected_tiles": sorted(changed_tiles),
        "palette": palette, "objects": meshes, "areas": earthwork, "controls": controls, "tree_moves": tree_moves,
        "site_display_copies": site_display_copies,
    })
    write(ROOT / "入口接地与挖填记录.json", {"sites": results, "readback_profiles": traces})


if __name__ == "__main__":
    main()

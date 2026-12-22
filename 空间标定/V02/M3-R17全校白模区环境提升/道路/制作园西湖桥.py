"""Build a reversible West Lake bridge candidate around the locked OSM crossing."""

from collections import Counter
from itertools import pairwise
import json

import numpy as np
import shapely as sh
from shapely.geometry import Point, Polygon, mapping, shape

from 制作道路补件 import HERE, R04, R09, TIN, frame
from 预审道路网 import FROZEN
from survey import TiledTin, digest, read, write_gzip


WAY = "way/301319408"
WATER_ID = "way/300917761"
WATER = R04 / "精修几何指标.json"
RECORD = HERE / "园西湖桥白模补件.json.gz"
MASK = HERE / "园西湖桥避让.geojson"
WIDTH = 2.0
ABUTMENTS = (.10, 34.32)
SPANS = ((7.24, 13.56, .68), (14.21, 20.93, .83), (21.63, 28.32, .72))


class BridgeSection:
    def __init__(self, line, level, ends):
        self.line = line
        self.anchor, self.normal = frame(line, 0.)
        self.tangent = np.array([self.normal[1], -self.normal[0]])
        self.water = level
        self.start, self.end = ends
        self.n_front = np.linspace(1.33, 5.65, 8)
        self.n_top = np.linspace(self.start, 14.24, 9)
        self.s_front = np.linspace(28.82, 33.36, 8)
        self.s_top = np.linspace(14.11, self.end, 9)
        self.stairs = np.concatenate([self.n_front, self.s_front])

    def world(self, s, across, z):
        xy = self.anchor + s * self.tangent + across * self.normal
        return [float(xy[0]), float(xy[1]), float(z)]

    def top(self, s):
        if s <= self.n_front[-1]:
            return self.n_top[np.searchsorted(self.n_front, s, side="right")]
        if s >= self.s_front[0]:
            return self.s_top[np.searchsorted(self.s_front, s, side="right")]
        t = (s-self.n_front[-1]) / (self.s_front[0]-self.n_front[-1])
        return (1-t)*14.24 + t*14.11 + .31*np.sin(np.pi*t)

    def deck_trace(self, left, right):
        interior = [float(s) for s in self.stairs if left < s < right]
        interior.extend(float(s) for s in np.arange(5.8, 28.8, .32) if left < s < right)
        trace = [(left, self.top(left))]
        for s in sorted(interior):
            if s in self.stairs:
                trace.append((s, self.top(s-1e-5)))
            trace.append((s, self.top(s)))
        trace.append((right, self.top(right)))
        return trace

    def arch(self, span, station):
        left, right, rise = span
        x = min(1., max(0., (station-left)/(right-left)))
        return self.water - .045 + rise * (4*x*(1-x))**.75

    def solid_bottom(self):
        result = [(0., 13.025), (1.25, 12.98), (3.7, 12.74), (5.8, self.water-.47)]
        for span in SPANS:
            left, right, _ = span
            result.append((left, self.water-.60))
            result.extend((float(s), self.arch(span, s)) for s in np.linspace(left, right, 24))
            result.append((right, self.water-.60))
        result.extend([(29.2, self.water-.55), (32.0, 12.67), (self.line.length, 12.705)])
        return result


class Solids:
    def __init__(self, section):
        self.section = section
        self.vertices = []
        self.faces = []
        self.material = []

    def extrude(self, outline, low, high, style):
        shape2d = sh.orient_polygons(Polygon(outline))
        if not shape2d.is_valid or shape2d.area < 1e-6:
            raise ValueError(f"园西湖桥纵剖无法闭合 {style}")
        perimeter = list(shape2d.exterior.coords)[:-1]
        vertices = [self.section.world(s, y, z) for y in (low, high) for s, z in perimeter]
        indices = {pair: i for i, pair in enumerate(perimeter)}
        n = len(perimeter)
        triangles = sh.constrained_delaunay_triangles(shape2d).geoms
        near = [[indices[p] for p in list(sh.orient_polygons(triangle).exterior.coords)[:-1]] for triangle in triangles]
        far = [[i+n for i in reversed(face)] for face in near]
        strip = [[a, a+n, b+n, b] for a, b in pairwise(list(range(n))+[0])]
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend([[i+offset for i in face] for face in near+far+strip])
        self.material.extend([style] * (len(near)+len(far)+len(strip)))

    def addition(self, key, title, kind):
        edges = Counter(tuple(sorted(edge)) for face in self.faces for edge in pairwise(face+[face[0]]))
        if any(uses != 2 for uses in edges.values()):
            raise ValueError(f"园西湖桥构件开口 {key}")
        return {"id": f"CAMPUS/R17/BRIDGE/WESTLAKE/{key}", "name": title, "kind": kind,
                "vertices": self.vertices, "faces": self.faces, "surface_style": self.material}


def create_body(section):
    body = Solids(section)
    outline = section.solid_bottom() + list(reversed(section.deck_trace(0., section.line.length)))
    body.extrude(outline, -WIDTH/2, WIDTH/2, "stone_body")
    return body.addition("BODY", "园西湖石拱桥 · 桥身、踏步与桥台候选", "bridge_body")


def create_caps(section):
    caps = Solids(section)
    trace = section.deck_trace(1.0, section.line.length-1.)
    foot = [(s, z-.014) for s, z in trace]
    top = [(s, z+.76) for s, z in trace]
    for lo, hi in ((-1.085, -.85), (.85, 1.085)):
        caps.extrude(foot + list(reversed(top)), lo, hi, "stone_parapet")
    breaks = sorted(set(np.concatenate([np.linspace(1.0, section.line.length-1., 36), section.stairs])))
    for s0, s1 in pairwise(breaks):
        if s1-s0 < .018:
            continue
        for lo, hi in ((-1.10, -.835), (.835, 1.10)):
            trace = section.deck_trace(s0+.004, s1-.004)
            cap_bottom = [(s, z+.758) for s, z in trace]
            cap_top = [(s, z+.837) for s, z in trace]
            caps.extrude(cap_bottom + list(reversed(cap_top)), lo, hi, "stone_cap")
    return caps.addition("PARAPETS", "园西湖石拱桥 · 两侧石栏与分段压顶候选", "bridge_parapet")


def create_ring(section):
    stones = Solids(section)
    for span in SPANS:
        for s0, s1 in pairwise(np.linspace(span[0], span[1], 15)):
            points = np.linspace(s0+.004, s1-.004, 4)
            edge = [(float(s), section.arch(span, float(s))+.012) for s in points]
            outer = [(s, z+.188) for s,z in edge]
            for lo, hi in ((-1.040, -.993), (.993, 1.040)):
                stones.extrude(edge + list(reversed(outer)), lo, hi, "arch_ring")
    return stones.addition("ARCH-STONES", "园西湖石拱桥 · 纵剖拱券砌块候选", "bridge_arch_stone")


def bridge_controls(tin, section):
    footing = [section.world(s, offset, 0.)[:2] for s in (.18,.52,1.15,3.05,5.8,29.25,31.05,33.6,34.27)
               for offset in (-.80, 0., .80)]
    samples = tin.sample(footing, full=True)
    if not np.isfinite(samples["dry_z"]).all():
        raise ValueError("园西湖桥干岸脚点需与实际地表接触")
    landings = [section.world(s, offset, section.top(s)) for s in (.12,.34,.58,33.7,34.,34.29)
                for offset in (-.68, 0., .68)]
    crossing = np.linspace(.14, section.line.length-.13, 188)
    lookup = [(float(s), section.top(float(s))) for s in crossing if np.min(abs(section.stairs-s)) > .026]
    probes = [section.world(s, off, z) for s,z in lookup for off in (-.62, 0., .62)]
    max_rise = float(max(a for stairs in (section.n_top, section.s_top) for a in abs(np.diff(stairs))))
    supply = [{"origin": section.world(s, -1.42, section.water+.25),
               "direction": [float(x) for x in section.normal]+[0.], "expect_hit": code}
              for s, code in [(np.mean(span[:2]), False) for span in SPANS] + [(13.9, True), (21.3, True)]]
    wet_controls = [section.world(float(s), off, section.water) for s in (8.25,12.1,15.9,20.1,24.9,27.0)
                    for off in (-1.5,1.5)]
    return {"dry_support": [[*pair, float(z)] for pair,z in zip(footing, samples["dry_z"], strict=True)],
            "landings": landings, "walking_surface_xyz": probes, "max_design_tread_rise_m": max_rise,
            "apertures_cross_checks": supply, "water_side_xyz": wet_controls}


def run():
    frozen, lake_settings = read(FROZEN), read(WATER)
    line = shape(next(row["geometry_local"] for row in frozen["roads"] if row["osm_id"] == WAY))
    lake = next(row for row in lake_settings["lakes"] if row["id"] == WATER_ID)
    wet_outline = shape(lake["water_outline_display"])
    wetline = line.intersection(wet_outline)
    wet_stations = [line.project(Point(xy)) for xy in wetline.coords]
    if not (wet_stations[0] < SPANS[0][0] < SPANS[-1][1] < wet_stations[1]):
        raise ValueError("园西湖桥拱脚与当前显示水线关系变化")
    width_control = [frame(line, s)[0]+frame(line, s)[1]*w for s in ABUTMENTS for w in (-.87, 0., .87)]
    tin = TiledTin(TIN)
    values = tin.sample(width_control, full=True)["dry_z"].reshape(2,3)
    if not np.isfinite(values).all() or np.ptp(values, axis=1).max() > .025:
        raise ValueError("园西湖桥两岸需要独立踏步接坡方案")
    section = BridgeSection(line, lake["level_display_m"], np.round(values.max(axis=1)+.007, 4))
    if np.linalg.norm(np.asarray(section.world(line.length,0.,0.)[:2]) - line.coords[-1]) > .001:
        raise ValueError("园西湖桥的候选纵轴未到达冻结另一端")
    items = [create_body(section), create_caps(section), create_ring(section)]
    walk_strip = line.buffer(1.10, cap_style="flat")  # Include the projecting parapet caps.
    result = {"schema_version": 1, "source_osm_way": WAY, "source_role": "independent_existing_bridge_deck",
              "old_scene_object": "园西湖步桥试显", "old_stable_id": WAY+"/bridge", "width_status": "inferred_M2_display",
              "width_m": WIDTH, "parapet_status": "inferred", "span_count_status": "inferred", "step_count_status": "inferred",
              "water_level_m": section.water, "distance_along_osm_m": line.length,
              "showing_water_stations_m": wet_stations, "showing_water_length_m": wetline.length,
              "spans_m": SPANS, "foundation_level_m": section.water-.60,
              "footing_level_status": "inferred below prior water display with no bathymetric survey",
              "evidence_ids": ["WESTLAKE-2026", "SYSU-2024-WESTWORKS", "FROZEN-OSM", "R09-TIN"],
              "sources": [{"path": str(p.relative_to(R09.parent)), "sha256": digest(p)} for p in (FROZEN, WATER, TIN)],
              "repairs": items, "controls": bridge_controls(tin, section)}
    write_gzip(RECORD, result)
    mask = {"type": "FeatureCollection", "coordinate_contract": "V01 local XY in metres", "features": [
        {"type": "Feature", "id": "CAMPUS/R17/BRIDGE/WESTLAKE", "geometry": mapping(walk_strip),
         "properties": {"id": "CAMPUS/R17/BRIDGE/WESTLAKE", "kind": "paving", "source_component": WAY}}]}
    MASK.write_text(json.dumps(mask, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("园西湖桥候选", len(items), sum(len(item["faces"]) for item in items), wetline.length,
          len(result["controls"]["walking_surface_xyz"]))


if __name__ == "__main__":
    run()

"""Derive building-local terrain and canopy profiles from signed scene readbacks."""
from collections import Counter
from hashlib import file_digest
from itertools import product
import json
from math import cos, radians, sin
from pathlib import Path

import numpy as np

from fabric_rules import HERE, PARAMETERS, eligible, location

WORK = HERE.parent / "工作"
SIDES = ("east", "west", "north", "south")
AXES = ((0, 1, 1), (0, -1, 1), (1, 1, 0), (1, -1, 0))


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def source_sha(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def spread_box(lo, hi):
    return np.asarray(list(product(*zip(lo, hi))))


class Terrain:
    def __init__(self, triangle_file, material_index):
        self.dataset = np.load(triangle_file)
        self.info = [r for r in material_index if r["kind"] in {"soil", "paving", "city"} and r["token"] in self.dataset]

    def query(self, xy, z0):
        lo, hi = xy.min(0)-.05, xy.max(0)+.05
        possible = [r for r in self.info if
                    np.all(np.array(r["box"][0])[:2] <= hi) and np.all(np.array(r["box"][1])[:2] >= lo)]
        best = [[] for _ in xy]
        for info in possible:
            tri = self.dataset[info["token"]]
            tlo, thi = tri.min(1), tri.max(1)
            select = np.all(tlo[:, :2] <= hi, axis=1) & np.all(thi[:, :2] >= lo, axis=1)
            if not select.any():
                continue
            tri, tlo, thi = tri[select], tlo[select], thi[select]
            # Top-facing triangles only. Barycentric interpolation retains the model's actual height.
            edge_a, edge_b = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
            determinant = edge_a[:, 0]*edge_b[:, 1] - edge_a[:, 1]*edge_b[:, 0]
            for i, dot in enumerate(xy):
                ids = np.where(np.all(tlo[:, :2] <= dot, axis=1) & np.all(thi[:, :2] >= dot, axis=1)
                               & (abs(determinant) > 0.00000001) & (tlo[:, 2] > z0-6) & (thi[:, 2] < z0+6))[0]
                if len(ids) == 0:
                    continue
                e, f, det = edge_a[ids], edge_b[ids], determinant[ids]
                offset = dot - tri[ids, 0, :2]
                a = (offset[:, 0]*f[:, 1]-offset[:, 1]*f[:, 0])/det
                b = (e[:, 0]*offset[:, 1]-e[:, 1]*offset[:, 0])/det
                within = (a >= -.0001) & (b >= -.0001) & (a+b <= 1.0001)
                if not within.any():
                    continue
                z = tri[ids, 0, 2] + a*e[:, 2] + b*f[:, 2]
                best[i].extend((float(v), info["key"]) for v in z[within])
        return best


def wall_bounds(part, rows):
    boxes = []
    for o in rows:
        if o["type"] != "MESH":
            continue
        props = o["props"]
        cid = o["id"].lower()
        role = props.get("role", "")
        c = o["collection"]
        if not eligible(part, cid, role, c) or location(part, cid, role, props.get("room_id", ""), c) == "inside":
            continue
        if part == "GATE":
            relevant = role == "stone_post"
        else:
            relevant = role in {"wall", "foundation", "column", "portal", "plinth"} and not cid.startswith(("r-", "roof.", "roof/"))
        if relevant:
            a, b = np.array(o["min"]), np.array(o["max"])
            if (b[2]-a[2]) >= .23 and b[2] >= PARAMETERS[part]["foot_reference_z_m"]-.7:
                boxes.append((a, b))
    return np.asarray(boxes)


def canopy(trees):
    bounds = np.asarray([t["bounds"] for t in trees if t.get("bounds")])
    return bounds[:, :, :2].mean(1), (bounds[:, 1, :2]-bounds[:, 0, :2])*.5, bounds[:, 1, 2]


def conditions(part, rows, terrain, trees):
    profile = PARAMETERS[part]
    boxes = wall_bounds(part, rows)
    assert len(boxes), part
    zref = profile["foot_reference_z_m"]
    frame_xy = (boxes[:, 0, :2].min(0)+boxes[:, 1, :2].max(0))*.5
    angle = radians(profile["axis_deg"])
    rotate = np.array([[cos(angle), -sin(angle)], [sin(angle), cos(angle)]])
    all_xy = np.array([(spread_box(a[:2], b[:2])-frame_xy)@rotate for a, b in boxes])
    low, high = all_xy.min(1), all_xy.max(1)
    lower = low.min(0)
    upper = high.max(0)
    near_ground = (boxes[:, 0, 2] < zref+3.0) & (boxes[:, 1, 2] > zref-2.7)
    roots, radius, treetop = trees
    contacts = Counter()
    out = {}
    for i, name in enumerate(SIDES):
        d, sign, u = AXES[i]
        us = np.linspace(lower[u] - .4, upper[u] + .4, min(103, max(18, round((upper[u]-lower[u])/.85))))
        positions = np.zeros((len(us), 2))
        near_heights = np.full(len(us), zref)
        for j, station in enumerate(us):
            mask = (low[:, u]-.4 < station) & (high[:, u]+.4 > station) & near_ground
            if np.any(mask):
                indices = np.where(mask)[0]
                boundaries = high[indices, d] if sign == 1 else low[indices, d]
                best = indices[int(np.argmax(sign*boundaries))]
                edge = high[best, d] if sign == 1 else low[best, d]
                near_heights[j] = np.clip(boxes[best, 0, 2]+.18, zref-2.7, zref+3.0)
            else:
                edge = upper[d] if sign == 1 else lower[d]
            positions[j, u] = station
            positions[j, d] = edge+sign*.48
        xy = positions@rotate.T+frame_xy
        matches = terrain.query(xy, zref)
        grades = []
        for j, found in enumerate(matches):
            if found:
                _, z, key = min((abs(z-near_heights[j]), z, key) for z, key in found)
                contacts[key] += 1
            else:
                z = near_heights[j]
                contacts["外墙底标高推定"] += 1
            grades.append(z)
        z = np.asarray(grades)
        # Waterlogged ground and overhanging crowns are local. Canopy effect fades with actual XY distance.
        if len(roots):
            delta = (xy[:, None, :]-roots[None, :, :])/np.maximum(radius[None, :, :]+1.7, .1)
            heightmask = np.clip((treetop[None, :]-z[:, None]-2.)/7.5, 0, 1)
            shade = np.clip((np.exp(-np.sum(delta**2, axis=2)*.88)*heightmask).max(1), 0, .97)
        else:
            shade = np.zeros(len(us))
        out[name] = np.round(np.stack((us, z, shade), axis=1), 5).tolist()
    return {"origin": [*frame_xy.tolist(), zref], "sides": out, "supporting_sample_sources": dict(contacts)}


def main():
    triangle_file = WORK / "场地.npz"
    index_file = WORK / "地表索引.json"
    tree_file = WORK / "乔木索引.json"
    indexed = HERE / "工作/原建筑材质与部件.json"
    scene_objects = read(indexed)
    terrain = Terrain(triangle_file, read(index_file))
    trees = canopy(read(tree_file))
    data = {
        "method": "固定 R16.1 取样，以四向墙脚附近三角内插原显示面，以临近真实树冠包络推定遮阴。",
        "source_sha256": {p.name: source_sha(p) for p in (triangle_file, index_file, tree_file)},
        "value_columns": ["local_facade_station_m", "z_world_model_m", "canopy_coverage_estimate"],
    }
    for part in PARAMETERS:
        data[part] = conditions(part, scene_objects[part], terrain, trees)
        print(part, Counter(data[part]["supporting_sample_sources"]), flush=True)
    (HERE / "周边遮阴与地面.json").write_text(json.dumps(data, ensure_ascii=False, indent=1)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()

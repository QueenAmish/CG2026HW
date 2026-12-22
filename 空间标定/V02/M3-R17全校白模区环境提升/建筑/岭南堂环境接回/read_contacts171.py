"""Measure the actual R17 terrain and tree contacts there before selecting work."""

from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import Point, shape


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
OLD = STAGE.parent / "M3-R16北湖西岸岭南学院连续景观"
sys.path.insert(0, str(HERE.parent / "门坪复查"))
from analyze_contacts17 import TriangleRaycast

ORIGIN = np.array((129.58828666326875, 399.92722986371024))
AXIS = np.array(((.9833415862119027, .18176722704123321),
                 (-.18176722704123321, .9833415862119027)))


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf8") as f:
            return json.load(f)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_region(tag):
    data = read(HERE / "读取" / (tag + "-实网格.json"))
    bank = np.load(HERE / "读取" / (tag + "-实网格.npz"))
    xyz, source, face = [], [], []
    for i, row in enumerate(data["objects"]):
        key = row["key"]
        xyz.append(bank[key])
        source.append(np.full(len(bank[key]), i))
        face.append(bank["slots_" + key][:, 0])
    return data, bank, TriangleRaycast(np.concatenate(xyz), np.concatenate(source), np.concatenate(face))


def rays(positions, meta, tree):
    records = []
    hits = tree.vertical(np.asarray(positions))
    for p, trace in zip(positions, hits, strict=True):
        best = {}
        for h, i, face, normal in trace:
            if normal > .45:
                o = meta[i]
                best.setdefault(o["id"], {"z_m": round(h,6), "face": face, "kind": o["kind"]})
        records.append({"xy": np.asarray(p).round(6).tolist(), "hits": best})
    return records


def north():
    tag = "north"
    data, _, tree = load_region(tag)
    labels, grid = [], []
    for u in (-7.24, -6.0, -4.05, -2.14, 0., 2.14, 4.05, 6.0, 7.24):
        for v in (17.55, 18.04, 19.45, 20.18, 20.56, 20.81, 21.06, 21.31, 21.56, 22.4, 23.42, 24.27, 25.0):
            labels.append((u,v))
            grid.append(ORIGIN + AXIS @ (u,v))
    stats = rays(grid, data["objects"], tree)
    for uv, row in zip(labels, stats):
        row["uv"] = uv
    return stats


def south():
    tag = "south"
    data, _, tree = load_region(tag)
    bounds = read(OLD / "建筑/超泉/接地与通行留白.geojson")
    ring = np.array(bounds["features"][0]["geometry"]["coordinates"][0][:-1])
    center = np.array([113.63319500670822, 334.66372566198703])
    points = []
    for r in (0., .50, .90, .993, 1., 1.03, 1.09, 1.19, 1.30, 1.3617, 1.41):
        for i, a in enumerate(ring):
            b = ring[(i+1)%len(ring)]
            for alpha in (.0, .25, .50, .75):
                p = center + r * (a + (b-a)*alpha - center)
                points.append((r, i, alpha, p))
    stats = rays([p[3] for p in points],data["objects"],tree)
    for spec, row in zip(points, stats):
        row.update(ring=spec[0], side=spec[1], fraction=spec[2])
    axis = []
    for y in range(346,389):
        for x in (104.00, 108.25, 113.63, 119., 123.65, 128., 133.):
            axis.append((x, y))
    return stats, rays(axis,data["objects"],tree)


def write():
    n = north()
    s, yard = south()
    ret = {"north": n, "fountain": s, "south_court": yard}
    (HERE / "读取/当前地表与脚点.json").write_text(json.dumps(ret, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    for name, rows in ret.items():
        found = defaultdict(list)
        for row in rows:
            for key, h in row["hits"].items():
                found[key].append(h["z_m"])
        print(name, len(rows), [(k,len(a),round(min(a),3),round(max(a),3)) for k,a in sorted(found.items())])
    for nrow in n:
        if nrow["uv"][0] == 0.:
            print("axis north",nrow["uv"],[(k,r["z_m"]) for k,r in nrow["hits"].items()])


if __name__ == "__main__":
    write()

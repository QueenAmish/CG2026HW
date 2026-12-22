"""Subdivide estimated flagstones on the unaltered saved land triangles."""

import json
from math import floor
from pathlib import Path
import random

import numpy as np
from shapely import MultiPoint, Point, Polygon, STRtree, box, constrained_delaunay_triangles, get_parts, set_precision, voronoi_polygons
from shapely.geometry import shape
from shapely.geometry.polygon import orient

from map_west import load
from plan_west import FOOTPRINT, NORTH, PRECHECK, SOUTH


HERE = Path(__file__).resolve().parent
WORK = HERE / "工作"
GRID = .00001


def fresh():
    return {"xyz": [], "faces": [], "slots": []}


def merge(target, extra):
    offset = len(target["xyz"])
    target["xyz"].extend(extra["xyz"])
    target["faces"].extend(tuple(index + offset for index in f) for f in extra["faces"])
    target["slots"].extend(extra["slots"])


class PublicSurface:
    def __init__(self, meta, package, area):
        self._polygons, self._planes, self._ids = [], [], []
        source_ids = (6, 7, 8, 9)
        for index in source_ids:
            triangles, slots = package[f"p{index}"], package[f"m{index}"]
            low, high = triangles[:, :, :2].min(1), triangles[:, :, :2].max(1)
            minx, miny, maxx, maxy = area.bounds
            select = (low[:, 0] <= maxx) & (low[:, 1] <= maxy) & (high[:, 0] >= minx) & (high[:, 1] >= miny)
            for xyz, slot in zip(triangles[select], slots[select], strict=True):
                specimen = Polygon(xyz[:, :2])
                mat = meta["objects"][index][3][int(slot)]
                if specimen.area < 1e-6 or not area.intersects(specimen) or "园西湖" in mat:
                    continue
                xy = xyz[:, :2]
                v = xyz[:, 2]
                gradient = np.linalg.solve(xy[1:] - xy[:1], v[1:] - v[0])
                if np.linalg.norm(gradient) > 1.0:
                    continue
                self._polygons.append(set_precision(specimen, GRID))
                self._planes.append((gradient[0], gradient[1], v[0] - np.sum(gradient * xy[0])))
                self._ids.append((meta["objects"][index][0], mat))
        self._tree = STRtree(self._polygons)

    def height(self, x, y):
        point = Point(x, y)
        options = self._tree.query(point.buffer(.0001), predicate="intersects")
        candidates = [(gx * x + gy * y + start, *self._ids[i]) for i in options
                      for gx, gy, start in [self._planes[i]] if self._polygons[i].distance(point) < .00007]
        if not candidates:
            raise ValueError(f"No public grade near {(x, y)}")
        return max(candidates)

    def cells(self, outline):
        indices = self._tree.query(outline, predicate="intersects")
        for i in indices:
            part = self._polygons[i].intersection(outline, grid_size=GRID)
            if part.area <= 5e-10:
                continue
            for polygon in get_parts(part):
                if polygon.geom_type == "Polygon" and polygon.area > 5e-10:
                    yield from get_parts(constrained_delaunay_triangles(polygon))


def solid(surface, outline, top, bottom, tone):
    """Close every exposed edge after partitioning along the actual grade faces."""
    edge_faces, seen_faces = {}, set()
    vertices, lookup, filled = [], {}, []
    for polygon in surface.cells(outline):
        corners = [tuple(round(value, 5) for value in xy) for xy in orient(polygon).exterior.coords[:-1]]
        if len(set(corners)) != 3:
            continue
        face = []
        for xy in corners:
            if xy not in lookup:
                lookup[xy] = len(vertices)
                vertices.append((*xy, surface.height(*xy)[0]))
            face.append(lookup[xy])
        member = tuple(sorted(face))
        if member in seen_faces:
            continue
        seen_faces.add(member)
        for a, b in zip(face, face[1:] + face[:1]):
            edge_faces.setdefault(tuple(sorted((a, b))), []).append(len(filled))
        filled.append(face)
    if not filled or max(map(len, edge_faces.values())) > 2:
        raise ValueError("Missing or overlapping parent triangles beneath a stone polygon")
    actual = sum(Polygon([vertices[i][:2] for i in f]).area for f in filled)
    if abs(actual - outline.area) > max(.0002, outline.area * .002):
        raise ValueError(f"Walking surface crossed a seam in the supporting grade: {actual} vs {outline.area}")
    mesh = fresh()
    missing = set(range(len(filled)))
    while missing:
        stack = [min(missing)]
        part = []
        missing.difference_update(stack)
        while stack:
            face = filled[stack.pop()]
            part.append(face)
            for a, b in zip(face, face[1:] + face[:1]):
                connected = [i for i in edge_faces[tuple(sorted((a, b)))] if i in missing]
                stack.extend(connected)
                missing.difference_update(connected)
        indices = sorted({i for face in part for i in face})
        remap = {old: index for index, old in enumerate(indices)}
        points = [vertices[i] for i in indices]
        count = len(indices)
        roof = [tuple(remap[i] for i in face) for face in part]
        edges = [(remap[a], remap[b]) for face in part for a, b in zip(face, face[1:] + face[:1])
                 if len(edge_faces[tuple(sorted((a, b)))]) == 1]
        faces = roof + [tuple(i + count for i in reversed(f)) for f in roof]
        faces += [(b, a, a + count, b + count) for a, b in edges]
        merge(mesh, {"xyz": [(x, y, z + top) for x, y, z in points] + [(x, y, z + bottom) for x, y, z in points],
                     "faces": faces, "slots": [tone] * len(faces)})
    return mesh


def stones(outline, seed):
    rng = random.Random(seed)
    a, b, c, d = outline.bounds
    samples = []
    for iy in range(floor((b - .95) / .51), floor((d + 1.1) / .51) + 1):
        for ix in range(floor((a - .95) / .53), floor((c + 1.1) / .53) + 1):
            samples.append((ix * .53 + rng.uniform(-.209, .209), iy * .51 + rng.uniform(-.205, .205)))
    for cell in get_parts(voronoi_polygons(MultiPoint(samples), extend_to=outline.envelope)):
        fit = cell.intersection(outline)
        for polygon in get_parts(fit):
            if polygon.geom_type != "Polygon" or polygon.area < .026:
                continue
            inner = polygon.buffer(-rng.uniform(.007, .011), join_style=2)
            for fragment in get_parts(inner):
                if fragment.area > .018:
                    yield set_precision(fragment, GRID), rng.randrange(5), rng.uniform(.009, .015)


def probe_catalogue(proof, bridge, footways, surface):
    origin = np.asarray(bridge["origin"])
    down, across = np.asarray(bridge["frame"])
    end = origin + down * bridge["length"]
    probes = {"bridge": [], "walk": [], "north_exit": []}
    for name, start, direction in ((NORTH, origin, -down), (SOUTH, end, down)):
        for lateral in (-.69, -.35, 0., .35, .69):
            in_bridge = start - direction * .045 + across * lateral
            on_stone = start + direction * .088 + across * lateral
            probes["bridge"].append([name, list(in_bridge), list(on_stone), surface.height(*on_stone)[0]])
        polygon = footways[name]
        low_x, low_y, high_x, high_y = polygon.bounds
        for x in np.linspace(low_x, high_x, 17):
            for y in np.linspace(low_y, high_y, 29):
                if polygon.contains(Point(x, y)) and polygon.boundary.distance(Point(x, y)) > .10:
                    z, comp, mat = surface.height(x, y)
                    probes["walk"].append([name, x, y, z, comp, mat])
    axis = shape(proof["parts"][NORTH]["centerline"])
    end = np.asarray(axis.coords[-1])
    direction = end - np.asarray(axis.coords[-2])
    direction /= np.linalg.norm(direction)
    lateral = np.asarray((direction[1], -direction[0]))
    for offset in (-.70, -.37, .0, .37, .70):
        for inset in np.arange(-.9, .9, .008):
            x, y = end + direction * inset + lateral * offset
            if "临水石面 · e893d3930" in surface.height(x, y)[2] and footways[NORTH].covers(Point(x, y)):
                before = end + direction * (inset - .06) + lateral * offset
                after = end + direction * (inset + .07) + lateral * offset
                probes["north_exit"].append([list(before), list(after), surface.height(*after)[0]])
                break
    if len(probes["north_exit"]) < 3:
        raise ValueError("The new paving does not meet the existing upper shore walk")
    return probes


def main():
    WORK.mkdir(exist_ok=True)
    metadata, terrain, bridge = load()
    outline = json.loads(FOOTPRINT.read_text(encoding="utf8"))
    proof = json.loads(PRECHECK.read_text(encoding="utf8"))
    footways = {item["id"]: set_precision(shape(item["geometry"]), GRID) for item in outline["features"]}
    scope = box(-478., -405., -449., -358.)
    surface = PublicSurface(metadata, terrain, scope)
    saved = {"parts": {}, "refs": {"geometry_source": metadata["source"], "grade_source": metadata["sha"]}}
    for name, polygon in footways.items():
        mortar = solid(surface, polygon, .0045, -.033, 0)
        flagstones = fresh()
        count = 0
        for fragment, tone, relief in stones(polygon, 541 if name == NORTH else 673):
            merge(flagstones, solid(surface, fragment, relief, -.009, tone))
            count += 1
        saved["parts"][name] = {"bed": mortar, "stones": flagstones, "stone_count": count}
    saved["checks"] = probe_catalogue(proof, bridge, footways, surface)
    output = WORK / "桥头按实网三角生成.json"
    output.write_text(json.dumps(saved, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(output, [(key, row["stone_count"], len(row["stones"]["faces"])) for key, row in saved["parts"].items()])


if __name__ == "__main__":
    main()

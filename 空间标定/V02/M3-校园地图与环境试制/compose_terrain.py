"""Trim the massing terrain under local site meshes and ease their exterior seams."""

import argparse
from collections import defaultdict
import gzip
import json
from math import ceil
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, shape


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
GRID = .00001
MIN_AREA = 5e-8
TRANSITION_WIDTH = 4.0


def load(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as stream:
        return json.load(stream)


def triangles(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type == "Polygon" and geometry.area > MIN_AREA:
        for item in sh.constrained_delaunay_triangles(geometry).geoms:
            if item.area > MIN_AREA:
                yield list(sh.orient_polygons(item).exterior.coords)[:3]
    elif geometry.geom_type in {"MultiPolygon", "GeometryCollection"}:
        for item in geometry.geoms:
            yield from triangles(item)


def curve_parts(geometry):
    if geometry.geom_type == "LineString" and not geometry.is_empty:
        yield geometry
    elif geometry.geom_type in {"MultiLineString", "GeometryCollection"}:
        for item in geometry.geoms:
            yield from curve_parts(item)


class Terrain:
    def __init__(self, vertices, faces, palette):
        self.vertices = np.asarray(vertices, dtype=float)
        data = np.asarray(faces, dtype=int)
        geom = self.vertices[data[:, :3]]
        self.xy = sh.polygons(geom[:, :, :2])
        clean = sh.area(self.xy) > MIN_AREA
        self.xy, self.faces = self.xy[clean], data[clean]
        self.tri = geom[clean]
        self.palette = palette
        self.anchor = self.tri[:, 0]
        coeffs = self.tri[:, 1:] - self.anchor[:, None]
        self.gradient = np.linalg.solve(coeffs[:, :, :2], coeffs[:, :, 2:3]).squeeze(2)
        self.index = sh.STRtree(self.xy)
        self.domain = None

    def z(self, xy, index=None):
        xy = np.asarray(xy, dtype=float)
        if index is None:
            point = Point(xy)
            hits = self.index.query(point, predicate="intersects")
            if not len(hits):
                hits = self.index.query(point, predicate="dwithin", distance=.00012)
            if not len(hits):
                return None
            index = int(min(hits))
        return float(self.anchor[index, 2] + self.gradient[index] @ (xy - self.anchor[index, :2]))

    def outline(self):
        if self.domain is None:
            self.domain = sh.union_all(self.xy, grid_size=GRID)
        return self.domain


class Output:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.lookup = {}

    def add(self, points, material):
        indices = []
        for point in points:
            key = tuple(round(float(value), 5) for value in point)
            index = self.lookup.get(key)
            if index is None:
                index = len(self.vertices)
                self.vertices.append(key)
                self.lookup[key] = index
            indices.append(index)
        if len(set(indices)) == 3:
            self.faces.append([*indices, material])


def external_transition(base, active, area, width):
    if area.is_empty:
        return (lambda xy, z: z), []
    owners = [record["mask"] for record in active]
    tree = sh.STRtree(owners)
    boundary = area.boundary
    curves = list(curve_parts(boundary))
    parts = []
    for line in curves:
        parts.extend(LineString([a, b]) for a, b in zip(line.coords, list(line.coords)[1:]) if a != b)
    edges = sh.STRtree(parts)
    cache = {}
    attempts = []

    def ease(xy, z):
        key = round(xy[0], 5), round(xy[1], 5)
        if key in cache:
            return z + cache[key]
        point = Point(xy)
        edge = parts[int(edges.nearest(point))]
        distance = point.distance(edge)
        if distance >= width:
            cache[key] = 0.0
            return z
        nearest = edge.interpolate(edge.project(point))
        foot = nearest.x, nearest.y
        nearby = tree.query(nearest, predicate="dwithin", distance=.00010)
        foot_z = base.z(foot)
        change = 0.0
        if foot_z is not None:
            for owner in sorted(nearby):
                surf = active[owner]["surface"].z(foot)
                if surf is not None:
                    fraction = 1 - distance / width
                    delta = surf - foot_z
                    change = delta * (fraction * fraction * (3 - 2 * fraction))
                    attempts.append(abs(delta))
                    break
        cache[key] = change
        return z + change

    return ease, attempts


def stage(root, project):
    source = project / "空间标定/V02/M2-全校园体量"
    raw = load(source / "校园场景数据.json.gz")
    geo = load(source / "校内空间数据.json")
    terrain = raw["terrain_mesh"]
    palette = [{"name": key, "hex": value} for key, value in raw["palette"]]
    base = Terrain(terrain["vertices"], np.column_stack((terrain["faces"], terrain["face_material"])), palette)
    campus = shape(geo["terrain_clip_local_xy"])
    water = sh.union_all([shape(row["geometry_local"]) for row in geo["water"]], grid_size=GRID)
    footprints = {row["part_id"]: shape(row["shape"]) for row in geo["mass_outlines"]}
    ids = list(footprints)
    footprint_tree = sh.STRtree(list(footprints.values()))
    records = root / "装配记录"
    manifest = load(root / "地图输入清单.json")
    order = sorted(manifest["detailed"], key=lambda row: (-footprints[row["part_id"]].area, row["part_id"]))
    guides = {row["part_id"]: load(records / f"{row['part_id'][-6:]}.json") for row in order}
    claimed = Polygon()
    assigned = []
    per_part = defaultdict(list)
    seam_plan = []
    for row in order:
        part = row["part_id"]
        plot = footprints[part]
        locality = plot.buffer(31.0).intersection(campus).difference(water)
        others = [footprints[ids[i]] for i in footprint_tree.query(locality, predicate="intersects") if ids[i] != part]
        locality = locality.difference(sh.union_all(others, grid_size=GRID)).buffer(0)
        for saved in load(records / f"{part[-6:]}.site.json.gz"):
            model = Terrain(saved["vertices"], saved["faces"], saved["materials"])
            region = sh.intersection(model.outline(), locality, grid_size=GRID).buffer(0)
            owner = sh.difference(region, claimed, grid_size=GRID).buffer(0)
            if owner.area < MIN_AREA:
                continue
            per_part[part].append({"available_m2": region.area, "selected_m2": owner.area,
                                   "overlap_assigned_to_neighbours_m2": region.area - owner.area})
            if owner.area < region.area - .02:
                seam_plan.append((part, sh.intersection(owner.boundary, claimed.buffer(.00006)), model))
            assigned.append({"part_id": part, "surface": model, "mask": owner})
            claimed = sh.union(claimed, owner, grid_size=GRID)
    print("SITE", len(assigned), claimed.area, flush=True)

    # Keep the exact archived TIN away from the patch bands. Triangles are cut at both
    # sides of each band so shared XY locations receive the same eased Z value.
    band = sh.difference(sh.intersection(claimed.buffer(TRANSITION_WIDTH), campus), water)
    ease, edge_samples = external_transition(base, assigned, claimed, TRANSITION_WIDTH)
    output = Output()
    hit = set(base.index.query(band, predicate="intersects"))
    tile_size = 44.0
    halo = float(np.ptp(base.tri[:, :, :2], axis=1).max()) + 2 * TRANSITION_WIDTH
    tile_masks = {}
    for i, face in enumerate(base.faces):
        material = int(face[3])
        if i not in hit:
            output.add(base.tri[i], material)
            continue
        key = tuple(np.floor(base.anchor[i, :2] / tile_size).astype(int))
        if key not in tile_masks:
            x, y = (grid * tile_size for grid in key)
            window = (x - halo, y - halo, x + tile_size + halo, y + tile_size + halo)
            local = sh.clip_by_rect(claimed, *window).buffer(0)
            shore = sh.clip_by_rect(water, *window).buffer(0)
            tile_masks[key] = local, [local.buffer(w).difference(shore).buffer(0)
                                      for w in (1.25, 2.6, TRANSITION_WIDTH)]
        local, contours = tile_masks[key]
        remainder = sh.difference(base.xy[i], local, grid_size=GRID).buffer(0)
        if remainder.is_empty:
            continue
        for perimeter in contours:
            skin = sh.intersection(remainder, perimeter, grid_size=GRID)
            for tri in triangles(skin):
                output.add([(*xy, ease(xy, base.z(xy, i))) for xy in tri], material)
            remainder = sh.difference(remainder, perimeter, grid_size=GRID).buffer(0)
            if remainder.is_empty:
                break
        for tri in triangles(remainder):
            output.add([(*xy, base.z(xy, i)) for xy in tri], material)
    print("BASE", len(output.faces), flush=True)

    material_keys = {(m["name"], m.get("hex")): idx for idx, m in enumerate(palette)}
    for record in assigned:
        model, mask = record["surface"], record["mask"]
        relabel = []
        for paint in model.palette:
            key = paint["name"], tuple(round(v, 4) for v in paint["rgba_linear"])
            if key not in material_keys:
                material_keys[key] = len(palette)
                palette.append(paint)
            relabel.append(material_keys[key])
        hits = model.index.query(mask, predicate="intersects")
        sh.prepare(mask)
        complete = sh.covers(mask, model.xy[hits])
        for i in hits[complete]:
            material = relabel[min(len(relabel) - 1, int(model.faces[i, 3]))] if relabel else 0
            output.add(model.tri[i], material)
        for i in hits[~complete]:
            material = relabel[min(len(relabel) - 1, int(model.faces[i, 3]))] if relabel else 0
            for tri in triangles(sh.intersection(model.xy[i], mask, grid_size=GRID)):
                output.add([(*xy, model.z(xy, i)) for xy in tri], material)

    cells = sh.STRtree([row["mask"] for row in assigned])
    seams = []
    for part, border, model in seam_plan:
        for segment in curve_parts(border):
            if segment.length < 1.0:
                continue
            maximum = (0.0, None, None)
            for d in np.linspace(0, segment.length, max(2, ceil(segment.length / 1.0))):
                p = segment.interpolate(float(d))
                a = model.z((p.x, p.y))
                if a is None:
                    continue
                for n in cells.query(p, predicate="dwithin", distance=.00012):
                    target = assigned[n]
                    if target["part_id"] == part:
                        continue
                    b = target["surface"].z((p.x, p.y))
                    if b is not None and abs(a - b) > maximum[0]:
                        maximum = abs(a - b), (p.x, p.y), target["part_id"]
            if maximum[0] > .08:
                seams.append({"part_id": part, "adjacent": maximum[2], "gap_m": maximum[0], "xy_m": maximum[1]})
    seams.sort(key=lambda row: -row["gap_m"])
    with gzip.open(root / "组合地表.json.gz", "wt", encoding="utf-8", compresslevel=4) as stream:
        json.dump({"vertices": output.vertices, "faces": output.faces, "materials": palette}, stream, separators=(",", ":"))
    result = {"source_scene": str(source.relative_to(project)), "details_with_site": len(per_part),
              "details_using_base_terrain": sorted(set(guides) - set(per_part)), "pieces": len(assigned),
              "trimmed_area_m2": claimed.area, "transition_width_m": TRANSITION_WIDTH,
              "maximum_eased_outer_boundary_delta_m": max(edge_samples, default=0.0),
              "overlapping_site_edge_gaps_over_8cm": seams,
              "mesh_vertices": len(output.vertices), "mesh_faces": len(output.faces), "by_part": per_part}
    (root / "地表合成记录.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print("GROUND", result["mesh_faces"], "candidate seams", len(seams), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument("--root", type=Path, default=HERE)
    args = parser.parse_args()
    stage(args.root.resolve(), args.project.resolve())

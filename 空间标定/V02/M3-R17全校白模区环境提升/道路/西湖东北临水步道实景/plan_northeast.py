"""Find the dry public upper edge and lay out only the supported walk in the saved field."""

from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.geometry.polygon import orient

import audit_w10 as a


HERE = Path(__file__).resolve().parent
WORK = HERE / "工作"
PLAN = HERE / "西湖北岸步道与护岸限界.json"
MASK = HERE / "西湖北岸新近步面排草.geojson"
GEOMETRY = WORK / "按现地三角制片.json"
OBSERVED = a.STAGE / "工作/精修/显示计算/西湖园林周边地表.json"
TREES = a.STAGE / "工作/精修/显示计算/西湖植被机会.json"
BRIDGE = HERE.parent / "西湖桥头步路/桥头实铺与草木避让.geojson"
AUTHOR_BOUNDS = (-489., -372., -454., -333.4)


class Field:
    def __init__(self):
        index = a.read(a.FIELD / "场地索引.json")
        if index["parent"] != a.SOURCE:
            raise ValueError("The site has changed since W10")
        ground, item, path = a.read_tile(index)
        self.src = a.sha(path)
        measured = ground["tri"].astype(float)
        chosen = a.covers(measured.min(1), measured.max(1), AUTHOR_BOUNDS)
        top = np.cross(measured[:, 1] - measured[:, 0], measured[:, 2] - measured[:, 0])[:, 2]
        chosen &= top > 1e-6
        polys, planes, codes = [], [], []
        for tri, tag in zip(measured[chosen], ground["code"][chosen], strict=True):
            poly = Polygon(tri[:, :2])
            if poly.area <= 1e-8:
                continue
            gradients = np.linalg.solve(tri[1:, :2] - tri[0, :2], tri[1:, 2] - tri[0, 2])
            z = tri[0, 2] - gradients @ tri[0, :2]
            planes.append([*gradients, z])
            polys.append(sh.set_precision(poly, .00005))
            codes.append(int(tag))
        self.faces = polys
        self.planes = np.asarray(planes)
        self.codes = np.asarray(codes)
        self.lookup = sh.STRtree(polys)

    def hit(self, x, y):
        point = Point(x, y)
        places = self.lookup.query(point.buffer(.0001), predicate="intersects")
        reaches = [int(i) for i in places if self.faces[i].distance(point) < .00008]
        if not reaches:
            raise ValueError(f"No signed dry grade near {x:.4f},{y:.4f}")
        z = self.planes[reaches] @ (x, y, 1.)
        i = reaches[int(z.argmax())]
        return float(z.max()), int(self.codes[i])

    def region(self, code):
        return sh.unary_union([face for face, k in zip(self.faces, self.codes, strict=True) if code == k], grid_size=.00005)


def north_axis(shore):
    stages = []
    area = box(*AUTHOR_BOUNDS)
    for y in np.linspace(-369.15, -334.00, 72):
        line = LineString([(area.bounds[0], y), (area.bounds[2], y)])
        high = [g.bounds[2] for g in sh.get_parts(line.intersection(shore)) if g.length > .10]
        if not high:
            raise ValueError(f"Shore alignment has no upper boundary at {y}")
        stages.append((max(high), y))
    raw = np.asarray(stages)
    average = raw.copy()
    kernel = np.array((1., 2., 3., 2., 1.)) / 9.
    for i in (0, 1):
        average[2:-2, i] = np.convolve(raw[:, i], kernel, mode="valid")
    direction = np.vstack((average[1] - average[0], average[2:] - average[:-2], average[-1] - average[-2]))
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    landward = np.column_stack((direction[:, 1], -direction[:, 0]))
    return raw, average, landward


def patches(field):
    rock = field.region(142)
    shoreline, upper, toward_land = north_axis(rock)
    # The documented retained tree next to the shoreline bend warrants a slight lakeward shift of the walking edge.
    offset = .785 - .235 * np.exp(-((upper[:, 1] + 346.8) / 2.6) ** 2) + .14 * np.exp(-((upper[:, 1] + 341.35) / 1.65) ** 2)
    path = upper + toward_land * offset[:, None]
    width = .92 + .065 * np.sin((upper[:, 1] + 369.5) * .32) + .03 * np.sin((upper[:, 1] + 366.3) * 1.45)
    width = np.minimum(width, .86 + .095 * (1 - np.exp(-((upper[:, 1] + 346.8) / 2.9) ** 2)))
    points_l = path - toward_land * width[:, None]
    points_r = path + toward_land * width[:, None]
    hard = Polygon(np.vstack((points_r, points_l[::-1])))
    signed_bridge = next(shape(r["geometry"]) for r in a.read(BRIDGE)["features"] if r["id"].endswith("NORTH-APPROACH"))
    hard = hard.difference(signed_bridge)
    recorded = [dict(id=row[2], xyz=row[3], collar_clear=.52) for row in a.read(OBSERVED)["trees"] if not row[4]]
    nearby = [r for r in a.read(TREES)["entries"] if r["type"] == "tree"] + recorded
    protected = []
    for tree in nearby:
        x, y, z = tree["xyz"]
        radius = tree.get("collar_clear", .46) + .16
        if hard.distance(Point(x, y)) < radius + .05:
            hard = hard.difference(Point(x, y).buffer(radius, quad_segs=8))
            protected.append({"id": str(tree["id"]), "xyz": [x, y, z], "reserved_radius_m": radius})
    if hard.geom_type != "Polygon" or not hard.is_valid or hard.area < 48.:
        raise ValueError("The upper land travel lane becomes disconnected")
    scenery = [r for r in a.read(TREES)["entries"] if r["type"] == "shrub"]
    shrubs = [{"id": r["id"], "xyz": r["xyz"], "distance_to_paving_m": hard.distance(Point(*r["xyz"][:2]))} for r in scenery
              if hard.distance(Point(*r["xyz"][:2])) < r.get("collar_clear", .17)]
    prev = {"true_rock_contact_area_m2": hard.intersection(rock).area, "water_overlap_m2": hard.intersection(field.region(141)).area,
            "bridge_shared_boundary_m": hard.boundary.intersection(signed_bridge.boundary.buffer(.00012)).length,
            "minimum_dry_clearance_to_water_m": hard.distance(field.region(141)), "tree_protection": protected,
            "shrub_placement_intersections": shrubs}
    if prev["water_overlap_m2"] > .00005 or prev["bridge_shared_boundary_m"] < 1.1:
        raise ValueError(f"The walk is crossing water or losing its existing stair approach: {prev}")
    actual_joint = hard.boundary.intersection(signed_bridge.boundary.buffer(.00015))
    checks = []
    for line in sh.get_parts(actual_joint):
        if line.geom_type != "LineString" or line.length < .12:
            continue
        for t in np.arange(.065, line.length - .015, .30):
            q = np.asarray(line.interpolate(t).coords[0])
            before = np.asarray(line.interpolate(max(0., t - .045)).coords[0])
            after = np.asarray(line.interpolate(min(line.length, t + .045)).coords[0])
            edge = after - before
            if np.linalg.norm(edge) < 1e-9:
                continue
            normal = np.array((-edge[1], edge[0])) / np.linalg.norm(edge)
            left, right = q + normal * .025, q - normal * .025
            if hard.covers(Point(*right)) and signed_bridge.covers(Point(*left)):
                left, right = right, left
            if hard.covers(Point(*left)) and signed_bridge.covers(Point(*right)):
                checks.append({"old_xy": right.tolist(), "new_xy": left.tolist(), "seam": q.tolist()})
    if len(checks) < 5:
        raise ValueError("Bridge approach contact cannot be verified across the original sides")
    prev["bridge_footway_probe_xy"] = checks
    return sh.set_precision(hard, .00005), LineString(path), shoreline, prev


def structure(field, area, centre):
    positions, faces = [], []
    registry, depths = {}, []
    minimum, maximum = float("inf"), -float("inf")
    for index in field.lookup.query(area, predicate="intersects"):
        datum = field.faces[index].intersection(area, grid_size=.00005)
        for island in sh.get_parts(datum):
            if island.geom_type != "Polygon" or island.area <= 1e-8:
                continue
            for triangle in sh.get_parts(sh.constrained_delaunay_triangles(island)):
                if triangle.geom_type != "Polygon" or triangle.area < 1e-8:
                    continue
                tri = []
                for x, y in orient(triangle, sign=1.).exterior.coords[:-1]:
                    key = round(x, 5), round(y, 5)
                    if key not in registry:
                        point = Point(x, y)
                        ground, code = field.hit(x, y)
                        center_near = centre.project(point)
                        center = centre.interpolate(center_near)
                        path_z, c = field.hit(center.x, center.y)
                        near = centre.interpolate(max(0, center_near - .17))
                        far = centre.interpolate(min(centre.length, center_near + .17))
                        toward = np.array((far.x - near.x, far.y - near.y))
                        toward /= np.linalg.norm(toward)
                        signed = (x - center.x, y - center.y) @ np.array((toward[1], -toward[0]))
                        top = max(ground + .007, min(ground + .090, path_z + .011 + .016 * signed))
                        registry[key] = len(positions)
                        positions.append([x, y, top, ground - .035])
                        depths.append(float(area.boundary.distance(point)))
                        minimum, maximum = min(minimum, top - ground), max(maximum, top - ground)
                    tri.append(registry[key])
                if len(set(tri)) == 3:
                    faces.append(tri)
    split_pinched_vertices(positions, depths, faces)
    tally = {}
    for tri in faces:
        for i, u in enumerate(tri):
            v = tri[(i + 1) % 3]
            key = tuple(sorted((u, v)))
            tally.setdefault(key, []).append((u, v))
    if max(map(len, tally.values())) > 2:
        raise ValueError("The existing high terrace overlaps itself under the new path")
    boundary = [data[0] for data in tally.values() if len(data) == 1]
    length = len(positions)
    vertices = [row[:3] for row in positions] + [[x, y, z1] for x, y, _, z1 in positions]
    sides = [list((v, u, u + length, v + length)) for u, v in boundary]
    lows = [[i + length for i in reversed(t)] for t in faces]
    # Reread strictly inside the stored triangles so that a ray on a float32 vertex cannot miss the skin.
    vertices_3d = np.asarray(vertices[:length])
    samples = []
    for tri in faces[::4]:
        points = vertices_3d[tri]
        projected = .5 * abs(np.cross(points[1] - points[0], points[2] - points[0])[2])
        if projected < .00008:
            continue
        x, y, top = points.mean(0)
        grade, code = field.hit(x, y)
        samples.append([float(x), float(y), grade, float(top), code])
    return {"vertices": vertices, "faces": faces + lows + sides, "edge_distance": depths * 2, "samples": samples,
            "top_face_count": len(faces), "rise_minmax_m": [minimum, maximum]}


def split_pinched_vertices(positions, depths, faces):
    """A point touching two clipped surface fans needs two separate foundation edges."""
    original = [tuple(face) for face in faces]
    incident = {}
    borders = {}
    for index, f in enumerate(faces):
        for i, u in enumerate(f):
            v = f[(i + 1) % 3]
            incident.setdefault(u, []).append(index)
            borders.setdefault(tuple(sorted((u, v))), []).append(index)
    for k, roots in incident.items():
        remaining = set(roots)
        first = True
        while remaining:
            pending = [min(remaining)]
            remaining.difference_update(pending)
            fan = []
            while pending:
                leaf = pending.pop()
                fan.append(leaf)
                for vertex in original[leaf]:
                    if vertex == k:
                        continue
                    connected = [i for i in borders.get(tuple(sorted((k, vertex))), ()) if i in remaining]
                    pending.extend(connected)
                    remaining.difference_update(connected)
            if first:
                first = False
                continue
            duplicate = len(positions)
            positions.append(list(positions[k]))
            depths.append(depths[k])
            for i in fan:
                faces[i] = [duplicate if v == k else v for v in faces[i]]


def main():
    WORK.mkdir(exist_ok=True)
    field = Field()
    hard, centre, edge, pre = patches(field)
    ground = structure(field, hard, centre)
    payload = {"area_m2": hard.area, "bounds_world_xy_m": hard.bounds, "length_center_m": centre.length,
               "signatures": {"source_scene": a.SOURCE, "tile_array": field.src},
               "hard_geometry": mapping(hard), "route": mapping(centre), "original_142_inner_shoreline": edge.tolist(),
               "distances_and_avoidance": pre, "paving_rise_range_m": ground["rise_minmax_m"]}
    a.save(PLAN, payload)
    a.save(MASK, {"type": "FeatureCollection", "coordinate_contract": "V01 local East/North metres", "features": [
        {"type": "Feature", "id": "R171/WESTLAKE/NORTHEAST/DRY-WALK", "geometry": mapping(hard),
         "properties": {"kind": "paving", "name": "园西湖东北上缘实际步路保护", "source_component": a.RECEIVER,
                        "area_m2": hard.area, "water_facing_edge_below_is_shore": True}}]})
    a.save(GEOMETRY, ground)
    a.save(HERE / "西湖北岸原树脚灌木及草皮退让核对.json", {
        "signed_field_sha256": a.SOURCE, "footprint_area_m2": hard.area, "tree_root_recesses": pre["tree_protection"],
        "shrub_crowns_to_relocate_or_check": pre["shrub_placement_intersections"], "grass_mask_file": MASK.name,
        "shared_bridge_dry_edge_probes": pre["bridge_footway_probe_xy"], "water_overlap_m2": pre["water_overlap_m2"]})
    print(payload["area_m2"], payload["bounds_world_xy_m"], payload["paving_rise_range_m"], pre, flush=True)


if __name__ == "__main__":
    main()

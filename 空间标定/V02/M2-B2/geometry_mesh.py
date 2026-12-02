"""Generate closed part meshes from polygon components with constrained caps."""

import math
from collections import Counter, defaultdict

from shapely import constrained_delaunay_triangles, orient_polygons
from shapely.affinity import translate
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from registry_input import require


def cycle(points):
    coords = []
    for xy in points:
        xy = tuple(xy[:2])
        if not coords or xy != coords[-1]:
            coords.append(xy)
    if coords[-1] == coords[0]:
        coords.pop()
    start = min(range(len(coords)), key=coords.__getitem__)
    return tuple(coords[start:] + coords[:start])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def edge_counts(faces):
    undirected, directed = Counter(), Counter()
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1], strict=True):
            undirected[tuple(sorted((a, b)))] += 1
            directed[(a, b)] += 1
    return undirected, directed


def connected_count(vertex_count, edges):
    neighbors = defaultdict(set)
    for a, b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    unseen = set(range(vertex_count))
    count = 0
    while unseen:
        count += 1
        stack = [unseen.pop()]
        while stack:
            for b in neighbors[stack.pop()] & unseen:
                unseen.remove(b)
                stack.append(b)
    return count


def qa_mesh(vertices, edges, faces, figure_parts, classes, height, tolerance):
    filled = height is not None
    expected_parts = len(figure_parts)
    area = sum(p.area for p in figure_parts)
    tol = max(tolerance["minimum_area_tolerance_m2"], tolerance["relative_tolerance"] * area)
    loops = sum(1 + len(p.interiors) for p in figure_parts)
    duplicates = len(faces) - len({tuple(sorted(f)) for f in faces})
    require(not duplicates, "重复面")
    undirected, directed = edge_counts(faces)
    mesh_edges = set(undirected) if filled else {tuple(sorted(edge)) for edge in edges}
    nonmanifold = sum(n != 2 for n in undirected.values()) if filled else 0
    direction_errors = sum(directed[(a, b)] != 1 or directed[(b, a)] != 1 for a, b in undirected)
    require(not nonmanifold and not direction_errors, "边界非流形或面绕向不一致")
    components = connected_count(len(vertices), mesh_edges)
    require(components == (expected_parts if filled else loops), "独立多边形或轮廓环被错误连接")
    caps = {"roof": [], "bottom": []}
    normals_bad = volume = 0
    if filled:
        for face, (kind, part_number) in zip(faces, classes, strict=True):
            coords = [vertices[i] for i in face]
            normal = cross(sub(coords[1], coords[0]), sub(coords[2], coords[0]))
            if kind in caps:
                normals_bad += not (normal[2] > 0 if kind == "roof" else normal[2] < 0)
                caps[kind].append(Polygon([v[:2] for v in coords]))
            else:
                a, b = coords[:2]
                xy = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                length = math.hypot(*normal[:2])
                require(length > 0 and normal[2] == 0, "墙面法线退化")
                step = min(0.0001, math.dist(a, b) / 80)
                dx, dy = normal[0] / length * step, normal[1] / length * step
                boundary = figure_parts[part_number]
                normals_bad += (boundary.contains(Point(xy[0] + dx, xy[1] + dy))
                                or not boundary.contains(Point(xy[0] - dx, xy[1] - dy)))
            for i in range(1, len(coords) - 1):
                volume += dot(coords[0], cross(coords[i], coords[i + 1])) / 6
        require(not normals_bad, "屋面、底面或墙面法线错误")
        require(abs(volume - area * height) <= max(tol * height, 0.0000001), "有向体积与轮廓乘高不符")
        original = unary_union(figure_parts)
        cap_areas = {kind: sum(p.area for p in values) for kind, values in caps.items()}
        cap_error = {kind: unary_union(values).symmetric_difference(original).area for kind, values in caps.items()}
        roof_union = unary_union(caps["roof"])
        courtyard_fill = sum(roof_union.intersection(Polygon(ring)).area for p in figure_parts for ring in p.interiors)
        require(max(cap_error.values()) <= tol and courtyard_fill <= tol
                and all(abs(a - area) <= tol for a in cap_areas.values()), "封盖面积或庭院贯通不合格")
    else:
        cap_areas, cap_error, courtyard_fill, volume = {}, {}, 0.0, None
    return {"verts": len(vertices), "edges": len(mesh_edges), "faces": len(faces), "faces_by_role": dict(Counter(k for k, _ in classes)),
            "polygon_components": expected_parts, "mesh_connected_components": components, "rings": loops,
            "holes": loops - expected_parts, "nonmanifold_edges": nonmanifold, "duplicate_faces": duplicates,
            "normal_errors": normals_bad, "footprint_area_m2": area, "cap_area_m2": cap_areas,
            "cap_symmetric_difference_m2": cap_error, "courtyard_filled_m2": courtyard_fill, "volume_m3": volume}


def build_mesh(geometry, origin, height, base, tolerance):
    require(geometry.is_valid and not geometry.is_empty and not geometry.has_z, "无效的二维输入几何")
    require(geometry.geom_type in ("Polygon", "MultiPolygon"), "建筑轮廓须为 Polygon 或 MultiPolygon")
    require(height is None or (math.isfinite(height) and height > 0), "显示高度须为正有限米值")
    require(math.isfinite(base), "显示基底须为有限米值")
    center = geometry.centroid
    local = orient_polygons(translate(geometry, xoff=-center.x, yoff=-center.y), exterior_cw=False)
    components = sorted(local.geoms, key=lambda p: (p.bounds, p.wkb)) if local.geom_type == "MultiPolygon" else [local]
    vertices, wire, faces, classes = [], [], [], []
    for part_number, poly in enumerate(components):
        rings = [cycle(poly.exterior.coords), *sorted(cycle(r.coords) for r in poly.interiors)]
        ring_points = {point for ring in rings for point in ring}
        pts = sorted(ring_points)
        offset = len(vertices)
        lo = {xy: offset + i for i, xy in enumerate(pts)}
        vertices.extend([[x, y, 0.0] for x, y in pts])
        ring_edges = [(lo[a], lo[b]) for ring in rings for a, b in zip(ring, ring[1:] + ring[:1], strict=True)]
        if height is None:
            wire.extend(ring_edges)
            continue
        top = len(vertices) - offset
        vertices.extend([[x, y, height] for x, y in pts])
        triangles = sorted(cycle(orient_polygons(t, exterior_cw=False).exterior.coords)
                           for t in constrained_delaunay_triangles(poly).geoms)
        require(all(len(t) == 3 and set(t) <= ring_points for t in triangles), "三角化边界点不一致")
        for triangle in triangles:
            a, b, c = (lo[xy] for xy in triangle)
            faces.extend([[c, b, a], [a + top, b + top, c + top]])
            classes.extend([("bottom", part_number), ("roof", part_number)])
        for a, b in ring_edges:
            faces.append([a, b, b + top, a + top])
            classes.append(("wall", part_number))
    qa = qa_mesh(vertices, wire, faces, components, classes, height, tolerance)
    require(abs(qa["footprint_area_m2"] - geometry.area) <= tolerance["minimum_area_tolerance_m2"],
            "UTM 转局部坐标改变了输入面积")
    return {"location": [center.x - origin["easting_m"], center.y - origin["northing_m"], base],
            "vertices": vertices, "edges": [list(pair) for pair in wire], "faces": faces, "qa": qa}

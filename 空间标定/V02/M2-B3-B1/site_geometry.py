"""Road, building contact, and section diagnostics using the common terrain field."""

import math
from itertools import combinations

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from terrain_surface import MIN_AREA, parts


def route_stations(geometry, interval):
    xy = np.asarray(geometry.coords, dtype=float)
    out = [xy[0]]
    for a, b in zip(xy, xy[1:]):
        distance = np.linalg.norm(b - a)
        if distance > 1e-7:
            steps = math.ceil(distance / interval)
            out.extend(a + (b - a) * (i / steps) if i < steps else b for i in range(1, steps + 1))
    return np.asarray(out)


def road_cells(stations, width_m):
    tangents = np.diff(stations, axis=0)
    tangents = tangents / np.linalg.norm(tangents, axis=1)[:, None]
    normals = np.column_stack([-tangents[:, 1], tangents[:, 0]])
    joins = [normals[0]]
    for a, b in zip(normals, normals[1:]):
        scale = 1 + np.dot(a, b)
        if scale < .5:
            raise ValueError("道路有尖锐折返，显示断面需单独审核")
        joins.append((a + b) / scale)
    joins.append(normals[-1])
    offset = width_m / 2 * np.asarray(joins)
    left, right = stations + offset, stations - offset
    cells = []
    for i in range(len(left) - 1):
        cell = Polygon([left[i], right[i], right[i + 1], left[i + 1]])
        if not cell.is_valid or cell.area <= MIN_AREA:
            raise ValueError("道路试显条带单元折叠")
        cells.append(cell)
    return cells


def road_previews(configs, road_features, source_nodes, scope, field, spacing):
    roads = []
    for config in configs:
        way_id = config["way_id"]
        source = road_features[way_id]
        tags = source["osm_tags"]
        source_geom = source["geometry"]
        if (source["route_role"] != "centerline" or tags["highway"] != config["expected_highway"]
                or source["grade_tags"] or source_geom.geom_type != "LineString"):
            raise ValueError(f"该道路的层级或类型需单独审核 {way_id}")
        stations = route_stations(source_geom, spacing)
        cells = [cell.intersection(scope) for cell in road_cells(stations, config["width_m"])]
        ribbon = unary_union(cells)
        if abs(sum(c.area for c in cells) - ribbon.area) > 1e-5:
            raise ValueError(f"道路显示条带有非相邻重叠 {way_id}")
        z = [field.z_mapping(xy)[0] for xy in stations]
        roads.append({
            "source": source, "width_m": config["width_m"], "stations_xyz": [list(xy) + [h] for xy, h in zip(stations, z)],
            "cells": cells, "ribbon": ribbon,
        })
    junctions = []
    for a, b in combinations(roads, 2):
        sa, sb = a["source"], b["source"]
        shared = sorted(set(sa["node_ids"]) & set(sb["node_ids"]))
        points = [(i, Point(source_nodes[i])) for i in shared]
        local = [(i, p) for i, p in points if sa["geometry"].distance(p) < 1e-6 and sb["geometry"].distance(p) < 1e-6]
        center_crossings = sa["geometry"].intersection(sb["geometry"])
        overlapping = a["ribbon"].intersection(b["ribbon"])
        if not local:
            if not center_crossings.is_empty or overlapping.area > 1e-6:
                raise ValueError("发现无共享 OSM 节点的道路交会，需单独核验层级")
            continue
        connection_rois = unary_union([p.buffer(max(a["width_m"], b["width_m"]) * 2) for _, p in local])
        if overlapping.difference(connection_rois).area > 1e-6 or not center_crossings.difference(connection_rois).is_empty:
            raise ValueError("共享节点外存在额外道路交叠")
        for node_id, p in local:
            z = field.z_mapping(p.coords[0])[0]
            distances = [
                [math.dist(p.coords[0], v[:2]), abs(z - v[2])] for r in (a, b) for v in r["stations_xyz"]
                if p.distance(Point(v[:2])) < 1e-6
            ]
            if len(distances) != 2:
                raise ValueError("共享 OSM 节点未进入两条道路的逐段采样")
            junctions.append({
                "node_id": node_id, "ways": [sa["stable_id"], sb["stable_id"]], "xy": list(p.coords[0]),
                "z_display_m": z, "max_station_minus_common_z_m": max(d[1] for d in distances),
                "provisional_grade_basis": "shared_osm_node_no_explicit_grade_tags",
                "overlap_assigned_to_way": sa["stable_id"], "merged_road_area_m2": overlapping.area,
            })

    occupied = None
    for road in roads:
        road["cells"] = [cell if occupied is None else cell.difference(occupied) for cell in road["cells"]]
        road["surface"] = unary_union(road["cells"])
        occupied = road["ribbon"] if occupied is None else occupied.union(road["ribbon"])
    return roads, junctions


def boundaries(geometry):
    return (LineString(ring.coords) for poly in parts(geometry, "Polygon") for ring in (poly.exterior, *poly.interiors))


def interval_geometry(line, geometry):
    return [[line.project(Point(piece.coords[0])), line.project(Point(piece.coords[-1]))]
            for piece in parts(line.intersection(geometry), "LineString")]


def build_sections(cfg, field, building, footprint, roads, lake, square):
    results = []
    for row in cfg["sections"]:
        line = LineString([row["a_xy"], row["b_xy"]])
        curve = [[line.project(Point(p[:2])), p[2]] for p in field.line(line, max_step=1.5)]
        raw = []
        for (x, y, _), (r, c, h) in zip(field.nodes, field.raw, strict=True):
            p = Point(x, y)
            measure, distance = line.project(p), line.distance(p)
            if 1e-8 < measure < line.length - 1e-8 and distance <= cfg["section_dem_corridor_m_each_side"]:
                raw.append({"s_m": measure, "cross_track_m": distance, "native_row": int(r), "native_col": int(c),
                            "H_EGM2008_m": h, "z_display_m": h - cfg["h0_display_m"]})
        intervals = []
        for kind, label, geometry in [
            ("building", "000128", footprint), ("lake", "园东湖范围", lake), ("square", "亲新广场", square),
            *(("road", r["source"]["name"], r["surface"]) for r in roads),
        ]:
            for a, b in interval_geometry(line, geometry):
                endpoints = sorted([a, b])
                intervals.append({"class": kind, "name": label, "s0_m": endpoints[0], "s1_m": endpoints[1]})
        expected = {"S1": {"building", "road"}, "S2": {"road", "lake"}, "S3": {"square"}}[row["id"]]
        if not expected <= {r["class"] for r in intervals} or not raw:
            raise ValueError(f"剖面未经过指定对象或无原生点 {row['id']}")
        results.append({
            **row, "length_m": line.length, "terrain_display_curve_s_z_m": curve,
            "raw_points_projected_within_corridor": sorted(raw, key=lambda r: r["s_m"]),
            "feature_intervals": sorted(intervals, key=lambda r: r["s0_m"]),
            "building_display_base_m": building["location"][2],
            "building_display_top_m": building["location"][2] + building["display_height_m"],
        })
    return results


def building_contact(field, outline, base_z):
    exterior = [p for ring in boundaries(outline) for p in field.line(ring, max_step=1.0)]
    footprint = field.sample_footprint(outline)
    edge = [p[2] for p in exterior]
    inside = [p[2] for p in footprint]
    if not inside:
        raise ValueError("000128 轮廓下无参考地形交集")
    severity = sorted(exterior, key=lambda p: p[2])
    return {
        "perimeter_point_count": len(edge),
        "perimeter_min_terrain_z_m": min(edge), "perimeter_max_terrain_z_m": max(edge),
        "footprint_min_terrain_z_m": min(inside), "footprint_max_terrain_z_m": max(inside),
        "maximum_local_gap_base_minus_terrain_m": max(0.0, base_z - min(inside)),
        "maximum_local_burial_terrain_minus_base_m": max(0.0, max(inside) - base_z),
        "perimeter_z_residual_signed_base_minus_ground_m": [base_z - max(edge), base_z - min(edge)],
        "lowest_ground_on_boundary_xyz_m": severity[0], "highest_ground_on_boundary_xyz_m": severity[-1],
        "ground_variation_checked_at_all_footprint_facet_intersection_vertices": True,
        "base_adjusted_to_eliminate_residual": False,
        "status": "provisional_contact_review",
    }

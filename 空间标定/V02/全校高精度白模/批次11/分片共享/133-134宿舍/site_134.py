"""Clip the independent 134 patch around 142, the east lane, and the registered lift."""

import gzip
import json
import math

from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import unary_union

from north_plan import Plate134
from prepare_site import Mesh, Surface, cells, plane_height, polygons, triangles


def prepare_134(folder, inputs, options):
    with gzip.open(folder / inputs["context_terrain"], "rt", encoding="utf-8") as stream:
        native = json.load(stream)
    source = Surface(native["vertices"], native["faces"])
    frame = Plate134(inputs["frozen_plan"])
    gate = frame.door(options)
    base = options["entry_floor_z_m"]
    ring = frame.footing_plan(options["elevator_attachment"])
    footprint = Polygon([frame.xy(*uv) for uv in ring])
    turn_v = frame.depth + 5.48
    turn = frame.xy(gate.lateral, turn_v)
    axes = LineString([turn, frame.xy(frame.length + 9., turn_v)])
    road = next(r for r in inputs["nearby_roads"] if r["osm_id"] == options["entry_road"])
    road_center = axes.intersection(shape(road["geometry_local"]))
    if road_center.geom_type != "Point" or road_center.is_empty:
        raise ValueError("134 东北支路接点不唯一")
    center_u, _ = frame.uv(road_center.x, road_center.y)
    end_u = center_u - options["road_shoulder_m"]
    path_axis = LineString([frame.xy(*gate.station(-.055)), turn, frame.xy(end_u, turn_v)])
    walk = path_axis.buffer(options["entry_half_width_m"], cap_style="flat", join_style="mitre")
    surround = path_axis.buffer(options["entry_half_width_m"] + .68, cap_style="flat", join_style="mitre")
    roads = [shape(r["geometry_local"]).buffer(options["protected_road_widths_m"][r["osm_id"]] / 2 + .028)
             for r in inputs["nearby_roads"] if r["osm_id"] in options["protected_road_widths_m"]]
    neighbors = [shape(row["shape"]).buffer(.23) for row in inputs["nearby_buildings"]]
    blend = 3.02
    total = footprint.buffer(blend, join_style="mitre").union(surround).difference(unary_union(roads + neighbors))
    patch = max((item for item in polygons(total) if item.intersects(footprint)), key=lambda item: item.area)
    edge = patch.boundary
    tread, platform, steps = .303, 1.28, 9
    climb_end = platform + tread * steps
    stride = LineString([frame.xy(*gate.station(climb_end)), turn, frame.xy(end_u, turn_v)])
    grade_start = base - 1.49

    def smooth(value):
        value = min(1., max(0., value))
        return value * value * (3. - 2. * value)

    def z_at(x, y, orig):
        pt = Point(x, y)
        if edge.distance(pt) < 2e-7:
            return orig
        reach = 1. - smooth((footprint.distance(pt) - .38) / (blend - .38))
        limit = base - .231
        local = orig + (min(0., limit - orig) + min(.25, max(0., base - 1.82 - orig))) * reach
        near = pt.distance(path_axis)
        reach = 1. - smooth((near - options["entry_half_width_m"]) / .68)
        if reach <= 0:
            return local
        u, v = frame.uv(x, y)
        if v <= frame.depth + climb_end and abs(u - gate.lateral) < 1.36:
            target = min(grade_start, local)
        else:
            portion = stride.project(pt) / stride.length
            target = grade_start * (1. - portion) + orig * portion
        reach *= smooth(edge.distance(pt) / .42)
        return local + (target - local) * reach

    display, outside = Mesh(), Mesh()
    cut = fill = 0.
    differences = []
    for triangle, row in zip(source.polygons, source.rows):
        def existing(x, y):
            return plane_height(row, x, y)
        for border in triangles(triangle.difference(patch)):
            outside.add(border, existing)
        affected = triangle.intersection(patch)
        if affected.area < 1e-9:
            continue
        for cell in cells(affected.bounds, pitch=1.20):
            region = cell.intersection(affected)
            for piece, style in ((region.difference(walk), "ground"), (region.intersection(walk), "paving")):
                for unit in triangles(piece):
                    def edited(x, y):
                        return z_at(x, y, existing(x, y))
                    display.add(unit, edited, style)
                    dz = [edited(x, y) - existing(x, y) for x, y in list(unit.exterior.coords)[:-1]]
                    differences.extend(dz)
                    cut += unit.area * sum(-min(d, 0.) for d in dz) / 3.
                    fill += unit.area * sum(max(d, 0.) for d in dz) / 3.
    surface = Surface(display.vertices, display.faces)

    def native_z(u, v):
        return source.z(*frame.xy(u, v))

    def display_z(u, v):
        return surface.z(*frame.xy(u, v))

    def station(u, v):
        return [u, v, display_z(u, v)]

    approach = [station(end_u - .058 - i * (end_u - .058 - gate.lateral) / 20, turn_v)
                for i in range(21)]
    approach.extend(station(*gate.station(5.48 - i * (5.48 - climb_end - .048) / 12))
                    for i in range(1, 13))
    rise = (base - approach[-1][2]) / steps
    if not .105 < rise < .196:
        raise ValueError(f"134 东北入楼踏步阶高异常 {rise:.4f}")
    footing = []
    for (u0, v0), (u1, v1) in zip(ring, ring[1:]):
        span = math.dist((u0, v0), (u1, v1))
        normal = ((v0 - v1) / span, (u1 - u0) / span)
        steps_along = math.ceil(span / .57)
        nodes = []
        for j in range(steps_along + 1):
            u, v = u0 + (u1 - u0) * j / steps_along, v0 + (v1 - v0) * j / steps_along
            z = display_z(u, v)
            # The west side is very close to 142. Keep the low toe inside its side clearance.
            outside_u, outside_v = u - normal[0] * .26, v - normal[1] * .26
            if not patch.covers(Point(*frame.xy(outside_u, outside_v))):
                lower = native_z(outside_u, outside_v)
            else:
                lower = display_z(outside_u, outside_v)
            nodes.append([u, v, z, lower])
        footing.append({"nodes": nodes, "inset_uv_m": [n * .23 for n in normal]})
    contacts = [{"id": identifier, "xyz": list(frame.xyz(station(u, v)))}
                for identifier, u, v in [("西邻勒脚", -.24, frame.depth * .58),
                    ("东端低侧", frame.length + .33, frame.depth * .50),
                    ("南侧墙脚", frame.length * .50, -.33),
                    ("北侧墙脚", frame.length * .52, frame.depth + .32),
                    ("入楼坡脚", approach[0][0], approach[0][1])]]
    profile = []
    for i in range(111):
        d = -.73 + i * (5.48 + .73) / 110
        uv = gate.station(d)
        profile.append([d, native_z(*uv), display_z(*uv)])
    native_range = [native_z(u, v) for u, v in frame.uv_outline]
    data = {
        "part_id": inputs["part_id"], "floor_z_m": base,
        "site": display.data(), "context": outside.data(), "replacement_outline": mapping(patch),
        "design_ground_outline": mapping(footprint), "protected_road_widths_m": options["protected_road_widths_m"],
        "footing_edges_local": footing, "contacts": contacts,
        "frozen_ground_estimates_m": [min(native_range), max(native_range)],
        "estimated_cut_m3": round(cut, 4), "estimated_fill_m3": round(fill, 4),
        "largest_cut_m": round(-min(differences), 5), "largest_fill_m": round(max(differences), 5),
        "entry": {"side": gate.side, "lateral_m": gate.lateral, "wall_coordinate_m": gate.wall,
                  "road": road["osm_id"], "road_distance_m": path_axis.length + options["road_shoulder_m"],
                  "road_xy_m": list(road_center.coords)[0], "shoulder_edge_distance_m": path_axis.length,
                  "approach_local": approach, "wall_to_top_platform_end_m": platform, "steps": steps,
                  "stair_end_m": climb_end, "step_rise_m": rise, "section": profile, "stair_tread_m": tread},
    }
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    (folder / "site_display.json.gz").write_bytes(gzip.compress(encoded, mtime=0))
    print(f"134 FFL {base:.3f} m, nine rises at {rise:.3f} m, cut {cut:.2f} m³, fill {fill:.2f} m³")

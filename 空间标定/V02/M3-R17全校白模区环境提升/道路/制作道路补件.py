"""Prepare editable R17 road repairs from the immutable R09 terrain and source roads."""

from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Point, Polygon, mapping, shape
from shapely.ops import substring

from 预审道路网 import ASSEMBLY, AXIS, BASE, FROZEN, HERE, R04, R09, TIN, V02
from 预审道路网 import display_layers, layer_top
from survey import MeshProbe, digest, read, write_gzip


sys.path.insert(0, str(BASE))
from mesh_fields import CampusTIN, Output, GRID, polygons, triangles


AXIS_ID = "way/300949482"
YUANDONG_ID = "way/301016542"
AXIS_SETTINGS = V02 / "M3-中轴景观道精修R05" / "中轴参数.json"
R09_MEASURES = R09 / "R09保存版复核.json"
HEIGHT_LIMIT_M = .03


def frame(line, station):
    xy = np.asarray(line.interpolate(station).coords[0])
    ahead = line.interpolate(min(line.length, station + .12)).coords[0]
    behind = line.interpolate(max(0., station - .12)).coords[0]
    tangent = np.asarray(ahead) - behind
    normal = tangent[::-1] * [-1, 1] / np.linalg.norm(tangent)
    return xy, normal


def flat_z(field, coords):
    candidates = field.index.query(Point(coords), predicate="dwithin", distance=.00020)
    if not len(candidates):
        raise ValueError(f"补件位置无连续地表支承 {coords}")
    index = int(candidates[0])
    return field.z(coords, index), int(field.faces[index, 3])


def prism_faces(top_faces, vertex_count):
    edges = Counter(tuple(sorted((a, b))) for face in top_faces for a, b in zip(face, face[1:] + face[:1], strict=True))
    faces = top_faces + [[i + vertex_count for i in reversed(face)] for face in top_faces]
    for face in top_faces:
        for a, b in zip(face, face[1:] + face[:1], strict=True):
            if edges[tuple(sorted((a, b)))] == 1:
                faces.append([b, a, a + vertex_count, b + vertex_count])
    return faces


def road_patch(tin, line, protective, upper_layers):
    # The nearby footway ends beside this bend. Retain its crossing apron.
    segment = substring(line, 200.1, 213.6)
    target = segment.buffer(2.5, cap_style="flat", join_style="round").difference(protective)
    field = tin.surface(target)
    result = Output()
    for i in field.index.query(target, predicate="intersects"):
        if field.faces[i, 3] != 40:
            continue
        clipped = sh.intersection(field.xy[i], target, grid_size=GRID)
        for tri in triangles(clipped):
            result.add([(*xy, field.z(xy, i) + .008) for xy in tri], 40)
    verts = np.asarray(result.vertices)
    top = [face[:3] for face in result.faces]
    outline = sh.union_all(sh.polygons(verts[np.asarray(top), :2]), grid_size=GRID)
    outlines = list(polygons(outline))
    if not 15 < outline.area < 55:
        raise ValueError(f"园东路旧地块覆盖面积超出预审范围 {outline.area:.3f} m²")
    surface = MeshProbe(verts, result.faces)
    probes = np.array([np.asarray(poly.representative_point().coords[0]) for poly in outlines])
    centers = verts[np.asarray(top)].mean(axis=1)[:, :2]
    probes = np.concatenate([probes, centers[::max(1, len(centers) // 45)]])
    base_z = np.asarray([flat_z(field, xy)[0] for xy in probes])
    top_z = surface.top(probes)
    prior = layer_top(upper_layers, probes)
    if not np.isfinite(top_z).all() or np.max(np.abs(top_z - base_z - .008)) > .0002:
        raise ValueError("园东路覆盖范围与原支承标高不合")
    if np.any(np.isfinite(prior) & (abs(prior - top_z) < .003)):
        raise ValueError("园东路补片与独立铺地的间距不足")
    n = len(verts)
    faces = prism_faces(top, n)
    return {"id": "CAMPUS/R17/ROAD/YUANDONG-PLAZA-EDGE", "name": "园东路 · 亲新广场西侧车道接合",
            "kind": "paving", "finish": "asphalt", "way_id": YUANDONG_ID,
            "basis": ["SYSU-2022-YIXIAN", "SYSU-2014-EASTLAKE", "FROZEN-OSM", "R09-TIN"],
            "width_m": 5., "width_status": "inferred", "station_bounds_m": [200.1, 213.6],
            "original_code_counts": {"40": len(faces)}, "face_material_code": [40] * len(faces),
            "vertices": np.concatenate([verts, verts - [0, 0, .034]]).tolist(), "faces": faces,
            "domains": [mapping(geom) for geom in outlines], "area_m2": outline.area,
            "checks": [[*xy.tolist(), float(base), float(top)] for xy, base, top in zip(probes, base_z, top_z, strict=True)]}


def axis_cut_stone(tin, line, branch, width, existing, paving):
    terminal = substring(line, 1097.38, 1151.80)
    field = tin.surface(terminal.buffer(2.25, cap_style="flat"))
    # A crossing footpath may enter from either side. Preserve the already constructed R05 ends.
    exclusion = sh.union_all([existing, branch.buffer(1.03)], grid_size=GRID)
    storage = []
    boundaries = np.linspace(1097.38, 1151.8, 104)
    for start, end in zip(boundaries[:-1], boundaries[1:], strict=True):
        stations = (start + .003, end - .003)
        ends = [frame(line, distance) for distance in stations]
        for side in (-1, 1):
            outer, inner = 2. * side, (2. - width) * side
            ring = [ends[0][0] + outer * ends[0][1], ends[1][0] + outer * ends[1][1],
                    ends[1][0] + inner * ends[1][1], ends[0][0] + inner * ends[0][1]]
            polygon = sh.orient_polygons(Polygon(ring))
            if polygon.intersection(exclusion).area > 1.e-5:
                continue
            xy = np.asarray(polygon.exterior.coords[:-1])
            controls = xy.mean(axis=0)
            storage.append((polygon, xy, controls))
    points = np.concatenate([coords for _, coords, _ in storage])
    base = np.asarray([flat_z(field, xy)[0] for xy in points])
    stone = layer_top(paving, points)
    rise = np.clip(np.nan_to_num(stone - base, nan=0.) + .007, .012, .024)
    top_z = base + rise
    vertices, faces, codes, check_rows = [], [], [], []
    for i, (domain, xy, coords) in enumerate(storage):
        z = top_z[i*4:i*4+4]
        top = np.column_stack([xy, z])
        solid = np.concatenate([top, np.column_stack([xy, base[i*4:i*4+4] - .067])])
        local_faces = [[0, 1, 2], [0, 2, 3], *prism_faces([[0, 1, 2], [0, 2, 3]], 4)[2:]]
        code = flat_z(field, coords)[1]
        row = top[[0, 2]].mean(axis=0)  # There is an explicit top diagonal between these vertices.
        check_rows.append([*coords.tolist(), flat_z(field, coords)[0], float(row[2])])
        offset = len(vertices)
        vertices.extend(solid.tolist())
        faces.extend([[v + offset for v in face] for face in local_faces])
        codes.extend([code] * len(local_faces))
    if len(storage) < 160 or max(row[3] - row[2] for row in check_rows) > HEIGHT_LIMIT_M:
        raise ValueError(f"中轴剩余齐平路缘的装配范围过小 {len(storage)}")
    return {"id": "CAMPUS/R17/ROAD/YIXIAN-EAST-EDGE", "name": "逸仙路东线 · 数学楼与一教之间的齐平切边",
            "kind": "paving", "finish": "granite_edge", "way_id": AXIS_ID,
            "basis": ["SYSU-2022-YIXIAN", "R05-AXIS", "R09-TIN"], "width_m": 4., "width_status": "documented",
            "stone_edge_width_m": width, "stone_edge_width_status": "inferred", "station_bounds_m": [1097.38, 1151.8],
            "source_typology": "R05 平接石边延续，引用旧显示边宽。石块逐块闭合。",
            "vertices": vertices, "faces": faces, "face_material_code": codes,
            "original_code_counts": dict(Counter(codes)), "domains": [mapping(poly) for poly, _, _ in storage],
            "area_m2": sum(poly.area for poly, _, _ in storage), "checks": check_rows[::3]}


def feature(key, kind, geometry, source):
    return {"type": "Feature", "id": key, "properties": {"id": key, "kind": kind, "source_component": source},
            "geometry": mapping(geometry)}


def avoidance(frozen, package):
    lake_reference = {row["osm_id"]: shape(row["geometry_local"]) for row in frozen["water"]}
    water_info = read(BASE / "全校园空间要素.json")["water"]
    refined = {row["id"]: row for row in read(R04 / "精修几何指标.json")["lakes"]}
    features = []
    for row in water_info:
        key = row["id"]
        plan = refined.get(key, row).get("water_outline_display")
        features.append(feature(key, "water", shape(plan) if plan else lake_reference[key],
                                "R04/TIN" if plan else "R03/R09/FROZEN-OSM"))
    roads = {item["osm_id"]: shape(item["geometry_local"]) for item in frozen["roads"]}
    for item in package:
        raw = substring(roads[item["way_id"]], *item["station_bounds_m"])
        domain = raw.buffer(item["width_m"] / 2, cap_style="flat", join_style="round")
        features.append(feature(item["id"], item["kind"], domain, item["way_id"]))
    return {"type": "FeatureCollection", "coordinate_contract": "local V01 x east, y north, metres, EPSG:32649 origin removed",
            "features": features}


def source_slots(tin, frozen, terrain_sha256):
    """Reproduce the R09 tile split, preserving codes even where names are duplicated."""
    codes = tin.f[:, 3]
    names = [row["name"] for row in tin.materials]
    display_classes = np.asarray([2 if i in (3, 4) or name.startswith("人工湖") else
                                  1 if i in (1, 2) or name.startswith("文献支持") else
                                  3 if i == 5 else 0 for i, name in enumerate(names)])
    centers = tin.v[tin.f[:, :3], :2].mean(axis=1)
    cells = np.floor(centers / 250).astype(np.int32)
    grouping = np.column_stack((cells, display_classes[codes]))
    keys, assigned, totals = np.unique(grouping, axis=0, return_inverse=True, return_counts=True)
    order = assigned.argsort(kind="stable")
    water_shapes = [shape(row["geometry_local"]) for row in frozen["water"]]
    water_ids = [row["osm_id"] for row in frozen["water"]]
    road_shape = {row["osm_id"]: shape(row["geometry_local"]) for row in frozen["roads"]}
    road_info = read(BASE / "全校园空间要素.json")["roads"]
    widths = read(V02 / "M2-全校园体量" / "体量参数.json")["nominal_road_widths_m"]
    specific_cars = []
    for row in road_info:
        tags = row["source_tags"]
        surface = {"asphalt": 1, "concrete": 2, "paving_stones": 3}.get(tags.get("surface"))
        if surface and tags.get("highway") in {"residential", "service"} and row["treatment"] != "underground_reference":
            width = widths.get(tags["highway"], 3.5)
            specific_cars.append((surface, row["osm_id"], road_shape[row["osm_id"]].buffer(width/2, cap_style="flat")))
    entries = {}
    for (x, y, kind), idx in zip(keys, np.split(order, np.cumsum(totals)[:-1]), strict=True):
        material_codes, face_counts = np.unique(codes[idx], return_counts=True)
        water = {}
        for code in material_codes[np.isin(material_codes, [3, 129, 141])]:
            points = centers[idx[codes[idx] == code]]
            hits = {key: int(sh.intersects_xy(outline, *points.T).sum())
                    for key, outline in zip(water_ids, water_shapes, strict=True)}
            water[int(code)] = {key: n for key, n in hits.items() if n > 0}
        key = f"CAMPUS/TERRAIN/{x}/{y}/{kind}"
        vehicle_positions = np.flatnonzero(codes[idx] == 2)
        car_points = centers[idx[vehicle_positions]]
        vehicle_material = np.zeros(len(car_points), dtype=int)
        sector_sources = []
        for family, road_id, corridor in specific_cars:
            covered = sh.intersects_xy(corridor, *car_points.T)
            if covered.any():
                vehicle_material[covered] = family
                sector_sources.append({"way_id": road_id, "face_hits": int(covered.sum()), "finish_id": family})
        entries[key] = {"slot_codes": material_codes.tolist(), "face_counts": face_counts.tolist(),
                        "water_source_counts": water,
                        "car_sector_face_indices": {int(v): vehicle_positions[vehicle_material == v].tolist()
                                                    for v in (1,2,3) if np.any(vehicle_material == v)},
                        "car_sector_sources": sector_sources}
    return {"terrain_sha256": terrain_sha256, "complete_tin_face_count": len(tin.f),
            "palette": names, "objects": entries}


def run():
    source = read(ASSEMBLY)
    if digest(TIN) != source["terrain_sha256"]:
        raise RuntimeError("R09 连续地表指纹与装配不符")
    frozen, axis, settings = [read(path) for path in (FROZEN, AXIS, AXIS_SETTINGS)]
    with np.load(TIN) as data:
        tin = CampusTIN({"vertices": data["vertices"], "faces": data["faces"], "materials": source["palette"]})
    roads = {item["osm_id"]: shape(item["geometry_local"]) for item in frozen["roads"]}
    protected = sh.union_all([shape(item["shape"]).buffer(.15) for item in frozen["mass_outlines"]]
                            + [shape(item["geometry_local"]) for item in frozen["water"]]
                            + [roads["way/301016523"].buffer(1.)], grid_size=GRID)
    paving, _, _ = display_layers()
    repairs = [road_patch(tin, roads[YUANDONG_ID], protected, paving),
               axis_cut_stone(tin, roads[AXIS_ID], roads["way/301016537"], settings["flush_edge_width_m"],
                              shape(axis["districts"]["total"]), paving)]
    retained = read(R09_MEASURES)
    report = {"schema_version": 1, "source_scene_sha256": retained["blend_sha256"],
              "terrain_sha256": source["terrain_sha256"], "coordinate_contract": "R09 EPSG:32649 local / EGM2008 / m",
              "provenance": [{"path": path.relative_to(V02).as_posix(), "sha256": digest(path)}
                             for path in (TIN, FROZEN, AXIS, ASSEMBLY, AXIS_SETTINGS)],
              "tolerances_m": {"control_z": .01, "supported_surface_delta": HEIGHT_LIMIT_M}, "repairs": repairs}
    write_gzip(HERE / "道路白模补件.json.gz", report)
    write_gzip(HERE / "R09地表原始槽位.json.gz", source_slots(tin, frozen, source["terrain_sha256"]))
    (HERE / "道路与水面避让.geojson").write_text(json.dumps(avoidance(frozen, repairs), ensure_ascii=False,
                                                      separators=(",", ":")) + "\n", encoding="utf-8")
    print([(item["name"], len(item["faces"]), round(item["area_m2"], 3)) for item in repairs])


if __name__ == "__main__":
    run()

"""Prepare and verify the South Campus coordinate reference in Blender."""

import argparse
import gzip
import hashlib
import json
import math
import subprocess
import tempfile
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

import numpy as np
import rasterio
from pyproj import CRS, Geod, Proj, Transformer
from rasterio.io import MemoryFile
from shapely import constrained_delaunay_triangles, make_valid
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import polygonize, transform, unary_union


FOLDER = Path(__file__).absolute().parent
SOURCE_FOLDER = FOLDER.parent / "资料"
PACK = SOURCE_FOLDER / "南校园_空间标定补充数据.zip"
OSM = SOURCE_FOLDER / "南校园_OSM快照_2026-11-30.json.gz"
DEFAULT_BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
SOURCE_DATE = "2026-11-30"
COORDINATE_REFERENCE = "WGS 84 / UTM zone 49N"
ORIGIN_LON, ORIGIN_LAT = 113.2925, 23.0996
ORIGIN_HEIGHT = 0.0
EXTRACT_BBOX = [113.2840, 23.0935, 113.3010, 23.1057]
OSM_URL = "https://api.openstreetmap.org/api/0.6/map.json?bbox=113.2840,23.0935,113.3010,23.1057"
BOUNDARY_ID = 300917756
GEOGRAPHIC = CRS.from_epsg(4326)
PROJECTED = CRS.from_epsg(32649)
FORWARD = Transformer.from_crs(GEOGRAPHIC, PROJECTED, always_xy=True)
INVERSE = Transformer.from_crs(PROJECTED, GEOGRAPHIC, always_xy=True)
EASTING0, NORTHING0 = FORWARD.transform(ORIGIN_LON, ORIGIN_LAT)
GEOD = Geod(ellps="WGS84")


def local_xy(lon, lat):
    easting, northing = FORWARD.transform(lon, lat)
    return easting - EASTING0, northing - NORTHING0


def project_geometry(geometry):
    return transform(local_xy, geometry)


def parts_of(geometry, geometry_type):
    if geometry.is_empty:
        return []
    if geometry.geom_type == geometry_type:
        return [geometry]
    return [part for child in getattr(geometry, "geoms", ()) for part in parts_of(child, geometry_type)]


def planar_mesh(geometry, anchor):
    vertices, faces = [], []
    vertex_index = {}
    for part in parts_of(geometry, "Polygon"):
        for triangle in constrained_delaunay_triangles(part).geoms:
            ring = list(triangle.exterior.coords)[:-1]
            if not triangle.exterior.is_ccw:
                ring.reverse()
            face = []
            for x, y in ring:
                point = (x - anchor[0], y - anchor[1], 0.0)
                if point not in vertex_index:
                    vertex_index[point] = len(vertices)
                    vertices.append(point)
                face.append(vertex_index[point])
            faces.append(face)
    if not faces:
        raise ValueError("Expected a positive-area polygon for a plan layer")
    return vertices, faces


def polygon_feature(geometry, source_id, label, source, properties=None):
    projected = project_geometry(geometry)
    point = projected.representative_point()
    anchor = [point.x, point.y]
    vertices, faces = planar_mesh(projected, anchor)
    return {
        "name": label,
        "geometry_type": "mesh",
        "anchor": [*anchor, 0.0],
        "vertices": vertices,
        "faces": faces,
        "properties": {
            "source_id": source_id,
            "source": source,
            "plane_role": "XY overlay; Z=0 is the display plane",
            "projected_area_m2": round(projected.area, 3),
            **(properties or {}),
        },
    }


def line_feature(geometry, source_id, label, source, properties=None):
    projected = project_geometry(geometry)
    parts = parts_of(projected, "LineString")
    if not parts:
        raise ValueError(f"Expected line geometry for {source_id}")
    anchor = parts[0].coords[0]
    return {
        "name": label,
        "geometry_type": "curve",
        "anchor": [*anchor, 0.0],
        "paths": [[[x - anchor[0], y - anchor[1], 0.0] for x, y in part.coords] for part in parts],
        "properties": {
            "source_id": source_id,
            "source": source,
            "plane_role": "XY overlay; Z=0 is the display plane",
            **(properties or {}),
        },
    }


def osm_layers(elements, boundary):
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
    ways = {e["id"]: e for e in elements if e["type"] == "way"}
    landmarks = {}
    building_features, road_features, water_features = [], [], []

    def polygon_from_element(element):
        if element["type"] == "way":
            refs = element["nodes"]
            if len(refs) < 4 or refs[0] != refs[-1]:
                return None
            return make_valid(Polygon([nodes[node_id] for node_id in refs]))
        if element["type"] != "relation" or element["tags"].get("type") != "multipolygon":
            return None
        rings = {"outer": [], "inner": []}
        for member in element["members"]:
            if member["type"] != "way" or member["ref"] not in ways:
                continue
            role = member["role"] or "outer"
            if role in rings:
                refs = ways[member["ref"]]["nodes"]
                rings[role].append(LineString([nodes[node_id] for node_id in refs]))
        exterior = unary_union(list(polygonize(rings["outer"])))
        holes = unary_union(list(polygonize(rings["inner"])))
        return make_valid(exterior.difference(holes))

    wanted = {"怀士堂", "格兰堂", "马丁堂", "南校园图书馆", "惺亭", "北门"}
    for element in elements:
        tags = element.get("tags", {})
        source_id = f'{element["type"]}/{element["id"]}'
        is_building = tags.get("building") not in (None, "no")
        is_water = tags.get("natural") == "water"
        name = tags.get("name")
        if element["type"] == "node":
            if name in wanted and boundary.covers(Point(nodes[element["id"]])):
                landmarks[name] = (nodes[element["id"]], source_id, "OSM 标注点")
            continue

        geometry = polygon_from_element(element) if is_building or is_water else None
        if geometry is not None and not geometry.is_empty:
            geometry = unary_union(parts_of(geometry, "Polygon"))
            if not geometry.is_empty and geometry.area > 0:
                if is_building:
                    w, s, e, n = geometry.bounds
                    if boundary.contains(Point((w + e) / 2, (s + n) / 2)):
                        properties = {"osm_building": tags["building"]}
                        if "building:levels" in tags:
                            properties["osm_building_levels"] = tags["building:levels"]
                        building_features.append(polygon_feature(geometry, source_id, name or f"建筑 {source_id}", "OpenStreetMap", properties))
                        if name in wanted:
                            p = geometry.representative_point()
                            landmarks[name] = ((p.x, p.y), source_id, "OSM 建筑轮廓内代表点")
                elif is_water:
                    water = unary_union(parts_of(geometry.intersection(boundary), "Polygon"))
                    if not water.is_empty and water.area > 0:
                        water_features.append(polygon_feature(water, source_id, name or f"水面 {source_id}", "OpenStreetMap"))

        if element["type"] == "way" and "highway" in tags:
            line = LineString([nodes[node_id] for node_id in element["nodes"]])
            segments = line.intersection(boundary)
            if any(part.length > 0 for part in parts_of(segments, "LineString")):
                road_features.append(line_feature(segments, source_id, name or f"道路 {source_id}", "OpenStreetMap", {"highway": tags["highway"], "shape_role": "centerline"}))

    return building_features, road_features, water_features, landmarks


def terrain_from_tiff(data):
    with MemoryFile(data) as memory, memory.open() as terrain:
        if terrain.crs.to_epsg() != 4326:
            raise ValueError(f"Unexpected FABDEM horizontal CRS {terrain.crs}")
        elevations = terrain.read(1, masked=True)
        if elevations.mask.any() or not np.isfinite(elevations.data).all():
            raise ValueError("The cropped FABDEM area contains missing elevations")
        row, col = np.indices(elevations.shape)
        lon, lat = terrain.transform * (col + 0.5, row + 0.5)
        easting, northing = FORWARD.transform(lon, lat)
        vertices = np.column_stack(((easting - EASTING0).ravel(), (northing - NORTHING0).ravel(), (elevations - ORIGIN_HEIGHT).ravel())).tolist()
        nx, ny = terrain.width, terrain.height
        faces = [[r * nx + c, (r + 1) * nx + c, (r + 1) * nx + c + 1, r * nx + c + 1] for r in range(ny - 1) for c in range(nx - 1)]
    return {
        "name": "FABDEM v1.2 估算地面",
        "geometry_type": "mesh",
        "anchor": [0.0, 0.0, 0.0],
        "vertices": vertices,
        "faces": faces,
        "properties": {"source": "FABDEM v1.2", "vertical_datum": "EGM2008", "confidence": "遥感估算地形", "source_grid_arcseconds": 1, "columns": nx, "rows": ny},
    }


def coordinate_checks(landmarks):
    checks = [{"name": "计算原点", "source": "固定的工作坐标原点", "source_id": "origin", "lon_lat": [ORIGIN_LON, ORIGIN_LAT], "expected_xyz_m": [0.0, 0.0, 0.0]}]
    for name, (lonlat, source_id, basis) in sorted(landmarks.items()):
        checks.append({"name": name, "source": basis, "source_id": source_id, "lon_lat": list(lonlat), "expected_xyz_m": [*local_xy(*lonlat), 0.0]})
    for x in (EXTRACT_BBOX[0], EXTRACT_BBOX[2]):
        for y in (EXTRACT_BBOX[1], EXTRACT_BBOX[3]):
            checks.append({"name": f"裁切角点 {x:.4f}, {y:.4f}", "source": "数据裁切范围", "source_id": "clip-bbox", "lon_lat": [x, y], "expected_xyz_m": [*local_xy(x, y), 0.0]})
    return checks


def prepare():
    with gzip.open(OSM, "rt", encoding="utf-8") as osm_file:
        elements = json.load(osm_file)["elements"]
    with ZipFile(PACK) as pack:
        coverage = json.loads(pack.read("sources.json"))
        boundary = make_valid(shape(json.loads(pack.read("south-campus-osm-boundary.geojson"))["features"][0]["geometry"]))
        buildings, roads, water, landmarks = osm_layers(elements, boundary)
        if len(buildings) != 296:
            raise ValueError(f"The saved OSM snapshot should reproduce 296 building areas, got {len(buildings)}")
        boundary_feature = line_feature(boundary.boundary, f"way/{BOUNDARY_ID}", "南校园范围（OSM）", "OpenStreetMap")
        terrain = terrain_from_tiff(pack.read("south-campus-fabdem-v1-2.tif"))
        overture, gba = [], []
        for f in json.loads(pack.read("south-campus-overture-buildings.geojson"))["features"]:
            if any(entry.get("dataset") == "OpenStreetMap" for entry in f["properties"].get("sources", [])):
                continue
            source_id = f.get("id") or f["properties"].get("id")
            overture.append(polygon_feature(make_valid(shape(f["geometry"])), source_id, f"Overture {source_id}", "Overture 2026-11-18.0", {"confidence": "待核查的补充轮廓"}))
        for f in json.loads(pack.read("south-campus-gba-lod1-height-estimates.geojson"))["features"]:
            p = f["properties"]
            source_id = f'{p["footprint_origin"]}/{p["gba_id"]}'
            gba.append(polygon_feature(make_valid(shape(f["geometry"])), source_id, f"GBA {source_id}", "GlobalBuildingAtlas LoD1", {"estimated_height_m": p["estimated_height_m"], "confidence": "遥感楼高估算，随轮廓存储"}))
        checks = coordinate_checks(landmarks)
        raster_checks = {}
        for name in ["south-campus-fabdem-v1-2.tif", "south-campus-esa-worldcover-2021.tif", "south-campus-meta-wri-canopy-height.tif"]:
            with MemoryFile(pack.read(name)) as mem, mem.open() as raster:
                projector = Transformer.from_crs(GEOGRAPHIC, raster.crs, always_xy=True)
                contained = []
                for check in checks:
                    if check["source_id"] == "clip-bbox":
                        continue
                    x, y = projector.transform(*check["lon_lat"])
                    if raster.bounds.left <= x <= raster.bounds.right and raster.bounds.bottom <= y <= raster.bounds.top:
                        contained.append(check["name"])
                raster_checks[name] = {"crs": str(raster.crs), "checks_inside_extent": contained, "pixel_size": list(raster.res)}

    return {
        "layers": {"boundary": [boundary_feature], "terrain": [terrain], "buildings": buildings, "roads": roads, "water": water, "overture": overture, "gba": gba},
        "checks": checks,
        "sources": coverage["files"],
        "layers_not_meshed": raster_checks,
        "reference": {
            "version": "V01",
            "status": "公开资料坐标标定底稿，现场控制待核",
            "date": SOURCE_DATE,
            "geographic_crs": "EPSG:4326 (输入顺序经度、纬度)",
            "projected_crs": "EPSG:32649",
            "projected_name": COORDINATE_REFERENCE,
            "projected_wkt": PROJECTED.to_wkt(),
            "axis": {"x": "投影东向", "y": "投影北向", "z": "向上"},
            "metres_per_blender_unit": 1.0,
            "origin": {"longitude": ORIGIN_LON, "latitude": ORIGIN_LAT, "easting_m": EASTING0, "northing_m": NORTHING0, "reference_height_m": ORIGIN_HEIGHT, "kind": "固定计算原点"},
            "grid_meridian_convergence_degrees_at_origin": Proj(PROJECTED).get_factors(ORIGIN_LON, ORIGIN_LAT).meridian_convergence,
            "vertical_preview_reference": "EGM2008（仅用于 FABDEM）",
            "horizontal_formula": "X=E−E0, Y=N−N0。E=X+E0, N=Y+N0。",
            "terrain_vertical_formula": "Z=H_EGM2008−H0",
            "plan_vertical_status": "平面轮廓、道路和水体显示于 Z=0。实际建筑基底、道路和水位高程待测。",
            "survey_reference_pending": "广州2000或校方平面测绘基准及1985国家高程基准，待取得控制成果后配准。",
            "control_points_observed_in_field": [],
            "distribution_scope": "课程非商业建模；各源图层保留原许可和来源。",
        },
        "input_files": {
            PACK.name: {"sha256": hashlib.sha256(PACK.read_bytes()).hexdigest()},
            OSM.name: {"sha256": hashlib.sha256(OSM.read_bytes()).hexdigest(), "description": "原始 OSM API 数据的 gzip 压缩快照", "url": OSM_URL, "license": "ODbL 1.0", "attribution": "© OpenStreetMap contributors"},
        },
    }


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8")


def build(blender, output):
    output = output.absolute()
    deliver = [output / name for name in ("中大南校园_坐标标定_V01.blend", "坐标基准与校验_V01.json", "坐标标定预览_V01.png")]
    if any(path.exists() for path in deliver):
        raise FileExistsError(f"指定输出目录已含结果文件，请用 --output 指定另一目录：{output}")
    prepared = prepare()
    with tempfile.TemporaryDirectory(prefix="sysu-coordinate-blender-") as scratch:
        work = Path(scratch)
        payload, scene, result, preview = (work / name for name in ("layers.json", "calibration.blend", "checks.json", "preview.png"))
        write_json(payload, prepared)
        command = [str(blender.absolute()), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(FOLDER / "blender_calibration.py")]
        subprocess.run([*command, "--", "build", str(payload), str(scene)], check=True)
        subprocess.run([*command, "--", "verify", str(payload), str(scene), str(result)], check=True)
        report = json.loads(result.read_text(encoding="utf-8"))
        geodesic_errors = []
        for check in report["points"]:
            actual = check["actual_xyz_m"]
            lon, lat = INVERSE.transform(actual[0] + EASTING0, actual[1] + NORTHING0)
            _, _, distance = GEOD.inv(*check["lon_lat"], lon, lat)
            check["round_trip_horizontal_error_m"] = distance
            geodesic_errors.append(distance)
        report["max_xy_round_trip_error_m"] = max(geodesic_errors)
        if report["max_xy_round_trip_error_m"] > 0.001:
            raise ValueError("Blender 世界坐标反算的数值偏差超过 1 毫米")
        report["validation_scope"] = "验证文件回读、统一比例和坐标数值。现场位置误差需使用实测检查点验收。"
        from plot_calibration import plot

        plot(prepared, preview)
        manifest = {**prepared["reference"], "input_files": prepared["input_files"], "sources": prepared["sources"], "raster_reference_checks": prepared["layers_not_meshed"], "validation": report}
        output.mkdir(parents=True, exist_ok=True)
        copyfile(scene, deliver[0])
        deliver[1].write_text(json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        copyfile(preview, deliver[2])
    print(json.dumps({"blend": str(deliver[0]), "reference": str(deliver[1]), "preview": str(deliver[2]), "counts": report["layer_object_counts"], "round_trip_error_m": report["max_xy_round_trip_error_m"]}, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--blender", type=Path, default=DEFAULT_BLENDER)
    ap.add_argument("--output", type=Path, default=FOLDER / "V01")
    args = ap.parse_args()
    build(args.blender, args.output)

"""Recover the signed west approach footprint and the exact code-63 receiving faces."""

from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Point, Polygon, box, mapping

import probe_h10 as source


HERE = Path(__file__).resolve().parent
NATIVE = source.STAGE.parent / "全校高精度白模/批次01/000091_黑石屋"
CONTROL = HERE / "黑石屋西阶原硬面控制.json"
FEATURE = HERE / "黑石屋西阶净面避草.geojson"
BOX = (-16.12, -2.52, -12.0, .52)
RECEIVER = "CAMPUS/TERRAIN/0/-1/0"
SURFACE = 63


def digest(path):
    return source.sha(path)


def main():
    baseline = source.read(NATIVE / "候选轮廓与地势核验.json")
    control = baseline["anchor"]
    axis = np.asarray((control["u_east_along_osm_axis"], control["v_north_along_osm_axis"]))
    origin = np.asarray(control["world_center_m"]) - np.asarray(baseline["design_raw_reference_center_uv_m"]) @ axis
    symbolic = box(*BOX)
    exact = Polygon(np.asarray(symbolic.exterior.coords) @ axis + origin)
    index = source.read(source.FIELD / "场地索引.json")
    if index["parent"] != source.SIGNATURE:
        raise ValueError("Ground scene changed after H10 was rendered")
    record = next(r for r in index["objects"] if r["key"] == RECEIVER)
    file = source.FIELD / (record["file"] + ".npz")
    with np.load(file) as data:
        tri, tags, face, slots = (data[name] for name in ("tri", "code", "face", "mat"))
    uv = (tri[..., :2] - origin) @ axis.T
    xmin, ymin, xmax, ymax = BOX
    pick = ((uv.max(1) >= (xmin, ymin)) & (uv.min(1) <= (xmax, ymax))).all(1)
    original = []
    other = []
    sampled = []
    for i in np.flatnonzero(pick):
        poly = Polygon(tri[i, :, :2])
        if poly.area < 1e-7:
            continue
        clipped = poly.intersection(exact)
        if clipped.area < .000002:
            continue
        if tags[i] == SURFACE:
            original.append(clipped)
            sampled.append([int(face[i]), int(slots[i]), float(clipped.area), float(min(tri[i, :, 2])), float(max(tri[i, :, 2]))])
        else:
            other.append([int(face[i]), int(tags[i]), float(clipped.area)])
    mask = sh.unary_union(original, grid_size=.00003)
    miss = exact.difference(mask.buffer(.00008)).area
    if miss > .011 or sum(r[-1] for r in other) > .011:
        raise ValueError(f"The native apron footprint differs from the true target tile: {miss}, {other}")
    polygon = exact
    raybook = source.read(HERE / "H10石坪像素与真网首击.json")
    in_frame = [{"pixel": r["pixel"], "source_face": r["winner"]["face_index_or_tag"], "xy": r["winner"]["coordinates"][:2]}
                for r in raybook["rays"] if r["winner"] and r["winner"]["component"] == RECEIVER and polygon.covers(Point(r["winner"]["coordinates"][:2]))]
    result = {"whole_source": source.SIGNATURE, "receiver_component": RECEIVER, "raw_tile_sha256": digest(file),
              "raw_file": record["file"], "source_surface_code": SURFACE, "material_slots": sorted({row[1] for row in sampled}),
              "native_source_component": "BS-W-path", "building_code": "000091", "world_origin_xy": origin.tolist(),
              "axis_uv": axis.tolist(), "native_local_bounds_uv_m": BOX, "shape_world_xy": list(polygon.exterior.coords),
              "area_m2": polygon.area, "actual_current_code63_cover_m2": mask.intersection(exact).area,
              "recorded_hard_surface_aligned_height_span_m": [min(row[3] for row in sampled), max(row[4] for row in sampled)],
              "parent_face_ids": sorted({row[0] for row in sampled}), "clipped_parent_area_and_height": sampled,
              "actual_H10_same_area_rays": in_frame}
    source.save(CONTROL, result)
    source.save(FEATURE, {"type": "FeatureCollection", "coordinate_contract": "V01 local XY metres", "features": [
        {"type": "Feature", "id": "R171/000091/BS-W-PATH", "geometry": mapping(polygon),
         "properties": {"kind": "paving", "name": "黑石屋西阶实际近坪", "source_component": "BS-W-path",
                        "receiver_component": RECEIVER, "source_surface_code": SURFACE, "area_m2": polygon.area}}]})
    print("091_apron", polygon.area, mask.intersection(exact).area, sorted({row[1] for row in sampled}), len(in_frame),
          polygon.bounds, flush=True)


if __name__ == "__main__":
    main()

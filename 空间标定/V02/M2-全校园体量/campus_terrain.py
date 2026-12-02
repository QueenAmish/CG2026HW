"""Bounded DEM interpolation, compact earthwork and a shared campus surface."""

from itertools import pairwise

import numpy as np
import shapely
from pyproj import Transformer
from rasterio.io import MemoryFile
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Point
from shapely.ops import unary_union

from campus_inputs import HeightField, parts, positive_integrals, require, triangles_by_native_grid, xy_area_batch

EPS_AREA = 1e-8


def native_field(raster_bytes, origin, subdiv):
    with MemoryFile(raster_bytes) as memory, memory.open() as src:
        values = src.read(1, masked=True)
        require(src.crs.to_epsg() == 4326 and src.tags().get("VERTICAL_DATUM") == "EGM2008" and not values.mask.any(),
                "冻结 FABDEM 的原生基准或有效范围改变")
        coarse = values.data.astype(float)
        ny, nx = coarse.shape
        x = np.arange((nx - 1) * subdiv + 1) / subdiv
        y = np.arange((ny - 1) * subdiv + 1) / subdiv
        by_rows = PchipInterpolator(np.arange(nx), coarse, axis=1)(x)
        dense = PchipInterpolator(np.arange(ny), by_rows, axis=0)(y)
        ix = np.clip(x.astype(int), 0, nx - 2)
        iy = np.clip(y.astype(int), 0, ny - 2)
        corners = np.stack([coarse[dy + iy[:, None], dx + ix[None, :]] for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1))])
        node_error = float(np.max(np.abs(coarse - dense[::subdiv, ::subdiv])))
        exceed = float(max(0, np.max(dense - corners.max(axis=0)), np.max(corners.min(axis=0) - dense)))
        require(node_error < 1e-10 and exceed < 1e-9, "插值未保留原值或出现超调")
        convert = Transformer.from_crs(src.crs, 32649, always_xy=True)

        def xyz(cols, rows, elevations):
            e, n = convert.transform(*(src.transform * (cols + .5, rows + .5)))
            return np.column_stack((np.asarray(e).ravel() - origin["easting_m"],
                                    np.asarray(n).ravel() - origin["northing_m"], elevations.ravel()))

        cols, rows = np.meshgrid(x, y)
        dverts = xyz(cols, rows, dense)
        rows, cols = np.indices(coarse.shape)
        raw_verts = xyz(cols, rows, coarse)
    raw_faces = np.asarray(list(triangles_by_native_grid(np.arange(nx * ny), nx, ny)), dtype=int).tolist()
    faces = list(triangles_by_native_grid(np.arange(dense.size), dense.shape[1], dense.shape[0]))
    native = {
        "vertices": raw_verts.tolist(), "faces": raw_faces,
        "native_rows_cols_H": [[int(r), int(c), float(z)] for r, c, z in zip(rows.ravel(), cols.ravel(), coarse.ravel(), strict=True)],
    }
    metadata = {"native_shape": [ny, nx], "display_shape": list(dense.shape), "native_centre_error_m": node_error,
                "cell_corner_envelope_overshoot_m": exceed, "subdivision": subdiv,
                "method": "PCHIP across original pixel centres, X then Y, triangulated after UTM projection",
                "display_cell_span_m": [28.46 / subdiv, 30.77 / subdiv], "native_ref_node_count": nx * ny}
    return indexed_field(dverts, faces), native, metadata


def indexed_field(vertices, faces):
    field = HeightField(np.asarray(vertices), [], faces, {})
    field.regions = np.asarray(field.regions, dtype=object)
    return field


class MeshBuffer:
    """Weld positions in a common local coordinate frame with a numerical tolerance."""

    def __init__(self):
        self.lookup = {}
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, triangle, material=0):
        ids = []
        for x, y, z in triangle:
            key = (round(float(x), 7), round(float(y), 7))
            idx = self.lookup.get(key)
            if idx is None:
                idx = len(self.vertices)
                self.vertices.append([float(x), float(y), float(z)])
                self.lookup[key] = idx
            else:
                require(abs(self.vertices[idx][2] - z) < 1e-5, "显示地形的共享平面坐标出现高程冲突")
            ids.append(idx)
        if len(set(ids)) != 3:
            return
        self.faces.append(ids)
        self.materials.append(material)

    def extend(self, mesh, material=0):
        for face in mesh["faces"]:
            self.add([mesh["vertices"][i] for i in face], material)

    def result(self):
        return {"vertices": self.vertices, "faces": self.faces, "face_material": self.materials}


def sample_surface(field, geometry):
    """Clip actual triangle facets in XY, keeping their original elevation planes."""
    builder = MeshBuffer()
    if geometry.is_empty:
        return builder.result()
    hits = np.sort(field.tree.query(geometry, predicate="intersects"))
    if not len(hits):
        return builder.result()
    triangles = np.asarray(field.regions, dtype=object)[hits]
    shapely.prepare(geometry)
    full = shapely.covers(geometry, triangles)
    for ti in field.faces[hits[full]]:
        builder.add(field.nodes[ti])
    for k in hits[~full]:
        for poly in parts(geometry.intersection(field.regions[k]), "Polygon"):
            if poly.area <= EPS_AREA:
                continue
            for tri in shapely.constrained_delaunay_triangles(poly).geoms:
                if tri.area <= EPS_AREA:
                    continue
                ring = list(tri.exterior.coords)[:-1]
                if not tri.exterior.is_ccw:
                    ring.reverse()
                builder.add([(*p, field.z_mapping(p, k)[0]) for p in ring])
    return builder.result()


def facade_ground(ground_mesh):
    vertices = np.asarray(ground_mesh["vertices"])
    faces = np.asarray(ground_mesh["faces"])
    counts = xy_area_batch(vertices[faces])
    require(len(counts) > 0, "部件缺少可用的建筑脚下面")
    heights = vertices[:, 2]
    return float(heights.min()), float(heights.max()), float(counts @ heights[faces].mean(axis=1) / counts.sum())


def smooth_weight(u):
    return 1 - u**3 * (10 + u * (-15 + 6 * u))


def make_patch(field, pad, limit, rings, fixed_level=None):
    patch = MeshBuffer()
    patch.extend(sample_surface(field, pad))
    for a, b in pairwise(rings):
        patch.extend(sample_surface(field, b.difference(a)))
    raw = patch.result()
    vertices, faces = np.asarray(raw["vertices"]), np.asarray(raw["faces"])
    require(len(faces) > 0, "整平区域没有初始地形")
    points = shapely.points(vertices[:, 0], vertices[:, 1])
    m, n = shapely.distance(points, pad), shapely.distance(points, limit.boundary)
    u = np.divide(m, m + n, out=np.zeros_like(m), where=m + n > 1e-12)
    weights = np.where(m <= 1e-7, 1., np.where(n <= 1e-7, 0., smooth_weight(u)))
    areas = xy_area_batch(vertices[faces])
    weights_f = weights[faces]
    z_f = vertices[:, 2][faces]
    level = float(areas @ (weights_f * z_f).mean(axis=1) / (areas @ weights_f.mean(axis=1))) if fixed_level is None else fixed_level
    delta = weights * (level - vertices[:, 2])
    _, fill = positive_integrals(areas, delta[faces])
    _, cut = positive_integrals(areas, -delta[faces])
    vertices[:, 2] += delta
    return raw | {"vertices": vertices.tolist()}, {
        "H_display_m": level, "cut_preview_m3": cut, "fill_preview_m3": fill, "net_fill_preview_m3": fill - cut,
        "max_cut_preview_m": float(max(0, -delta.min())), "max_fill_preview_m": float(max(0, delta.max())),
        "influence_area_m2": float(areas.sum()), "mesh_pieces_area_error_m2": abs(float(areas.sum()) - limit.area),
    }


def grade_buildings(field, active, campus, fixed_features, cfg):
    geometries = [r["local"] for r in active]
    tree = shapely.STRtree(geometries)
    occupied, results, meshes, pads = [], {}, [], []
    order = sorted(range(len(active)), key=lambda i: (not active[i]["part_id"].endswith(cfg["pilot_part_suffix"]),
                                                       -geometries[i].area, active[i]["part_id"]))
    for index in order:
        row, shape = active[index], geometries[index]
        uid = row["part_id"]
        base = sample_surface(field, shape)
        hmin, hmax, mean = facade_ground(base)
        result = {"source_surface_min_m": hmin, "source_surface_max_m": hmax, "source_surface_area_mean_m": mean,
                  "local_mode": "conforming_bottom", "grade_reason": "height_span_requires_conforming_base"}
        if hmax - hmin > 2 * cfg["max_site_delta_m"]:
            results[uid] = result
            continue
        pilot = uid.endswith(cfg["pilot_part_suffix"])
        margin = cfg["pilot_platform_margin_m"] if pilot else cfg["nominal_platform_margin_m"]
        widths = [cfg["pilot_transition_width_m"], *cfg["transition_widths_m"][1:]] if pilot else cfg["transition_widths_m"]
        pad = shape.buffer(margin, quad_segs=4)
        for width in dict.fromkeys(widths):
            limit = shape.buffer(margin + width, quad_segs=4)
            adjacent = tree.query(limit.buffer(.15), predicate="intersects")
            blocked = (any(i != index for i in adjacent) or fixed_features.intersects(limit)
                       or not campus.covers(limit) or any(g.intersection(limit).area > EPS_AREA for g in occupied))
            if blocked:
                result["grade_reason"] = "use_conforming_base_to_preserve_neighbourhood"
                continue
            rings = [shape.buffer(margin + width * x / 5, quad_segs=4) for x in range(6)]
            mesh, effort = make_patch(field, pad, limit, rings)
            moved = (effort["cut_preview_m3"] + effort["fill_preview_m3"]) / effort["influence_area_m2"]
            if max(effort["max_cut_preview_m"], effort["max_fill_preview_m"]) > cfg["max_site_delta_m"] or moved > cfg["max_site_earthwork_per_area_m"]:
                result["grade_reason"] = "avoid_high_cut_fill"
                continue
            require(effort["mesh_pieces_area_error_m2"] < .001, "建筑整平区域存在缺面")
            result.update(effort, local_mode="balanced_platform", grade_reason="local_cut_fill_balance",
                          transition_width_m=width, platform_margin_m=margin)
            occupied.append(limit)
            meshes.append(mesh)
            pads.append({"part_id": uid, "shape": pad, "limit": limit, "metrics": effort})
            break
        results[uid] = result
    return results, occupied, meshes, pads


def water_display(field, water, cfg):
    works, modes = [], []
    for row in water:
        geom = row["local"]
        low, high, average = facade_ground(sample_surface(field, geom))
        record = {"source_id": row["stable_id"], "name": row["name"] or "未命名水面",
                  "source_dem_z_range_m": [low, high], "status": "reference_shoreline", "display_water_z_m": None,
                  "area_m2": geom.area}
        if high - low > 2 * cfg["max_lake_delta_m"]:
            modes.append(record | {"ring": geom.boundary.buffer(1.05).intersection(geom), "core": None})
            continue
        taper = min(5.5, max(1.5, (high - low) * 3.1))
        core = geom.buffer(-taper, quad_segs=4)
        if core.is_empty or core.area < .20 * geom.area:
            taper *= .55
            core = geom.buffer(-taper, quad_segs=4)
        if core.is_empty:
            modes.append(record | {"ring": geom.boundary.buffer(.95).intersection(geom), "core": None})
            continue
        rings = [geom.buffer(-taper * (1 - i / 5), quad_segs=4).intersection(geom) for i in range(6)]
        level = (high + low) / 2
        mesh, limits = make_patch(field, core, geom, rings, fixed_level=level)
        require(limits["mesh_pieces_area_error_m2"] < .001, "湖岸坡带裁切面积错误")
        works.append((geom, mesh))
        modes.append(record | {"status": "flat_water_preview", "display_water_z_m": level, "bank_band_width_m": taper,
                               "maximum_water_zone_adjustment_m": max(limits["max_cut_preview_m"], limits["max_fill_preview_m"]),
                               "core": core, "ring": None})
    return modes, works


def combine_display(field, campus, effects):
    union = unary_union([p for p, _ in effects])
    layers = MeshBuffer()
    outside = sample_surface(field, campus.difference(union))
    layers.extend(outside)
    for _, mesh in effects:
        layers.extend(mesh)
    combined = layers.result()
    return indexed_field(combined["vertices"], combined["faces"]), combined

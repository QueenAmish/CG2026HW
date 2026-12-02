"""An exact, piecewise-linear elevation field on the original FABDEM lattice."""

import math

import numpy as np
from pyproj import Transformer
from rasterio.io import MemoryFile
from rasterio.windows import Window, from_bounds
from shapely import STRtree, constrained_delaunay_triangles
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import transform

UTM = "EPSG:32649"
MIN_AREA = 1e-9


def parts(geometry, kind):
    if geometry.is_empty:
        return
    if geometry.geom_type == kind:
        yield geometry
        return
    for child in getattr(geometry, "geoms", ()):
        yield from parts(child, kind)


def native_window(raster, local_area, origin, pad_m=0):
    e0, n0 = origin["easting_m"], origin["northing_m"]
    full = translate(local_area.buffer(pad_m) if pad_m else local_area, xoff=e0, yoff=n0)
    project = Transformer.from_crs(UTM, raster.crs, always_xy=True)
    native = transform(project.transform, full.segmentize(15))
    requested = from_bounds(*native.bounds, raster.transform)
    x0, y0 = max(0, math.floor(requested.col_off)), max(0, math.floor(requested.row_off))
    x1 = min(raster.width, math.ceil(requested.col_off + requested.width))
    y1 = min(raster.height, math.ceil(requested.row_off + requested.height))
    if x1 <= x0 or y1 <= y0:
        raise ValueError("所选范围落在原生栅格外")
    return Window(x0, y0, x1 - x0, y1 - y0)


def triangles_by_native_grid(indices, nx, ny):
    for row in range(ny - 1):
        for col in range(nx - 1):
            northwest = row * nx + col
            a, b, c, d = [indices[i] for i in (northwest, northwest + nx, northwest + nx + 1, northwest + 1)]
            for triangle in ((a, b, c), (a, c, d)):
                if min(triangle) >= 0:
                    yield triangle


class HeightField:
    @classmethod
    def load(cls, content, local_area, origin, h0, context_m):
        with MemoryFile(content) as memory, memory.open() as raster:
            window = native_window(raster, local_area, origin, context_m)
            data = raster.read(1, window=window, masked=True)
            if raster.crs.to_epsg() != 4326 or raster.tags().get("VERTICAL_DATUM") != "EGM2008":
                raise ValueError("参考栅格的水平或高程基准与冻结来源不符")
            row, col = np.indices(data.shape)
            row, col = row + int(window.row_off), col + int(window.col_off)
            lon, lat = raster.transform * (col + .5, row + .5)
            forward = Transformer.from_crs(raster.crs, UTM, always_xy=True)
            east, north = forward.transform(lon, lat)
            valid = ~np.ma.getmaskarray(data) & np.isfinite(data.data)
            indexes = np.full(valid.shape, -1)
            indexes[valid] = np.arange(valid.sum())
            nx, ny = int(window.width), int(window.height)
            raw = np.column_stack([row[valid], col[valid], data.data[valid]])
            nodes = np.column_stack([
                east[valid] - origin["easting_m"], north[valid] - origin["northing_m"], data.data[valid] - h0,
            ])
            meta = {
                "dataset": "FABDEM v1.2",
                "native_horizontal_crs": str(raster.crs),
                "vertical_datum": "EGM2008",
                "native_affine": list(raster.transform)[:6],
                "native_raster_shape_rows_cols": [raster.height, raster.width],
                "native_window_col_row_width_height": [int(x) for x in window.flatten()],
                "grid_degrees_per_pixel": list(raster.res),
                "h0_display_m": h0,
                "nodata_cells_in_window": int((~valid).sum()),
                "diagonal": "northwest_to_southeast",
                "z_rule": "Z_display = H_EGM2008 - H0_display",
            }
        return cls(nodes, raw, list(triangles_by_native_grid(indexes.ravel(), nx, ny)), meta)

    def __init__(self, nodes, raw, faces, meta):
        self.nodes, self.raw, self.faces, self.meta = nodes, raw, np.asarray(faces, dtype=int), meta
        face_points = nodes[self.faces, :2]
        self.regions = [Polygon(xy) for xy in face_points]
        self.tree = STRtree(self.regions)
        self.anchor = face_points[:, 0]
        self.inverse = np.linalg.inv(np.transpose(face_points[:, 1:] - self.anchor[:, None], (0, 2, 1)))
        self.original = {(int(row), int(col)): i for i, (row, col, _) in enumerate(raw)}

    def z_mapping(self, xy, face=None):
        point = np.asarray(xy, dtype=float)
        if face is None:
            p = Point(xy)
            hits = self.tree.query(p, predicate="intersects")
            if not len(hits):
                # Overlay and line intersections can round by a few nanometers at the exact grid edge.
                hits = self.tree.query(p, predicate="dwithin", distance=1e-7)
            if not len(hits):
                raise ValueError(f"显示对象超出有效原生网格 {xy}")
            face = int(min(hits))
        b, c = self.inverse[face] @ (point - self.anchor[face])
        weights = np.array([1 - b - c, b, c])
        if np.min(weights) < -1e-7 or np.max(weights) > 1 + 1e-7:
            raise ValueError(f"顶点超出所属原生三角形 {xy}, {weights}")
        weights = np.clip(weights, 0, 1)
        weights /= weights.sum()
        indexes = self.faces[face]
        z = float(weights @ self.nodes[indexes, 2])
        return z, [*map(int, indexes), *map(float, weights)]

    def reference(self):
        return {
            "vertices": self.nodes.tolist(), "faces": self.faces.tolist(),
            "native_rows_cols_H": [[int(r), int(c), float(h)] for r, c, h in self.raw],
            "native_grid": self.meta,
        }

    def refined(self):
        builder = SurfaceBuilder(self)
        for i, ids in enumerate(self.faces):
            a, b, c = self.nodes[ids, :2]
            ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
            for ring in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)):
                builder.add_triangle(ring, i)
        return builder.result()

    def sample_footprint(self, geometry):
        return [
            [*xy, self.z_mapping(xy, face)[0]]
            for face in sorted(self.tree.query(geometry, predicate="intersects"))
            for poly in parts(geometry.intersection(self.regions[face]), "Polygon")
            for ring in (poly.exterior, *poly.interiors)
            for xy in list(ring.coords)[:-1]
        ]

    def line(self, geometry, max_step=5.0):
        """Add terrain facet crossings so the entire displayed line follows the same surface."""
        vertices = []
        for a, b in zip(geometry.coords, list(geometry.coords)[1:]):
            segment = LineString([a, b])
            distance = segment.length
            if distance <= 1e-9:
                continue
            divisions = max(1, math.ceil(distance / max_step))
            measures = [distance * i / divisions for i in range(divisions + 1)]
            for face in self.tree.query(segment, predicate="intersects"):
                for sub in parts(segment.intersection(self.regions[face]), "LineString"):
                    measures.extend(segment.project(Point(xy)) for xy in (sub.coords[0], sub.coords[-1]))
            previous = None
            for offset in sorted(measures):
                if previous is not None and offset - previous < 1e-7:
                    continue
                previous = offset
                xy = segment.interpolate(offset).coords[0]
                z = self.z_mapping(xy)[0]
                if not vertices or math.dist(vertices[-1][:2], xy) > 1e-7:
                    vertices.append([*xy, z])
        return vertices


class SurfaceBuilder:
    def __init__(self, field):
        self.field = field
        self.indices = {}
        self.vertices = []
        self.faces = []
        self.mappings = []

    def add_triangle(self, coords, source_face):
        keys = [tuple(round(float(v), 8) for v in xy) for xy in coords]
        if len(set(keys)) != 3:
            return
        indices = []
        for xy, key in zip(coords, keys, strict=True):
            if key not in self.indices:
                self.indices[key] = len(self.vertices)
                z, mapping = self.field.z_mapping(xy, source_face)
                self.vertices.append([float(xy[0]), float(xy[1]), z])
                self.mappings.append(mapping)
            indices.append(self.indices[key])
        self.faces.append(indices)

    def add_clipped(self, geometry):
        for source_face in sorted(self.field.tree.query(geometry, predicate="intersects")):
            intersection = geometry.intersection(self.field.regions[source_face])
            for region in parts(intersection, "Polygon"):
                if region.area <= MIN_AREA:
                    continue
                for triangle in constrained_delaunay_triangles(region).geoms:
                    if triangle.area <= MIN_AREA:
                        continue
                    ring = triangle.exterior
                    coords = list(ring.coords)[:-1]
                    self.add_triangle(coords if ring.is_ccw else coords[::-1], source_face)

    def result(self):
        if not self.faces:
            raise ValueError("显示多边形与地形没有可生成的有效交集")
        return {"vertices": self.vertices, "faces": self.faces, "native_vertex_mappings": self.mappings}


def mesh_on_ground(field, geometry_pieces):
    builder = SurfaceBuilder(field)
    for piece in geometry_pieces:
        builder.add_clipped(piece)
    return builder.result()


def projected_mesh_area(surface):
    vertices = np.asarray(surface["vertices"])[:, :2]
    triangles = vertices[np.asarray(surface["faces"])]
    va, vb = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    return float(np.abs(va[:, 0] * vb[:, 1] - va[:, 1] * vb[:, 0]).sum() / 2)

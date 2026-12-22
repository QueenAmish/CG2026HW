"""Plan sub-metre, source-aligned display geometry in the local V01 metre frame."""

import json
import numpy as np
import shapely as shp
from shapely.geometry import GeometryCollection, Polygon, box, mapping, shape


def polygons(item):
    if item.is_empty:
        return
    if item.geom_type == "Polygon":
        yield item
    elif hasattr(item, "geoms"):
        for p in item.geoms:
            yield from polygons(p)


def triangles(geometry):
    for polygon in polygons(geometry):
        if polygon.area < 1e-8:
            continue
        if len(polygon.exterior.coords) == 4 and not polygon.interiors:
            yield np.asarray(polygon.exterior.coords[:3], dtype=float)
            continue
        for tri in shp.constrained_delaunay_triangles(polygon).geoms:
            if tri.area > 1e-8:
                yield np.asarray(tri.exterior.coords[:3], dtype=float)


def shapes(xy):
    return shp.polygons(shp.linearrings(xy))


def read_geometry(path):
    v = json.loads(path.read_text(encoding="utf-8-sig"))
    if v["type"] == "FeatureCollection":
        return shp.union_all([shape(r["geometry"]) for r in v["features"]], grid_size=1.e-6)
    return shape(v["geometry"] if v["type"] == "Feature" else v)


def footprint(points, within=None):
    if not len(points):
        return GeometryCollection()
    rings = shapes(points[..., :2])
    keep = shp.area(rings) > 1.e-8
    if within is not None:
        keep &= shp.intersects(rings, within)
    return shp.union_all(rings[keep], grid_size=1.e-6)


def surface_cut(source_xyz, indices, domain):
    """Preserve each source plane and vertex, subtracting the exact coverage geometry."""
    g = shapes(source_xyz[..., :2])
    hit = shp.intersects(domain, g)
    full = shp.covers(domain, g) & hit
    out = [source_xyz[full]]
    parents = [indices[full]]
    for i in np.flatnonzero(hit & ~full):
        clipped = g[i].intersection(domain)
        if clipped.area <= 1.e-8:
            continue
        p = source_xyz[i]
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        if abs(normal[2]) <= 1.e-8:
            continue
        coords = list(triangles(clipped))
        if not coords:
            continue
        xy = np.asarray(coords)
        z = p[0, 2] - np.sum((xy - p[0, :2]) * normal[:2], axis=-1) / normal[2]
        out.append(np.dstack((xy, z)))
        parents.append(np.full(len(xy), indices[i], np.int32))
    return np.concatenate(out), np.concatenate(parents)


def gridded(geometry, surface, step):
    """Keep curved boundaries and add longitudinal stations inside larger surfaces."""
    min_x,min_y,max_x,max_y = geometry.bounds
    cuts=[]
    for x in np.arange(np.floor(min_x/step)*step,max_x,step):
        cross=geometry.intersection(box(x,min_y-1,x+step,max_y+1))
        if not cross.is_empty:
            cuts.extend(triangles(cross))
    xy=np.asarray(cuts)
    if not len(xy):
        return np.empty((0,3,3), dtype=np.float32)
    return np.dstack((xy,surface(xy[...,0],xy[...,1])))


def features(rows):
    return {"type":"FeatureCollection",
            "features":[{"type":"Feature","properties":fields,"geometry":mapping(geom)}
                        for geom,fields in rows if not geom.is_empty]}

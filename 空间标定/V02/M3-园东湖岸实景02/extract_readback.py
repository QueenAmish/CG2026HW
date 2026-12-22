"""Shared access to the triangles read from the saved model."""

import gzip
import json

from shapely.geometry import Point


MAIN_TERRAIN = "组合地表 · revised"
LEGACY_WALK = "步行铺面.001"


def load(path):
    reader = gzip.open if path.suffix == ".gz" else open
    with reader(path,"rt",encoding="utf-8-sig") as stream:
        return json.load(stream)


def terrain_of(record, terrain_class):
    return terrain_class(record["vertices"],record["faces"],[])


def top_at(surface, xy, required=True):
    point=Point(xy)
    candidates=surface.index.query(point,predicate="intersects")
    if len(candidates)==0:
        candidates=surface.index.query(point,predicate="dwithin",distance=.00008)
    value=max((surface.z(xy,i) for i in candidates),default=None)
    if value is None and required:
        raise ValueError(f"No saved mesh support at {xy}")
    return value

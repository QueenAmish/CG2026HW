"""Same-coordinate display basis for the 219 towing tank."""

import gzip
import json
from math import hypot
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INPUT = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
FROZEN_RING = INPUT["frozen_plan"]["coordinates"][0]
DX = FROZEN_RING[1][0] - FROZEN_RING[0][0]
DY = FROZEN_RING[1][1] - FROZEN_RING[0][1]
OLD_LENGTH = hypot(DX, DY)
AXIS = (DX / OLD_LENGTH, DY / OLD_LENGTH)
ORIGIN = tuple((FROZEN_RING[0][i] + FROZEN_RING[3][i]) / 2 for i in range(2))

WEST = -3.05
JOIN = 3.78
EAST = 212.15
SOUTH = -5.34
NORTH = 5.34
ANNEX_NORTH = 3.20
WALL = 0.32
WALL_FOOT = 15.22
FLOOR = 16.44
SLAB = 0.245
EAVE_BEARING = 20.29
EAVE = 20.57
RIDGE = 22.12
ROOF_HALF = 5.67
ROOF_START = JOIN - 0.30
ROOF_END = EAST + 0.32
WEST_ROOF_LOW = 19.48
WEST_ROOF_HIGH = 19.93

POOL_BEGIN = 5.20
DEEP_END = POOL_BEGIN + 100.0
POOL_END = DEEP_END + 104.0
WATER_Z = 17.04
DEEP_Z = WATER_Z - 3.30
SHALLOW_Z = WATER_Z - 0.80
POOL_EDGE = 3.0
CURB = 0.40
CURB_TOP = 17.17
RAIL_V = 3.218
RAIL_TOP = 17.337

ENTRY_Y = 0.10
ENTRY_WIDTH = 3.22
ENTRY_HEAD = 19.21
EAST_RAIN_END = 213.68
X_SITE = (-12.0, 221.6)
Y_SITE = (-7.42, 9.00)
EAST_APRON_Y = (-2.25, 2.38)
EAST_PATH_X = (216.10, 219.35)
EAST_APRON_END = EAST_PATH_X[1]

WALL_RING = (
    (WEST, SOUTH), (EAST, SOUTH), (EAST, NORTH), (JOIN, NORTH),
    (JOIN, ANNEX_NORTH), (WEST, ANNEX_NORTH), (WEST, SOUTH),
)
SITE_RING = (
    (X_SITE[0], Y_SITE[0]), (X_SITE[1], Y_SITE[0]), (X_SITE[1], Y_SITE[1]),
    (X_SITE[0], Y_SITE[1]), (X_SITE[0], Y_SITE[0]),
)

# CAD21/56421 in already registered project coordinates. Ends at the sheet edge.
CAD_RING_FRAGMENT = (
    (386.195, -284.673), (322.054, -280.601), (318.215, -280.389),
    (318.109, -282.534), (311.673, -282.217), (311.137, -290.574),
    (317.687, -291.116), (329.092, -291.754), (386.231, -295.398),
)


def world(u, v, z=None):
    """Project the building's long and short axes into east/north without changing Z."""
    ex, ey = AXIS
    east = ORIGIN[0] + u * ex - v * ey
    north = ORIGIN[1] + u * ey + v * ex
    return (east, north) if z is None else (east, north, z)


def station(east, north):
    """Convert a world XY pair to building station and offset."""
    dx, dy = east - ORIGIN[0], north - ORIGIN[1]
    return AXIS[0] * dx + AXIS[1] * dy, -AXIS[1] * dx + AXIS[0] * dy


def terrain_input():
    with gzip.open(ROOT / "terrain_input.json.gz", "rt", encoding="utf-8") as stream:
        return json.load(stream)


def roof_z(v):
    return RIDGE - abs(v) / ROOF_HALF * (RIDGE - EAVE)


def annex_z(u):
    return WEST_ROOF_LOW + (u - WEST) / (JOIN - WEST) * (WEST_ROOF_HIGH - WEST_ROOF_LOW)

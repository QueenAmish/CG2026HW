"""Local axes and room boundaries for the three wings of Northeast 351."""

import json
from dataclasses import dataclass
from math import hypot
from pathlib import Path


HERE = Path(__file__).resolve().parent
CAMPUS = json.loads((HERE / "campus_input.json").read_text(encoding="utf-8"))
FROZEN = CAMPUS["frozen_plan"]["coordinates"][0]
DX, DY = FROZEN[1][0] - FROZEN[0][0], FROZEN[1][1] - FROZEN[0][1]
LENGTH = hypot(DX, DY)
AXIS = DX / LENGTH, DY / LENGTH
NORTH = -AXIS[1], AXIS[0]
ORIGIN = FROZEN[0][0] - 58 * NORTH[0], FROZEN[0][1] - 58 * NORTH[1]
REVISION = "B30-351-R03"
COUNT = "000133"

LEVELS = {
    "B1": 12.58,
    "L1": 15.18,
    "L2": 18.30,
    "L3": 21.25,
    "L4": 24.20,
    "L5": 27.15,
    "L6": 30.10,
    "L7": 33.05,
    "L8": 36.00,
    "L9": 38.95,
}
ROOF, COPING = 41.90, 42.93
UPPER = tuple(f"L{index}" for index in range(2, 10))

NORTH_Y, NORTH_RETURN = 58.0, 36.72
WEST_SPINE, EAST_SPINE = 17.42, 24.72
POCKET_NORTH, POCKET_SOUTH = 27.25, 18.95
WEST_POCKET, EAST_POCKET = 10.80, 39.72
SOUTH_RETURN, SOUTH_FACE = 7.46, -1.22
EAST_FACE = 55.0

OUTLINE = (
    (0.0, NORTH_Y), (EAST_FACE, NORTH_Y), (EAST_FACE, NORTH_RETURN),
    (EAST_SPINE, NORTH_RETURN), (EAST_SPINE, POCKET_NORTH),
    (EAST_POCKET, POCKET_NORTH), (EAST_POCKET, POCKET_SOUTH),
    (EAST_SPINE, POCKET_SOUTH), (EAST_SPINE, SOUTH_RETURN),
    (EAST_FACE, SOUTH_RETURN), (EAST_FACE, SOUTH_FACE),
    (WEST_SPINE, SOUTH_FACE), (WEST_SPINE, POCKET_SOUTH),
    (WEST_POCKET, POCKET_SOUTH), (WEST_POCKET, POCKET_NORTH),
    (WEST_SPINE, POCKET_NORTH), (WEST_SPINE, NORTH_RETURN), (0.0, NORTH_RETURN),
)
BASEMENT_EAST = 28.84
BASEMENT = (
    (0.0, NORTH_Y), (BASEMENT_EAST, NORTH_Y), (BASEMENT_EAST, NORTH_RETURN),
    (EAST_SPINE, NORTH_RETURN), (EAST_SPINE, POCKET_NORTH),
    (EAST_POCKET, POCKET_NORTH), (EAST_POCKET, POCKET_SOUTH),
    (WEST_POCKET, POCKET_SOUTH), (WEST_POCKET, POCKET_NORTH),
    (WEST_SPINE, POCKET_NORTH), (WEST_SPINE, NORTH_RETURN), (0.0, NORTH_RETURN),
)

WALL = .30
CORRIDOR_X = 21.12
HALL_SOUTH, HALL_NORTH = 46.22, 48.57
HALL_TAIL = 6.14
POST_DOOR_Y = 42.22
POST_APRON_WALL_Y = (36.34, 47.42)
WALL_CORE_INSET = .13
SHOP_DOOR_Y = 3.76
DORM_DOOR_X = 21.08
POST_ROAD = (-9.8459, POST_DOOR_Y)
DORM_ROAD = (DORM_DOOR_X, -7.1307)
SHOP_ROAD = (68.15922, SHOP_DOOR_Y)

MAIN_HOLE = (26.40, 31.22, 20.40, 25.05)
WEST_HOLE = (.64, 4.15, 38.12, 44.57)
SUNKS = ((7.10, 24.07, 44.81, 49.32), (28.12, 45.18, 44.81, 49.32))

NORTH_BAYS = (.40, 4.78, 9.29, 13.82, 18.33, 22.86, 27.40, 31.96,
              36.49, 41.03, 45.58, 50.12, 54.62)
INNER_WEST_BAYS = (4.59, 8.86, 13.09, 17.30)
INNER_EAST_BAYS = (24.86, 29.14, 34.12, 39.12, 44.12, 49.33, 54.62)
SOUTH_BAYS = (22.42, 27.70, 32.98, 38.26, 43.76, 49.26, 54.62)


@dataclass(frozen=True)
class DormBay:
    wing: str
    number: int
    x0: float
    x1: float
    corridor_wall: float
    facade: float

    @property
    def outside(self):
        return 1 if self.facade > self.corridor_wall else -1

    @property
    def balcony_line(self):
        return self.facade - 1.13 * self.outside

    @property
    def door_x(self):
        return self.x0 + 1.04

    @property
    def center(self):
        return (self.x0 + self.x1) / 2


def bays(edges, wing, corridor, facade):
    return tuple(DormBay(wing, i + 1, a, b, corridor, facade)
                 for i, (a, b) in enumerate(zip(edges, edges[1:])))


N_DORMS = bays(NORTH_BAYS, "N", HALL_NORTH, NORTH_Y)
NW_DORMS = bays(INNER_WEST_BAYS, "NW", HALL_SOUTH, NORTH_RETURN)
NE_DORMS = bays(INNER_EAST_BAYS, "NE", HALL_SOUTH, NORTH_RETURN)
S_DORMS = bays(SOUTH_BAYS, "S", 5.15, SOUTH_FACE)
UPPER_DORMS = N_DORMS + NW_DORMS + NE_DORMS + S_DORMS
L1_DORMS = N_DORMS[:6]


def world(x, y, z=None):
    """Convert a native plan pair into V01 easting and northing offsets."""
    wx = ORIGIN[0] + AXIS[0] * x + NORTH[0] * y
    wy = ORIGIN[1] + AXIS[1] * x + NORTH[1] * y
    return (wx, wy) if z is None else (wx, wy, z)


def local(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * AXIS[0] + dy * AXIS[1], dx * NORTH[0] + dy * NORTH[1]


def rect(bounds):
    x0, x1, y0, y1 = bounds
    return ((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def next_level(level):
    names = tuple(LEVELS)
    i = names.index(level)
    return LEVELS[names[i + 1]] if i + 1 < len(names) else ROOF

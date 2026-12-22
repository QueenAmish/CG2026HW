"""Frozen plan, observed volumes and explicitly estimated display dimensions of Building 551."""
from dataclasses import dataclass
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPUS = json.loads((ROOT / "campus_input.json").read_text(encoding="utf8"))
PART = CAMPUS["part_id"]
RING = CAMPUS["frozen_plan"]["coordinates"][0]
ORIGIN = RING[2]
BASE_LENGTH = math.dist(RING[3], RING[4])
U = tuple((RING[4][i] - RING[3][i]) / BASE_LENGTH for i in range(2))
V = (-U[1], U[0])
FRAME = {"translation": ORIGIN, "u": U, "v": V}


def local(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * U[0] + dy * U[1], dx * V[0] + dy * V[1]


def world(x, y, z):
    return (
        ORIGIN[0] + x * U[0] + y * V[0],
        ORIGIN[1] + x * U[1] + y * V[1],
        z,
    )


PLAN = tuple(local(*RING[i]) for i in (2, 1, 0, 9, 8, 7, 6, 5, 4, 3))
MAIN_PLAN = (PLAN[2], PLAN[3], PLAN[8], (PLAN[2][0], PLAN[9][1]))
# Match the roof tier of each wall to the storey count on the construction plan.
FACE_NAMES = (
    "south-west-wing", "west-wing-south-return", "south-main", "east-wing-south-return",
    "south-east-wing", "east-wing", "north-east-wing", "east-wing-north-return",
    "north-main", "west-wing",
)
TOP_NAMES = ("south-main", "east-main-upper", "north-main", "west-main-upper")
MAIN_ENTRY = 33.3
NORTH_ENTRY = 34.0
WALL_DEPTH = 0.38
CORRIDOR = (14.62, 17.22)
FLOOR_Z = 16.44
FLOOR_HEIGHT = 3.48
FLOORS = tuple(round(FLOOR_Z + k * FLOOR_HEIGHT, 3) for k in range(5))
MAIN_EAVE = round(FLOOR_Z + 5 * FLOOR_HEIGHT - .04, 3)
WING_EAVE = round(FLOOR_Z + 4 * FLOOR_HEIGHT - .04, 3)
MAIN_RIDGE = 36.37
WEST_RIDGE = 31.92
EAST_RIDGE = 32.06
SURVEY = "HZ-551"
SCOPE = "SYSU-551-SCOPE"
PHOTO = "551-2026-SOUTH"
PLATFORM = "SYSU-PHYS-551"
MAP = "SYSU-MAP-551"
ROOF_AERIAL = "551-ROOF-IMAGERY"
TEM = "SYSU-551-102"
TEM_PHOTO = "SYSU-551-102-PHOTO"
SEM = "SYSU-551-104"
TARGET = "SYSU-551-223-TARGET"
VME = "SYSU-551-223-VME"
ADDRESS = "SYSU-551-306"
OLD_LAB = "SYSU-551-404-HIST"
PROGRAM = "551-FITOUT-DESIGN"
SITE = "551-SITE-DESIGN"
FREEZE = CAMPUS["frozen_source_ids"][2]
GROUND = CAMPUS["frozen_source_ids"][-1]


@dataclass(frozen=True)
class Stairwell:
    tag: str
    x0: float
    x1: float
    door: float

    @property
    def centers(self):
        return (self.x0 + .93, self.x1 - .93)

    @property
    def void(self):
        return (self.x0+.06, self.x1-.06, 19.21, 24.21)


STAIRS = (Stairwell("stair-west", 14.57, 19.25, 16.9),
          Stairwell("stair-east", 45.45, 50.14, 47.80))
LIFT = (36.45, 39.29, 17.35, 20.62)


def write_json(path, document):
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf8")

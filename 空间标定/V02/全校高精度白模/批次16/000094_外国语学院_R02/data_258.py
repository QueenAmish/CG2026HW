"""Coordinate record and 258-specific room and envelope control dimensions."""
from dataclasses import dataclass
from pathlib import Path
import json
import math

ROOT = Path(__file__).resolve().parent
INPUT = json.loads((ROOT / "campus_input.json").read_text(encoding="utf8"))
RING = INPUT["frozen_plan"]["coordinates"][0]
ORIGIN = tuple(RING[3])
WIDTH = math.dist(ORIGIN, RING[2])
U = tuple((end - start) / WIDTH for end, start in zip(RING[2], ORIGIN))
V = (-U[1], U[0])
FRAME = {"translation": ORIGIN, "u": U, "v": V}


def local(x, y):
    a, b = x - ORIGIN[0], y - ORIGIN[1]
    return a * U[0] + b * U[1], a * V[0] + b * V[1]


def world(x, y, z):
    return (ORIGIN[0] + x * U[0] + y * V[0],
            ORIGIN[1] + x * U[1] + y * V[1], z)


# Unlike the rendering reference, all wall and stair stations remain in metres.
PLAN = tuple(local(*RING[i]) for i in (3, 2, 1, 0))
FROZEN = INPUT["frozen_source_ids"][1]
GROUND = INPUT["frozen_source_ids"][-1]
DOC = "FLS-OFFICIAL"
WEST = "FLS-WEST"
FU = "FLS-WEST-FU"
WEST_STEPS = "FLS-WEST-CROP"
WEST_ATTIC = "FLS-WEST-ATTIC-R02"
ORTHO = "FLS-ORTHO"
ENTRY = "FLS-MOVEIN25"
ALUMNI = "FLS-ALUMNI"
AUDITORIA = "FLS-ROOMS"
HALL = "FLS-101"
VOICE = "FLS-INTERPRET"
HISTORY = "FLS-HISTORY26"
DESIGN = "FLS-PLAN-DESIGN"

LENGTH = (PLAN[2][1] + PLAN[3][1]) / 2.
WALL = .41
HEIGHTS = (15.66, 20.05, 23.45, 26.85, 30.25, 33.65)
ROOF = 37.05
MAIN_Y = 25.96
WEST_PIER_OFFSETS = (4.15, 12.27, 20.65)
WEST_ATTIC_GABLE_WIDTH = 10.38
WEST_ATTIC_INNER_FIELD_HALF_WIDTH = 3.395
LOBBY = (9.45, 22.88, 18.24, 34.66)  # Architectural opening below documented glazed roof.
HALL_X0, HALL_X1 = 7.42, 31.91
HALL_Y0, HALL_Y1 = 37.78, 51.52
PASS_X_WEST, PASS_X_EAST = 8.07, 24.06
PASS_Y_SOUTH, PASS_Y_NORTH = 16.62, 36.27
CORRIDOR_SOUTH = (14.48, 18.24)
CORRIDOR_NORTH = (34.66, 37.78)
LIFT = (26.35, 31.22, 31.03, 34.42)


@dataclass(frozen=True)
class Core:
    code: str
    x0: float
    x1: float
    entrance_y: float
    start_y: float
    sign: int

    @property
    def centers(self):
        return self.x0+.89, self.x1-.89

    @property
    def void(self):
        a, b = sorted((self.start_y-.04*self.sign, self.start_y+5.34*self.sign))
        return self.x0+.042, self.x1-.042, a, b


CORES = (Core("NW", .80, 6.50, 37.78, 39.12, 1),
         Core("SE", 25.53, 31.50, 14.48, 13.48, -1))


def write_json(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


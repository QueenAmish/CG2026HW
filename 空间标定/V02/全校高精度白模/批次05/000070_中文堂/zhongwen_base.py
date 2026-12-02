"""274 中文堂 display geometry in the fixed campus coordinates."""

import gzip
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
PROGRAM = HERE.parents[1]
sys.path.insert(0, str(PROGRAM / "批次03/000038_岭南堂"))
from lingnan_core import Hall, HeightField, load, mesh_on_ground, rectangle, save
from model_mesh import cuboid, eased_box, elliptical_arch, loft, prism, sphere, tube, turned

FLOORS = {f"L{i}": h for i, h in enumerate((18.02, 22.46, 25.95, 29.11, 32.19, 35.27, 38.35, 41.43, 44.51), 1)}
EAVE = 47.65
X0, X1, Y0, Y1 = -17.55, 17.55, -20.58, 20.53
INNER_END, RETURN = -5.35, -5.82
ADD_X, ADD_N = 26.43, -8.46
GROUND_PLAN = unary_union((box(X0, Y0, X1, Y1), box(X1, Y0, ADD_X, ADD_N)))
UPPER_PLAN = unary_union((box(X0, Y0, X1, RETURN), box(X0, RETURN, INNER_END, Y1)))
STAIR_X = {"west": (-16.73, -12.58), "east": (11.97, 16.22)}
STAIR_FRONT, STAIR_TURN, STAIR_BACK = -12.49, -7.55, -6.10
PASSAGE_Y = -13.77
FACADE = ("ZW-FACADE", "ZW-ENTRY", "ZW-AERIAL")
FORM = ("ZW-AERIAL", "SYSU-SC-DRAFT-GEOM-000070-R001")
GROUND = ("V01/校园显示地形", "ZW-ENTRY", "ZW-AERIAL")
ACADEMIC = ("ZW-CAP", "ZW-ROOMS", "ZW-FLOOR9", "ZW-INSTITUTE")
SEATS = {"105": 382, "201": 93, "203": 48, "204": 54, "206": 143, "207": 193, "301": 66, "305": 60}


class ChineseHall(Hall):
    def __init__(self):
        self.input = load(HERE / "campus_input.json")
        self.source = shape(self.input["frozen_plan"])
        corners = np.asarray(self.source.exterior.coords)[:-1]
        east = corners[1] - corners[0]
        east /= np.linalg.norm(east)
        north = np.array((-east[1], east[0]))
        self.matrix = np.column_stack((east, north))
        self.origin = (corners[0] + corners[5]) * .5
        self.foot = self.input["geometry_revision"]
        self.plan = GROUND_PLAN
        with gzip.open(HERE / "terrain_input.json.gz", "rt", encoding="utf-8") as file:
            self.terrain_raw = json.load(file)
        vertices = np.asarray(self.terrain_raw["vertices"])
        local_vertices = np.column_stack((self.local(vertices[:, :2]), vertices[:, 2]))
        self.field = HeightField(local_vertices, [], self.terrain_raw["faces"], {})
        self.terrain_bounds = self.terrain_raw["bounds_xy_m"]
        self.rows, self.views = {}, {}
        self.rooms, self.paths, self.control, self.site_contacts = [], [], [], []
        self.inventory, self.roof_spec, self.site = {}, {}, {}

    def label(self, *args, state="documented", **kwargs):
        super().label(*args, **kwargs)
        self.rows[args[0] + "/letter"]["state"] = state

    def native_z(self, x, y):
        return self.field.z_mapping((x, y))[0]


def transform_add(add, transform):
    def place(material, item, smooth=False):
        return add(material, {"vertices": [transform(*p) for p in item["vertices"]], "faces": item["faces"]}, smooth)
    return place


def angled_panel(add, material, xy, top, thickness=.13):
    contour = list(xy)
    return add(material, loft([[(x, y, top(x,y)-depth) for x, y in contour] for depth in (thickness, 0.)]))


def line_beam(add, material, a, b, width, depth, up=(0, 0, 1)):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    u = b - a
    u /= np.linalg.norm(u)
    v = np.cross(up, u)
    v /= np.linalg.norm(v)
    w = np.cross(u, v)
    offsets = (-v*width/2-w*depth/2, v*width/2-w*depth/2, v*width/2+w*depth/2, -v*width/2+w*depth/2)
    return add(material, loft([[tuple(p+offset) for offset in offsets] for p in (a,b)]))


def level_ceiling(index):
    return (list(FLOORS.values()) + [EAVE])[index + 1] - .19


def inset_form(index, offset):
    return (GROUND_PLAN if index < 3 else UPPER_PLAN).buffer(-offset, join_style=2)



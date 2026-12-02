"""309 号独立白模的可调整显示参数，长度为米。"""

from pathlib import Path
import json
import math


FOLDER = Path(__file__).resolve().parent
CONTEXT = json.loads((FOLDER / "campus_input.json").read_text(encoding="utf-8"))
STUDY = json.loads((FOLDER / "拟定平面与体量.json").read_text(encoding="utf-8"))
ANGLE = math.radians(STUDY["transformation"]["rotation_degrees_from_positive_X"])
U = (math.cos(ANGLE), math.sin(ANGLE))
V = (-U[1], U[0])
CENTER = STUDY["transformation"]["frozen_structural_anchor_xy_m"]
DEPTH = STUDY["transformation"]["frozen_reference_dimensions_m"][1]
COORDS = {"u": U, "v": V, "translation": CENTER}


def plan(level, x, y):
    data = STUDY["floor_guide"][level]
    east, south, _west, north = data["frame_px"]
    x_mid = (east + max(p[0] for p in data["shell_px"])) / 2
    scale = DEPTH / (north - south)
    return (scale * (x_mid - x), scale * (y - (south + north) / 2))


def world(x, y):
    return (CENTER[0] + U[0] * x + V[0] * y, CENTER[1] + U[1] * x + V[1] * y)


def local(x, y):
    x, y = x - CENTER[0], y - CENTER[1]
    return (x * U[0] + y * U[1], x * V[0] + y * V[1])


OUTLINE = [plan("1F", *p) for p in STUDY["floor_guide"]["1F"]["shell_px"]]
EAST, SOUTH = OUTLINE[0]
WEST_MAIN, NORTH = OUTLINE[1][0], OUTLINE[-1][1]
WEST_ANNEX = OUTLINE[3][0]
DOOR_X = plan("1F", 884, 1196)[0]
PORCH_L, PORCH_R = sorted(plan("1F", val, 1196)[0] for val in (676, 1403))
PORCH_N = plan("1F", 676, 1412)[1]
VERANDA_Y = plan("1F", 676, 522)[1]
BASE = float(CONTEXT["display_ground_contact_range_m"][0])
L1 = BASE + .435
L2 = L1 + 3.66
L0 = L1 - 2.72
EAVE = L2 + 3.46
RIDGE = EAVE + 1.68
PORCH_FOOT = BASE + .015
ENTRY_STEPS = 3
CELLAR = (WEST_MAIN + .07, -4.27, -2.5, -1.72)
CELLAR_STAIR = (WEST_MAIN - 3.88, -4.27, WEST_MAIN + .07, -2.38)
CELLAR_TREADS = 14
MAIN_STAIR = (-2.79, 2.95, 1.93, 5.71)
SPIRAL = (-6.54, 4.59, 1.035)
SPIRAL_STAIR = (SPIRAL[0] - 1.19, SPIRAL[1] - 1.16, SPIRAL[0] + 1.16, SPIRAL[1] + 1.19)
STATUE = (-2.74, 13.64)
STATUE_FACING = math.radians(-23)
PORCH_UPPER_Y = PORCH_N - .42
LANDSCAPE_BOUNDS = (-31.2, -17., 43.3, 28.)


def room_box(level, x0, y0, x1, y1):
    a, b = plan(level, x0, y0), plan(level, x1, y1)
    return (*[min(a[i], b[i]) for i in range(2)], *[max(a[i], b[i]) for i in range(2)])


ROOMS = (
    ("B1-STORE", "B1", "半地下室·杂物与后勤", "cellar_store", CELLAR, "inferred"),
    ("L1-HALL", "L1", "北入口正厅", "museum_reception", room_box("1F", 707, 537, 1071, 1130), "documented"),
    ("L1-E-NORTH", "L1", "东展区·居住学者", "exhibit", room_box("1F", 286, 855, 674, 1140), "documented"),
    ("L1-E-SOUTH", "L1", "东展区·会客旧址及壁炉", "heritage_exhibit", room_box("1F", 285, 538, 674, 845), "documented"),
    ("L1-VERANDA", "L1", "南五拱通廊", "open_gallery", room_box("1F", 280, 242, 1858, 501), "documented"),
    ("L1-DOCENT", "L1", "展馆讲解员室", "staff_office", room_box("1F", 1110, 536, 1599, 929), "documented"),
    ("L1-W-LOBBY", "L1", "西附跨过厅", "service_lobby", room_box("1F", 1634, 689, 1867, 922), "inferred"),
    ("L1-W-SUPPORT", "L1", "西便门内周转室", "museum_store", room_box("1F", 1901, 704, 2102, 1043), "inferred"),
    ("L1-W-WC", "L1", "西廊内设备及卫生支持", "washroom", room_box("1F", 1619, 530, 1850, 669), "inferred"),
    ("L1-LOOSE-STORE", "L1", "西外低屋·储存", "grounds_store", (-15.1, -8.16, -12.6, -6.1), "inferred"),
    ("L1-LOOSE-WORK", "L1", "西外低屋·维护间", "grounds_workroom", (-17.9, -8.16, -15.1, -6.1), "inferred"),
    ("L2-N-HALL", "L2", "二层起居通道", "open_reception", room_box("2F", 754, 930, 1127, 1125), "documented"),
    ("L2-LIVING", "L2", "二层藤椅客厅", "historic_living", room_box("2F", 750, 467, 1169, 906), "documented"),
    ("L2-BED", "L2", "陈寅恪与唐筼卧室", "historic_bedroom", room_box("2F", 291, 469, 710, 1129), "documented"),
    ("L2-STUDY", "L2", "南廊东书房", "historic_study", room_box("2F", 287, 160, 733, 433), "documented"),
    ("L2-CLASS", "L2", "南廊西课室", "historic_classroom", room_box("2F", 1185, 158, 1988, 431), "documented"),
    ("L2-EXHIBIT", "L2", "学术、生平与手稿展厅", "museum_exhibit", room_box("2F", 1215, 469, 1726, 904), "documented"),
    ("L2-W-WC", "L2", "西侧小卫生间", "washroom", room_box("2F", 1758, 654, 1984, 901), "photo_estimated"),
    ("L2-W-LOBBY", "L2", "西附跨前室", "museum_preparation", room_box("2F", 1532, 945, 1721, 1125), "inferred"),
    ("L2-W-SUPPORT", "L2", "西附跨内周转陈列", "museum_store", room_box("2F", 2041, 663, 2254, 1027), "inferred"),
)

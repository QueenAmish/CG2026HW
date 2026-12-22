"""Dimensions and programme of the east-side Yuandong Road shopping row."""

import json
import math
from dataclasses import dataclass
from pathlib import Path


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
CAMPUS = json.loads((HERE / "campus_input.json").read_text(encoding="utf-8"))
PART = CAMPUS["part_id"]
REVISION = "B30-275-R01"
SCENE = "园东路对街商业 · 000275"
SOURCE_OUT = "R172_Out_000275"
SOURCE_IN = "R172_In_000275"

POLYGON = CAMPUS["frozen_plan"]["coordinates"][0]
ORIGIN = tuple(POLYGON[0])
AXIS_DELTA = tuple(b - a for a, b in zip(POLYGON[0], POLYGON[1]))
LENGTH = math.hypot(*AXIS_DELTA)
ALONG = tuple(value / LENGTH for value in AXIS_DELTA)
INWARD = (-ALONG[1], ALONG[0])
OUTWARD = tuple(-value for value in INWARD)
DEPTH = 6.68

L2 = 17.25
L1_LINTEL = 16.965
UPPER_WALL = 1.59
ROOF_UNDERSIDE = 20.225
ROOF_TOP = 20.53
WEST_DECK = -0.20
WEST_EAVE = -0.65
FRONT_TIE = -0.82

STAIR_START = 16.62
STAIR_END = 21.00
STAIR_LOWER = (17.02, 18.48)
STAIR_UPPER = (19.14, 20.61)
STAIR_BOTTOM_DEPTH = 1.13
STAIR_TURN_DEPTH = 4.09
STAIR_LANDING_BACK = 5.43
STAIR_STEPS = 10


@dataclass(frozen=True)
class Unit:
    id: str
    name: str
    use: str
    start: float
    end: float
    recess: float
    entry_offset: float
    entry_width: float
    sign: str
    subline: str
    fascia: str
    letters: str
    claim: str

    @property
    def center(self):
        return (self.start + self.end) / 2.0

    @property
    def entry(self):
        return self.center + self.entry_offset


# Follow the photographed four northern shopfronts, the open stair, and the southern row.
# The glass plane, door handedness and frame subdivision are deliberately established per shop.
GROUND_UNITS = (
    Unit("L1-01", "水果店", "produce", 0.0, 4.31, 0.39, 0.53, 1.24,
         "鲜果店", "水果 · 鲜切", "fruit_panel", "wine", "GROUND-2023"),
    Unit("L1-02", "眼镜店", "optical", 4.31, 8.48, 0.34, -0.06, 1.40,
         "眼镜", "验光 · 配镜", "charcoal", "letter_white", "LEASE-2024"),
    Unit("L1-03", "文具店", "stationery", 8.48, 12.76, 0.47, -0.30, 1.11,
         "M&G 晨光文具", "文具 · 学习用品", "paper_panel", "wine", "GROUND-2023"),
    Unit("L1-04", "电子维修候选铺", "repair", 12.76, STAIR_START, 0.44, 0.24, 1.39,
         "电子维修", "配件 · 检测", "blue_fascia", "letter_white", "LEASE-2024"),
    Unit("L1-05", "照相馆", "photo", STAIR_END, 24.52, 0.67, -0.19, 1.07,
         "照相馆", "证件照 · 冲印", "ochre_fascia", "wine", "GUIDE-2023"),
    Unit("L1-06", "校园生活服务候选铺", "supplies", 24.52, 28.60, 0.37, 0.35, 1.18,
         "生活用品", "", "river_fascia", "letter_white", "GUIDE-2015"),
    Unit("L1-07", "校园礼品候选铺", "gifts", 28.60, 33.23, 0.48, -0.18, 1.18,
         "校园礼品", "纪念品 · 文创", "warm_fascia", "wine", "LEASE-2019"),
    Unit("L1-08", "瑞幸咖啡候选铺", "coffee", 33.23, 37.79, 0.38, 0.34, 1.40,
         "luckin coffee", "瑞幸咖啡", "navy_fascia", "letter_white", "GUIDE-2024"),
    Unit("L1-09", "烘焙售卖间", "bakery", 37.79, 42.59, 0.47, -0.36, 1.46,
         "面包 · 西点", "BAKERY", "bakery_panel", "charcoal", "LEASE-2024"),
    Unit("L1-10", "烘焙后场", "bakery_prep", 42.59, LENGTH, 0.53, 0.69, 1.12,
         "", "", "bakery_panel", "charcoal", "LEASE-2024"),
)

UPPER_UNITS = (
    Unit("L2-01", "快剪接待间", "salon_reception", 0.0, 4.31, 1.72, 0.44, 1.23,
         "理发", "预约 · 等候", "charcoal", "letter_white", "LEASE-2024"),
    Unit("L2-02", "快剪理发区", "salon", 4.31, 12.76, 1.79, -0.36, 1.37,
         "快剪", "理发 · 洗护", "charcoal", "letter_white", "LEASE-2024"),
    Unit("L2-03", "缝补间", "tailor", 12.76, STAIR_START, 1.69, -0.41, 1.07,
         "缝补", "", "upper_mint", "charcoal", "LEASE-2024"),
    Unit("L2-04", "店务接待候选间", "office_reception", STAIR_END, 26.22, 1.75, 0.34, 1.14,
         "校园服务", "", "navy_fascia", "letter_white", "LEASE-2021"),
    Unit("L2-05", "店务办公候选间", "office", 26.22, 31.79, 1.70, -0.59, 1.06,
         "", "", "upper_mint", "charcoal", "LEASE-2021"),
    Unit("L2-06", "工作与资料候选间", "records", 31.79, 37.79, 1.81, 0.33, 1.12,
         "", "", "upper_mint", "charcoal", "LEASE-2021"),
    Unit("L2-07", "会商候选间", "meeting", 37.79, 42.59, 1.62, -0.42, 1.11,
         "", "", "upper_mint", "charcoal", "LEASE-2021"),
    Unit("L2-08", "店务备品候选间", "staff", 42.59, LENGTH, 1.65, 0.55, 1.08,
         "", "", "upper_mint", "charcoal", "LEASE-2021"),
)


def xyz(along, inward, z):
    return (
        ORIGIN[0] + along * ALONG[0] + inward * INWARD[0],
        ORIGIN[1] + along * ALONG[1] + inward * INWARD[1],
        z,
    )


def local(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return dx * ALONG[0] + dy * ALONG[1], dx * INWARD[0] + dy * INWARD[1]


def json_write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

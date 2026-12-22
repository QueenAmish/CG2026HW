"""Room programme and navigation in the surveyed 389 building frame."""

from dataclasses import dataclass, replace

from plan_389 import (COURT, COURT_PLAN, EXTERIOR, PLAN_PROGRAM, ROOMS_BY_BAY, SOURCE_PLAN, STAIRS,
                      UPPER_PLAN, rect_pixels, u, v, xy)
from office301_389 import DOOR_PX, SOURCE as ROOM_301_SOURCE
from survey_389 import COURT_GRADE, Frame, GROUND, RISE


MAIN_ROOF = 29.54
UPPER_ROOF = 32.72
OUTLINE = EXTERIOR[::-1]
NORTH_CORE = STAIRS["main"][0]
EAST_CORE = STAIRS["south_east"][0]
MAIN_LINK = xy(574,307)


def floor_z(level):
    return GROUND + RISE * (level - 1)


def ring(rect):
    x0, y0, x1, y1 = rect
    return [(x0,y0), (x0,y1), (x1,y1), (x1,y0), (x0,y0)]


@dataclass(frozen=True)
class Room:
    bay: str
    lo: float
    hi: float
    wall: float
    depth: float
    axis: str = "x"
    inward: int = 1
    door_at: float | None = None

    @property
    def door(self):
        return self.door_at if self.door_at is not None else self.lo + 1.18

    def xy(self, u, v):
        n = self.wall + self.inward * v
        return (u,n) if self.axis == "x" else (n,u)

    @property
    def width(self):
        return self.hi-self.lo


def read_room(bay):
    bounds, side, door = ROOMS_BY_BAY[bay]
    x0,y0,x1,y1 = rect_pixels(bounds)
    if side in {"north", "south"}:
        return Room(bay,x0,x1,y1 if side=="north" else y0,y1-y0,"x",
                    -1 if side=="north" else 1,u(door))
    return Room(bay,y0,y1,x1 if side=="east" else x0,x1-x0,"y",
                -1 if side=="east" else 1,v(door))


NAMES = {
    "classroom":"讲授课室", "lecture_tiered":"阶梯讲学厅", "lecture":"讲学厅",
    "drawing":"工程绘图室", "seminar":"研讨课室", "meeting":"会议室",
    "lab":"教学实验室", "office":"研究办公室", "toilet":"洗手间",
    "equipment":"设备间", "property":"物业值班室", "foyer":"教学前厅",
}

ROOM_SOURCE_ADD = {
    "106": ("SSSE-106-2025", "SSSE-106-2026"), "213": ("JWB-2026",),
    "117": ("JWB-2026",), "405": ("SSSE-405-2025",), "506": ("SSSE-506-2024",),
    "301": (ROOM_301_SOURCE,), "305": ("SYSU-2023",), "307": ("SYSU-2023",),
}

UPPER_SET = {
    4: {"N1":("414","lecture",68,"ZWC-2026"), "NI":("405","meeting",40,"ZWC-2026")},
    5: {"NI":("506","meeting",45,"ZWC-2026")},
    6: {"N1":("631","meeting",35,"ZWC-2026"), "NW":("630","office",0,"SSSE-630")},
}
UPPER_BAYS = ("N1","N2","N3","N4","NW","NWC","NI_LONG","E2","E3",
               "C_LONG","SVC","S1","S2","S3","W2","A1","A2","A3","A4","AWC")


def room_rows(level):
    if level in PLAN_PROGRAM:
        for bay,(code,use,count) in PLAN_PROGRAM[level].items():
            room = read_room(bay)
            if level == 3 and code == "301":
                room = replace(room, door_at=u(DOOR_PX))
            yield room,code,use,count,SOURCE_PLAN
    elif level == 7:
        yield read_room("U1"),"720","meeting",35,"ZWC-2026"
        yield read_room("U2"),"U2","equipment",0,"389-DESIGN"
    else:
        assigned = UPPER_SET[level]
        bays=tuple(b for b in UPPER_BAYS if b!="NI_LONG") + ("NI", "NI2") if level in (4,5) else UPPER_BAYS
        for index,bay in enumerate(bays,1):
            if bay in assigned:
                yield read_room(bay),*assigned[bay]
            else:
                kind = "toilet" if bay.endswith("WC") or bay=="SVC" else "lab" if index%3==0 else "office"
                yield read_room(bay),f"{level}-{bay}",kind,0,"389-DESIGN"


def room_by_number(level, code):
    return next(room for room,n,*_ in room_rows(level) if n == str(code))


def walk_to_room(room, level=None):
    bay = room.bay
    door = room.xy(room.door,0.)
    start = MAIN_LINK
    if bay == "E1":
        route = [start,(door[0],v(305)),(door[0],v(366))]
    elif bay in {"E2","E3"}:
        route = [start,xy(1454,306),(u(1454),door[1])]
    elif bay in {"EWC","C1","C2","C3","C_LONG","S1","S2","S3","SVC","W2","A1","A2","A3","A4","AWC"}:
        if level == 3:
            # The drawn third-floor corridor is east of the 301 partition.
            route = [start, xy(639,307), xy(639,465)]
        else:
            route = [start,xy(586,307),xy(586,465),xy(639,465)]
        if bay == "W2":
            route += [(u(639),door[1])]
        elif bay in {"A1","A2","A3","A4","AWC"}:
            route += [xy(639,966),(door[0],v(966))]
        else:
            route += [xy(639,846),(door[0],v(846))]
    else:
        route = [start,(door[0],v(307))]
    return [*route,door,room.xy(room.door,.69 if bay=="A3" else .90)]

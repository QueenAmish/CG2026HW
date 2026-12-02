"""583 authored plans in a fixed metric frame, with separate evidence for each zone."""

from dataclasses import dataclass
from pathlib import Path
import json
import math

import numpy as np
from shapely import Polygon, box, geometry
from shapely.ops import unary_union

from kit import Registry


ROOT = Path(__file__).resolve().parent
INPUT = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8-sig"))
CAL = json.loads((ROOT / "证据校准.json").read_text(encoding="utf-8-sig"))
O, U, V = (np.array(CAL[key]) for key in ("center_local_world_m", "u_world", "v_world"))
ZE = CAL["display_candidates"]["levels"]
Z = {f"{wing}{i+1}": z for wing in "ABC" for i, z in enumerate(ZE[wing]["floor_display_z_m"])}
ROOF = {wing: ZE[wing]["roof_display_z_m"] for wing in "ABC"}
ENTRY_LOW = CAL["display_candidates"]["east_entry_lower_landing_display_z_m"]
ENTRY_STEPS = CAL["display_candidates"]["east_entry_stair_count_candidate"]
R = ("FS-01", "FS-03", "FS-04")
A_REF = ("FS-04", "FS-06", "FS-07", "FS-08", "FS-32")
B_REF = ("FS-03", "FS-08", "FS-20", "FS-21")
C_REF = ("FS-03", "FS-04", "FS-13", "FS-14")
SITE_REF = ("FS-02", "FS-04", "FS-08", "FS-32")


def world(x, y, z):
    point = O + U * x + V * y
    return [*point.tolist(), z]


def local(a):
    vec = np.asarray(a) - O
    return np.column_stack((vec @ U, vec @ V))


def poly_local(geo):
    value = geometry.shape(geo)
    return Polygon(local(value.exterior.coords), [local(r.coords) for r in value.interiors])


def make_registry():
    return Registry(O, U, V)


# The height model uses this independently editable outline. R001 stays available as comparison.
FROZEN = poly_local(INPUT["frozen_plan"])
A_EDGES = (14.74, -20.39, 25.47, 20.29)
A_MAIN = box(*A_EDGES)
B_MAIN = FROZEN.intersection(box(-42., -38., 14.74, -11.2))
C_MAIN = FROZEN.intersection(box(-42., 9.35, 14.74, 37.0))
B_ROUND = FROZEN.intersection(box(14.74, -47., 40., -20.39))
C_ROUND = FROZEN.intersection(box(14.74, 20.29, 40., 45.))
COURT_A5 = box(11.48, -5.79, 16.32, 5.54)
A101 = (4.90, -34.3, 24.88, -14.74)
A101_SHAPE = box(*A101)
AUDIT_CONFLICT_B = box(4.68, -35.18, 14.74, -14.67)
B_SKY = box(-22.7, -25.35, 9.85, -21.83)
C_SKY = box(-25.0, 22.0, 9.5, 26.03)
B_CORR = -19.89
B_LOWER = -27.11
C_CORR = 21.28
A_CORR = 22.46
ROUND_ROOFS = {"C": 12.2, "B": 13.1}
HALL_CEILING = 13.986
A_FLOORS = {1: A_MAIN, 2: A_MAIN.difference(box(20.1, -4.62, 25.8, 4.75)),
            3: unary_union((A_MAIN, COURT_A5)), 4: unary_union((A_MAIN, COURT_A5))}


@dataclass(frozen=True)
class Stair:
    wing: str
    x: float
    y: float
    run: float
    width: float
    direction: float = 1.

    def xy(self, length, across):
        return (self.x + self.direction * length, self.y + across)

    def bounds(self, lo, hi, left, right):
        x0, x1 = sorted((self.x + self.direction * lo, self.x + self.direction * hi))
        return (x0, self.y + left, x1, self.y + right)

    def hole(self):
        return box(*self.bounds(.09, self.run+.06, .00, self.width))


CORES = {
    "A": Stair("A", 20.7, -8.52, 5.67, 3.42, -1.),
    "B": Stair("B", -25.20, -26.34, 6.65, 3.81, -1.),
    "C": Stair("C", -25.63, 16.9, 6.39, 3.81, -1.),
}


@dataclass(frozen=True)
class Space:
    level: str
    number: str
    label: str
    use: str
    bounds: tuple
    door: tuple
    reference: tuple
    state: str
    variant: int = 0

    @property
    def id(self):
        return self.level + "-" + self.number

    @property
    def z(self):
        return Z[self.level]

    def portal(self):
        side, along, width = self.door
        x0, y0, x1, y1 = self.bounds
        edges = {
            "N": (along, y1, 0., 1.),
            "S": (along, y0, 0., -1.),
            "W": (x0, along, -1., 0.),
            "E": (x1, along, 1., 0.),
        }
        return [*edges[side], width]


def space(level, number, label, use, bounds, side, refs, state="inferred",
          center=None, width=1.16, variant=0):
    a, b, c, d = bounds
    if center is None:
        center = .5*(a+c) if side in ("N", "S") else .5*(b+d)
    return Space(level, number, label, use, bounds, (side, center, width), tuple(refs), state, variant)


def room_table():
    result = {
        "A1": [
            space("A1", "101", "A101 讲学厅", "lecture_hall", A101, "N", ("FS-23", "FS-24"),
                  "documented", center=16.6, width=2.15),
            space("A1", "106", "A106 力学课室", "classroom", (17.83, 7.16, 24.92, 19.44),
                  "S", ("FS-11", "FS-25"), "documented", center=20.03),
            space("A1", "107", "A107 教学课室", "classroom", (19.19,-13.65,24.91,-9.08),
                  "N", ("FS-11", "FS-31"), "documented", width=1.08),
            space("A1", "CARE", "东一层教学值班", "office", (15.21,-4.42,18.51,-1.3),
                  "E", ("FS-10", "FS-12"), "documented"),
        ],
        "A2": [
            space("A2", "204", "讨论准备", "meeting", (15.35,8.12,20.43,14.60),
                  "E", ("FS-04", "FS-10"), width=1.06),
            space("A2", "207", "自习与候课", "study", (15.35,14.78,24.88,19.53),
                  "S", ("FS-04", "FS-10"), center=22.31),
            space("A2", "208", "南端视听支持", "technical", (15.35,-18.88,20.72,-9.25),
                  "E", ("FS-04", "FS-23"), width=1.12),
        ],
        "A3": [
            space("A3", "302", "A302 学术办公室", "office", (15.38,4.41,20.58,8.70),
                  "E", ("FS-10", "FS-26"), "documented"),
            space("A3", "ACADEMIC", "三层学术会议中心", "meeting", (15.43,9.15,24.90,19.48),
                  "S", ("FS-10","FS-27"), "documented", center=22.54, width=1.51),
            space("A3", "SEMINAR", "会务准备与候会", "study", (15.49,-19.44,20.87,-9.01),
                  "E", ("FS-10", "FS-27"), width=1.12),
            space("A3", "LOUNGE", "学术中心接待", "lounge", (12.03,-4.51,17.97,3.93),
                  "E", ("FS-04", "FS-10"), width=1.32),
        ],
        "A4": [
            space("A4", "402", "A402 学术报告厅", "medium_hall", (15.38,5.32,24.93,19.43),
                  "S", ("FS-26",), "documented", center=22.27, width=1.66),
            space("A4", "403", "A403 会议室", "meeting", (15.36,-19.26,20.91,-9.24),
                  "E", ("FS-26",), "documented", width=1.16),
            space("A4", "AV", "报告厅设备间", "technical", (12.03,-4.51,17.97,3.93),
                  "E", ("FS-04", "FS-26"), width=1.18),
        ],
    }
    known_b = {
        1: [("102","实验教学室","wet"),("107","基础教学实验","wet"),("108","示教实验","wet"),
            ("PREP","教学准备","technical"),("STORE","收纳与更衣","storage")],
        2: [("LAB-W","初阶综合实验","wet"),("LAB-M","分组实验","wet"),("LAB-E","预习与观察","dry"),
            ("TABLE","教学辅导","office"),("PREP","教具准备","storage"),("STAFF","实验值守","office")],
        3: [("302-2","历史房号 B302-2 教学支持","dry"),("LAB-C","现代教学实验","wet"),
            ("LAB-E","基础实验间","wet"),("TUTOR","课程辅导","meeting"),("STORE","设备存放","technical"),
            ("PREP","耗材收纳与准备","storage")],
        4: [("LAB-W","定性实验教学","wet"),("LAB-E","公用示教","wet"),("CLASS","课程讨论","classroom"),
            ("PREP","教师准备","office"),("EQUIP","教学器材间","technical"),("STORE","器材整理","storage")],
        5: [("LAB-W","大类实验西间","wet"),("LAB-E","大类实验东间","wet"),("CLASS","小组示教","dry"),
            ("EAST","东廊实验辅助","technical"),("PREP","教学准备","storage"),("WORK","讨论与记录","study")],
        6: [("606","历史房号 B606 教学实验","dry"),("LAB","实验教学","wet"),("STUDY","理论与实验复核","study"),
            ("PREP","教师工作间","office"),("STORE","设备与柜架","technical"),("CARE","实验值班","office")],
        7: [("LAB","高区示教实验","wet"),("WORK","技术值守与备课","office"),("TECH","屋面设备配套","technical"),
            ("CLASS","高层教学支持","dry"),("STORE","器材与检修","storage"),("PREP","公用配套间","technical")],
    }
    for i, kinds in known_b.items():
        key = "B"+str(i)
        x_segments = [(-31.5,-20.4),(-19.95,-9.0),(-8.55,3.75 if i<3 else 13.80)]
        rows = []
        for j, (n,label,use) in enumerate(kinds):
            a,c = x_segments[j % 3]
            stop = -21.42 if j<3 else -28.19
            if j<3:
                b,d = -18.32,-12.16
                side = "S"
                center = c-2.28 if j % 2 else a+2.45
            else:
                b,d = -34.52,-28.26
                side = "N"
                center = c-2.23 if j % 2 else a+2.49
            if i in (1,2) and j==2:
                c=2.93
            documented = n in ("102", "107", "108")
            refs = ("FS-21","FS-22") if i in (1,3,6) else B_REF
            rows.append(space(key,n,("B"+n+" " if n[0].isdigit() else "")+label,use,
                              (a,b,c,d),side,refs,"documented" if documented else "inferred",
                              center=center,width=1.60 if use=="wet" else 1.16,variant=i+j))
        result[key]=rows

    c_types = {
        1: [("106","C106 数学公共课室","classroom"),("102","C102 公共教学","classroom"),("OFF","教务辅助","office"),
            ("CLASS","公共课室","classroom"),("PREP","值班与准备","office")],
        2: [("202","C202 公共课室","classroom"),("SEMINAR","小组讨论课室","meeting"),("OFF","课程答疑","office"),
            ("CLASS","中型课堂","classroom"),("STORE","视听支持","technical")],
        3: [("CLASS-W","公共教室","classroom"),("CLASS-C","多媒体课室","classroom"),("OFF","器材与值班","office"),
            ("DRAW","绘图与教学","dry"),("PREP","备课室","study")],
        4: [("401","C401 电子电路基础","electronics"),("LAB-C","电子示教","electronics"),("OFF","教师与记录","office"),
            ("LAB-N","测量工作台教室","electronics"),("TECH","器材准备","technical")],
        5: [("501","C501 电工电子","electronics"),("502","C502 电工电子","electronics"),("503","C503 电工电子","electronics"),
            ("LAB-N","电子器件实训","electronics"),("PREP","设备储备","storage")],
        6: [("PHYS-W","基础物理实验","physics"),("PHYS-E","测量与实验","physics"),("OFF","数据记录","study"),
            ("TRAIN","光具座与传感器教室","physics"),("PREP","物理实验准备","technical")],
        7: [("PHYS-W","大类物理教学","physics"),("PHYS-E","分组物理教学","physics"),("OFF","讨论与计算","classroom"),
            ("TRAIN","基础物理实验","physics"),("PREP","器材和工具","storage")],
        8: [("PHYS-W","大类物理西间","physics"),("PHYS-E","大类物理东间","physics"),("OFF","实验教师空间","office"),
            ("TRAIN","分组实验","physics"),("TECH","设备外壳与电气设备","technical")],
        9: [("PHYS-W","大类物理实验上层","physics"),("PHYS-E","仪器课堂","physics"),("OFF","队组讨论","meeting"),
            ("TRAIN","实验准备与演示","physics"),("PREP","器材收纳","storage")],
    }
    for i,kinds in c_types.items():
        key="C"+str(i)
        rows=[]
        shapes=[
            ((-37.35,10.46,-19.20,16.56),"N",-23.41),
            ((-18.79,11.70,-1.35,17.16),"N",-5.01),
            ((-.95,11.86,12.74,17.10),"N",9.65),
            ((-31.66,23.93,-11.50,30.34),"S",-15.04),
            ((-11.05,23.91,8.03,34.66),"S",1.31)
        ]
        if i>=4:
            shapes[3]=((-31.66,27.10,-11.50,30.34),"S",-15.04)
            shapes[4]=((-11.05,27.05,8.03,34.66),"S",1.31)
        for j,((n,label,use),(bounds,side,center)) in enumerate(zip(kinds, shapes, strict=True)):
            refs = ("FS-13","FS-16","FS-33") if i<=3 else (("FS-17",) if i<=5 else ("FS-14","FS-15","FS-18"))
            documented = n.isdigit()
            rows.append(space(key,n,label,use,bounds,side,refs,"documented" if documented else "inferred",
                              center=center,width=1.52 if use in ("classroom","electronics","physics") else 1.16,
                              variant=i+j))
        result[key]=rows
    # Include filled entry wings and distinct B/C support areas.
    result["B1"].append(space("B1","ROUND","南圆端课程休息厅","lounge",(25.26,-40.14,32.62,-31.59),
                              "W",("FS-03","FS-04","FS-32"),center=-36.6,width=1.5))
    result["C1"].append(space("C1","ROUND","北圆端等候厅","lounge",(23.06,28.16,31.7,38.28),
                              "W",("FS-03","FS-04","FS-32"),center=33.02,width=1.45))
    for lvl,rooms in list(result.items()):
        if lvl[0]=="B":
            bounds=(-37.0,-25.81,-33.4,-21.24)
            if int(lvl[1:])!=1:
                bounds=(-31.5,-21.36,-28.0,-18.62)
                # The west stairs and rooms share a dedicated accessible hall.
                bounds=(-37.0,-25.81,-33.4,-21.24)
            rooms.append(space(lvl,"WC","楼层盥洗","restroom",bounds,"E",B_REF,width=.86))
        elif lvl[0]=="C":
            bounds=(-37.84,18.30,-33.28,22.95)
            rooms.append(space(lvl,"WC","楼层盥洗","restroom",bounds,"E",C_REF,width=1.04))
        elif int(lvl[1:])>1:
            bounds=(15.41,-3.72,18.38,.25) if lvl=="A2" else (18.23,-3.72,20.64,-1.16)
            rooms.append(space(lvl,"WC","报告厅盥洗","restroom",bounds,"E",A_REF,width=1.02))
    return result


SPACES = room_table()


def floor_shape(lvl):
    wing, number = lvl[0], int(lvl[1:])
    if wing=="A":
        solid = A_FLOORS[number]
        if number==1:
            solid=solid.difference(A101_SHAPE)
            solid=solid.difference(box(14.73,-15.08,18.08,-4.61))
            solid=solid.difference(box(14.73,5.3,17.82,18.95))
    elif wing=="B":
        solid=B_MAIN
        if number in (1,2):
            solid=solid.difference(AUDIT_CONFLICT_B)
        if number>1:
            lo, hi = -21.97, 9.3
            aperture=B_SKY.intersection(box(lo,-26.,hi,-20.95))
            if number in (2,4,6):
                aperture=aperture.difference(box(-9.02,-25.72,-6.65,-21.62))
            else:
                aperture=aperture.difference(box(-17.05,-25.72,-14.78,-21.62))
            solid=solid.difference(aperture)
    else:
        solid=C_MAIN
        if number>=5:
            solid=solid.difference(C_SKY.difference(box(-4.83,21.8,-2.28,26.12)))
        solid=solid.difference(box(10.88,24.0,14.52,28.05))
    if number>1:
        solid=solid.difference(CORES[wing].hole())
    return solid


def entry_arc(y):
    return 29.50+3.02*(1.-(y/20.65)**2)


def stair_boundary(y,step):
    return entry_arc(y)+.285*step


def entry_surface(z_curve):
    vals=np.linspace(-18.8,18.8,97)
    a=[(z_curve(y), y) for y in vals]
    return a


def plate_band(left,right):
    return Polygon(entry_surface(left)+entry_surface(right)[::-1])


def stage_depth(y):
    # The main hall descends from the doorway towards the screen.
    return Z["A1"]-.113*min(11,max(0,math.floor((-y-16.70)/1.17)+1))



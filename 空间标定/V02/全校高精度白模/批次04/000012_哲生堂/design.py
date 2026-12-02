"""Published dimensions and a separately editable floor plan for 571."""
import json
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from shapely.geometry import box

from kit import Registry

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


INPUT = read("campus_input.json")
CAL = read("证据校准.json")
GRADE = CAL["candidate_display_profile"]
ORIGIN, EAST, NORTH = (np.asarray(CAL[k]) for k in ("center_xy_m", "u_axis", "v_axis"))
BASE = GRADE["L1_display_z_m"]
LOFT = 15.10
LOFT_SIDE = 5.40
Z = {f"L{i}": BASE + GRADE[f"L{i}_{'roof_inset_floor' if i == 4 else 'finished_floor'}_relative_m"]
     for i in range(1, 5)}
EAVE = BASE + GRADE["center_eave_relative_m"]
RIDGE = BASE + GRADE["main_ridge_relative_m"]
PEAK = BASE + GRADE["highest_ornament_relative_m"]
A, B = 21.05, 8.30
WALL = .42
AI, BI = A - WALL, B - WALL
ROOF_A, ROOF_B = 23.55, 9.88
GALLERY_A, GALLERY_B = 22.28, 9.22
C = 1.56
BODY = box(-A, -B, A, B)
COLS = (-17.26, -12.70, -8.13, -3.54, 3.54, 8.13, 12.70, 17.26)
L1_THRESH_N = (8.305, 9.14, 9.45, 14.37)
L1_THRESH_S = (-8.305, -9.36)
EVID_SITE = ("ZS-01","ZS-03","ZS-07","ZS-11","ZS-27","V01/校园显示地形")
EVID_ARCH = ("ZS-02","ZS-03","ZS-04","ZS-05","ZS-07","ZS-11","ZS-12","ZS-13")


def local(xy):
    delta = np.asarray(xy) - ORIGIN
    return np.column_stack((delta @ EAST, delta @ NORTH))


def registry():
    return Registry(ORIGIN, EAST, NORTH)


@dataclass(frozen=True)
class Stair:
    key: str
    direction: int
    u_first: float
    v_outer: float

    def map(self, q, p):
        return (self.u_first + self.direction*q, self.direction*p+self.v_outer)

    def domain(self, near=0.0, far=5.82, p_min=0.0, p_max=3.63):
        a, b = self.map(near, p_min), self.map(far, p_max)
        return box(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))


CORES = (Stair("west", 1, -11.8, -5.19), Stair("east", -1, 8.95, 5.19))
AUD = (10.55,-BI,AI,BI)
CORRIDOR_REFS = ("ZS-10","ZS-11","ZS-23","ZS-24")


@dataclass(frozen=True)
class Space:
    key: str
    name: str
    use: str
    bounds: tuple
    door_side: str
    door_center: float
    door_width: float
    sources: tuple
    state: str

    def report(self):
        return {"room_id": self.key,"bounds_m": self.bounds,"use": self.use,
                "door": {"side":self.door_side,"center_m":self.door_center,"clear_m":self.door_width},
                "placement_state":"inferred", "function_state":self.state, "sources":self.sources}

    def door_anchor(self):
        a,b,c,d=self.bounds
        return {
            "S":(self.door_center,b,(0,1)),
            "N":(self.door_center,d,(0,-1)),
            "W":(a,self.door_center,(1,0)),
            "E":(c,self.door_center,(-1,0)),
        }[self.door_side]


def room(level, no, title, use, a, b, c, d, side, door=None, width=1.02, refs=(), state="inferred"):
    center=(a+c)/2 if side in {"N","S"} else (b+d)/2
    return Space(f"{level}-{no}", title,use,(a,b,c,d),side,center if door is None else door,width,
                 refs or CORRIDOR_REFS,state)


def assign_rooms():
    L1=[
        room("L1","101","101 纳米探针光谱","nano", -AI,C,-15.10,BI,"S",refs=("ZS-15",),state="documented"),
        room("L1","103","103 电子束直写","beam",-15.10,C,-9.76,BI,"S",refs=("ZS-16",),state="documented"),
        room("L1","104","104 飞秒光学","optical",-9.76,C,-4.25,BI,"S",refs=("ZS-17",),state="documented"),
        room("L1","VISITOR","访客与资料","service",-4.25,C,-1.9,BI,"S",width=.94,refs=("ZS-10","ZS-11")),
        room("L1","PREP","设备耗材与洗涤","wet",1.91,5.19,10.53,BI,"S",9.74,refs=("ZS-10","ZS-14")),
        room("L1","111","111 多学科计算平台","compute",10.53,C,15.36,BI,"S",refs=("ZS-28",),state="documented"),
        room("L1","113","113 浮区炉预览","furnace",15.36,C,AI,BI,"S",refs=("ZS-11","ZS-30")),
        room("L1","114","114 磁学测量","magnet",-AI,-BI,-13.47,-C,"N",refs=("ZS-19",),state="documented"),
        room("L1","WORK","设备检修","work",-13.47,-BI,-5.98,-5.19,"N",-12.66),
        room("L1","STORE","备件柜与运维","store",-5.98,-BI,-1.90,-C,"N"),
        room("L1","109","109 外延设备与控制","vacuum",1.90,-BI,10.50,-C,"N",width=1.35,refs=("ZS-14","ZS-18"),state="documented"),
        room("L1","SHARED","值班与设备预约","office",10.50,-BI,15.17,-C,"N"),
        room("L1","WC","卫生间","restroom",15.17,-BI,AI,-C,"N",15.98),
    ]
    L2=[
        room("L2","209","209 衍射与单晶定向","xray",-AI,C,-13.45,BI,"S",width=1.26,refs=("ZS-20","ZS-21"),state="documented"),
        room("L2","OPTICS","光学工作区","optical",-13.45,C,-6.40,BI,"S",refs=("ZS-10","ZS-17")),
        room("L2","SAMPLE","样品准备与共享检测","wet",-6.40,C,3.13,BI,"S",refs=("ZS-10","ZS-14")),
        room("L2","UTILITY","层间管线检修","work",3.13,5.19,10.53,BI,"S",9.77),
        room("L2","LAB","综合分析室","analysis",10.53,C,16.0,BI,"S",refs=("ZS-10","ZS-14","ZS-19")),
        room("L2","BOX","备品柜","store",16.0,C,AI,BI,"S"),
        room("L2","OBS","物性测试与记录","analysis",-AI,-BI,-13.47,-C,"N",refs=("ZS-10","ZS-19")),
        room("L2","MATERIAL","材料备品","store",-13.47,-BI,-5.98,-5.19,"N",-12.63),
        room("L2","GROUP","小组研讨","meet",-5.98,-BI,3.6,-C,"N"),
        room("L2","STAFF","开放平台工位","office",3.6,-BI,9.42,-C,"N"),
        room("L2","TOOLS","样品整备","work",9.42,-BI,15.1,-C,"N"),
        room("L2","WC","卫生间","restroom",15.1,-BI,AI,-C,"N",15.98),
    ]
    L3=[
        room("L3","305","305 电子学实验室","electronics",-AI,C,-12.20,BI,"S",width=1.25,refs=("ZS-22",),state="documented"),
        room("L3","READ","科研讨论与阅览","read",-12.20,C,-6.25,BI,"S"),
        room("L3","BRIEF","会务准备","office",-6.25,C,3.13,BI,"S",refs=("ZS-23",)),
        room("L3","STORE","报告厅器材与库房","store",3.13,5.19,10.55,BI,"S",9.74,refs=("ZS-23",)),
        room("L3","TEST","仪器维护与控制","work",-AI,-BI,-13.47,-C,"N",refs=("ZS-22",)),
        room("L3","ATTEND","梯侧备品","store",-13.47,-BI,-5.98,-5.19,"N",-12.66),
        room("L3","DISCUSSION","科研研讨","meet",-5.98,-BI,2.9,-C,"N",refs=("ZS-23","ZS-29")),
        room("L3","WC","会场配套卫生间","restroom",2.9,-BI,10.55,-C,"N",4.07),
        room("L3","307","307 学术报告厅","auditorium",*AUD,"W",0.0,2.03,("ZS-23","ZS-29"),"documented"),
    ]
    L4=[
        room("L4","405","405 斜顶交流厅","attic_meeting",-LOFT,C,3.13,LOFT_SIDE,"S",-5.7,1.46,("ZS-24","ZS-29"),"documented"),
        room("L4","READ","书籍与小组阅读","read",10.53,C,LOFT,LOFT_SIDE,"S",12.65,1.15,("ZS-24",)),
        room("L4","WEST","靠低顶书柜与备品","store",-LOFT,-LOFT_SIDE,-13.47,-C,"N",-14.3,.91,("ZS-24",)),
        room("L4","WAIT","工会休息区","lounge",-5.98,-LOFT_SIDE,4.8,-C,"N",-.55,1.25,("ZS-24","ZS-29")),
        room("L4","TEA","茶水与等候","tea",4.8,-LOFT_SIDE,10.92,-C,"N",7.71,1.15,("ZS-24","ZS-29")),
        room("L4","STOR","会议室储物","store",10.92,-LOFT_SIDE,LOFT,-C,"N",12.67,.95,("ZS-24",)),
    ]
    return {"L1":L1,"L2":L2,"L3":L3,"L4":L4}

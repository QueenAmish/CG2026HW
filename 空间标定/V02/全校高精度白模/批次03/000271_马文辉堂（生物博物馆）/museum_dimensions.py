"""Display parameters of Ma Wenhui Hall, in metres and the fixed campus CRS."""

from pathlib import Path
import math
import json

DIR=Path(__file__).resolve().parent
CONTEXT=json.loads((DIR/"campus_input.json").read_text(encoding="utf-8"))
STUDY=json.loads((DIR/"新旧平面与近场证据.json").read_text(encoding="utf-8"))
ANCHOR=STUDY["candidate_front_geometry"]["curve_center_xy_m"]
RADIUS=STUDY["candidate_front_geometry"]["radius_m"]
orig=CONTEXT["frozen_plan"]["coordinates"][0]
ANGLE=math.atan2(orig[6][1]-orig[5][1],orig[6][0]-orig[5][0])
U=(math.cos(ANGLE),math.sin(ANGLE))
V=(-U[1],U[0])
TRANSFORM={"u":U,"v":V,"translation":ANCHOR}


def to_world(x,y):
    return (ANCHOR[0]+x*U[0]+y*V[0],ANCHOR[1]+x*U[1]+y*V[1])


def to_local(x,y):
    dx,dy=x-ANCHOR[0],y-ANCHOR[1]
    return (dx*U[0]+dy*U[1],dx*V[0]+dy*V[1])


RAW=tuple(to_local(x,y) for x,y in STUDY["candidate_outline"]["coordinates"][0][:-1])
THETA_LO=math.atan2(RAW[16][1],RAW[16][0])
THETA_HI=math.atan2(RAW[11][1],RAW[11][0])
THETA=(THETA_LO+THETA_HI)/2


def arc(theta,r=RADIUS):
    return (math.cos(theta)*r,math.sin(theta)*r)


def front(rad,tangent=0.):
    return (math.cos(THETA)*rad-math.sin(THETA)*tangent,
            math.sin(THETA)*rad+math.cos(THETA)*tangent)


OUTLINE=[*RAW[:11],*(arc(THETA_HI+(THETA_LO-THETA_HI)*i/36) for i in range(37)),*RAW[17:]]
SHELL_APPROACH=15.534
L1=15.971
LEVELS={"L1":L1,"L2":L1+3.66,"L3":L1+7.10,"L4":L1+10.46,"L5":L1+13.72}
ROOF=LEVELS["L5"]+3.36
TOWER_TOP=ROOF+1.93
GROUND_SOUTH=15.48
LOWER_FOUNDATION=14.61

ATRIUM=[(-6.14,-10.53),(-5.94,-2.75),(-1.99,.89),(2.95,.87),(6.18,-.65),(5.90,-2.91),
        (4.52,-4.56),(3.12,-5.68),(1.3,-6.31),(-.28,-6.82),(-.45,-9.28)]

# Two parallel stair runs and a return platform. The primary flight is supported by the public tour.
# (x minimum, y minimum, x maximum, y maximum), opened through levels 2-5.
PRIMARY=(7.54,6.10,11.77,12.24)
SECONDARY=(-24.29,-11.82,-18.44,-7.27)
LIFT=(7.44,12.66,9.58,14.59)
TOWERS=(
    ("front-left",(-5.24,-14.19,.03,-9.08),0),
    ("front-right",(9.96,-.08,14.55,3.81),1),
    ("west-tip",(-24.40,-12.52,-21.13,-7.93),0),
    ("north-tip",(7.59,19.42,11.34,23.42),1),
)

ROOMS=(
    ("L1-FOYER","L1","马文辉堂弧窗门厅","museum_reception",(2.37,-7.38,8.,-1.14),"documented"),
    ("L1-ELEPHANTS","L1","通高综合展·亚洲象和林地生态","museum_diorama",(-5.40,-9.65,1.27,-2.38),"documented"),
    ("L1-SPECIES","L1","综合展·大型动物与北极熊柜","museum_exhibit",(-12.8,-11.96,-6.79,-1.12),"documented"),
    ("L1-INSECTS","L1","综合展·昆虫和植物","museum_exhibit",(-23.65,-6.93,-14.09,-1.09),"documented"),
    ("L1-WORKS","L1","作品展示与科普阅读","learning_gallery",(4.84,1.12,10.90,4.84),"documented"),
    ("L1-FOSSILS","L1","化石与生命演化展厅","museum_exhibit",(.61,7.44,6.17,23.79),"documented"),
    ("L1-LOCKER","L1","综合展后备陈列与管理","museum_preparation",(-17.88,-12.45,-14.25,-9.09),"inferred"),
    ("L1-WASH","L1","首层服务配套间","washroom",(1.10,1.18,4.20,4.49),"inferred"),
    ("L2-GALLERY","L2","二层生命科学长廊","interpretation_gallery",(2.93,-6.66,6.71,-3.42),"documented"),
    ("L2-WORKSHOP","L2","公众教育教室和讨论","classroom",(-22.84,-6.62,-15.28,-1.39),"inferred"),
    ("L2-STUDY","L2","教学展览资料与标本识读","education_resource",(-14.93,-11.37,-7.42,-6.35),"inferred"),
    ("L2-ADMIN","L2","教育管理与休息","museum_office",(.50,14.63,6.08,22.89),"inferred"),
    ("L2-PREP","L2","展演器具准备","museum_preparation",(-5.36,-.48,1.80,4.40),"inferred"),
    ("L2-WASH","L2","教育层服务配套","washroom",(9.80,16.46,11.74,19.20),"inferred"),
    ("L3-ECOLOGY","L3","脊椎动物生态展厅","museum_diorama",(-14.40,-12.04,-7.03,-1.27),"documented"),
    ("L3-AQUATICS","L3","水生动物标本陈列室","museum_exhibit",(.52,14.74,11.53,22.85),"documented"),
    ("L3-BIRDS","L3","鸟类和哺乳动物展厅","museum_exhibit",(-4.86,-8.91,6.26,1.86),"documented"),
    ("L3-CABINETS","L3","两栖及爬行动物观察带","museum_exhibit",(.65,7.69,6.23,13.7),"documented"),
    ("L3-GALLERY-SUPPORT","L3","陈列周转与检修","museum_store",(-23.33,-6.73,-18.30,-1.38),"inferred"),
    ("L3-WASH","L3","展览层服务配套","washroom",(-17.35,-12.13,-14.99,-9.51),"inferred"),
    ("L4-MEMORIAL","L4","蒲蛰龙院士纪念室","commemoration",(-23.65,-6.96,-17.58,-1.39),"photo_estimated"),
    ("L4-INSECTS","L4","昆虫标本整理与藏品库","collection_store",(-16.81,-12.15,-8.17,-7.36),"inferred"),
    ("L4-DRY-PREP","L4","标本分拣和展具检修","collection_preparation",(.57,15.33,11.87,22.75),"inferred"),
    ("L4-WORK","L4","科研通用工作室","research_workspace",(-5.41,-8.05,3.19,1.57),"inferred"),
    ("L4-MEET","L4","馆务研讨与培训","meeting_room",(.49,6.80,6.57,13.82),"inferred"),
    ("L4-WASH","L4","库层服务及设备","washroom",(4.10,-2.11,6.89,1.56),"inferred"),
    ("L5-ARCHIVE","L5","资料档案与干式藏品库","collection_store",(-23.56,-6.82,-16.48,-1.4),"inferred"),
    ("L5-ADMIN","L5","馆务办公","museum_office",(-16.64,-12.08,-7.32,-7.34),"inferred"),
    ("L5-SURVEY","L5","标本形态记录及资料整理","research_workspace",(.62,15.04,11.66,22.91),"inferred"),
    ("L5-WORK","L5","研究及专题展板准备","museum_preparation",(-5.36,-8.14,3.17,1.60),"inferred"),
    ("L5-EQUIPMENT","L5","维护和设备供给","service_room",(.65,7.39,6.49,13.83),"inferred"),
    ("L5-WASH","L5","顶层服务配套","washroom",(4.06,-2.09,6.92,1.29),"inferred"),
)

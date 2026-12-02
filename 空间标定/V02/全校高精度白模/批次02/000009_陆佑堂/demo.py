"""The photographed public demonstration room and L5 research teaching areas."""

import math

import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, box

from design import DEMO_SOURCES, FIFTH_SOURCES, L2, L5
from fixtures import cabinet, chair, coils, cradle, lens_bench, monitor, scope, shelf_wall, table, tube
from kit import Plane, cube, eased, oval, prism, revolve, rod


DEMO_BOUNDS=(-13.795,1.11,9.05,7.626)
DEMO_SPINE_V=4.095
DEMO_DOOR_X=7.54
FIFTH_LIBRARY="l5-n2"
FIFTH_EXPERIMENT="l5-n3"


def slab_ring(add,x,y,z,r,w,ratio=1.,depth=.042,material="stone_light"):
    shape=affinity.scale(Point(x,y).buffer(r,quad_segs=46),xfact=ratio,yfact=1.,origin=(x,y))
    add(material,prism(shape.difference(shape.buffer(-w)),z,z+depth))


def ribbon(curve,x0,x1,width):
    xs=np.linspace(x0,x1,65)
    return Polygon([(x,curve(x)-width*.5) for x in xs]+[(x,curve(x)+width*.5) for x in xs[::-1]])


def instrument_island(add,x,v,z,r,tool):
    add("wood",revolve(x,v,[(z,.81*r),(z+.063,.86*r),(z+.104,.9*r)],54),True)
    add("wall",revolve(x,v,[(z+.099,.9*r),(z+.61,.923*r),(z+.818,.99*r)],64),True)
    add("stone",revolve(x,v,[(z+.632,.932*r),(z+.659,.966*r),(z+.715,.961*r)],64),True)
    add("stone_light",revolve(x,v,[(z+.808,.985*r),(z+.828,1.017*r),(z+.874,1.017*r),(z+.892,r)],64),True)
    if tool=="spectrum":
        lens_bench(add,x+.07,v,z+.893,min(r*1.44,1.64))
        scope(add,x-.12,v-.40*r,z+.893,.91)
    elif tool=="kinetic":
        cradle(add,x-.16,v+.07,z+.894,min(1.13*r,.87))
        tube(add,x+.09,v-.36*r,z+.893,min(1.28*r,1.19))
    else:
        coils(add,x,v+.22,z+.893)
        scope(add,x-.23,v-.18,z+.893,.93)


def demo_room(g):
    rid="l2-demonstration"
    add=g.component("l2-demo-islands","四座照片口径圆台、光学导轨、牛顿摆及线圈类仪器","equipment","L2","L2",
                    "photo_estimated",DEMO_SOURCES,walk="obstacle",room=rid)
    for x,v,r,what in ((3.79,5.035,.879,"spectrum"),(.42,3.78,.922,"kinetic"),
                       (-3.86,4.86,1.1,"mutual"),(-8.04,4.63,.89,"spectrum")):
        instrument_island(add,x,v,L2,r,what)
    cabinet_add=g.component("l2-curved-showcase","左右连续弧柜、台面、抽屉与演示仪器","equipment","L2","L2",
                            "photo_estimated",DEMO_SOURCES,walk="obstacle",room=rid)
    for side in (-1,1):
        def run(x):
            t=(x+13.25)/19.83
            return 4.34+side*(2.48-.34*math.sin(t*math.pi)**2)
        body=ribbon(run,-12.99,7.26,.733)
        top=ribbon(run,-13.07,7.33,.817)
        cabinet_add("painted",prism(ribbon(run,-12.88,7.19,.626),L2,L2+.09))
        cabinet_add("wall",prism(body,L2+.078,L2+.808))
        cabinet_add("stone_light",prism(top,L2+.804,L2+.887))
        for i,x in enumerate(np.linspace(-12.38,6.74,16)):
            y=run(x)-side*.333
            cabinet_add("stone",eased(x-.401,y-.043,x+.406,y+.043,L2+.13,L2+.731,.021))
            cabinet_add("metal",rod([(x-.086,y-side*.047,L2+.652),(x+.087,y-side*.047,L2+.652)],.012,12))
            if i%4==0:
                tube(cabinet_add,x,run(x)+.021,L2+.887,1.17)
            elif i%4==1:
                cradle(cabinet_add,x,run(x),L2+.89,.57)
            elif i%4==2:
                coils(cabinet_add,x,run(x),L2+.89)
            else:
                scope(cabinet_add,x,run(x),L2+.89,1.)
    boards=g.component("l2-demo-panels","圆形灯箱与方形展板成排展陈","fixture","L2","L2",
                       "photo_estimated",DEMO_SOURCES,walk="obstacle",room=rid)
    z=L2+1.76
    left=Plane((0,1.29),(1,0),(0,1))
    right=Plane((0,7.522),(1,0),(0,-1))
    for k,x in enumerate(np.linspace(-12.18,6.46,11)):
        if abs(x-DEMO_DOOR_X)<1.11:
            continue
        C=Point(x,z).buffer(.495,quad_segs=31)
        boards("stone",left.extrude(C,0,.047))
        boards("fixture_light",left.extrude(C.buffer(-.068),.052,.068))
        boards("paper",left.block(x-.23,z+.194,x+.226,z+.231,.069,.075))
        for j in range(5):
            h=z-.150+j*.051
            boards("book_2",left.block(x-.201,h,x+.199-(j%3)*.041,h+.014,.069,.074))
        braces=box(x-.389,z-.498,x+.389,z+.498)
        boards("wood",right.extrude(braces,0,.052))
        boards("fixture_light",right.extrude(braces.buffer(-.070,join_style=2),.052,.066))
        for j in range(7):
            h=z-.201+j*.049
            boards("book_2",right.block(x-.212,h,x+.196-(j%3)*.037,h+.014,.067,.077))
    back=Plane((-13.64,0),(0,1),(1,0))
    for v in (2.03,3.68,5.33,7.00):
        panel=box(v-.506,z-.46,v+.506,z+.432)
        boards("wood",back.extrude(panel,0,.046))
        boards("fixture_light",back.extrude(panel.buffer(-.071,join_style=2),.048,.072))
        for j in range(6):
            h=z-.23+j*.085
            boards("book_2",back.block(v-.322,h,v+.31-(j%3)*.055,h+.025,.073,.079))
        if v in (2.03,7.0):
            cabinet_add("stone_light",eased(-13.55,v-.47,-12.99,v+.48,L2+.018,L2+.866,.053))
    ceiling=g.component("l2-demo-grid-and-luminous-canopies","展厅格顶、圆弧顶片、灯带及悬吊件","ceiling","L2","L2",
                        "photo_estimated",("LY-03","LY-12","LY-16"),room=rid,walk="obstacle")
    ceiling("wood",cube(-13.73,1.15,9.01,7.57,L2+2.476,L2+2.508))
    for x in np.arange(-13.66,9.0,.416):
        ceiling("joinery",cube(x-.013,1.153,x+.013,7.54,L2+2.431,L2+2.478))
    for y in np.arange(1.19,7.55,.395):
        ceiling("joinery",cube(-13.72,y-.014,9.01,y+.014,L2+2.438,L2+2.477))
    for x,v,r,ry in ((6.22,4.76,.74,1.65),(2.37,3.36,1.08,1.46),(-1.43,5.15,.91,1.42),
                  (-4.94,3.04,1.09,1.51),(-8.24,4.78,1.02,1.40),(-11.33,3.61,.68,1.44)):
        slab=affinity.scale(Point(x,v).buffer(r,quad_segs=44),ry,1,origin=(x,v))
        ceiling("wall",prism(slab,L2+2.257,L2+2.325))
        slab_ring(ceiling,x,v,L2+2.231,r,.156,ry,.035)
        ceiling("fixture_light",prism(slab.buffer(-.166),L2+2.239,L2+2.272))
        for dx in (-.36,.36):
            ceiling("metal",rod([(x+dx,v,L2+2.29),(x+dx,v,L2+2.513)],.012,10),True)
    for v in (1.44,7.19):
        strip=lambda x: v+.106*math.cos((x+12.8)*.78)
        ceiling("stone",prism(ribbon(strip,-13.64,8.89,.444),L2+2.330,L2+2.438))
        ceiling("fixture_light",prism(ribbon(strip,-13.58,8.83,.057),L2+2.319,L2+2.335))
    return [("l2-demo-islands",rid),("l2-curved-showcase",rid),("l2-demo-panels",rid),("l2-demo-grid-and-luminous-canopies",rid)]


def science_gallery(g):
    rid="l2-science-gallery"
    add=g.component("l2-scientists-wall","廊外科学家墙的凹框、浮雕肖像与名牌","fixture","L2","L2",
                    "photo_estimated",("LY-12",),walk="obstacle",room=rid)
    panel=Plane((0,1.008),(1,0),(0,-1))
    for x in np.arange(-11.26,4.48,.49):
        for z in (L2+1.06,L2+1.50,L2+1.94):
            f=box(x-.136,z-.174,x+.136,z+.169)
            add("wood",panel.extrude(f.difference(f.buffer(-.027,join_style=2)),.009,.050))
            add("paper",panel.extrude(f.buffer(-.027,join_style=2),.010,.025))
            p=panel.xyz(x,z+.013,.032)
            add("stone",oval(*p,.055,.016,.076,16,10),True)
            p=panel.xyz(x,z-.043,.035)
            add("stone",oval(*p,.075,.014,.027,16,8),True)
            add("metal",panel.block(x-.065,z-.125,x+.068,z-.106,.025,.039))
    g.room(rid,"L2","演示厅外科学家走廊","exhibition","documented",["l2-scientists-wall"])


def fifth_library(g,room):
    rid=room["id"]
    add=g.component("l5-library-shelves-and-table","阅览讨论室两侧书架、书册和长桌","furniture","L5","L5",
                    "photo_estimated",FIFTH_SOURCES,walk="obstacle",room=rid)
    a,v0,b,v1=room["bounds"]
    m=(a+b)*.5-.4
    shelf_wall(add,a+.39,b-.39,6.03,L5,-1,"library-north")
    shelf_wall(add,a+.46,b-1.75,1.54,L5,1,"library-south")
    width=min(5.40,b-a-2.5)
    table(add,m,3.69,L5,width,1.40,.768)
    for x in np.linspace(m-width*.399,m+width*.399,6):
        for side in (-1,1):
            chair(add,x,3.69+side*1.05,L5,0 if side>0 else math.pi)
        add("paper",eased(x-.131,3.315,x+.112,3.535,L5+.77,L5+.793,.007))
    for dir in (-1,1):
        chair(add,m+dir*(width/2+.43),3.70,L5,dir*(-math.pi/2))
    for x in np.linspace(a+.80,b-.95,5):
        for y in (2.74,4.87):
            p=eased(x-.64,y-.096,x+.64,y+.096,L5+2.21,L5+2.258,.014)
            add("fixture_light",p)
    lid=g.component("l5-library-services-ceiling","阅览室吊顶、连贯横档与分格送风口","ceiling","L5","L5",
                    "photo_estimated",FIFTH_SOURCES,walk="obstacle",room=rid)
    fifth_ceiling(lid,a,b,2.293,5.93)
    return "l5-library-shelves-and-table"


def fifth_experiment(g,room):
    rid=room["id"]
    add=g.component("l5-experiment-two-benches","实验二区白色设备台、抽屉、显示器和开放仪器","equipment","L5","L5",
                    "photo_estimated",FIFTH_SOURCES,walk="obstacle",room=rid)
    a,_,b,_=room["bounds"]
    for x in (a+1.39,b-1.50):
        for side in (2.92,5.14):
            table(add,x,side,L5,2.12,.94,.859,"stone_light",True)
            scope(add,x-.43,side,L5+.86,.91)
            lens_bench(add,x+.53,side,L5+.86,.65)
            chair(add,x,side-.74,L5,stool=True)
        monitor(add,x,2.88,L5+.861)
    tabletop=L5+.909
    cabinet(add,(a+b)/2,6.01,L5,min(b-a-.38,4.),.49,.907,"drawers")
    for x in np.linspace(a+1.0,b-1.0,4):
        coils(add,x,6.01,tabletop)
    for x in np.linspace(a+.7,b-.7,5):
        add("fixture_light",eased(x-.52,4.10,x+.52,4.27,L5+2.336,L5+2.392,.011))
        for x0 in (x-.41,x+.41):
            add("metal",rod([(x0,4.18,L5+2.38),(x0,4.18,L5+2.443)],.009,9))
    lid=g.component("l5-open-lab-services-ceiling","实验二区分格吊顶、吊装线光与通风槽","ceiling","L5","L5",
                    "photo_estimated",FIFTH_SOURCES,walk="obstacle",room=rid)
    fifth_ceiling(lid,a,b,2.436,5.93)
    return "l5-experiment-two-benches"


def fifth_ceiling(add,a,b,lower_edge,north):
    z=L5+lower_edge
    add("plaster",cube(a+.056,1.146,b-.057,north,z,z+.083))
    for x in np.arange(a+1.06,b-.58,1.86):
        add("wall",cube(x-.085,1.16,x+.085,north,z-.105,z+.017))
        add("metal",eased(x-.44,5.34,x+.45,5.54,z-.035,z+.006,.008))
        for i in range(11):
            u=x-.405+i*.076
            add("glass_matte",cube(u,5.365,u+.022,5.523,z-.042,z-.034))

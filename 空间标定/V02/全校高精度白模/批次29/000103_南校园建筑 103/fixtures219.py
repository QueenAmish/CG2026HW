"""Room fixtures and work surfaces for the occupied spaces at the ends."""

from math import cos, pi, sin

import basis219 as b
from geometry219 import MeshParts
from interior219 import CONTROL, SERVICE, STAGE


def table(x0, x1, y0, y1, top, bench=False):
    unit = MeshParts()
    unit.box(x0,x1,y0,y1,top-.055,top,"timber" if bench else "sill")
    for x in (x0+.085,x1-.085):
        for y in (y0+.073,y1-.073):
            unit.box(x-.021,x+.021,y-.021,y+.021,b.FLOOR,top-.054,"trim")
        unit.box(x-.021,x+.021,y0+.07,y1-.07,b.FLOOR+.15,b.FLOOR+.197,"trim")
    unit.box(x0+.086,x1-.085,y1-.16,y1-.113,top-.21,top-.056,"trim")
    return unit


def monitor(parts, x, y, z, width):
    parts.box(x-.142,x+.104,y-.192,y+.192,z,z+.033,"trim")
    parts.box(x-.034,x+.034,y-.055,y+.055,z+.033,z+.282,"frame")
    parts.box(x-.056,x+.034,y-width/2,y+width/2,z+.157,z+.157+width*.56,"trim")
    parts.box(x+.033,x+.041,y-width*.46,y+width*.46,z+.182,z+.136+width*.56,"screen")


def control_room(building):
    top = b.FLOOR + .77
    desk = table(-2.55,-1.81,.87,2.53,top)
    for y in (1.33,2.08):
        monitor(desk, -2.34, y, top, .58)
        desk.box(-2.18,-1.96,y-.207,y+.198,top,top+.025,"rubber")
        desk.box(-2.04,-1.94,y+.23,y+.31,top,top+.034,"trim")
    desk.box(-2.46,-2.12,.95,1.44,b.FLOOR+.04,b.FLOOR+.54,"trim")
    building.mesh("room.control-console", "控制间 · 双工位监测台与双屏", "furniture", desk, interior=True,
                  walk="obstacle", room=CONTROL, layer="equipment", sources=("NEWS-2024", "PLAN-219"))

    seats = MeshParts()
    for x,y in ((-1.18,1.38),(-1.27,2.14)):
        z = b.FLOOR
        for i in range(5):
            h = i*2*pi/5
            a,c = cos(h), sin(h)
            seats.round_sweep([(x,y,z+.095),(x+a*.30,y+c*.30,z+.062)],.021,"frame",12)
            seats.round_sweep([(x+a*.30-c*.019,y+c*.30+a*.019,z+.036),
                               (x+a*.30+c*.019,y+c*.30-a*.019,z+.036)],.036,"rubber",10)
        seats.round_sweep([(x,y,z+.094),(x,y,z+.459)],.042,"frame",16)
        seats.box(x-.208,x+.214,y-.225,y+.225,z+.459,z+.525,"rubber")
        seats.box(x+.178,x+.217,y-.199,y+.198,z+.549,z+.932,"rubber")
        for dy in (-.152,.152):
            seats.box(x+.182,x+.213,y+dy-.021,y+dy+.021,z+.488,z+.57,"frame")
    building.mesh("room.control-seating", "控制间 · 带脚轮的操作椅", "furniture", seats, interior=True,
                  walk="obstacle", room=CONTROL, layer="equipment", sources=("PLAN-219",))

    cabinet = MeshParts()
    for x in (-2.24,-1.50,-.76):
        cabinet.box(x-.32,x+.32,-.430,.031,b.FLOOR,b.FLOOR+1.79,"white-metal")
        cabinet.box(x-.28,x+.28,.031,.049,b.FLOOR+.065,b.FLOOR+1.699,"trim")
        cabinet.box(x+.20,x+.228,.049,.076,b.FLOOR+.78,b.FLOOR+.947,"frame")
        for i in range(9):
            z = b.FLOOR+1.33 + i*.028
            cabinet.box(x-.20,x-.02,.049,.056,z,z+.011,"rubber")
    building.mesh("room.control-rack", "控制间 · 仪器柜、通风格与把手", "equipment", cabinet, interior=True,
                  walk="obstacle", room=CONTROL, layer="equipment", sources=("NEWS-2024", "PLAN-219"))


def service_room(building):
    bench = table(.51,2.81,-4.90,-4.23,b.FLOOR+.87,bench=True)
    bench.box(.66,2.66,-4.89,-4.36,b.FLOOR+.255,b.FLOOR+.30,"white-metal")
    for x in (.92,1.53,2.14):
        bench.box(x-.18,x+.18,-4.65,-4.42,b.FLOOR+.87,b.FLOOR+1.07,"car")
        bench.round_sweep([(x-.071,-4.53,b.FLOOR+1.07),(x-.070,-4.53,b.FLOOR+1.12),
                           (x-.052,-4.53,b.FLOOR+1.141),(x+.052,-4.53,b.FLOOR+1.141),
                           (x+.070,-4.53,b.FLOOR+1.12),(x+.071,-4.53,b.FLOOR+1.07)],.013,"frame",10)
    building.mesh("room.maintenance-bench", "维护间 · 工具台与工具箱", "furniture", bench, interior=True,
                  walk="obstacle", room=SERVICE, layer="equipment", sources=("PLAN-219",))

    pump = MeshParts()
    y = -4.13
    z = b.FLOOR+.384
    pump.box(-2.33,-.22,y-.41,y+.45,b.FLOOR,b.FLOOR+.131,"concrete")
    pump.box(-2.22,-.30,y-.31,y+.29,b.FLOOR+.131,b.FLOOR+.205,"rail")
    pump.box(-2.02,-1.28,y-.229,y+.23,b.FLOOR+.205,z-.082,"rail")
    pump.box(-1.22,-.642,y-.229,y+.23,b.FLOOR+.205,z-.110,"rail")
    pump.round_sweep([(-2.13,y,z),(-1.98,y,z),(-1.42,y,z)], [.159,.184,.184], "car",20)
    pump.round_sweep([(-1.43,y,z),(-1.07,y,z)],.072,"rail",16)
    pump.round_sweep([(-1.14,y,z),(-.91,y,z),(-.50,y,z)],[.22,.225,.143],"car",20)
    pump.round_sweep([(-.50,y,z),(-.445,y,z)],.177,"frame",20)
    pipe = [(-.447,y,z),(-.084,y,z),(.026,y,z+.022),(.116,y,z+.083),(.177,y,z+.187),
            (.197,y,z+.301),(.197,y,z+.86),(.197,y-.05,z+.991),(.197,y-.16,z+1.08),
            (.197,y-.335,z+1.10),(.197,-5.025,z+1.10)]
    pump.round_sweep(pipe,.072,"trim",16)
    pump.round_sweep([(-.025,y,z+.007),(.016,y,z+.011)],.095,"frame",16)
    pump.round_sweep([(.197,y,z+.618),(.197,y,z+.7)],.101,"frame",16)
    pump.box(.144,.250,-5.019,-4.19,z+.606,z+.672,"frame")
    for i in range(8):
        x = -1.95 + .064*i
        pump.round_sweep([(x,y,z),(x+.018,y,z)],.196,"car",16)
    building.mesh("room.service-pump", "维护间 · 底座、泵体和连续弯管", "equipment", pump, interior=True,
                  walk="obstacle", room=SERVICE, layer="equipment", sources=("NEWS-2024", "PLAN-219"))

    rack = MeshParts()
    for x in (.85,2.96):
        for shelf_y in (-1.30,-.76):
            rack.box(x-.024,x+.024,shelf_y-.024,shelf_y+.024,b.FLOOR,b.FLOOR+1.98,"frame")
    for height in (.27,.79,1.29,1.81):
        rack.box(.82,2.99,-1.32,-.735,b.FLOOR+height-.035,b.FLOOR+height,"white-metal")
        for i in range(4):
            x = 1.10+.51*i
            rack.box(x-.175,x+.175,-1.26,-.90,b.FLOOR+height,b.FLOOR+height+.20,"trim")
            rack.box(x-.185,x+.185,-1.271,-.888,b.FLOOR+height+.197,b.FLOOR+height+.229,"car")
    building.mesh("room.maintenance-storage", "维护间 · 开架和分类件箱", "furniture", rack, interior=True,
                  walk="obstacle", room=SERVICE, layer="equipment", sources=("PLAN-219",))


def model_hull():
    model = MeshParts()
    x0 = 206.71
    y0 = -4.757
    base = 17.363
    frames = [(0,.074),(.13,.101),(.34,.126),(.62,.131),(.96,.117),(1.21,.079),(1.40,.007)]
    for u, beam in frames:
        lowering = .056 * (u / 1.4) ** 2
        model.vertices.extend([(x0+u,y0-beam,base+.119+lowering), (x0+u,y0-beam*.77,base+.045),
                               (x0+u,y0,base+.011+lowering), (x0+u,y0+beam*.77,base+.045),
                               (x0+u,y0+beam,base+.119+lowering)])
    for i in range(len(frames)-1):
        for j in range(5):
            a,c = i*5+j, i*5+(j+1)%5
            model.faces.append((a,c,c+5,a+5))
            model.finishes.append("car" if j != 4 else "white-metal")
    model.faces.extend([(4,3,2,1,0),tuple(5*(len(frames)-1)+i for i in range(5))])
    model.finishes.extend(("car","car"))
    model.box(207.02,207.55,y0-.065,y0+.065,base+.126,base+.210,"white-metal")
    model.box(207.49,207.58,y0-.059,y0+.059,base+.167,base+.195,"screen")
    model.box(207.09,207.23,y0-.016,y0+.016,base+.210,base+.270,"trim")
    model.round_sweep([(207.13,y0,base+.262),(207.13,y0,base+.332)],.008,"frame",8)
    return model


def staging(building):
    top = b.FLOOR+.89
    prep = table(206.54,208.55,-5.0,-4.526,top,bench=True)
    for x, shim in ((207.07,.009),(207.69,.028)):
        prep.along_x(x-.058,x+.058,[(-4.92,top),(-4.60,top),(-4.60,top+.072+shim),
                                    (-4.71,top+.037+shim),(-4.80,top+.037+shim),(-4.92,top+.072+shim)],"rubber")
    for x in (206.64,208.45):
        prep.round_sweep([(x,-4.93,b.FLOOR),(x,-4.93,b.FLOOR+.053)],.033,"rail",12)
    building.mesh("room.launch-bench", "装配区 · 船模操作台与承托", "furniture", prep, interior=True,
                  walk="obstacle", room=STAGE, layer="equipment", sources=("MEET-2024", "PLAN-219"))
    building.mesh("room.launch-boat", "装配区 · 托架上的试验模型船", "equipment", model_hull(), interior=True,
                  room=STAGE, layer="equipment", sources=("MEET-2024", "PLAN-219"))

    ag = MeshParts()
    ag.box(209.81,210.36,4.51,4.99,b.FLOOR,b.FLOOR+.107,"trim")
    for y in (4.60,4.90):
        ag.round_sweep([(210.103,y,b.FLOOR+.107),(210.103,y,b.FLOOR+1.27)],.024,"frame",12)
    ag.box(209.983,210.22,4.37,5.014,b.FLOOR+1.12,b.FLOOR+1.61,"trim")
    ag.box(210.22,210.229,4.42,4.967,b.FLOOR+1.149,b.FLOOR+1.584,"screen")
    building.mesh("room.launch-display", "装配区 · 带支座的数据显示屏", "equipment", ag, interior=True,
                  walk="obstacle", room=STAGE, layer="equipment", sources=("MEET-2024", "PLAN-219"))

    life = MeshParts()
    for x, y, sign in ((204.36,4.955,1),(31.43,-4.955,-1)):
        z = b.FLOOR+1.33
        sides = 24
        cross = 12
        verts, faces = [], []
        for i in range(sides):
            a = 2*pi*i/sides
            for j in range(cross):
                h = 2*pi*j/cross
                r = .255+.047*cos(h)
                verts.append((x+r*cos(a),y+.047*sin(h),z+r*sin(a)))
        for i in range(sides):
            for j in range(cross):
                q, t = (i+1)%sides, (j+1)%cross
                faces.append((i*cross+j,i*cross+t,q*cross+t,q*cross+j))
        life.append(verts,faces,"safety")
        n0,n1=sorted((y,5.023*sign))
        life.box(x-.058,x+.058,n0,n1,z+.231,z+.280,"frame")
    building.mesh("room.perimeter-safety", "池边 · 挂架与救生圈", "equipment", life, interior=True,
                  room=STAGE, layer="equipment", sources=("HALL-2024", "PLAN-219"))

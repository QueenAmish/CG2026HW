"""Two separated U stairs with open slab wells and independently sampled treads."""

from dataclasses import dataclass

import basis351 as b
from exterior351 import open_portal
from mesh351 import Frame, Parts, pierced_wall


@dataclass(frozen=True)
class StairPlan:
    name: str
    run: float
    far_end: float
    first_lane: tuple
    next_lane: tuple
    convert: object

    def low(self, u, v, z):
        return self.convert(u, v, z)

    def upper(self, u, v, z):
        return self.convert(self.run-u, -v, z)


MAIN = StairPlan("main", 3.40, 4.82, (20.42,22.15), (23.24,25.035),
                 lambda u,v,z: (b.MAIN_HOLE[0]+u,v,z))
WEST = StairPlan("west", 4.50, 6.45, (.66, 2.10), (2.62,4.135),
                 lambda u,v,z: (v,b.WEST_HOLE[3]-u,z))


def stair_count(z, delta):
    if z == b.LEVELS["L1"]:
        return 11
    if delta > 3.1:
        return 10
    return 9


def riser_run(length, steps, z0, rise):
    profile = [(0, z0-.15), (length, z0+steps*rise-.235)]
    dx = length/steps
    for i in reversed(range(steps)):
        height = z0+(i+1)*rise
        profile.extend(((dx*(i+1), height), (dx*i, height)))
    return profile


def body(frame, width, length, steps, z, rise):
    profile = riser_run(length, steps, z, rise)
    a, c = width
    tread = Parts().prism([frame(x,c,h) for x,h in profile], [frame(x,a,h) for x,h in profile], "concrete")
    d = length/steps
    # Thin tread strips interlock with the concrete nosing and leave the rise visible.
    slip = Parts()
    for i in range(steps):
        x = d*i
        h = z + (i+1)*rise
        slip.box(x+.025, x+.053, a+.065, c-.065, h-.008, h+.003, "stone")
    return tread.join(slip.transformed(frame))


def rail(frame, side, length, steps, z, rise, to_left):
    a = Parts()
    first = z+rise
    last = z+rise*steps
    pitch = length/steps
    tongue = first+.90
    top = last+.90
    v = side
    # The sloping bar is a continuous solid with two eased returns into the anchors.
    pts = [(.097,v,tongue-.113), (.101,v,tongue-.045), (.127,v,tongue-.012), (.166,v,tongue),
           (.228,v,tongue+.009), (length-.155,v,top-.022), (length-.104,v,top-.019),
           (length-.052,v,top-.037), (length-.030,v,top-.075), (length-.030,v,top-.126)]
    a.tube([frame(*pt) for pt in pts], .024,"metal",14)
    for i in range(0, steps, 2):
        x = pitch*(i+.55)
        h = z+(i+1)*rise
        cap_z = tongue + (top-tongue)*(x-.16)/(length-.32)
        head = min(top-.051, cap_z-.015)
        a.tube([frame(x,v,h-.014),frame(x,v,head)], .017,"aluminum",10)
        a.tube([frame(x,v,h-.006),frame(x,v,h+.036)], .037,"metal",12)
        a.tube([frame(x,v,head-.018),frame(x,v,head+.027)], .029,"metal",12)
    farther = v + (.037 if to_left else -.037)
    for i in range(steps):
        for fraction in (.35,.68):
            x = pitch*(i+fraction)
            h = z+(i+1)*rise
            peak = tongue + (top-tongue)*(x-.14)/(length-.28) - .054
            a.tube([frame(x,farther,h+.025),frame(x,farther,peak)], .0085,"aluminum",8)
    return a


def steps(building, plan, level, z, top):
    rise_count = stair_count(z, top-z)
    rise = (top-z)/(2*rise_count)
    mid = (z+top)/2
    first_lane, next_lane = plan.first_lane, plan.next_lane
    reverse_lane = -next_lane[1], -next_lane[0]
    key = f"{level}/stair.{plan.name}"
    options = dict(level=level, interior=True, sources=("DESIGN-351", "LIFT-351"), walk="support")
    building.mesh(key+".lower", "折梯下段 · 连续实体踏步", "stair",
                  body(plan.low, first_lane, plan.run, rise_count, z, rise), **options)
    building.mesh(key+".upper", "折梯上段 · 连续实体踏步", "stair",
                  body(plan.upper, reverse_lane, plan.run, rise_count, mid, rise), **options)
    mid_landing = Parts().box(plan.run, plan.far_end, first_lane[0], next_lane[1],
                              mid-.22, mid, "concrete").transformed(plan.low)
    building.mesh(key+".landing", "折梯中平台 · 实板", "stair", mid_landing, **options)

    bars = rail(plan.low, first_lane[1]-.067, plan.run, rise_count, z, rise, True)
    bars.join(rail(plan.upper, reverse_lane[1]-.067, plan.run, rise_count, mid, rise, True))
    corner = plan.far_end-.08
    rail_height = mid+.88
    along = (first_lane[0]+.036, first_lane[1]-.05, next_lane[0]+.05, next_lane[1]-.036)
    bars.tube([plan.low(corner, along[0], rail_height), plan.low(corner, along[-1], rail_height)], .023,"metal",12)
    for v in along:
        bars.tube([plan.low(corner, v, mid-.004), plan.low(corner, v, rail_height)], .016,"aluminum",10)
        bars.tube([plan.low(corner, v, mid-.006), plan.low(corner, v, mid+.041)], .036,"metal",12)
    for v in (along[0]+.26, along[1]+.21, along[2]+.26, along[-1]-.19):
        bars.tube([plan.low(corner,v,mid+.032), plan.low(corner,v,rail_height-.013)], .011,"metal",8)
    building.mesh(key+".rails", "梯段扶手、底盘卡箍与平台栏杆", "railing", bars, level=level, interior=True,
                  sources=("DESIGN-351",), walk="obstacle")

    p0 = sum(first_lane)/2
    p1 = sum(next_lane)/2
    run_pitch = plan.run/rise_count
    route = [plan.low(-.25,p0,z)]
    route.extend(plan.low(run_pitch*(i+.50), p0, z+(i+1)*rise) for i in range(rise_count))
    route.append(plan.low(plan.run+.44, p0, mid))
    route.append(plan.low(plan.run+.44, p1, mid))
    route.extend(plan.upper(run_pitch*(i+.50), -p1, mid+(i+1)*rise) for i in range(rise_count))
    route.append(plan.upper(plan.run+.27, -p1, top))
    return route


def stairwell_walls(building, level):
    z = b.LEVELS[level]
    top = b.next_level(level)-.23
    extents = ((25.85,31.38,20.21,20.395),(25.85,31.38,25.055,25.218),
               (31.225,31.383,20.395,25.055))
    pieces = Parts()
    for x0,x1,y0,y1 in extents:
        pieces.box(x0,x1,y0,y1,z,top,"plaster")
    building.mesh(f"{level}/stair.main.walls", "中央楼梯间 · 两侧及中间端墙", "wall", pieces,
                  interior=True, level=level, walk="obstacle")

    if level == "B1":
        return
    x0,x1,y0,y1 = b.WEST_HOLE
    west = Parts().box(x0-.16,x0,y0-.16,y1,z,top,"plaster")
    west.box(x1,x1+.19,y0-.16,y1,z,top,"plaster")
    west.box(x0,x1,y0-.16,y0,z,top,"plaster")
    building.mesh(f"{level}/stair.west.walls", "北翼西端辅梯间", "wall", west, level=level,
                  interior=True, walk="obstacle")


def roof_head(building):
    z, top = b.ROOF, 44.28
    x0, x1, y0, y1 = 24.68, 31.53, 19.92, 25.58
    west = Frame((x0,y1),(x0,y0))
    hole = (1.03, 2.82, z, z+2.16)
    frame = Parts()
    frame.join(pierced_wall(west, 0, west.length, 0, .23, z, top, (hole,), "ivory", "plaster"))
    frame.box(x0+.23,x1,y0,y0+.211,z,top,"ivory")
    frame.box(x0+.23,x1,y1-.211,y1,z,top,"ivory")
    frame.box(x1-.211,x1,y0+.211,y1-.211,z,top,"ivory")
    frame.box(x0-.14,x1+.13,y0-.14,y1+.14,top,top+.196,"roof")
    frame.box(x0-.15,x1+.14,y0-.15,y1+.15,top+.196,top+.232,"ivory")
    building.mesh("roof/stair-head", "中央梯间出屋面 · 门洞、顶盖及压线", "wall", frame, level="RF",
                  sources=("AIR-2021","DESIGN-351"), walk="obstacle")
    building.mesh("roof/service-door", "出屋面检修门 · 扇与框", "door", open_portal(hole,west), level="RF",
                  sources=("DESIGN-351",), walk="obstacle")
    motor = Parts().box(10.92,14.51,20.01,25.81,z,z+2.19,"ivory")
    motor.box(10.82,14.60,19.91,25.91,z+2.19,z+2.38,"roof")
    for y in (21.09, 22.01, 24.80):
        motor.box(10.88,10.928,y-.22,y+.22,z+1.01,z+1.71,"dark")
        for i in range(7):
            h=z+1.045+i*.09
            motor.box(10.855,10.88,y-.215,y+.215,h,h+.026,"aluminum")
    building.mesh("roof/elevator-hood", "候选电梯出屋面罩及设备百叶", "equipment", motor,
                  level="RF", sources=("AIR-2021","LIFT-351","DESIGN-351"), walk="obstacle")


def build(building):
    main, alternative = {}, {}
    for level, z in b.LEVELS.items():
        upper = b.next_level(level)
        stairwell_walls(building, level)
        main[level] = steps(building, MAIN, level, z, upper)
        if level not in ("B1", "L9"):
            alternative[level] = steps(building, WEST, level, z, upper)
    roof_head(building)
    return main, alternative

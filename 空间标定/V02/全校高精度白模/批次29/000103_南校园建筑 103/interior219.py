"""The installed tank, the running gear, and the single occupied deck."""

from math import cos, pi, sin

import basis219 as b
from exterior219 import FRAMES
from geometry219 import MeshParts


HALL = "L1-TANK"
STAGE = "L1-STAGE"
CONTROL = "L1-CONTROL"
SERVICE = "L1-SERVICE"
CAR_X = 181.70
CAR_WHEELS = (CAR_X - 2.02, CAR_X + 2.02)
CAR_DECK = 18.16


def floors(building):
    x0, x1 = b.JOIN + b.WALL, b.EAST - b.WALL
    y0, y1 = b.SOUTH + b.WALL, b.NORTH - b.WALL
    outer_pool = b.POOL_EDGE + b.CURB
    deck = b.FLOOR
    slabs = {
        "south-walk": (x0, x1, y0, -outer_pool),
        "north-walk": (x0, x1, outer_pool, y1),
        "west-crossing": (x0, b.POOL_BEGIN - b.CURB, -outer_pool, outer_pool),
        "east-crossing": (b.POOL_END + b.CURB, x1, -outer_pool, outer_pool),
        "annex": (b.WEST + b.WALL, b.JOIN, y0, b.ANNEX_NORTH - b.WALL),
        "east-threshold": (x1, b.EAST, b.ENTRY_Y - b.ENTRY_WIDTH / 2, b.ENTRY_Y + b.ENTRY_WIDTH / 2),
        "west-annex-threshold": (b.WEST, b.WEST + b.WALL, -3.17, -1.89),
        "control-threshold": (b.JOIN, x0, 0.905, 1.975),
        "service-threshold": (b.JOIN, x0, -3.04, -1.94),
    }
    for key, footprint in slabs.items():
        building.box(f"floor.{key}", f"L1 楼板 · {key}", "floor", (*footprint, deck - b.SLAB, deck),
                     "concrete", interior=True, walk="support", layer="floor",
                     sources=("V01-SITE-219", "HALL-2024", "PLAN-219"))
    building.box("wall.annex-partition", "西附房 · 控制间与维护间隔墙", "wall",
                 (b.WEST + b.WALL, b.JOIN, -0.70, -0.48, b.FLOOR, 19.37), "plaster",
                 interior=True, walk="obstacle", layer="partition", sources=("PLAN-219",))


def tank(building):
    p0, p1, p2 = b.POOL_BEGIN, b.DEEP_END, b.POOL_END
    v = b.POOL_EDGE
    bottom = b.DEEP_Z - 0.27
    pool_section = [(p0, bottom), (p2, bottom), (p2, b.SHALLOW_Z),
                    (p1, b.SHALLOW_Z), (p1, b.DEEP_Z), (p0, b.DEEP_Z)]
    slab = MeshParts().along_y(-v, v, pool_section, "concrete")
    building.mesh("pool.basin-floor", "204 米池体 · 深浅段底板及交接竖面", "equipment", slab,
                  state="documented", sources=("SOET-219", "PLAN-219"), interior=True, room=HALL, layer="pool")
    edge = MeshParts()
    for sign in (-1, 1):
        side0, side1 = sorted((v * sign, (v + b.CURB) * sign))
        edge.box(p0 - b.CURB, p2 + b.CURB, side0, side1, bottom, b.CURB_TOP, "concrete")
    edge.box(p0 - b.CURB, p0, -v, v, bottom, b.CURB_TOP, "concrete")
    edge.box(p2, p2 + b.CURB, -v, v, bottom, b.CURB_TOP, "concrete")
    building.mesh("pool.basin-edge", "整体池壁、端坎与钢轨台座", "equipment", edge,
                  state="photo_estimated", sources=("SOET-219", "HALL-2024", "MEET-2024", "PLAN-219"),
                  interior=True, walk="obstacle", room=HALL, layer="pool")
    building.box("pool.water", "池水 · 同一水位面", "equipment",
                 (p0 + .001, p2 - .001, -v + .001, v - .001, b.WATER_Z - .008, b.WATER_Z), "water",
                 interior=True, room=HALL, layer="water", sources=("SOET-219", "HALL-2024", "PLAN-219"))

    for label, y in (("south", -b.RAIL_V), ("north", b.RAIL_V)):
        bed = MeshParts()
        bed.box(p0 + .07, p2 - .07, y - .133, y + .133, b.CURB_TOP, b.CURB_TOP + .028, "rail-bed")
        anchors = MeshParts()
        segments = round((p2 - p0 - .6) / .55)
        for i in range(segments + 1):
            u = p0 + .30 + (p2 - p0 - .60) * i / segments
            anchors.box(u - .060, u + .060, y - .114, y + .114, b.CURB_TOP + .028,
                        b.CURB_TOP + .047, "rail")
            for sign in (-1, 1):
                bolt = y + sign * .085
                anchors.round_sweep([(u, bolt, b.CURB_TOP+.046), (u, bolt, b.CURB_TOP+.075)], .016, "rail", 8)
                anchors.round_sweep([(u, bolt, b.CURB_TOP+.073), (u, bolt, b.CURB_TOP+.093)], .014, "white-metal", 6)
                clamp_y = sorted((y + sign * .037, y + sign * .103))
                anchors.box(u - .037, u + .037, *clamp_y, b.CURB_TOP + .047, b.CURB_TOP + .063, "rail")
        base = b.CURB_TOP + .035
        z = b.RAIL_TOP
        profile = [(y-.067,base), (y+.067,base), (y+.067,base+.018), (y+.024,base+.029), (y+.019,z-.035),
                   (y+.041,z-.027), (y+.044,z-.006), (y+.038,z), (y-.038,z), (y-.044,z-.006),
                   (y-.041,z-.027),(y-.019,z-.035),(y-.024,base+.029),(y-.067,base+.018)]
        rail = MeshParts().along_x(p0 + .11, p2 - .11, profile, "rail")
        for key, title, part in (("bed", "弹性轨板", bed), ("anchors", "压板与螺栓", anchors), ("head", "钢轨实截面", rail)):
            building.mesh(f"pool.rail-{label}-{key}", f"{label} · {title}", "equipment", part,
                          state="photo_estimated", sources=("NEWS-2024", "HALL-2024", "PLAN-219"),
                          interior=True, room=HALL, layer="pool")


def clear_corners(u0, u1, v0, v1, h, r):
    """One bent handrail, returned around three corners to a boarding gap."""
    points = [(u1, 1.81, h), (u1, v0 + r, h)]
    for i in range(1, 7):
        angle = -pi * i / 12
        points.append((u1 - r + r * cos(angle), v0 + r + r * sin(angle), h))
    points.append((u0 + r, v0, h))
    for i in range(1, 7):
        angle = -pi / 2 - pi * i / 12
        points.append((u0 + r + r * cos(angle), v0 + r + r * sin(angle), h))
    points.append((u0, v1 - r, h))
    for i in range(1, 7):
        angle = pi - pi * i / 12
        points.append((u0 + r + r * cos(angle), v1 - r + r * sin(angle), h))
    return [*points, (u1, v1, h)]


def carriage(building):
    a, c = CAR_X - 2.94, CAR_X + 2.94
    body, worktop, wheels, guard = (MeshParts() for _ in range(4))
    under = b.RAIL_TOP + .261
    for v in (-b.RAIL_V, b.RAIL_V):
        body.box(a, c, v - .375, v + .335, under, CAR_DECK - .040, "car")
        body.box(a + .12, c - .13, v - .335, v + .295, CAR_DECK - .041, CAR_DECK, "frame")
        for x in CAR_WHEELS:
            z = b.RAIL_TOP + .207
            wheels.round_sweep([(x, v - .063, z), (x, v + .063, z)], .207, "rail", 24)
            for flange in (-1, 1):
                width = sorted((v + flange * .063, v + flange * .076))
                wheels.round_sweep([(x, width[0], z), (x, width[1], z)], .230, "rail", 24)
            wheels.round_sweep([(x,v-.235,z),(x,v+.269,z)], .071,"frame",16)
            body.box(x-.179, x+.182, v-.267, v-.069, z-.119, under+.105, "car")
            body.box(x-.179, x+.182, v+.070, v+.275, z-.119, under+.105, "car")
    for x in (a+.14, c-.14):
        body.box(x - .091, x + .091, -3.10,3.10, under+.018,under+.17,"frame")
        body.box(x - .085, x + .085, -3.10,3.10, CAR_DECK-.116,CAR_DECK-.039,"white-metal")
        for j in range(41):
            y = (j-20) * .145
            body.box(x-.089, x+.089, y-.014,y+.014, under+.166,CAR_DECK-.110,"white-metal")
        for n, m in ((-2.91,-1.49),(-1.49,-.05),(.05,1.49),(1.49,2.90)):
            body.strut((x,n,under+.147),(x,m,CAR_DECK-.106), .064, .052,"rail")
    worktop.box(a + .21,c - .21,-2.895,2.895, CAR_DECK-.111,CAR_DECK, "frame")
    worktop.box(a+.44,a+1.52,-1.98,-1.00, CAR_DECK, CAR_DECK+.96,"white-metal")
    worktop.box(a+.56,a+1.44,-1.93,-1.05,CAR_DECK+.97,CAR_DECK+1.01,"frame")
    worktop.box(a+.65,a+1.35,-1.80,-1.30,CAR_DECK+1.011,CAR_DECK+1.056,"screen")
    worktop.box(c-1.54,c-.78,1.55,2.42,CAR_DECK,CAR_DECK+.74,"white-metal")
    worktop.box(c-1.48,c-.83,1.60,2.37,CAR_DECK+.74,CAR_DECK+.77,"safety")
    worktop.box(CAR_X - .47,CAR_X + .47,-.36,.36,b.RAIL_TOP+.076,CAR_DECK-.112,"car")
    worktop.round_sweep([(CAR_X,0,b.RAIL_TOP+.078),(CAR_X,0,b.WATER_Z+.105)],.043,"rail",12)
    worktop.box(CAR_X-.19,CAR_X+.19,-.124,.124,b.WATER_Z+.09,b.WATER_Z+.15,"frame")

    guard_y = 2.84
    for x in (a + .415, CAR_X - 1.44, CAR_X, CAR_X + 1.44, c - .434):
        for sign in (-1, 1):
            y = sign * guard_y
            guard.box(x - .064,x+.064,y-.064,y+.064,CAR_DECK,CAR_DECK+.019,"frame")
            guard.round_sweep([(x,y,CAR_DECK+.019),(x,y,CAR_DECK+1.02)],.029,"white-metal",12)
    for y in (-1.46, 0, 1.46):
        guard.round_sweep([(a+.25,y,CAR_DECK),(a+.25,y,CAR_DECK+1.02)],.029,"white-metal",12)
    for y in (1.81, guard_y):
        guard.box(c-.322,c-.218,y-.054,y+.054,CAR_DECK,CAR_DECK+.019,"frame")
        guard.round_sweep([(c-.27,y,CAR_DECK+.019),(c-.27,y,CAR_DECK+1.025)],.033,"white-metal",12)
    for z, radius in ((CAR_DECK+.55,.022),(CAR_DECK+1.02,.033)):
        guard.round_sweep(clear_corners(a+.25,c-.27,-guard_y,guard_y,z,.13), radius,"white-metal",16)
    for key, label, part in (("frame","拖车 · 箱梁与格栅",body),("wheels","拖车 · 轮缘、轴与轨面",wheels),
                              ("deck","拖车 · 工作平台、控制台及阻力架",worktop),("guard","拖车 · 连续弯管防护栏",guard)):
        building.mesh(f"pool.carriage-{key}", label, "equipment", part,
                      state="photo_estimated", sources=("NEWS-2024", "HALL-2024", "LAB-2022", "PLAN-219"),
                      interior=True, room=HALL, layer="equipment")


def steel_platforms(building):
    platforms, steps = MeshParts(), MeshParts()
    y0, y1, x0, x1 = 1.95, 2.94, b.POOL_END - 3.05, b.POOL_END + .18
    deck_z = 17.18
    for sign in (-1, 1):
        a, c = sorted((y0*sign, y1*sign))
        platforms.box(x0,x1,a,c,deck_z-.048,deck_z,"white-metal")
        for u in (x0+.072,x1-.096):
            for y in (a+.072,c-.072):
                platforms.box(u-.039,u+.039,y-.039,y+.039,b.SHALLOW_Z,deck_z-.048,"frame")
        for i in range(24):
            u = x0 + (i+.5) * (x1 - x0) / 24
            platforms.box(u-.012,u+.012,a+.035,c-.035,deck_z,deck_z+.005,"frame")
        # Three risers plus the upper seated tread meet the end decking.
        for i in range(4):
            u = x1 + i*.276
            top = deck_z - (.185 * i)
            steps.box(u,u+.276,a,c,b.FLOOR-.04,top,"frame")
            steps.box(u+.021,u+.043,a+.047,c-.047,top,top+.008,"white-metal")
    building.mesh("pool.end-platforms", "浅端 · 两侧铝板作业台与脚座", "equipment", platforms,
                  interior=True, walk="support", state="photo_estimated", sources=("MEET-2024", "HALL-2024", "PLAN-219"),
                  room=STAGE, layer="equipment")
    building.mesh("pool.end-steps", "浅端 · 池端工作台踏步", "stair", steps,
                  interior=True, walk="support", sources=("MEET-2024", "PLAN-219"), room=STAGE, layer="floor")


def wave_systems(building):
    paddle = MeshParts()
    u = b.POOL_BEGIN + .67
    paddle.box(u, u+.15,-2.94,2.94,b.DEEP_Z+.25,b.CURB_TOP+.13,"frame")
    for y in (-2.79,-1.42,0.0,1.42,2.79):
        paddle.box(u-.18,u,y-.055,y+.055,b.DEEP_Z+.28,b.CURB_TOP+.18,"rail")
    for y in (-2.63,2.63):
        paddle.box(b.POOL_BEGIN+.07,u+.06,y-.10,y+.10,b.DEEP_Z,b.DEEP_Z+.135,"concrete")
        paddle.box(b.POOL_BEGIN+.12,b.POOL_BEGIN+.26,y-.070,y+.070,b.DEEP_Z+.13,b.CURB_TOP+.21,"frame")
        paddle.round_sweep([(b.POOL_BEGIN+.16,y,b.CURB_TOP+.155),(u+.03,y,b.CURB_TOP+.155)],.060,"rail",16)
    building.mesh("pool.wavemaker", "深端 · 作动器、造波板与底座", "equipment", paddle,
                  interior=True, sources=("NEWS-2024", "PLAN-219"), room=HALL, layer="equipment")

    damping = MeshParts()
    a = 201.3
    for i in range(26):
        u = a + .15*i
        h = b.SHALLOW_Z + .22 + .015*i
        damping.box(u,u+.087,-2.88,2.88,h-.068,h,"frame")
    for y in (-2.65,.0,2.65):
        damping.along_y(y-.06,y+.06,[(a-.03,b.SHALLOW_Z),(a+3.94,b.SHALLOW_Z),(a+3.94,b.SHALLOW_Z+.605),
                                     (a-.03,b.SHALLOW_Z+.143)],"concrete")
    building.mesh("pool.damping", "浅端 · 消波栅条与承台", "equipment", damping,
                  interior=True, sources=("LAB-2022", "PLAN-219"), room=HALL, layer="equipment")


def rafters(building):
    roof_trusses, supports, tension, purlins, fixtures = (MeshParts() for _ in range(5))
    def under(v):
        return b.roof_z(v) - .12

    for x in FRAMES:
        span = 5.10
        profile = [(-span, under(-span)-.275),(0,under(0)-.275),(span,under(span)-.275),
                   (span,under(span)-.090),(0,under(0)-.090),(-span,under(-span)-.090)]
        roof_trusses.along_x(x-.147,x+.147,profile,"plaster")
        for sign in (-1,1):
            yz = [(sign*y,z) for y,z in [(5.023,19.63),(4.30,20.12),(4.30,under(4.30)-.273),
                                          (5.023,under(5.023)-.273)]]
            supports.along_x(x-.155,x+.155,yz,"plaster")
            roof_trusses.strut((x,sign*2.99,20.449),(x,sign*2.71,under(2.71)-.245),.18,.16,"plaster")
            ys = sorted((sign*2.90,sign*3.085))
            tension.box(x-.105,x+.105,*ys,20.407,20.466,"frame")
            tension.round_sweep([(x-.048,sign*4.96,20.407),(x-.048,sign*2.91,20.55),
                                (x-.048,sign*.032,21.40)],.014,"frame",10)
            y = sign*2.02
            fixtures.round_sweep([(x+.42,y,under(y)-.019),(x+.42,y,20.852)],.011,"frame",10)
            fixtures.round_sweep([(x+.42,y,20.849),(x+.42,y,20.805),(x+.42,y,20.748),
                                  (x+.42,y,20.699),(x+.42,y,20.674)], [.054,.060,.105,.17,.174], "frame",20)
            fixtures.round_sweep([(x+.42,y,20.674),(x+.42,y,20.658)], .163, "lamp",20)
        for du in (-.061,.061):
            tension.round_sweep([(x+du,-4.975,20.426),(x+du,4.975,20.426)],.012,"white-metal",10)
    for y in (-4.85,-3.05,-1.56,0,1.56,3.05,4.85):
        purlins.box(b.JOIN+.22,b.EAST-.23,y-.055,y+.055,under(y)-.101,under(y)+.003,"plaster")
    for key,title,part,kind in (("trusses","混凝土人字屋架",roof_trusses,"structure"),
                                ("corbels","高窗旁斜牛腿",supports,"structure"),("ties","细拉杆",tension,"structure"),
                                ("purlins","屋面纵檩",purlins,"structure"),("lights","双列灯具与灯吊杆",fixtures,"equipment")):
        building.mesh(f"hall.{key}",title,kind,part,state="photo_estimated",sources=("HALL-2024", "PLAN-219"),
                      interior=True,layer="structure")

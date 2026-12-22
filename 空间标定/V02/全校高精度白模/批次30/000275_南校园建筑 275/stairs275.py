"""The photographed mid-façade stair opening and the two-flight candidate behind it."""

from dataclasses import dataclass

from basis275 import (
    L2, STAIR_BOTTOM_DEPTH, STAIR_END, STAIR_LANDING_BACK, STAIR_LOWER, STAIR_START,
    STAIR_STEPS, STAIR_TURN_DEPTH, STAIR_UPPER, UPPER_WALL,
)
from mesh275 import Assembly, along_prism, rounded_path, tube_geometry


@dataclass(frozen=True)
class Flight:
    name: str
    ends: tuple
    start: float
    end: float
    bottom: float
    top: float

    @property
    def center(self):
        return sum(self.ends) * .5

    @property
    def rise(self):
        return (self.top - self.bottom) / STAIR_STEPS

    @property
    def pitch(self):
        return (self.end - self.start) / STAIR_STEPS

    @property
    def travel(self):
        return 1.0 if self.pitch > 0 else -1.0

    def depth_at(self, t):
        return self.start + self.pitch * t

    def nose_height(self, t):
        return self.bottom + self.rise * (1 + t)

    def path_points(self):
        return [
            (self.center, self.depth_at(i + .51), self.bottom + self.rise * (i + 1))
            for i in range(STAIR_STEPS)
        ]


SOURCES = ("GROUND-2023", "GRADE-R187", "DESIGN-275")


def plans(grade):
    low_z = grade["stair_floor_z_m"]
    middle = (low_z + L2) * .50
    return (
        Flight("lower", STAIR_LOWER, STAIR_BOTTOM_DEPTH, STAIR_TURN_DEPTH, low_z, middle),
        Flight("upper", STAIR_UPPER, STAIR_TURN_DEPTH, UPPER_WALL, middle, L2),
    )


def monolith(model, flight):
    perimeter = [(flight.start, flight.bottom)]
    for i in range(STAIR_STEPS):
        d0 = flight.depth_at(i)
        d1 = flight.depth_at(i + 1)
        z = flight.bottom + flight.rise * (i + 1)
        perimeter.extend(((d0, z), (d1, z)))
    perimeter.extend(((flight.end, flight.top - .237), (flight.start, flight.bottom - .225)))
    body = model.shape("一体实步踏段 · " + flight.name, "Stair." + flight.name + ".body",
                       along_prism(*flight.ends, perimeter), "step", "stair", layer="STAIR",
                       walk="support", sources=SOURCES,
                       more={"riser_count": STAIR_STEPS, "tread_m": abs(flight.pitch), "riser_m": flight.rise})
    coords, _ = along_prism(*flight.ends, perimeter)
    model.anchor(body, 4, coords[4])
    nosing = Assembly()
    for i in range(STAIR_STEPS):
        d = flight.depth_at(i)
        low, high = sorted((d, d + flight.travel * .043))
        z = flight.bottom + flight.rise * (i + 1)
        nosing.box((flight.ends[0] + .014, flight.ends[1] - .014, low, high, z - .007, z + .003), "step_nose")
    nosing.finish(model, "各级踏鼻防滑压条", "Stair." + flight.name + ".nosing", "stair_trim", layer="STAIR",
                  walk="support", sources=SOURCES)


def flight_posts(model, flight, side, station):
    x = station
    handle = "Stair." + flight.name + "." + side

    supports = Assembly()
    infill = Assembly()
    for i in range(STAIR_STEPS):
        u = i + .48
        d = flight.depth_at(u)
        z_plate = flight.bottom + flight.rise * (i + 1)
        high = flight.nose_height(u) + .935
        if i in (0, 2, 4, 6, 8, 9):
            supports.box((x - .039, x + .039, d - .042, d + .042, z_plate - .003, z_plate + .014), "stainless")
            supports.tube([(x, d, z_plate + .004), (x, d, high - .005)], .018, "charcoal", 12)
            for dx, dy in ((-.025, -.027), (.025, .027)):
                supports.tube([(x + dx, d + dy, z_plate + .011), (x + dx, d + dy, z_plate + .020)], .006, "stainless", 8)
        bars = ((i + .19, i + .77) if i in (0, 2, 4, 6, 8, 9) else (i + .23, i + .57, i + .83))
        for t in bars:
            y = flight.depth_at(t)
            z = flight.nose_height(t)
            infill.tube([(x, y, z_plate - .003), (x, y, z + .927)], .0065, "charcoal", 8)
    supports.finish(model, "梯栏立柱、脚盘及螺栓", handle + ".posts", "guardrail_post", walk="obstacle",
                    layer="STAIR", sources=SOURCES)
    infill.finish(model, "梯栏竖杆插接", handle + ".infill", "guardrail", walk="obstacle",
                  layer="STAIR", sources=SOURCES)


def turning_handrail(model, lower, upper, name, x0, x1, back):
    """The handrail and its lower chord each sweep across both flights and their U-turn."""
    start_z = lower.nose_height(0)
    middle_z = lower.nose_height(STAIR_STEPS)
    end_z = upper.nose_height(STAIR_STEPS)
    guide = [(x0, lower.start - .20, start_z), (x0, lower.start, start_z),
             (x0, lower.end, middle_z), (x0, back, middle_z), (x1, back, middle_z),
             (x1, upper.start, middle_z), (x1, upper.end, end_z), (x1, upper.end - .16, end_z)]
    for token, height, radius, name_zh in (("rail", .935, .024, "跨两跑的连续弯制扶手"),
                                           ("chord", .142, .016, "跨平台连续下弦弯管")):
        path = rounded_path([(s, d, z + height) for s, d, z in guide], .117 if name == "outer" else .084)
        model.shape(name_zh, f"Stair.turn.{name}.{token}", tube_geometry(path, radius, 14),
                    "charcoal", "handrail" if token == "rail" else "guardrail", walk="obstacle",
                    smooth=True, sources=SOURCES, layer="STAIR")

    post = Assembly()
    join_z = middle_z + .935
    base = lower.top
    count = max(3, round((x1 - x0) / .121))
    for j in range(1, count):
        s = x0 + (x1 - x0) * j / count
        if s - x0 < .128 or x1 - s < .128:
            continue
        radius = .018 if j % 6 == 1 else .0065
        if radius > .010:
            post.box((s - .035, s + .036, back - .036, back + .035, base - .004, base + .013), "stainless")
        post.tube(((s, back, base - .003), (s, back, join_z - .005)), radius, "charcoal", 10)
    if name == "outer":
        for s in (x0, x1):
            for j in range(1, 8):
                d = 4.132 + j * .131
                radius = .016 if j in {1, 6} else .0065
                post.tube(((s, d, base - .004), (s, d, join_z - .005)), radius, "charcoal", 10)
    post.finish(model, "回转平台杆件插接与底脚", f"Stair.turn.{name}.posts", "guardrail_post",
                walk="obstacle", layer="STAIR", sources=SOURCES)


def level_guard(model, ident, points, post_centers, base):
    top = base + 1.063
    lower = base + .141
    run = lambda z: rounded_path([(s, d, z) for s, d in points], .079)
    model.shape("平台连续管式收边", ident + ".cap", tube_geometry(run(top), .022, 14),
                "charcoal", "handrail", walk="obstacle", sources=SOURCES, layer="STAIR", smooth=True)
    model.shape("平台栏杆下弦", ident + ".low", tube_geometry(run(lower), .014, 12),
                "charcoal", "guardrail", walk="obstacle", sources=SOURCES, layer="STAIR", smooth=True)
    supports = Assembly()
    for s, d in post_centers:
        supports.box((s - .033, s + .033, d - .033, d + .033, base - .004, base + .012), "stainless")
        supports.tube(((s, d, base + .008), (s, d, top - .004)), .0157, "charcoal", 12)
    for a, b in zip(points, points[1:]):
        delta = (b[0] - a[0], b[1] - a[1])
        count = int((delta[0] ** 2 + delta[1] ** 2) ** .5 / .13)
        for j in range(1, count):
            s, d = (a[i] + delta[i] * j / count for i in range(2))
            if any((s - x) ** 2 + (d - y) ** 2 < .048 ** 2 for x, y in post_centers):
                continue
            supports.tube(((s, d, lower + .003), (s, d, top - .006)), .006, "charcoal", 8)
    supports.finish(model, "平台立柱与竖杆", ident + ".posts", "guardrail_post", walk="obstacle",
                    layer="STAIR", sources=SOURCES)


def build_stair(model, grade):
    lower, upper = plans(grade)
    a, b = STAIR_START + .082, STAIR_END - .081
    model.box("梯下实体地坪", "Stair.ground.floor", (a, b, STAIR_BOTTOM_DEPTH, 6.475,
                                                     lower.bottom - .18, lower.bottom),
              "step", "floor", walk="support", layer="STAIR", zone="interior", sources=SOURCES)
    model.box("双跑回转平台", "Stair.mid.land", (a, b, STAIR_TURN_DEPTH, STAIR_LANDING_BACK,
                                             lower.top - .236, lower.top), "step", "floor", walk="support",
              layer="STAIR", zone="interior", sources=SOURCES)
    model.box("回转平台承重横梁", "Stair.mid.beam", (a, b, 5.295, STAIR_LANDING_BACK,
                                               lower.top - .382, lower.top - .209),
              "plaster_shadow", "beam", layer="STAIR", zone="interior", sources=SOURCES)
    for name, s in (("north", STAIR_START), ("south", STAIR_END)):
        model.box("梯井侧桥梁与楼板收口", "Stair.gallery.edge_beam." + name,
                  (s - .102, s + .104, UPPER_WALL, 6.466, L2 - .287, L2 + .004),
                  "plaster_shadow", "beam", layer="STAIR", zone="interior", sources=SOURCES)

    # Landings and flights share their design boundaries. The clear flight is an open portal.
    monolith(model, lower)
    monolith(model, upper)
    for flight in (lower, upper):
        left, right = flight.ends
        flight_posts(model, flight, "north", left + .056)
        flight_posts(model, flight, "south", right - .056)
    turning_handrail(model, lower, upper, "outer", lower.ends[0] + .056, upper.ends[1] - .056, 5.305)
    turning_handrail(model, lower, upper, "inner", lower.ends[1] - .056, upper.ends[0] + .056, 4.369)
    level_guard(model, "Stair.gallery.guard", [(16.76, 1.464), (19.087, 1.464)],
                [(16.80, 1.464), (17.85, 1.464), (19.045, 1.464)], L2)

    model.box("平台右侧砖柱脚护角", "Stair.mid.corner_block",
              (20.78, STAIR_END - .10, STAIR_TURN_DEPTH + .045, STAIR_LANDING_BACK + .055,
               lower.top - .223, lower.top + .074), "plinth", "trim", layer="STAIR", sources=SOURCES)
    model.box("梯间门楣下的防雨金属折边", "Stair.portal.flash",
              (STAIR_START + .125, STAIR_END - .125, -.108, .208, 16.87, 16.974),
              "roof_cap", "trim", layer="L1", sources=SOURCES)
    for s in (STAIR_START + .228, STAIR_END - .225):
        model.box("梯口灯具壁托", "Stair.portal.sconce." + str(round(s, 2)),
                  (s - .043, s + .045, .12, .19, 15.63, 15.948), "light_opal", "equipment",
                  layer="STAIR", sources=SOURCES)


def circulation_points(grade):
    lower, upper = plans(grade)
    return ([(lower.center, STAIR_BOTTOM_DEPTH - .02, lower.bottom)] + lower.path_points() +
            [(lower.center, 4.765, lower.top), (upper.center, 4.765, lower.top)] + upper.path_points() +
            [(upper.center, 1.375, L2), (upper.center, .817, L2)])

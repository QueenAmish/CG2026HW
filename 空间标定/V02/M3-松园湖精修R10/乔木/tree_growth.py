"""Generate an individual standing tree from a site placement."""

from math import atan2, cos, pi, radians, sin, sqrt, tau
import random

from mathutils import Vector

from tree_geometry import GOLDEN, HABITS, UP, Geometry, bark_material, horizontal, leaf_material, point_on, wood_path


def root_crown(wood, rng, diameter, crown_width, support, kind):
    if kind == "fan":
        return
    count = rng.randrange(5, 9) if kind == "fig" else rng.randrange(4, 7)
    phase = rng.uniform(0, tau)
    for i in range(count):
        direction = horizontal(phase + i * tau / count + rng.uniform(-.25, .25))
        max_reach = min(1.75 if kind == "fig" else 1.0, diameter * 1.48, crown_width * .25)
        reach = max_reach * rng.uniform(.65, 1.15)
        side = UP.cross(direction)
        for _ in range(4):
            tip = direction * reach
            if support(tip.x, tip.y) is not None:
                break
            reach *= .62
        point = []
        for t in (.07, .31, .53, .75, 1.0):
            v = direction * reach * t + side * (reach * .12 * sin(pi * t))
            ground_z = support(v.x, v.y)
            if ground_z is None:
                ground_z = -.37 * t
            v.z = ground_z + diameter * .42 * (1 - t) ** 2 - .065 * t
            point.append(v)
        radii = [diameter * r for r in (.26, .19, .11, .051, .017)]
        wood.tube(point, radii, 9, rng, ridges=.21)


def canopy_tree(record, support):
    kind = record["form"]
    habit = HABITS[kind]
    wood = Geometry()
    rng = random.Random(record["seed"])
    rx, ry = record["crown_radii_m"]
    h = record["height_m"]
    dbh = record["dbh_m"]
    thin = kind.endswith("hedge")
    angle = radians(record["lean_bearing_deg"])
    drift_axis = horizontal(angle)
    side_axis = UP.cross(drift_axis)
    lean = record["lean_m"]
    sway = rng.uniform(.042, .145) * min(rx, ry)
    clearance = record.get("crown_wall_clearance")
    trunk = []
    for f in (0, .035, .124, .245, .360, .476, .590, .702, .814, .897, .947):
        v = drift_axis * (lean * f ** 1.40) + side_axis * (sin(pi * f * 2.25) * sway)
        v.z = h * f if f else -max(.12, dbh * .22)
        trunk.append(v)
    root_crown(wood, rng, dbh, min(rx, ry), support, kind)
    wood.tube(trunk, [dbh * t for t in (.79, .63, .53, .49, .435, .361, .298, .218, .13, .066, .018)],
              18 if record["feature"] else 12, rng, ridges=.16 if kind == "fig" else .09)
    points = []

    def shape_limit(point, ceiling=.95):
        flow = max(0.0, point.z / h) ** 1.4
        dx = point.x - drift_axis.x * lean * flow * .74
        dy = point.y - drift_axis.y * lean * flow * .74
        distance = sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
        apical = 1 - max(0, (point.z / h) - .70) * (1.26 if kind == "camphor" else .79)
        edge = min(.93, apical)
        if distance > edge:
            point.x -= dx * (1 - edge / distance)
            point.y -= dy * (1 - edge / distance)
        point.z = max(h * (.22 if thin else habit.first_fork * .92), min(ceiling * h, point.z))
        if clearance is not None:
            away = Vector((*clearance["away_from_wall"], 0))
            upper = clearance["canopy_overhang_allowed_above_display_m"] - record["xy_z_m"][2]
            stop = max(0.0, min(1.0, (upper + 1.8 - point.z) / 1.8))
            farthest = clearance["distance_to_projection_m"] - (.97 if thin else 1.15)
            retract = max(0.0, -point.dot(away) - farthest) * stop
            point += away * retract
        return point

    def shoot(anchor, axis, value=1.0):
        sideways = UP.cross(axis).normalized()
        direction = (axis * rng.uniform(.85, 1.06) + sideways * rng.uniform(-.80, .80)
                     + UP * rng.uniform(-.57, .46)).normalized()
        rotation = direction.to_track_quat("X", "Z").to_euler("XYZ")
        foliage_scale = (rng.uniform(.83, 1.44) if kind in ("fig", "camphor", "smooth") else rng.uniform(.72, 1.31))
        foliage_scale *= habit.shoot_scale * value
        if record["zone"] == "PH":
            foliage_scale *= .46
        scale = (foliage_scale, foliage_scale * rng.uniform(.80, 1.20), foliage_scale * rng.uniform(.83, 1.10))
        points.append((anchor, rng.randrange(5), scale, rotation))

    branches = []
    count = habit.branch_count + rng.choice((-1, 0, 0, 1, 2))
    spare = record["zone"] == "FR"
    if thin or spare:
        count -= 2
    phase = rng.uniform(0, tau)
    for i in range(count):
        tier = i / max(1, count - 1)
        bearing = phase + i * GOLDEN + rng.uniform(-.37, .37)
        unit = horizontal(bearing)
        side = UP.cross(unit)
        birth = min(.76, habit.first_fork + tier * (.53 if thin else .44) + rng.uniform(-.036, .036))
        b = point_on(trunk, birth)
        radius = habit.branch_length * (1 - .35 * tier ** 2) * rng.uniform(.65, 1.13)
        tip = Vector((unit.x * rx * radius, unit.y * ry * radius, 0))
        tip += drift_axis * lean * (.47 + .25 * tier)
        tip.z = h * (habit.height_profile + .20 * tier + rng.uniform(-.11, .095))
        if kind == "tiered":
            tip.z = h * (.42 + .135 * ((i + 1) // 3) + rng.uniform(-.025, .04))
        if thin:
            tip.z = h * (.40 + .37 * tier + rng.uniform(-.14, .12))
        tip = shape_limit(tip)
        r0 = max(dbh * (.28 - .14 * tier) * rng.uniform(.91, 1.25), .011 if thin else .035)
        bow = h * rng.uniform(-.073, -.019) if kind in ("fig", "tiered") else h * rng.uniform(-.046, .019)
        main = wood_path(b, tip, rng.uniform(-.20, .22) * min(rx, ry), bow, side)
        main[1] = b.lerp(main[1], .75) + UP * (r0 * .7)
        wood.tube(main, [r0 * s for s in (1.12, .94, .72, .52, .36, .22, .11)], 10 if record["feature"] else 8, rng)
        branches.append((main, unit, r0))
    branches.append((trunk[-3:], horizontal(phase + .4), dbh * .13))

    for main, unit, radius in branches:
        side = UP.cross(unit)
        count_2 = rng.randint(3, 4) if thin or spare else rng.randint(4, 6)
        for second in range(count_2):
            along = .21 + .77 * (second + rng.uniform(.1, .8)) / count_2
            birth = point_on(main, along)
            sign = 1 if second % 2 else -1
            fan = (unit * rng.uniform(.26, .69) + side * sign * rng.uniform(.63, 1.02)).normalized()
            delta = Vector((fan.x * rx, fan.y * ry, .0)) * rng.uniform(.22, .41)
            lift = h * rng.uniform(-.062, .167)
            if kind == "tiered":
                lift = h * rng.uniform(-.022, .074)
            tip = shape_limit(birth + delta + UP * lift)
            if (tip - birth).length < .10:
                tip += UP * max(.11, h * .08)
            small = wood_path(birth, tip, rng.uniform(-.072, .078) * min(rx, ry), h * .02,
                              UP.cross(fan), 4)
            r0 = max(.008, radius * (.43 - .23 * along))
            wood.tube(small, [r0 * s for s in (1, .76, .53, .32, .14)], 6, rng)
            count_3 = rng.randint(3, 4) if thin or spare else rng.randint(4, 6)
            for third in range(count_3):
                f = .15 + .83 * (third + rng.uniform(.12, .7)) / count_3
                shoot_base = point_on(small, f)
                side_3 = UP.cross(fan)
                direction = (fan * rng.uniform(.48, .81) + side_3 * (-1 if third % 2 else 1)
                             * rng.uniform(.55, 1.16)).normalized()
                span = rng.uniform(.14, .31)
                delta = Vector((direction.x * rx, direction.y * ry, .0)) * span
                tip = shape_limit(shoot_base + delta + UP * (h * rng.uniform(-.062, .116)))
                if (tip - shoot_base).length < .08:
                    tip += UP * max(.09, h * .048)
                twig = wood_path(shoot_base, tip, min(rx, ry) * rng.uniform(-.041, .047),
                                 h * rng.uniform(-.021, .014), side_3, 3)
                rr = max(.0044, r0 * (.42 - .13 * f))
                wood.tube(twig, [rr * s for s in (1, .75, .46, .19)], 5, rng)
                count_leafy = 2 if thin else habit.twig_density - int(spare)
                for j in range(count_leafy):
                    t = .22 + .77 * (j + rng.uniform(.12, .94)) / count_leafy
                    along_leaf = point_on(twig, t)
                    side_shoot = horizontal(atan2(direction.y, direction.x) + (1 if j % 2 else -1) * rng.uniform(.55, 1.62))
                    direction_3d = (side_shoot + UP * rng.uniform(-.58, .75)).normalized()
                    small_step = min(rx, ry) * rng.uniform(.046, .16)
                    sprout = shape_limit(along_leaf + direction_3d * small_step, ceiling=.972)
                    if (sprout - along_leaf).length > .04:
                        wood.tube([along_leaf, sprout], [max(.0024, rr * .30), .0017], 4, rng)
                    else:
                        sprout = along_leaf
                    shoot(sprout, direction_3d, .65 if thin else 1.0)
    if kind == "fig" and record["feature"] and h > 8:
        for near_branch, _, _ in branches[:4]:
            for n in range(rng.randint(3, 6)):
                start = point_on(near_branch, rng.uniform(.35, .77))
                length = rng.uniform(.52, 2.44)
                side = horizontal(rng.uniform(0, tau))
                end = start - UP * length + side * .17
                ribbon = wood_path(start, end, .065, .0, UP.cross(side), 5)
                rr = rng.uniform(.013, .029)
                wood.tube(ribbon, [rr * t for t in (1, .81, .76, .64, .44, .21)], 5, rng)
    return wood, points


def fan_leaf(geometry, origin, centerline, sideways, span, droop, rng, dry):
    """A costapalmate fan with connected bases and separate pleated, split lobes."""
    basis = sideways.normalized()
    normal = basis.cross(centerline).normalized()
    angle = rng.uniform(1.31, 1.61)
    ribs = rng.randint(25, 33)
    front, back = (3, 4) if dry else (1, 2)
    tone = rng.uniform(.25, .85)
    for j in range(ribs):
        f = 2 * (j + .5) / ribs - 1
        a = angle * f
        radial = (centerline * cos(a) + basis * sin(a)).normalized()
        side = (basis * cos(a) - centerline * sin(a)).normalized()
        rib = span * (1 - .35 * abs(f) ** 1.8) * rng.uniform(.87, 1.12)
        half_open = (angle / ribs) * .93
        top = []
        bottom = []
        for t, multiplier in ((.018, .97), (.28, 1.0), (.55, .93), (.78, .71), (.92, .45), (1, .092)):
            center = (origin + radial * (t * rib) + normal * (.074 * sin(pi * t) * rib)
                      - UP * (droop * rib * t ** 2.4) + side * (rng.uniform(-.020, .020) * t ** 2))
            width = max(.0013, sin(half_open) * t * span * multiplier)
            crest = normal * width * .55
            trace = [center - side * width - crest, center, center + side * width - crest]
            if t > .98:
                trace[1] -= radial * (.031 * rib)
            top.append([geometry.vertex(p + normal * .00115) for p in trace])
            bottom.append([geometry.vertex(p - normal * .00115) for p in trace])
        for a0, a1, b0, b1 in zip(top, top[1:], bottom, bottom[1:]):
            for q in (0, 1):
                geometry.face((a0[q], a0[q + 1], a1[q + 1], a1[q]), front, tone)
                geometry.face((b0[q], b1[q], b1[q + 1], b0[q + 1]), back, tone)
            geometry.face((b0[0], a0[0], a1[0], b1[0]), back, tone)
            geometry.face((a0[2], b0[2], b1[2], a1[2]), back, tone)
        for q in (0, 1):
            geometry.face((bottom[0][q], bottom[0][q + 1], top[0][q + 1], top[0][q]), back, tone)
            geometry.face((top[-1][q], top[-1][q + 1], bottom[-1][q + 1], bottom[-1][q]), back, tone)


def fan_palm(record):
    rng = random.Random(record["seed"])
    h = record["height_m"]
    rx, ry = record["crown_radii_m"]
    size = (rx + ry) * .50
    radius = record["dbh_m"] / 2
    lean = record["lean_m"] * horizontal(radians(record["lean_bearing_deg"]))
    wood = Geometry()
    fronds = Geometry()
    head = h - min(size * .74, h * .29)
    stem = []
    radii = []
    count = max(24, int(head / .064))
    for i in range(count):
        t = i / (count - 1)
        z = t * head if i else -.13
        point = lean * t ** 1.59 + Vector((.035 * sin(8 * t), .023 * sin(9 * t), z))
        stem.append(point)
        radii.append(radius * (1 + .47 * (1 - t) ** 15 + .78 * t ** 17 + rng.uniform(-.08, .08)))
    wood.tube(stem, radii, 16, rng, ridges=.13)
    hub = stem[-1]
    for i in range(rng.randrange(23, 29)):
        tier = i / 27.0
        dry = i < 5
        a = i * GOLDEN + rng.uniform(-.31, .31)
        radial = horizontal(a)
        across = radial.cross(UP).normalized()
        rise = (.28 + 1.22 * tier) if not dry else -.17
        base = hub + UP * ((tier - .44) * min(.42, size * .24)) + radial * .07
        arm = min(size, max(rx * abs(radial.x), ry * abs(radial.y))) * rng.uniform(.39, .65)
        end = base + radial * (arm * (1 - .54 * tier)) + UP * (arm * (rise - .64))
        petiole = wood_path(base, end, .03, .13 * arm, across, 5)
        petiole_r = min(radius * .38, .036)
        wood.tube(petiole, [petiole_r * x for x in (1.0, .83, .64, .45, .32, .22)], 7, rng, ridges=.03)
        direction = (radial + UP * (rise - .52)).normalized()
        span = size * rng.uniform(.57, .84) * (.82 if dry else 1)
        fan_leaf(fronds, end, direction, across, span, rng.uniform(.39, .70) if not dry else .88, rng, dry)
    return wood, fronds


def palm_materials():
    leaf = HABITS["fan"].green
    dry = (.145, .095, .038)
    return [bark_material("palm"), leaf_material("fan", leaf), leaf_material("fan", leaf, True),
            leaf_material("old fan", dry), leaf_material("old fan", dry, True)]

"""The four-post lakeside pavilion, its stepped terrace and curved planter."""

from math import cos, hypot, pi, radians, sin
from random import Random

from mathutils import Vector

from garden_components import Mesh


PAVILION_XY = (291.44, 339.46)
PAVILION_YAW = radians(-7.5)
PAD = 10.675
EAVE = PAD + 2.76
EAVE_HALF_SPAN = 2.48
PLANTER_CENTER = (291.52, 339.96)
PLANTER_RADIUS = 3.67
PLANTER_ANGLES = (19.0, 119.0)
PLANTER_SOIL = 10.991

# The approach is the south side; the three other sides descend to the lake.
DECK_EDGE = [(297.65, 334.95), (297.18, 337.40), (296.83, 339.42), (296.07, 341.54),
             (294.63, 343.10), (292.62, 343.89), (290.50, 344.18), (288.43, 343.86),
             (286.60, 342.57), (285.22, 340.92), (284.74, 339.16), (285.03, 337.38),
             (285.73, 335.89), (287.59, 334.75), (290.23, 334.52), (294.48, 334.56)]


def local(u, v, z):
    c, s = cos(PAVILION_YAW), sin(PAVILION_YAW)
    return PAVILION_XY[0] + c * u - s * v, PAVILION_XY[1] + s * u + c * v, z


def outline_curve(nodes, subdivision=4):
    points = [Vector(p) for p in nodes]
    curve = []
    for i, b in enumerate(points):
        a, c, d = points[i - 1], points[(i + 1) % len(points)], points[(i + 2) % len(points)]
        for j in range(subdivision):
            t = j / subdivision
            cubic = 2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3
            curve.append(tuple(cubic / 2))
    return curve


def expanded(ring, amount):
    center_x, center_y = 291.25, 338.95
    result = []
    for x, y in ring:
        dx, dy = x - center_x, y - center_y
        radial = amount / hypot(dx, dy)
        # The stair courses die back along the dry footpath.
        south = min(1.0, max(.22, (y - 333.8) / 4.6))
        result.append((x + dx * radial * south, y + dy * radial * south))
    return result


def pad_height(xy, terrain):
    x, y = xy
    if y >= 336.5:
        return PAD
    return max(PAD, terrain.z(x, y) + .013)


def terrace(build):
    terrain = build.terrain
    xy = outline_curve(DECK_EDGE, 5)
    rings = [expanded(xy, offset) for offset in (2.56, 1.35, .58, 0.0)]
    levels = [9.29, 9.79, 10.23, PAD]
    count = len(xy)
    loops = [[(x, y, min(terrain.z(x, y) - .020, 9.10)) for x, y in rings[0]]]
    materials = []
    for i, (ring, level) in enumerate(zip(rings, levels, strict=True)):
        if i:
            loops.append([(x, y, levels[i - 1]) for x, y in ring])
            materials.append("pebble")
        loops.append([(x, y, pad_height((x, y), terrain) if i == 3 else level) for x, y in ring])
        materials.append("stone_wet" if i == 0 else "mortar")

    base = Mesh()
    faces, mats = [tuple(reversed(range(count)))], ["stone_wet"]
    for n, mat in enumerate(materials):
        offset = n * count
        for j in range(count):
            a, b = offset + j, offset + (j + 1) % count
            faces.append((a, b, b + count, a + count))
            mats.append(mat)
    offset = (len(loops) - 1) * count
    faces.append(tuple(offset + j for j in range(count)))
    mats.append("pebble")
    verts = [p for loop in loops for p in loop]
    base.add(verts, faces, "mortar")
    base.face_material = mats
    obj = build.emit("pavilion.terrace.body", "亭台 · 四层整体阶座与水洗石踏面", "亭台", base, "photo_estimated", ["G-LAKE-FRONT", "G-R09"],
                     elements=4, description="后缘跟随入口承托面。临水侧分为三道独立弧形退台和底层台座。")
    for x, y in ((288.65, 343.29), (293.0, 343.0), (287.0, 339.0), (292.0, 335.30)):
        z = pad_height((x, y), terrain)
        build.probe(obj, (x, y), z, "terrace_tread")
    for x, y in ((288.48, 344.43), (293.99, 342.21), (284.89, 338.01)):
        build.support(obj, (x, y), min(terrain.z(x, y) - .020, 9.10), role="R09_terrace_embed")

    weathered_stone = Mesh()
    rng = Random(3291)
    for tier, ring in enumerate(rings):
        top = levels[tier]
        bottom = levels[tier - 1] if tier else 8.52
        bands = 2 if tier else 4
        for course in range(bands):
            z0 = bottom + (top - bottom) * course / bands
            z1 = bottom + (top - bottom) * (course + 1) / bands
            for start in range((course * 2) % 3, count, 2):
                a = Vector(ring[start])
                b = Vector(ring[(start + 2) % count])
                p = (a + b) / 2
                if p.y < 336.57:
                    continue
                delta = b - a
                t = delta.normalized()
                # The narrow bevel and joint gap expose masonry rhythm even in raking light.
                edge_push = rng.uniform(.013, .030)
                q = p + Vector((t.y, -t.x)) * edge_push
                key = "stone_wet" if tier == 0 and z1 <= 9.19 else rng.choice(("stone_a", "stone_b", "stone_c", "stone_d"))
                weathered_stone.chamfered_box((q.x, q.y, (z0 + z1) / 2),
                                             (max(.06, delta.length - .014), .049, z1 - z0 - .012),
                                             tuple(t), key, chamfer=.005)
    build.emit("pavilion.terrace.masonry", "亭台 · 逐皮退台石砌立面", "亭台", weathered_stone, "photo_estimated",
               ["G-LAKE-FRONT"], description="深色第一皮位于受水和潮气影响的石脚。")

    footing = Mesh()
    slab = [local(u, v, 0)[:2] for u, v in [(-1.99, -1.99), (1.99, -1.99), (1.99, 1.99), (-1.99, 1.99)]]
    footing.prism(slab, PAD - .015, PAD + .135, "plinth")
    top = [local(u, v, 0)[:2] for u, v in [(-1.93, -1.93), (1.93, -1.93), (1.93, 1.93), (-1.93, 1.93)]]
    footing.prism(top, PAD + .131, PAD + .171, "plinth")
    obj = build.emit("pavilion.plinth", "亭身 · 带出檐石檐口的方基座", "亭身", footing, "photo_estimated",
                     ["G-LAKE-FRONT"], description="柱座分别安在石基上。南边从露骨料亭台抬一步。")
    build.probe(obj, PAVILION_XY, PAD + .171, "plinth_top")


def bench_dimensions(mesh, xy, tangent, z, length, direction, has_back=True):
    tx, ty = tangent
    nx, ny = -ty * direction, tx * direction
    px, py = xy
    for side in (-1, 1):
        span = side * (length / 2 - .24)
        x, y = px + tx * span, py + ty * span
        mesh.chamfered_box((x, y, z + .188), (.135, .42, .398), tangent, "stone_dark", .014)
        if has_back:
            a = (x + nx * .145, y + ny * .145, z + .38)
            b = (x + nx * .223, y + ny * .223, z + .84)
            mesh.tube([a, b], [.028, .027], "iron", 8)
    for j in range(5):
        shift = (j - 2) * .080
        mesh.chamfered_box((px + nx * shift, py + ny * shift, z + .427),
                           (length, .070, .062), tangent, "seat", .008)
    if has_back:
        for h, shift in ((.665, .184), (.767, .208)):
            mesh.chamfered_box((px + nx * shift, py + ny * shift, z + h),
                               (length, .044, .090), tangent, "seat", .009)


def planter_ring(build):
    rng = Random(11239)
    retaining = Mesh()
    soil_mesh = Mesh()
    edging = Mesh()
    ox, oy = PLANTER_CENTER
    theta = [radians(PLANTER_ANGLES[0] + j * (PLANTER_ANGLES[1] - PLANTER_ANGLES[0]) / 36) for j in range(37)]

    def point(a, r):
        angle = a - radians(PLANTER_ANGLES[0])
        wiggle = .09 * sin(angle * 2.6)
        ra = r + wiggle
        return ox + ra * cos(a), oy + ra * sin(a)

    def arc(r):
        return [point(a, r) for a in theta]

    def sector(inner, outer):
        return [*arc(outer), *reversed(arc(inner))]

    ring = sector(PLANTER_RADIUS - .445, PLANTER_RADIUS + .348)
    retaining.prism(ring, PAD - .014, PAD + .074, "mortar")
    for inner, outer in ((PLANTER_RADIUS - .445, PLANTER_RADIUS - .308),
                         (PLANTER_RADIUS + .242, PLANTER_RADIUS + .348)):
        retaining.prism(sector(inner, outer), PAD + .070, PAD + .321, "mortar")
    for i, j in ((0, 1), (35, 36)):
        end = [point(theta[i], PLANTER_RADIUS - .342), point(theta[i], PLANTER_RADIUS + .265),
               point(theta[j], PLANTER_RADIUS + .265), point(theta[j], PLANTER_RADIUS - .342)]
        retaining.prism(end, PAD + .071, PAD + .304, "stone_b")
    soil_mesh.prism(sector(PLANTER_RADIUS - .314, PLANTER_RADIUS + .255), PAD + .071, PLANTER_SOIL, "soil")
    for radius in (PLANTER_RADIUS - .370, PLANTER_RADIUS + .310):
        for j in range(0, 36, 2):
            a, b = Vector(point(theta[j], radius)), Vector(point(theta[j + 2], radius))
            tangent = (b - a).normalized()
            x, y = (a + b) / 2
            edging.chamfered_box((x, y, PAD + .310), ((b - a).length - .010, .130, .095),
                                 tuple(tangent), rng.choice(("stone_a", "stone_b", "cap")), .005)
            if j == 0 or j == 34:
                for course in range(2):
                    height = PAD + .063 + course * .123
                    retaining.chamfered_box((x, y, height), ((b - a).length - .012, .175, .116),
                                            tuple(tangent), "stone_c", .004)
    for outer in (True, False):
        radius = PLANTER_RADIUS + (.35 if outer else -.45)
        for j in range(0, 36, 3):
            a, b = Vector(point(theta[j], radius)), Vector(point(theta[j + 3], radius))
            t = (b - a).normalized()
            x, y = (a + b) / 2
            for course in range(2):
                retaining.chamfered_box((x, y, PAD + .069 + .116 * course),
                                        ((b - a).length - .014, .045, .110), tuple(t),
                                        rng.choice(("stone_a", "stone_b", "stone_c")), .004)

    build.emit("pavilion.planter.wall", "亭台 · 低弧花池砌体", "亭台", retaining, "photo_estimated", ["G-LAKE-FRONT"])
    build.emit("pavilion.planter.cap", "亭台 · 弧花池分块压顶", "亭台", edging, "photo_estimated", ["G-LAKE-FRONT"])
    soil = build.emit("pavilion.planter.soil", "亭台 · 弧池栽植土床", "亭台", soil_mesh, "inferred", ["G-LAKE-FRONT"])
    build.probe(soil, point(radians(72), PLANTER_RADIUS), PLANTER_SOIL, "planter_soil")
    build.planter_arc = {
        "centerline_xy_m": arc(PLANTER_RADIUS), "soil_top_m": PLANTER_SOIL,
        "bed_width_m": .61, "wall_top_m": PAD + .3575,
    }

    rest = Mesh()
    theta_bench = radians(54)
    center = point(theta_bench, PLANTER_RADIUS - .97)
    tangent = (-sin(theta_bench), cos(theta_bench))
    bench_dimensions(rest, center, tangent, PAD, 1.66, -1)
    obj = build.emit("pavilion.rest_bench", "亭台 · 花池内侧独立座凳", "亭台", rest,
                     "photo_estimated", ["G-LAKE-FRONT"], elements=1)
    build.probe(obj, center, PAD + .458, "bench_seat")


def roof_point(side, radial, across, lift=0.0):
    radial = max(.018, radial)
    limit = max(.05, EAVE_HALF_SPAN * radial)
    corner = min(1.04, abs(across) / limit)
    q = EAVE_HALF_SPAN * radial + .105 * (1 - corner**2) * radial**4
    z = EAVE + 1.85 * max(0.0, 1 - radial)**1.74 + .43 * corner**3.8 * min(1.0, radial)**3.7
    z -= .063 * max(0.0, radial - 1.0)
    angle = side * pi / 2
    return local(across * cos(angle) + q * sin(angle), across * sin(angle) - q * cos(angle), z + lift)


def patch_faces(rows, columns):
    return [(i * columns + j, (i + 1) * columns + j,
             (i + 1) * columns + j + 1, i * columns + j + 1)
            for i in range(rows - 1) for j in range(columns - 1)]


def panels(build):
    shell = Mesh()
    hip_ridges = Mesh()
    sockets = Mesh()
    for side in range(4):
        rows = 28
        columns = 19
        for layer, mat in ((-.199, "timber_dark"), (-.017, "glaze_base")):
            points = []
            for i in range(rows):
                r = .035 + .965 * i / (rows - 1)
                for j in range(columns):
                    across = r * EAVE_HALF_SPAN * (-1 + 2 * j / (columns - 1))
                    points.append(roof_point(side, r, across, layer))
            shell.solid_plate(points, patch_faces(rows, columns), .062, mat)

        rng = Random(5130 + side)
        glaze = Mesh()
        pitch = .192
        count = 0
        for k in range(-12, 13):
            for ku in range(2):
                across = (k + .50 * ku) * pitch
                cover = ku == 0
                width = .061 * rng.uniform(.90, 1.04) if cover else .076 * rng.uniform(.94, 1.06)
                threshold = max(.092, (abs(across) + width + .075) / EAVE_HALF_SPAN)
                if threshold >= .992:
                    continue
                start = 1.0
                while start > threshold + .006:
                    run = rng.uniform(.089, .116)
                    top = max(threshold, start - run)
                    end = start + (.005 if start == 1 else .022)
                    if end - top < .028:
                        break
                    surface = []
                    for i in range(5):
                        t = i / 4
                        rr = top + (end - top) * t
                        lap = .014 * t**3
                        for j in range(7):
                            lateral = (j - 3) / 3
                            arch = cos(lateral * pi / 2)
                            relief = (.027 + .052 * arch) if cover else (.019 - .016 * arch)
                            surface.append(roof_point(side, rr, across + width * lateral, lap + relief))
                    variant = rng.choices(("glaze_0", "glaze_1", "glaze_2", "glaze_3"), (.14, .43, .34, .09))[0]
                    glaze.solid_plate(surface, patch_faces(5, 7), .022 if cover else .016, variant)
                    if cover and start == 1.0:
                        a = roof_point(side, .989, across, .030)
                        b = roof_point(side, 1.027, across, .038)
                        sockets.tube([a, b], [.038, .036], variant, 10)
                    start -= run
                    count += 1
        build.emit(f"pavilion.roof.tiles.{side + 1}", f"亭屋面 · 第 {side + 1} 坡实体仰瓦和筒瓦", "亭身", glaze,
                   "photo_estimated", ["G-LAKE-FRONT"], elements=count,
                   description="每块瓦由顺坡重叠的闭合实体网格构成。")

        stations = [.035 + .991 * i / 27 for i in range(28)]
        ridge = [roof_point(side, r, EAVE_HALF_SPAN * r, .077 + .03 * r**3) for r in stations]
        tip = roof_point(side, 1.040, EAVE_HALF_SPAN * 1.04, .177)
        tip_up = (tip[0] + .026 * (tip[0] - PAVILION_XY[0]), tip[1] + .026 * (tip[1] - PAVILION_XY[1]), tip[2] + .086)
        hip_ridges.tube([*ridge, tip, tip_up], [.071 - .023 * r for r in stations] + [.036, .019], "glaze_2", 10)
        for i in range(2, len(stations) - 2, 2):
            rr = stations[i]
            a = roof_point(side, rr - .007, EAVE_HALF_SPAN * (rr - .007), .088)
            b = roof_point(side, rr + .015, EAVE_HALF_SPAN * (rr + .015), .088)
            hip_ridges.tube([a, b], [.075 - .022 * rr, .071 - .022 * rr], "glaze_1", 10)

    apex = EAVE + 1.85
    profile = [(apex - .23, .124), (apex - .16, .156), (apex - .10, .145), (apex - .07, .108),
               (apex + .019, .074), (apex + .094, .056), (apex + .143, .077),
               (apex + .196, .086), (apex + .217, .073)]
    hip_ridges.lathe(PAVILION_XY, profile, "glaze_2", 16)
    build.emit("pavilion.roof.structural_shell", "亭屋面 · 折举青灰垫层和木下皮", "亭身", shell,
               "inferred", ["G-LAKE-FRONT"], elements=8)
    build.emit("pavilion.roof.drip_ends", "亭屋面 · 口滴与筒瓦封头", "亭身", sockets,
               "photo_estimated", ["G-LAKE-FRONT"])
    obj = build.emit("pavilion.roof.hips_finial", "亭屋面 · 翘角四垄斜脊与中央脊饰", "亭身", hip_ridges,
                     "photo_estimated", ["G-LAKE-FRONT"], elements=5)
    build.probe(obj, PAVILION_XY, profile[-1][0], "roof_finial")


def carpentry(build):
    timber = Mesh()
    tucked_seat = Mesh()
    heading = (cos(PAVILION_YAW), sin(PAVILION_YAW))
    zfloor = PAD + .171
    beam_z = EAVE - .322
    for i, (u, v) in enumerate(((-1.63, -1.63), (1.63, -1.63), (1.63, 1.63), (-1.63, 1.63)), 1):
        x, y, _ = local(u, v, zfloor)
        post = Mesh()
        post.chamfered_box((x, y, zfloor + .043), (.36, .36, .092), heading, "plinth", .022)
        post.lathe((x, y), [(zfloor + .078, .191), (zfloor + .108, .193), (zfloor + .145, .166),
                            (zfloor + .191, .136), (zfloor + .228, .133)], "plinth", 12)
        post.lathe((x, y), [(zfloor + .218, .133), (zfloor + .27, .126), (zfloor + .322, .113),
                            (beam_z - .088, .103), (beam_z, .111)], "timber", 16)
        post.lathe((x, y), [(beam_z - .14, .105), (beam_z - .085, .145), (beam_z + .026, .145)], "timber_dark", 12)
        obj = build.emit(f"pavilion.post.{i:02}", f"亭柱 {i} · 朱棕圆柱与石鼓础", "亭身", post,
                         "photo_estimated", ["G-LAKE-FRONT"])
        build.probe(obj, (x, y), beam_z + .026, "post_head")
        build.support(obj, (x, y), zfloor - .003, zfloor, "pavilion_plinth")

    for side in range(4):
        angle = PAVILION_YAW + side * pi / 2
        t = (cos(angle), sin(angle))
        tx, ty = t
        cx, cy = -ty, tx
        a = (PAVILION_XY[0] - cx * 1.64, PAVILION_XY[1] - cy * 1.64)
        timber.chamfered_box((*a, beam_z + .012), (3.61, .195, .232), t, "timber_dark", .010)
        timber.chamfered_box((*a, beam_z + .190), (3.71, .143, .092), t, "timber", .006)
        for edge in (-1, 1):
            lo = (a[0] + tx * 1.56 * edge, a[1] + ty * 1.56 * edge, beam_z - .385)
            up = (a[0] + tx * 1.05 * edge, a[1] + ty * 1.05 * edge, beam_z - .082)
            timber.tube([lo, up], [.069, .053], "timber_dark", 8)
        for j in range(-8, 9):
            across = j * .246
            start = roof_point(side, .48, across * .47, -.29)
            mid = roof_point(side, .74, across * .78, -.253)
            end = roof_point(side, .991, across, -.208)
            timber.tube([start, mid, end], [.045, .042, .037], "timber", 8)
        eaves = [roof_point(side, .980, EAVE_HALF_SPAN * (-.984 + j * .123), -.166) for j in range(17)]
        timber.tube(eaves, [.045] * 17, "timber_dark", 8)
        if side == 0:
            continue
        bench_dimensions(tucked_seat, a, t, zfloor, 2.75, -1, has_back=False)
        timber.chamfered_box((*a, zfloor + .668), (2.84, .085, .077), t, "timber", .013)
        for dist in (-1.10, 0.0, 1.10):
            x, y = a[0] + tx * dist, a[1] + ty * dist
            timber.chamfered_box((x, y, zfloor + .533), (.064, .068, .239), t, "timber_dark", .005)

    build.emit("pavilion.carpentry", "亭身 · 檐板、枋、斜托、椽和连座靠栏", "亭身", timber,
               "photo_estimated", ["G-LAKE-FRONT"], elements=4)
    build.emit("pavilion.inner_seats", "亭身 · 三侧实座与石脚", "亭身", tucked_seat,
               "photo_estimated", ["G-LAKE-FRONT"], elements=3)


def build_pavilion(build):
    terrace(build)
    planter_ring(build)
    carpentry(build)
    panels(build)

"""501: four separate elevations, roof, entrance and ground contact."""

from dataclasses import dataclass
from math import ceil, cos, pi, sin, sqrt

from mathutils import Vector

from geometry_501 import (
    BACK, CENTRE, D, EAVE, L, RIDGE, TOP, X0, X1, Y0, Y1, Z,
    Mesh, Side, SOURCE_SHELL, SOURCE_SITE, THICK, anchor, box,
    contact, opening_checks, world,
)


SIDES = {"N": Side("N", Y1), "S": Side("S", Y0), "E": Side("E", X1), "W": Side("W", X0)}
BAYS = [2.62, 6.01, 9.40, 12.79, 16.18, CENTRE, 22.96, 26.35, 29.74, 33.13, 36.52]
SOUTH_BAYS = [2.73, 6.12, 9.53, 12.91, 16.14, 19.57, 23.05, 26.45, 29.93, 33.19, 36.56]
STAIR_WIDTH = 3.0
ENTRY_FRONT = Y1 + 1.10
ENTRY_TOE = ENTRY_FRONT + 1.78


@dataclass(frozen=True)
class Opening:
    key: str
    center: float
    width: float
    sill: float
    head: float
    rise: float = 0.0
    gallery: bool = False

    @property
    def ends(self):
        return self.center - self.width / 2, self.center + self.width / 2

    def head_at(self, x):
        if not self.rise:
            return self.head
        radius = self.width**2 / (8 * self.rise) + self.rise / 2
        return self.head - radius + sqrt(max(0.0, radius**2 - (x - self.center)**2))

    def top_curve(self, num=18):
        start, end = self.ends
        return [(start + (end-start)*i/num, self.head_at(start + (end-start)*i/num))
                for i in range(num+1)]


def running_bond(mesh, side, low, high, z0, z1, cuts):
    pitch, row_h = .245, .073
    for row in range(ceil((z1-z0)/row_h)):
        a = z0 + row * row_h + .003
        b = min(z1 - .003, a + row_h - .006)
        segments = [(low, high)]
        for cut in cuts:
            left, right = cut.ends
            border = .122
            if b <= cut.sill or a >= cut.head + border:
                continue
            if cut.rise and a > cut.head - cut.rise + border:
                radius = cut.width**2/(8*cut.rise) + cut.rise/2
                relative_z = a - border - (cut.head - radius)
                half = sqrt(max(0, radius**2 - relative_z**2))
                left,right = cut.center-half,cut.center+half
            segments = [pair for x, y in segments for pair in (
                (x, min(y, left - .025)), (max(x, right + .025), y))
                        if pair[1] - pair[0] > .008]
        for x, y in segments:
            start = low - pitch + .5 * (row % 2) * pitch
            for col in range(int((x-start)/pitch), ceil((y-start)/pitch)):
                x0 = max(x + .001, start + col * pitch + .004)
                x1 = min(y - .001, start + (col + 1) * pitch - .004)
                if x1 - x0 > .008:
                    side.box(mesh, x0, x1, -.004, .013 + .001 * ((row + col) % 3), a, b, "brick")


def ring(side, mesh, cut, bands, d0, d1, material):
    profile = cut.top_curve()
    for a, b in zip(profile, profile[1:]):
        u0, za = a
        u1, zb = b
        poly = [(u0, za), (u1, zb), (u1, zb + bands), (u0, za + bands)]
        if bands > 0 and material == "brick_trim":
            inset = min(.005, (u1-u0)/8)
            for k in (0,3):
                poly[k] = (poly[k][0]+inset,poly[k][1])
            for k in (1,2):
                poly[k] = (poly[k][0]-inset,poly[k][1])
        side.panel(mesh, poly, d0, d1, material)


def exterior_window(side, cut, level):
    left, right = cut.ends
    spring = min(cut.head_at(left), cut.head_at(right))
    pieces = Mesh()
    side.box(pieces, left-.115, right+.115, -.29, .11, cut.sill-.085, cut.sill, "stone")
    side.box(pieces, left-.087, right+.087, -.36, .065, cut.sill-.134, cut.sill-.085, "stone")
    side.box(pieces, left, right, -.23, -.145, cut.sill, cut.sill+.065, "wood")
    for a, b in ((left, left+.067), (right-.067, right)):
        side.box(pieces, a, b, -.23, -.143, cut.sill+.06, spring, "wood")
    ring(side, pieces, cut, -.065, -.23, -.143, "wood")
    center = cut.center
    for x in (center-cut.width/4, center, center+cut.width/4):
        size = .030 if x == center else .019
        side.box(pieces, x-size, x+size, -.227, -.154, cut.sill+.066,
                 min(cut.head_at(x-size), cut.head_at(x+size))-.065, "wood")
    for fraction in (.38, .72):
        height = cut.sill + (spring-cut.sill)*fraction
        side.box(pieces, left+.067, right-.067, -.226, -.153, height-.018, height+.018, "wood")
    if cut.rise:
        ring(side, pieces, cut, .127, -.019, .051, "brick_trim")
        for x in (left, right):
            side.box(pieces, x-.03, x+.03, -.015, .043, spring-.091, spring+.016, "stone")
    else:
        side.box(pieces, left-.055, right+.055, -.02, .067, cut.head, cut.head+.102, "brick_trim")
    pieces.object(cut.key + "-joinery", "木框扇、窗槛与券楣 · " + cut.key,
                  "window", "shell")
    glass = Mesh()
    top = [(x, z-.067) for x, z in cut.top_curve() if left+.064 < x < right-.064]
    poly = [(left+.055, cut.sill+.048), (right-.055, cut.sill+.048),
            (right-.055, cut.head_at(right-.055)-.055), *reversed(top),
            (left+.055, cut.head_at(left+.055)-.055)]
    side.panel(glass, poly, -.194, -.180, "window_glass")
    glass.object(cut.key + "-glass", "分格玻璃 · " + cut.key, "glazing", "shell")
    if not cut.gallery:
        checks = opening_checks
        checks.append({
            "id": cut.key, "axis": side.code, "level": level,
            "outside": world(side.point(cut.center+.11, .20, (cut.sill+spring)/2)),
            "inside": world(side.point(cut.center+.11, -THICK-.12, (cut.sill+spring)/2)),
        })


def outer_row(side, span, z0, z1, cuts, level):
    a0, a1 = span
    solid, cladding = Mesh(), Mesh()
    cursor = a0
    for cut in cuts:
        left, right = cut.ends
        side.box(solid, cursor, left, -THICK, 0, z0, z1, "brick_mortar")
        side.box(solid, left, right, -THICK, 0, z0, cut.sill, "brick_mortar")
        arch = cut.top_curve()
        profile = arch + [(right, z1), (left, z1)]
        side.panel(solid, profile, -THICK, 0, "brick_mortar")
        if cut.gallery:
            trim = Mesh()
            ring(side, trim, cut, .125, -.016, .082, "brick_trim")
            if cut.sill - z0 > .3:
                side.box(trim, left-.022, right+.022, -.39, .054, cut.sill-.075, cut.sill+.017, "stone")
                side.box(trim, left+.105, right-.105, -.031, .036, z0+.21, cut.sill-.17, "brick")
                side.box(trim, left+.07, right-.07, -.038, .052, z0+.14, z0+.21, "brick_trim")
            trim.object(cut.key + "-arch", "北廊砖券与栏板收头 · " + cut.key,
                        "trim", "shell", walk="obstacle")
            opening_checks.append({
                "id": cut.key, "axis": "N", "level": level,
                "outside": world(side.point(cut.center, .28, cut.sill+.38)),
                "inside": world(side.point(cut.center, -.60, cut.sill+.38)),
            })
        else:
            exterior_window(side, cut, level)
        cursor = right
    side.box(solid, cursor, a1, -THICK, 0, z0, z1, "brick_mortar")
    obj = solid.object(f"wall-{side.code}-{level}", f"{side.code} 承重墙 · {level}",
                       "wall", "shell", walk="obstacle")
    running_bond(cladding, side, a0, a1, z0, z1, cuts)
    cladding.object(f"brick-{side.code}-{level}", f"{side.code} 清水砖 · {level}", "trim", "shell")
    return obj


def build_walls():
    for i, z in enumerate(Z):
        top = TOP[i+1]
        name = f"L{i+1}"
        cuts_n, cuts_s = [], []
        for k, center in enumerate(BAYS):
            is_entry = i == 0 and k == 5
            w = 2.58 if k == 5 else 2.39
            sill = z if is_entry else z + (.86 if i == 0 else .93)
            head = z + (2.77 if k == 5 else 2.64)
            cuts_n.append(Opening(f"N-{name}-{k+1:02}", center, w, sill, head,
                                  .31 if k == 5 else .17, True))
        for k, center in enumerate(SOUTH_BAYS):
            w = 1.76 if k == 5 else (1.31 if k in (0, 10) else 1.56)
            sill = z + (.94 if k != 5 else 1.15)
            head = z + (2.58 if k == 5 else 2.47)
            cuts_s.append(Opening(f"S-{name}-{k+1:02}", center, w, sill,
                                  head, .19 if i == 0 else 0))
        south = outer_row(SIDES["S"], (X0, X1), z, top, cuts_s, name)
        north = outer_row(SIDES["N"], (X0, X1), z, top, cuts_n, name)
        if i == 0:
            anchor(south)
        if i == 2:
            anchor(north, 5)
        for side_code, axes in (("E", (2.41, 5.68, 9.20)), ("W", (2.65, 6.18, 9.44))):
            cuts = [Opening(f"{side_code}-{name}-{k+1:02}", center,
                            1.38 if k < 2 else .91, z + (.95 if k < 2 else 1.23),
                            z + (2.51 if k < 2 else 2.31), .16 if i == 0 and k < 2 else 0)
                    for k, center in enumerate(axes)]
            outer_row(SIDES[side_code], (Y0+THICK, Y1-THICK), z, top, cuts, name)

    # Stepped masonry ties and the square pilasters get separate wall sections.
    for code, side in SIDES.items():
        span = (X0-.04, X1+.04) if code in "NS" else (Y0-.046, Y1+.046)
        cornice = Mesh()
        for z, projection, height in (
            (Z[1]-.157, .071, .075), (Z[1]-.082, .096, .064),
            (Z[2]-.143, .072, .078), (Z[2]-.065, .101, .062),
            (25.325, .08, .072), (25.397, .135, .074),
            (25.471, .194, .075), (25.546, .257, .085),
        ):
            side.box(cornice, *span, -.023, projection, z, z+height, "brick_trim")
        cornice.object("cornice-" + code, f"{code} 退台挑砖与腰线", "trim", "shell")
    for code, bay, width in (("N", BAYS, .49), ("S", SOUTH_BAYS, .38)):
        side = SIDES[code]
        axes = [X0+.22] + [(a+b)/2 for a,b in zip(bay,bay[1:])] + [X1-.22]
        for k, center in enumerate(axes):
            pilaster = Mesh()
            w = width if 0 < k < len(axes)-1 else .43
            for i, floor in enumerate(Z):
                z1 = TOP[i+1]
                side.box(pilaster, center-w/2, center+w/2, -.015, .115, floor+.115, z1-.29, "brick")
                side.box(pilaster, center-w/2-.034, center+w/2+.034, -.018, .158, floor+.065, floor+.115, "brick_trim")
                side.box(pilaster, center-w/2-.052, center+w/2+.052, -.018, .172, floor, floor+.065, "stone")
                side.box(pilaster, center-w/2-.026, center+w/2+.026, -.011, .154, z1-.29, z1-.22, "brick_trim")
                side.box(pilaster, center-w/2-.044, center+w/2+.044, -.012, .178, z1-.22, z1-.151, "brick_trim")
                side.box(pilaster, center-w/2, center+w/2, -.018, .103, z1-.151, z1, "brick")
            pilaster.object(f"pier-{code}-{k+1:02}", f"{code} 整高砖墩 {k+1:02}",
                            "column", "shell", walk="obstacle")


def build_roof():
    x0, x1, y0, y1 = -.11, L+.11, -.10, D+.10
    mx, hx0, hx1 = (y1+y0)/2, 4.55, L-4.55
    corners = [(x0,y0,EAVE), (x1,y0,EAVE), (x1,y1,EAVE), (x0,y1,EAVE)]
    high_e, high_w = (hx1,mx,RIDGE), (hx0,mx,RIDGE)
    vertices = corners + [high_e, high_w]
    slopes = [(0,1,4,5), (1,2,4), (2,3,5,4), (3,0,5)]
    roof = Mesh()
    roof.add(vertices + [(x,y,z-.145) for x,y,z in vertices],
             slopes + [tuple(j+6 for j in reversed(f)) for f in slopes] +
             [(i, i+6, (i+1)%4+6, (i+1)%4) for i in range(4)], "roof_tile")
    shell = roof.object("hip-roof-closed", "四坡瓦屋面实体", "roof", "roof", walk="obstacle")
    anchor(shell, 5)

    def rolled_strip(mesh, a, b, radius, material, up=(0,0,1)):
        start, end = Vector(a), Vector(b)
        longitudinal = (end-start).normalized()
        transverse = longitudinal.cross(Vector(up)).normalized()
        normal = transverse.cross(longitudinal)
        # The cross-section shares a flat base with the roof and a raised half-round cap.
        profile = [radius*(cos(j*pi/7)*transverse + sin(j*pi/7)*normal) for j in range(8)]
        if (profile[1]-profile[0]).cross(profile[2]-profile[1]).dot(longitudinal) < 0:
            profile.reverse()
        mesh.cyclic_sweep((start, end), (profile, profile), material)

    ridge_mesh = Mesh()
    rolled_strip(ridge_mesh, high_w, high_e, .146, "roof_ridge")
    for corner, peak in ((corners[0], high_w),(corners[1], high_e),
                         (corners[2], high_e),(corners[3],high_w)):
        rolled_strip(ridge_mesh, corner, peak, .102, "roof_ridge")
    ridge_mesh.object("ridge-crown-and-hips", "瓦脊与四条斜脊", "roof", "roof")

    for code, index in (("S",0),("E",1),("N",2),("W",3)):
        tiles = Mesh()
        outer = corners[index:index+2] if index < 3 else [corners[3], corners[0]]
        head_a, head_b = ((high_w, high_e), (high_e, high_e),
                          (high_e, high_w), (high_w, high_w))[index]
        a, b, ca, cb = map(Vector, (*outer, head_a, head_b))
        normal = (b-a).cross(ca-a).normalized()
        count = ceil((b-a).length/.175)
        for j in range(count):
            pos = .5 + j
            start = a.lerp(b, pos/count)
            if code in "NS":
                xt = start.x
                vmax = min(1.0, (xt-x0)/(hx0-x0), (x1-xt)/(x1-hx1))
                end = start.lerp(Vector((xt, mx, RIDGE)), vmax)
            else:
                yt = start.y
                vmax = min(1.0, (yt-y0)/(mx-y0), (y1-yt)/(y1-mx))
                end = start.lerp(Vector((ca.x, yt, RIDGE)), vmax)
            raw = end - start
            if raw.length < .12:
                continue
            end -= raw.normalized() * .054
            start -= normal * .013
            end -= normal * .013
            courses = max(1, ceil((end-start).length/.61))
            for band in range(courses):
                # Each closed rib joins the subsequent rib with a small tapered overlap.
                base = start.lerp(end, band/courses)
                cap = start.lerp(end, min(1, (band+1)/courses + .026/courses))
                rolled_strip(tiles, base, cap, .052 if band else .058, "roof_tile", normal)
        tiles.object("tile-courses-" + code, "实体叠瓦 · " + code, "roof", "roof")

    eaves = Mesh()
    for side in (Side("S",Y0),Side("N",Y1)):
        side.box(eaves, x0, x1, .355, .471, EAVE-.19, EAVE-.045, "wood")
        for i in range(68):
            x = .21 + i * (L-.42)/67
            side.box(eaves, x-.039, x+.039, -.16, .431, EAVE-.205, EAVE-.102, "wood")
    for side in (Side("E",X1),Side("W",X0)):
        side.box(eaves, y0, y1, .363, .479, EAVE-.19, EAVE-.045, "wood")
        for i in range(20):
            y = .24 + i * (D-.48)/19
            side.box(eaves, y-.043, y+.043, -.12, .432, EAVE-.201, EAVE-.102, "wood")
    eaves.object("fascia-and-rafter-tails", "四向檐板和实体椽端", "trim", "roof")


def build_site(terrain):
    # Narrow ray-readable reference surfaces match the loaded R19.3 triangles.
    terrain.panel("north", (X0, X1, Y1-.04, Y1+.64), .24)
    terrain.panel("south", (X0, X1, Y0-.69, Y0+.04), .24)
    terrain.panel("east", (X1-.08, X1+.66, Y0-.69, Y1+.64), .24)
    terrain.panel("west", (X0-.66, X0+.08, Y0-.69, Y1+.64), .24)
    terrain.panel("approach-reference", (CENTRE-1.66, CENTRE+1.66, Y1+.64, 16.72), .22)
    for tag, point in [
        ("north-west", (2.72,Y1+.18)), ("north-east", (L-2.72,Y1+.18)),
        ("south-west", (2.80,Y0-.24)), ("south-east", (L-2.8,Y0-.24)),
        ("east-return", (X1+.25, 5.2)), ("west-return", (X0-.23, 5.2)),
        ("entry-slope", (CENTRE, ENTRY_TOE+.20)),
    ]:
        contact(tag, (*point, terrain.z(*point)))

    profile_report = {}
    for code, side in SIDES.items():
        if code in "NS":
            spans = [(X0, X1)] if code == "S" else [(X0, CENTRE-1.29), (CENTRE+1.29, X1)]
        else:
            spans = [(Y0, Y1)]
        for i, (start, end) in enumerate(spans):
            foundation = Mesh()
            segments = ceil((end-start)/.34)
            sample = [start+(end-start)*j/segments for j in range(segments+1)]
            read = [[s, terrain.z(*side.point(s,.10,0)[:2])] for s in sample]
            profile_report[f"{code}-{i+1}"] = read
            low = [(s,z-.16) for s,z in read]
            poly = low + [(end,Z[0]-.075),(start,Z[0]-.075)]
            side.panel(foundation, poly, -THICK-.04, .116, "stone")
            side.box(foundation, start, end, -THICK-.042, .152, Z[0]-.075, Z[0], "stone")
            obj = foundation.object(f"plinth-{code}-{i+1}", f"{code} 实体勒脚 {i+1}",
                                    "foundation", "shell", SOURCE_SITE+SOURCE_SHELL,
                                    walk="obstacle")
            if code == "E":
                anchor(obj, 6)

    # Square return stones close the exposed corners across the two wall faces.
    for label,x,y,sx,sy in (("SW",X0,Y0,-1,-1),("SE",X1,Y0,1,-1),
                             ("NW",X0,Y1,-1,1),("NE",X1,Y1,1,1)):
        x0,x1=sorted((x,x+sx*.116))
        y0,y1=sorted((y,y+sy*.116))
        base=min(terrain.z(x0,y0),terrain.z(x1,y1))-.16
        box("plinth-return-"+label,"勒脚转角石 "+label,"foundation","shell",
            (x0,x1,y0,y1,base,Z[0]-.075),"stone",source=SOURCE_SITE+SOURCE_SHELL)
        x0,x1=sorted((x,x+sx*.152))
        y0,y1=sorted((y,y+sy*.152))
        box("plinth-cap-return-"+label,"勒脚转角压顶 "+label,"foundation","shell",
            (x0,x1,y0,y1,Z[0]-.075,Z[0]),"stone",source=SOURCE_SITE+SOURCE_SHELL)

    cx = CENTRE
    toe = terrain.z(cx, ENTRY_TOE)
    path_size = 1.37
    # The approach receives a thin matching hard finish over the existing grade.
    walk = Mesh()
    row_y = [ENTRY_TOE+.015, ENTRY_TOE+.40, 14.91, 15.52, 16.03, 16.60]
    xs = [cx-path_size, cx, cx+path_size]
    vertices = [(x, y, terrain.z(x,y) + .013) for y in row_y for x in xs]
    for i in range(len(row_y)-1):
        for j in range(2):
            a = i*3+j
            walk.prism([vertices[a],vertices[a+1],vertices[a+4],vertices[a+3]],
                       [(vertices[k][0], vertices[k][1], vertices[k][2]-.057)
                        for k in (a,a+1,a+4,a+3)], "site_paving")
    walk.object("north-access-paving", "北校道至踏步短接铺装", "paving", "entry",
                SOURCE_SITE+SOURCE_SHELL, walk="support")

    stairs, stations = Mesh(), []
    foot_step = (ENTRY_FRONT-ENTRY_TOE)/5
    rise = (Z[0]-toe-.013)/5
    tread_profile=[(ENTRY_TOE,toe+.013)]
    for i in range(5):
        front = ENTRY_TOE+i*foot_step
        back = front+foot_step
        height = toe+.013+(i+1)*rise
        tread_profile.extend(((front,height),(back,height)))
        stations.append(((front+back)/2,height))
    edge0,edge1 = cx-STAIR_WIDTH/2,cx+STAIR_WIDTH/2
    def step_section(x):
        underside=[(y,terrain.z(x,y)-.14) for y in
                   (ENTRY_FRONT,ENTRY_FRONT-.4,ENTRY_FRONT-.9,ENTRY_TOE+.44,ENTRY_TOE)]
        return [(x,y,z) for y,z in tread_profile+underside]
    stairs.prism(step_section(edge0),step_section(edge1),"stone")
    stairs.object("north-entry-monolith-steps", "北门实心石阶与埋入承梁", "steps", "entry",
                  SOURCE_SITE+SOURCE_SHELL, walk="support")
    landing = Mesh()
    top = [(cx-1.29,Y1,Z[0]),(cx+1.29,Y1,Z[0]),
           (cx+1.29,Y1+.16,Z[0]),(cx+1.54,Y1+.25,Z[0]),
           (cx+1.54,ENTRY_FRONT,Z[0]),(cx-1.54,ENTRY_FRONT,Z[0]),
           (cx-1.54,Y1+.25,Z[0]),(cx-1.29,Y1+.16,Z[0])]
    landing.prism([(x,y,terrain.z(x,y)-.14) for x,y,z in top],top,"stone")
    sill = landing.object("north-entry-landing", "北廊实心平台和石门槛", "threshold", "entry",
                          SOURCE_SITE+SOURCE_SHELL, walk="support")
    anchor(sill, len(top)+3)
    contact("entry-threshold", (cx,Y1+.45,Z[0]))

    gate = Mesh()
    # Stone jambs support the curved brick doorway, with a thin transom opening.
    side = SIDES["N"]
    for sign in (-1, 1):
        a = cx+sign*1.29
        side.box(gate, a-.09, a+.09, -.39, .228, Z[0], Z[0]+.206, "stone")
        side.box(gate, a-.061, a+.061, -.12, .163, Z[0]+.206, Z[0]+2.47, "brick_trim")
    side.box(gate, cx-.60, cx+.60, .03, .154, Z[0]+2.82, Z[0]+2.99, "wood")
    gate.object("north-entry-arch-jamb", "北廊正中门柱与门楣牌座", "door", "entry", walk="obstacle")

    # The paired timber leaves have axes at the reveals and are held fully open.
    leaf=Mesh()
    leaf.box(0,1.13,-.035,.035,0,.14,"wood")
    leaf.box(0,.074,-.035,.035,.14,2.28,"wood")
    leaf.box(1.056,1.13,-.035,.035,.14,2.28,"wood")
    leaf.box(.074,1.056,-.035,.035,1.045,1.147,"wood")
    leaf.box(.074,1.056,-.035,.035,2.16,2.28,"wood")
    leaf.box(.075,1.055,-.022,.022,.142,1.045,"wood")
    leaf.box(.075,1.055,-.010,.012,1.147,2.16,"window_glass")
    for at in (.404,.741):
        leaf.box(at-.024,at+.024,-.035,.035,1.147,2.16,"wood")
    leaf.tube((1.00,-.068,1.037),(1.00,-.035,1.037),.017,"metal",12)
    leaf.tube((1.00,-.070,.976),(1.00,-.070,1.087),.013,"metal",12)
    for k,sign in enumerate((-1,1),1):
        pivot=cx+sign*1.174
        result=Mesh()
        result.add_from(leaf,lambda v:(pivot-sign*.034*v[0]+v[1],
                                       Y1-.045-.999*v[0]-sign*.034*v[1], Z[0]+.019+v[2]))
        result.object(f"north-entry-leaf-{k}",f"北门开启木玻璃扇 {k}","door","entry",walk="obstacle")
    points = [(cx,y,terrain.z(cx,y)+.013) for y in reversed(row_y[1:])]
    points += [(cx,y,z) for y,z in stations]
    points += [(cx,ENTRY_FRONT-.25,Z[0]),(cx,Y1+.28,Z[0]),(cx,Y1-.35,Z[0])]
    return points, profile_report


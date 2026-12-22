"""Construct the 389 wall field, real window recesses, entrance portal and roof."""

from math import ceil, cos, pi, radians, sin

from geometry import Geometry
from layout_389 import COURT_PLAN, GROUND, MAIN_ROOF, OUTLINE, RISE, UPPER_PLAN, UPPER_ROOF
from lift_389 import PLAN_LIFT, X0 as LIFT_X0, X1 as LIFT_X1, flank_windows, opening_on_court_edge
from plan_389 import SOURCE_PLAN, WEST_ENTRY_V, WEST_WALL, u, v


COURT_SOURCE = ["SSSE-2023", "SYSU-2023", "GP-REUNION-2024", "GP-PORTAL-PRE2023",
                "ZWC-389-COURT", "SSSE-106-2025"]


def edges(points):
    for n, ((x, y), (xx, yy)) in enumerate(zip(points, points[1:]), 1):
        if y == yy:
            yield n, "x", min(x, xx), max(x, xx), y, 1 if x < xx else -1
        elif x == xx:
            yield n, "y", min(y, yy), max(y, yy), x, 1 if y > yy else -1
        else:
            raise ValueError((x, y, xx, yy))


def inside(x, y, polygon):
    if not polygon:
        return False
    return sum((v > y) != (b > y) and x < u + (a-u)*(y-v)/(b-v)
               for (u, v), (a, b) in zip(polygon, polygon[1:])) % 2 == 1


def slab(outer, holes, low, high):
    """Weld cells across their common edges and keep the exposed perimeter only."""
    rings = (outer, *holes)
    xs = sorted({x for poly in rings for x, _ in poly})
    ys = sorted({y for poly in rings for _, y in poly})
    cells = {(i, j) for i, (a, b) in enumerate(zip(xs, xs[1:]))
             for j, (c, d) in enumerate(zip(ys, ys[1:]))
             if inside((a+b)/2, (c+d)/2, outer) and
             not any(inside((a+b)/2, (c+d)/2, h) for h in holes)}
    vertices, faces, indices = [], [], {}

    def index(i, j, t):
        key = (i, j, t)
        if key not in indices:
            indices[key] = len(vertices)
            vertices.append((xs[i], ys[j], high if t else low))
        return indices[key]

    for i, j in sorted(cells):
        plan = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]
        underside = [index(x, y, 0) for x, y in plan]
        top = [index(x, y, 1) for x, y in plan]
        faces += [tuple(reversed(underside)), tuple(top)]
        for a, neighbor in enumerate(((i, j-1), (i+1, j), (i, j+1), (i-1, j))):
            if neighbor not in cells:
                b = (a + 1) % 4
                faces.append((underside[a], underside[b], top[b], top[a]))
    geom = Geometry()
    geom.push(vertices, faces)
    return geom


class Face:
    def __init__(self, axis, line, direction):
        self.axis, self.line, self.direction = axis, line, direction

    def block(self, geom, a, b, recess, projection, z, top):
        c, d = sorted((self.line + recess*self.direction, self.line + projection*self.direction))
        geom.between(a, b, c, d, z, top, self.axis)

    def xyz(self, t, offset, z):
        n = self.line + self.direction*offset
        return (t, n, z) if self.axis == "x" else (n, t, z)


def architrave(face, rails, a, b, z, top, inner, outer, width=.055, sill=True):
    face.block(rails, a, a+width, inner, outer, z, top)
    face.block(rails, b-width, b, inner, outer, z, top)
    face.block(rails, a+width, b-width, inner, outer, top-width, top)
    if sill:
        face.block(rails, a+width, b-width, inner, outer, z, z+width)


def glazing(face, metal, glass, reveal, opening, wing, deep=False):
    a, b, sill, head = opening
    set_back = -.245 if deep else -.155
    architrave(face, metal, a, b, sill, head, set_back-.072, set_back+.004)
    architrave(face, reveal, a-.041, b+.041, sill-.028, head+.028, -.36, -.016, width=.041)
    n = max(2, round((b-a)/(.98 if wing else .82)))
    width = (b-a-.11)/n
    has_transom = head-sill > 1.60
    if has_transom:
        face.block(metal, a+.055, b-.055, set_back-.07, set_back+.006, head-.30, head-.259)
    for j in range(n):
        left = a+.055+j*width
        right = left+width
        if j:
            face.block(metal, left-.018, left+.020, set_back-.072, set_back+.009, sill+.055, head-.055)
        l, r = left+(.023 if j else .001), right-(.020 if j < n-1 else .001)
        h = head-.302 if has_transom else head-.057
        face.block(glass, l, r, set_back-.039, set_back-.026, sill+.057, h)
        if has_transom:
            face.block(glass, l, r, set_back-.034, set_back-.021, head-.257, head-.056)
        if j % 2 == 0 and width > .48:
            architrave(face, metal, l+.017, r-.014, sill+.077, h-.016, set_back-.018, set_back+.012, width=.024)


def door_portal(face, frame, glass, doors, hardware, a, b, z, court):
    top = z + (2.43 if court else 2.49)
    jamb = -.55 if court else -.16
    architrave(face, frame, a, b, z, top, jamb-.075, jamb+.06, width=.083, sill=False)
    center = (a+b)*.5
    left, right = center-1.40,center+1.40
    for edge in (left, right):
        face.block(frame, edge-.046, edge+.046, jamb-.07, jamb+.058, z+.008, top-.082)
    for l, r in ((a+.086, left-.048), (right+.048, b-.086)):
        face.block(glass, l, r, jamb-.018, jamb-.005, z+.083, top-.088)
        for offset in (0., 1.026):
            face.block(frame, l, r, jamb-.041, jamb+.027, z+.038+offset, z+.080+offset)
    for u, mirror in ((left+.012, 1), (right-.012, -1)):
        angle = radians(82)

        def point(along, side, height):
            return face.xyz(u+mirror*(cos(angle)*along-sin(angle)*side),
                            jamb+sin(angle)*along+cos(angle)*side, z+height)

        def leaf_box(g, p, q, low, high, inset=-.026, outside=.026):
            outline = [point(p, inset, low), point(q, inset, low), point(q, outside, low), point(p, outside, low)]
            signed = sum(l[0]*r[1]-l[1]*r[0] for l, r in zip(outline, outline[1:]+outline[:1]))
            if signed < 0:
                outline.reverse()
            g.prism([v[:2] for v in outline], z+low, z+high)

        for p, q in ((0., .053), (1.17, 1.225)):
            leaf_box(doors, p, q, .033, 2.318)
        for lo, hi in ((.034, .088), (1.045, 1.092), (2.264, 2.318)):
            leaf_box(doors, .053, 1.17, lo, hi)
        for lo, hi in ((.090, 1.042), (1.094, 2.261)):
            leaf_box(glass, .055, 1.168, lo, hi, -.007, .007)
        for side in (-.080, .080):
            hardware.tube(point(1.069, side, .89), point(1.069, side, 1.47), .014, 12)
            for h in (.92, 1.44):
                hardware.tube(point(1.069, 0, h), point(1.069, side, h), .011, 10)
        for h in (.25, 1.17, 2.12):
            hardware.tube(point(.015, 0, h-.036), point(.015, 0, h+.036), .016, 12)


def window_schedule(i, side, a, b, line, z, h, level, on_court, upper, entry=False):
    span = b-a
    if span < 1.5:
        return [], None
    port = (WEST_ENTRY_V-2.61,WEST_ENTRY_V+2.61,z,z+2.43) if entry and level == 1 else None
    if upper:
        if side == "y" or span < 5.:
            return [], port
        count = max(1, round(span/4.7))
        clear = [(a+.33+j*(span-.66)/count+.16, a+.33+(j+1)*(span-.66)/count-.16) for j in range(count)]
        return [(l, r, z+1.33, z+2.34) for l, r in clear], port
    stair_window = None
    if not on_court:
        if side == "x" and line in (v(194),v(325),v(941),v(1077),v(817),v(951)) and 2.5<span<4.5:
            return [(a+.57,b-.58,z+.30,z+min(h-.25,3.20))],port
        if side == "y" and line in (u(503),u(257),u(1486)) and 6.<span<9.:
            stair_window = (a+.57,a+2.35,z+.33,z+min(h-.26,3.19))
            a += 2.90
        span = b-a
    if on_court and i == 1 and span>=20.:
        ends = [a+.32, a+6.15, a+11.91, a+17.72, b-.32]
    elif on_court:
        count = 5 if i in (2, 3, 4) else 4
        ends = [a+.19 + j*(span-.38)/count for j in range(count+1)]
    else:
        pitch = 4.15 if side == "y" else 4.72 if line > 48 else 4.15
        count = max(1, round(span/pitch))
        ends = [a+.17+j*(span-.34)/count for j in range(count+1)]
    full_windows = [stair_window] if stair_window else []
    for index, (l, r) in enumerate(zip(ends, ends[1:])):
        pier = ({1:.51,2:.53,3:.67,4:.53}.get(i,.51) if on_court else .28 if span>7 else .23)
        low = z+(.96 if on_court else .87)
        high = z+min(h-.43, 2.34 if on_court else 2.56)
        if on_court and i == 1 and level < 3:
            low, high = z+(.63 if level == 1 else 1.02), z+2.64
        if on_court and i in (2, 4):
            low, high = z+(.78 if level == 1 else 1.00), z+2.24
        if on_court and i == 3:
            low, high = ((z+.57, z+2.50) if level == 1 else
                         (z+(.59 if level == 2 else .96), z+2.63))
        if not on_court and side == "y" and span < 10.:
            l += .24
            r -= .20
            low, high = z+1.23, z+2.59
        parts = [(l+pier*.5, r-pier*.5)]
        if port:
            left, right = port[:2]
            parts = [(l+pier*.5, min(r-pier*.5, left-.28)), (max(l+pier*.5, right+.28), r-pier*.5)]
        full_windows.extend((ll, rr, low, high) for ll, rr in parts if rr-ll>.62)
    return full_windows, port


def louver(face, fins, brackets, a, b, z, court=False):
    count, pitch = (11, .058) if court else (8, .052)
    front = .531 if court else .451
    rear = .362 if court else .382
    for k in range(count):
        zz = z + k*pitch
        face.block(fins, a, b, rear, front, zz, zz+.023)
    screen_height = (count-1)*pitch+.023
    for i in range(max(2, ceil((b-a)/1.45)+1)):
        u = a+.035+i*(b-a-.07)/(max(2, ceil((b-a)/1.45)+1)-1)
        face.block(brackets, u-.017, u+.017, rear-.033, rear+.004, z-.027, z+screen_height)
        face.block(brackets, u-.041, u+.041, -.015, .026, z+.003, z+.119)
        for low, high in ((.027, .027), (-.225, .050)):
            brackets.tube(face.xyz(u, .012, z+low), face.xyz(u, rear-.02, z+high), .013, 8)


def build_level(rig, level, z):
    height = UPPER_ROOF-z if level == 7 else RISE
    envelope = [("upper", UPPER_PLAN[::-1])] if level == 7 else [("envelope", OUTLINE), ("court", COURT_PLAN[::-1])]
    for zone, field in envelope:
        internal = zone == "court"
        for i, axis, a, b, line, direction in edges(field):
            face = Face(axis, line, direction)
            entry = zone=="envelope" and axis=="y" and line==WEST_WALL and a<WEST_ENTRY_V<b
            plaza_wing = zone=="envelope" and axis=="x" and line==v(864) and direction==1
            in_court = internal or entry or plaza_wing
            style = 3 if entry else 2 if plaza_wing else 2 if internal and axis=="y" else 1 if internal else i
            tag = f"L{level}-{'west-portal' if entry else 'west-plaza-wing' if plaza_wing else f'{zone}-{i:02}'}"
            wall, frames, panes, reveal, piers, hoods, fins, mount, doors, hardware, drains = (Geometry() for _ in range(11))
            openings, port = window_schedule(style, axis, a, b, line, z, height, level, in_court, level==7,entry=entry)
            lift_port = opening_on_court_edge(level,zone,axis,a,b,line,z)
            if lift_port:
                openings = flank_windows(z)
            recess = .38 if in_court else .34
            edge, inner = sorted((line, line-direction*recess))
            openings_in_wall = openings + [cut for cut in (port,lift_port) if cut]
            rig.wall_bands(wall, a, b, edge, inner, z-.09, z+height-.04, openings_in_wall, axis)
            first_north = entry and level==1
            for j, op in enumerate(openings):
                l, r, low, high = op
                glazing(face, frames, panes, reveal, op, in_court, in_court and style==1 and level<3)
                if in_court and style == 3 and level > 1:
                    # Two distinct concrete bands with a recessed narrow light between them.
                    face.block(hoods, l-.079, r+.079, -.064, .258, high-.36, high-.176)
                    face.block(hoods, l-.098, r+.098, -.044, .219, high+.04, high+.66)
                    face.block(hoods, l-.043, r+.043, -.05, .088, low-.034, low+.005)
                else:
                    face.block(hoods, l-.056, r+.056, -.047, .15, low-.045, low+.017)
                if level==7:
                    face.block(hoods, l-.06, r+.06, -.025, .14, high+.08, high+.17)
                elif in_court and style in (1, 2, 4) and not (style == 1 and level == 1):
                    face.block(hoods, l-.084, r+.084, -.046, .201, high+.038, high+.219)
                    louver(face, fins, mount, l-.04, r+.04, high+.280, court=True)
                elif not in_court and high-low < 2.32:
                    face.block(hoods, l-.118, r+.118, -.035, .185, high+.075, high+.218)
                    if i in (9, 13, 15) and j % 2 == 0 and level>1:
                        louver(face, fins, mount, l+.1, r-.1, high+.145)
            for left, right in zip(sorted(openings),sorted(openings)[1:]):
                l, r = left[1], right[0]
                gap = r-l
                if .15 < gap < .9:
                    face.block(piers, l+.025, r-.025, -.023, .162 if in_court else .072, z-.075, z+height-.018)
            if in_court and style in (2, 4):
                drains_at = [op[0]-.15 for op in openings[1::2]]
                for t in drains_at:
                    drains.tube(face.xyz(t, .17, z-.12), face.xyz(t, .17, z+height-.12), .038, 12)
                    for zz in (z+.42, z+2.76):
                        face.block(mount, t-.047, t+.047, -.025, .161, zz, zz+.031)
                        drains.tube(face.xyz(t, .17, zz), face.xyz(t, .17, zz+.03), .049, 12)
                    if level == 1:
                        drains.tube(face.xyz(t,.17,z-.12),face.xyz(t,.27,z-.69),.038,12)
                        drains.tube(face.xyz(t,.27,z-.69),face.xyz(t,.40,z-.88),.038,12)
            if port:
                door_portal(face, frames, panes, doors, hardware, *port[:2], z, first_north)
                a0, b0 = port[:2]
                if first_north:
                    architrave(face, piers, a0-.32, b0+.32, z, z+2.79, -.56, .152, width=.31, sill=False)
                else:
                    architrave(face, piers, a0-.24, b0+.24, z, z+2.69, -.042, .098, width=.224, sill=False)
            if in_court and style == 1 and level in (1, 2):
                # The opposite wing reads as a plaster fascia over lower recessed glazing.
                strips = [(a+.025,LIFT_X0-.017),(LIFT_X1+.017,b-.025)] if lift_port else [(a+.025,b-.025)]
                for l, r in strips:
                    face.block(hoods, l, r, -.025, .27, z+(.24 if level==1 else 2.72), z+(.53 if level==1 else 3.12))
            if b-a>7 and not in_court and level<=6:
                face.block(hoods, a+.03, b-.03, -.019, .05, z+3.31, z+3.39)
            source = [SOURCE_PLAN,*COURT_SOURCE] if in_court else ["ORTHO-289", "AERIAL-389-2024", "SATELLITE-389-2017", "389-DESIGN"]
            if lift_port:
                source.append(PLAN_LIFT)
            state = "photo_estimated" if in_court else "inferred"
            groups = [
                ("wall",wall,"wall","court_masonry" if in_court else "plaster","obstacle"),
                ("window-frames",frames,"window","window","obstacle"),
                ("glazing",panes,"window","pane","obstacle"),
                ("window-reveals",reveal,"window","interior","obstacle"),
                ("piers",piers,"trim","court_masonry" if in_court else "pilaster","obstacle"),
                ("sunhoods",hoods,"trim","stone","obstacle"),
                ("screen-fins",fins,"louver","metal",None),
                ("screen-brackets",mount,"bracket","metal",None),
                ("open-doors",doors,"door","window","obstacle"),
                ("door-pulls",hardware,"door_hardware","steel","obstacle"),
                ("drains",drains,"drain","steel",None),
            ]
            for suffix,g,role,material,walk in groups:
                if g.faces:
                    obj, points = rig.add(f"{tag}-{suffix}",g,role,material,state=state,src=source,walk=walk)
                    if suffix=="wall" and level in (1,4,7) and i in (1,3,9):
                        rig.add_checks(obj, points, [0])


def podium(rig):
    base, coping = Geometry(), Geometry()
    for name, outline in (("outside", OUTLINE), ("court", COURT_PLAN[::-1])):
        for _, axis, a, b, line, sign in edges(outline):
            face = Face(axis, line, sign)
            face.block(base, a, b, -.38, .021, 4.91 if name=="outside" else 7.09, GROUND-.012)
            face.block(coping, a+.012, b-.012, -.089, .044, GROUND-.268, GROUND-.176)
    rig.create("F-plinth",base,"foundation","base",layer=rig.found,walk="obstacle",src=["389-DESIGN"])
    rig.create("F-water-table",coping,"trim","stone",layer=rig.found,walk="obstacle",src=["389-DESIGN"])


def roof(rig):
    deck = slab(OUTLINE, [COURT_PLAN, UPPER_PLAN], MAIN_ROOF-.36, MAIN_ROOF)
    upper = slab(UPPER_PLAN, [], UPPER_ROOF-.26, UPPER_ROOF)
    parapet, caps, taper, cabinets, supports, flues, flash, west_crown = (Geometry() for _ in range(8))
    for outline, top in [(OUTLINE,MAIN_ROOF), (COURT_PLAN[::-1],MAIN_ROOF), (UPPER_PLAN[::-1],UPPER_ROOF)]:
        for i, axis, a, b, line, sign in edges(outline):
            f = Face(axis,line,sign)
            variation = (.25 if axis == "x" and (line > 60. or line < 14.) else .065) if outline is not UPPER_PLAN else .0
            top_line = top + .61 + variation
            entrance_edge = outline is OUTLINE and ((axis=="y" and line==WEST_WALL and a<WEST_ENTRY_V<b)
                                    or (axis=="x" and line==v(864) and sign==1))
            if entrance_edge:
                f.block(west_crown,a+.010,b-.010,-.252,-.018,top-.015,top+.83)
                # Open crown slots carry a continuous top band visible in the archival entrance photo.
                f.block(west_crown,a+.010,b-.010,-.252,-.018,top+1.42,top+1.81)
                n=max(2,round((b-a)/3.9))
                for k in range(n+1):
                    p=a+.17+(b-a-.34)*k/n
                    f.block(west_crown,p-.14,p+.14,-.254,-.018,top+.828,top+1.421)
                top_line=top+1.81
            else:
                f.block(parapet,a+.015,b-.015,-.252,-.018,top-.015,top_line)
            f.block(caps,a+.015,b-.015,-.303,.029,top_line,top_line+.067)
            f.block(flash,a+.024,b-.024,-.49,-.259,top+.003,top+.037)
    for x, y, z in [(45.1, 15.6, MAIN_ROOF), (67.3, 50.8, MAIN_ROOF), (16.4, 13.9, MAIN_ROOF),
                    (51.1, 60.6, MAIN_ROOF), (32.7, 59.9, UPPER_ROOF)]:
        for dx in (-.72,.72):
            taper.chamfer_box(x+dx-.16,x+dx+.16,y-.58,y+.58,z,z+.16,corner=.034)
            supports.box(x+dx-.091,x+dx+.091,y-.48,y+.48,z+.158,z+.292)
            for dy in (-.39,.39):
                supports.tube((x+dx,y+dy,z+.283),(x+dx,y+dy,z+.329),.043,12)
        cabinets.chamfer_box(x-.92,x+.92,y-.60,y+.60,z+.293,z+.97,corner=.04)
        for j in range(9):
            cabinets.box(x-.72,x+.72,y-.624,y-.602,z+.40+j*.049,z+.418+j*.049)
        fan_x=x+.31
        for j in range(12):
            ang=2*pi*j/12
            cabinets.tube((fan_x,y,z+.985),(fan_x+.31*cos(ang),y+.31*sin(ang),z+.985),.010,8)
        for dia in (.308,.264):
            locations=[(fan_x+dia*cos(2*pi*i/24),y+dia*sin(2*pi*i/24),z+.985) for i in range(24)]
            for a,b in zip(locations,locations[1:]+locations[:1]):
                cabinets.tube(a,b,.008,8)
        flues.tube((x-.56,y+.52,z+.57),(x-.56,y+.86,z+.57),.083,16)
        flues.tube((x-.56,y+.86,z+.57),(x-.56,y+.86,z+.21),.083,16)
        supports.box(x-.69,x-.43,y+.72,y+1.0,z,z+.215)
    for x,y in [(42.0,63.00),(67.42,61.0),(60.72,21.89),(26.94,24.29),(32.0,45.6)]:
        z=MAIN_ROOF
        flues.chamfer_box(x-.32,x+.32,y-.32,y+.32,z,z+.114,corner=.04)
        flues.tube((x,y,z+.113),(x,y,z+.67),.115,18)
        flues.tube((x,y,z+.68),(x,y,z+.736),.174,18,rad_top=.091)
        for dx in (-.064,.064):
            flues.tube((x+dx,y,z+.648),(x+dx,y,z+.696),.010,8)
    headhouses, housing_caps, walkway = (Geometry() for _ in range(3))
    for x0,x1,y0,y1,top in ((46.58,50.15,61.12,63.95,1.72),
                             (3.08,6.24,6.23,9.88,1.62),
                             (68.65,72.22,14.78,18.42,1.63),
                             (58.96,66.42,18.21,22.48,1.21),
                             (11.76,17.05,15.12,19.47,1.39)):
        headhouses.box(x0,x1,y0,y1,MAIN_ROOF-.011,MAIN_ROOF+top)
        housing_caps.box(x0-.081,x1+.081,y0-.081,y1+.081,MAIN_ROOF+top-.012,MAIN_ROOF+top+.117)
    walkway.box(28.74,32.18,26.72,43.10,MAIN_ROOF-.014,MAIN_ROOF+.42)
    for x in (28.78,32.13):
        walkway.box(x-.051,x+.051,26.76,43.04,MAIN_ROOF+.411,MAIN_ROOF+.60)
    for y in (29.5,35.4,41.3):
        walkway.box(28.82,32.11,y-.022,y+.022,MAIN_ROOF+.417,MAIN_ROOF+.437)
    components = [
        ("west-crown",west_crown,"roof_trim","court_masonry"), ("headhouses",headhouses,"wall","court_masonry"), ("house-caps",housing_caps,"roof","roof"),
        ("west-walkway-cap",walkway,"roof","metal"),
        ("deck", deck, "roof", "roof"), ("upper-deck",upper,"roof","roof"),
        ("parapets",parapet,"wall","plaster"), ("copings",caps,"roof_trim","stone"),
        ("upstands",flash,"roof_trim","steel"), ("plant-plinths",taper,"foundation","base"),
        ("air-units",cabinets,"equipment","steel"), ("duct-supports",supports,"bracket","metal"),
        ("roof-flues",flues,"equipment","steel"),
    ]
    for key, geom, role, material in components:
        obj, points = rig.add(f"R-{key}", geom, role, material, layer=rig.roof,
                              src=["ORTHO-289", "SATELLITE-389-2017", "AERIAL-389-2024", "389-DESIGN"], state="inferred")
        if key in ("deck","upper-deck"):
            rig.add_checks(obj, points, [0])

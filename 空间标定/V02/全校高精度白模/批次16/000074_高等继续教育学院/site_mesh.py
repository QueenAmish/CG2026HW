"""Rebuild the adjustable terrain patch, court, and path from Yuandong Road."""
import math

from exterior import CHINESE_FONT, COURT_LEVEL, COURT_WING_GATES, PORTAL_Y, WEST_APRON_LEVEL, emit
from geometry import DISPLAY_Z_OFFSET, Mesh, ORIGINAL_PLAN, ORIGINAL_TERRAIN, OUTLINE, Z, lerp, text_mesh

SITE_SOURCES = (ORIGINAL_TERRAIN, "ENTRY104", "AIR104-21", "AIR104-24", "SET104")
ROAD_APPROACH = [
    (-25.32, .65), (-19.18, 2.70), (-12.40, 6.00), (-8.30, 10.50),
    (-7.45, 15.35), (-6.48, 19.21), (-4.68, 20.28), (-3.48,PORTAL_Y),
]


def blend(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2*t)


def apron_fraction(x, y):
    outside_centre = min(blend((y - 12.10)/2.6),blend((34.00-y)/2.6))
    east_end = 34.77 + 3.68*outside_centre
    east_plateau = min(blend((x - 6.65) / .98), blend((east_end - x) / 3.38))
    east_width = min(blend((y - 10.51) / 1.0), blend((35.69 - y) / 1.02))
    west_plateau = min(blend((x + 26.00) / 14.0), blend((1.65 - x) / 1.15))
    west_width = min(blend((y + 1.25) / 14.88), blend((45.20 - y) / 10.3))
    return east_plateau * east_width, west_plateau * west_width


def under_building(x, y):
    inside=False
    for a,c in zip(OUTLINE, OUTLINE[1:]+OUTLINE[:1]):
        if (a[1]>y)!=(c[1]>y) and x < a[0]+(y-a[1])*(c[0]-a[0])/(c[1]-a[1]):
            inside=not inside
    return inside


def approach_grade(b):
    segments=[]
    length=0.
    for a,c in zip(ROAD_APPROACH,ROAD_APPROACH[1:]):
        dx,dy = c[0]-a[0],c[1]-a[1]
        run=math.hypot(dx,dy)
        segments.append((a,dx,dy,run,length))
        length+=run
    baseline=b.ground(*ROAD_APPROACH[0])

    def graded(x,y,z):
        best=math.inf
        station=0.
        for a,dx,dy,run,start in segments:
            t=max(0.,min(1.,((x-a[0])*dx+(y-a[1])*dy)/(run*run)))
            distance=math.hypot(x-a[0]-t*dx,y-a[1]-t*dy)
            if distance<best:
                best=distance
                station=start+t*run
        selected=lerp(baseline,WEST_APRON_LEVEL,blend((station-1.20)/(length-3.7)))
        strength=blend((5.25-best)/3.40)*blend((x+27.)/1.36)
        return lerp(z,selected,strength)
    return graded


def terrain_patch(b):
    x1, x2, y1, y2, delta = -27.0, 39.0, -16.2, 46.8, .55
    nx, ny = math.ceil((x2 - x1) / delta), math.ceil((y2 - y1) / delta)
    dx, dy = (x2 - x1) / nx, (y2 - y1) / ny
    graded_approach=approach_grade(b)
    verts, faces, materials = [], [], []
    metrics = {"max_cut": 0.0, "max_fill": 0.0, "cut_m3": 0.0, "fill_m3": 0.0}
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x1 + i * dx, y1 + j * dy
            frozen = b.ground(x, y)
            east_weight, west_weight = apron_fraction(x, y)
            base = lerp(frozen, COURT_LEVEL, east_weight)
            z = graded_approach(x,y,lerp(base,WEST_APRON_LEVEL,west_weight))
            if under_building(x,y):
                z=min(z,Z[0]-.255)
            verts.append((x, y, z))
            change = z - frozen
            if change < 0:
                metrics["max_cut"] = min(metrics["max_cut"], change)
                metrics["cut_m3"] += -change * dx * dy
            else:
                metrics["max_fill"] = max(metrics["max_fill"], change)
                metrics["fill_m3"] += change * dx * dy
    for j in range(ny):
        for i in range(nx):
            k = j * (nx+1) + i
            x, y, _ = verts[k]
            paved_east = 7.92 < x < 34.02 and 11.54 < y < 34.61
            paved_west = -12.50 < x < .03 and 10.62 < y < 35.38
            material = "path" if paved_east or paved_west else "field"
            faces += [(k, k+1, k+nx+2), (k, k+nx+2, k+nx+1)]
            materials += [material, material]
    mesh = Mesh()
    mesh.vertices, mesh.faces, mesh.materials = verts, faces, materials
    terrain=emit(b, "SITE-V01-ADJUSTED-TERRAIN", mesh, "site", "inferred", SITE_SOURCES,
                 walk="support", collection="Site")
    for face in terrain.data.polygons:
        face.use_smooth=True
    b.site_details = {
        "cut_fill_sample": {key: round(value, 4) for key, value in metrics.items()},
        "sample_spacing_m": [dx, dy],
        "bounds_building_axes_m": [x1, x2, y1, y2], "court_surface_m": COURT_LEVEL+DISPLAY_Z_OFFSET, "west_apron_surface_m":WEST_APRON_LEVEL+DISPLAY_Z_OFFSET,
        "transition": "Longitudinal graded western path with a lateral terrain transition, eastern courtyard and frozen surface at adjustment edges",
    }

    def saved_ground(x, y):
        i = min(nx - 1, max(0, int((x - x1) / dx)))
        j = min(ny - 1, max(0, int((y - y1) / dy)))
        k = j * (nx+1) + i
        u, v = (x - (x1 + i*dx)) / dx, (y - (y1 + j*dy)) / dy
        a, c, f, d = [verts[vv][2] for vv in (k, k+1, k+nx+1, k+nx+2)]
        return a * (1-u) + c*(u-v) + d*v if v < u else a*(1-v) + d*u + f*(v-u)

    b.site_details["sections"] = {}
    for name, start, end in (
        ("west_entry", (-16.5, PORTAL_Y), (2.06, PORTAL_Y)),
        ("east_court", (7.8, PORTAL_Y), (34.3, PORTAL_Y)),
        ("north_court_return", (19.4, 28.5), (19.4, 37.9)),
        ("south_octagonal_return", (12.4, -14.45), (12.4, -8.6)),
    ):
        b.site_details["sections"][name] = [
            [round(x, 3), round(y, 3), round(b.ground(x,y)+DISPLAY_Z_OFFSET, 3), round(saved_ground(x,y)+DISPLAY_Z_OFFSET, 3)]
            for x, y in ((lerp(start[0], end[0], v/24), lerp(start[1], end[1], v/24)) for v in range(25))
        ]
    return saved_ground


def paving(b, terrain):
    plan = []
    for a, c in zip(ROAD_APPROACH, ROAD_APPROACH[1:]):
        n = math.ceil(math.dist(a, c) / .55)
        plan.extend((lerp(a[0], c[0], k/n), lerp(a[1], c[1], k/n)) for k in range(n))
    plan.append(ROAD_APPROACH[-1])
    mesh = Mesh()
    path_heights=[]
    for ind, q in enumerate(plan):
        a, c = plan[max(0, ind - 1)], plan[min(ind + 1, len(plan) - 1)]
        length = math.dist(a, c)
        nx, ny = -(c[1] - a[1]) / length, (c[0] - a[0]) / length
        taper=min(1.,ind/3.,(len(plan)-1-ind)/3.)
        path_heights.append(terrain(*q)+.015*taper)
        for offset in (1.05, 0, -1.05):
            x, y = q[0] + nx * offset, q[1] + ny * offset
            mesh.vertices.append((x, y, terrain(x, y) + taper*(.014 if offset else .015)))
    for i in range(0, len(mesh.vertices) - 3, 3):
        mesh.faces += [(i,i+3,i+4), (i,i+4,i+1), (i+1,i+4,i+5), (i+1,i+5,i+2)]
        mesh.materials += ["path"] * 4
    emit(b, "SITE-WALK-FROM-YUANDONG-ROAD", mesh, "site_path", "inferred", SITE_SOURCES,
         walk="support", collection="Site")
    return [(x,y,z) for (x,y),z in zip(plan,path_heights)]


def stone_seal(b, terrain):
    x, y = -10.1, PORTAL_Y
    base = terrain(x, y)
    direction = (-.522, 0, .853)
    a = (x + .12, y, base + .96)
    top = tuple(a[i] + .145 * direction[i] for i in range(3))
    supports = Mesh().box(x-1.40, x+.78, y-1.29, y+1.29, base-.038, base+.13, "stone")
    rear, front = x-1.11, x+.64
    zr = a[2] - (rear-a[0]) * direction[0] / direction[2]
    zf = a[2] - (front-a[0]) * direction[0] / direction[2]
    supports.extrude([(rear,y-1.02,base+.115), (front,y-1.02,base+.115),
                      (front,y-1.02,zf), (rear,y-1.02,zr)], (0,2.04,0), "stone")
    emit(b, "SITE-STONE-SEAL-SUPPORT", supports, "site_marker_pedestal", sources=("COURT104", "CAMP104"),
         walk="obstacle", collection="Site")
    disk = Mesh().rod(a, top, 1.74, "stone", 78)
    for r in (1.53, 1.26):
        pts = [(top[0] + .853*r*math.sin(th*math.tau/84) - .012,
                y + r*math.cos(th*math.tau/84),
                top[2] + .522*r*math.sin(th*math.tau/84) + .02) for th in range(84)]
        for u, v in zip(pts, pts[1:] + pts[:1]):
            disk.rod(u, v, .019, "reveal", 7)
    emit(b, "SITE-STONE-SEAL-DISK-AND-INLAID-RINGS", disk, "site_marker", sources=("COURT104", "CAMP104"),
         walk="obstacle", collection="Site")
    axes = ((0, -1, 0), (.853, 0, .522), direction)
    for title, dy, size, font, tag in (
        ("中山大学艺术学院", .70, .188, CHINESE_FONT, "CN"),
        ("ART", -.13, .56, None, "ART"),
        ("SUN YAT-SEN UNIVERSITY", -.85, .111, None, "EN"),
    ):
        pos = (top[0] + .853*dy - .013, y, top[2] + .522*dy + .02)
        lettering = text_mesh(title, pos, size, "frame", axes, font=font)
        emit(b, "SITE-STONE-SEAL-LETTERS-" + tag, lettering, "site_lettering",
             sources=("COURT104", "CAMP104"), collection="Site")
    b.contact("seal-foundation-ground", (x - 1.49, y, terrain(x-1.49, y)))


def build_site(b):
    terrain = terrain_patch(b)
    route = paving(b, terrain)
    z = Z[1]
    east_z = Z[0]
    west_steps = Mesh()
    for index in range(3):
        high = z - .15 * (2 - index)
        x = -3.30 + .35 * index
        width = 3.0 + .11 * (2 - index)
        west_steps.box(x, x+.35, PORTAL_Y-width, PORTAL_Y+width, WEST_APRON_LEVEL-.22, high, "stone")
    west_steps.box(-2.25, 0.0, OUTLINE[2][1], OUTLINE[1][1], WEST_APRON_LEVEL-.24, z, "stone")
    emit(b, "SITE-ENTRY-LANDING-AND-THREE-STEPS", west_steps, "site_stair",
         sources=("ENTRY104", "AIR104-21", ORIGINAL_TERRAIN), walk="support", collection="Site", anchor=True)
    east_access = {}
    mouth = (34.24,PORTAL_Y)
    for side, sign, edge_y, gallery_y in (
        ("N",1.,OUTLINE[1][1],35.99),("S",-1.,OUTLINE[2][1],9.61)
    ):
        x=COURT_WING_GATES[side]
        before=edge_y-sign*1.15
        after=edge_y+sign*.18
        points=(mouth, (30.16,(PORTAL_Y+before)/2), (x,before-sign*.78), (x,before-sign*.08))
        wing_route=[(px,py,terrain(px,py)) for px,py in points]
        bed=Mesh()
        sill=[(x-.91,before,terrain(x-.91,before)-.009),
              (x+.91,before,terrain(x+.91,before)-.009),
              (x+.91,after,east_z), (x-.91,after,east_z)]
        bed.extrude(sill,(0,0,-.155),"stone")
        emit(b,f"SITE-EAST-{side}-DOOR-SILL",bed,"site_path","inferred",
             ("AIR104-24","EXAM104","SET104",ORIGINAL_TERRAIN),walk="support",collection="Site")
        b.contact(f"east-{side.lower()}-side-threshold",(x,after,east_z))
        wing_route.extend(((x,before,terrain(x,before)),
                      (x,(before+after)/2,(terrain(x,before)-.009+east_z)/2),
                      (x,after,east_z),(x,gallery_y,east_z)))
        east_access[side]=wing_route
    for j, x in enumerate((-3.12, -2.77, -2.42)):
        b.contact(f"west-entry-step-{j+1}", (x, PORTAL_Y, z-.15*(2-j)))
    for tag, x, y in (("west-low", -.16, 6.0), ("west-high", -.16, 37.3),
                      ("south-octagon", 12.7, -10.62), ("north-corner", 6.00, 43.82),
                      ("east-south-end", 34.17, 6.25), ("east-north-end", 34.17, 38.0)):
        b.contact(tag, (x, y, terrain(x, y)))
    b.contact("east-court-floor-near-central-wall", (9.22, PORTAL_Y, terrain(9.22, PORTAL_Y)))
    for tag,y in (("south",16.05),("north",30.10)):
        b.contact(f"west-{tag}-arcade-pier-near-floor",(-1.19,y,z))
    b.contact("door-threshold", (1.54, PORTAL_Y, z))
    stone_seal(b, terrain)

    trace = Mesh()
    for a, c in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
        trace.rod((*a, east_z + .27), (*c, east_z + .27), .047, "frame", 8)
    reference = emit(b, "V01-FROZEN-FOOTPRINT-TRACE", trace, "reference",
                     "documented", (ORIGINAL_PLAN,), collection="Review")
    reference.hide_render = True

    route.extend([(-3.37, PORTAL_Y, terrain(-3.37,PORTAL_Y)),
                  (-3.12, PORTAL_Y, z-.30), (-2.77, PORTAL_Y, z-.15),
                  (-2.42, PORTAL_Y, z), (-2.06, PORTAL_Y, z), (-1.03, PORTAL_Y,z),
                  (.12, PORTAL_Y, z), (1.52, PORTAL_Y, z), (2.56, PORTAL_Y, z),
                  (4.42, PORTAL_Y, z), (6.28, PORTAL_Y, z)])
    return route, east_access

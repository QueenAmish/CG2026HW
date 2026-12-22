"""The broad north wing, narrow south wing and the four-sided 351 spine."""

from pathlib import Path

import bpy

import basis351 as b
from mesh351 import Frame, Parts, pierced_wall


EDGE_LABELS = (
    "north", "northeast", "north-inner-east", "spine-east-north", "east-pocket-north",
    "east-pocket-tip", "east-pocket-south", "spine-east-south", "south-gallery", "southeast",
    "south", "spine-west-south", "west-pocket-south", "lift-west", "west-pocket-north",
    "spine-west-north", "north-inner-west", "northwest",
)
BAY_EDGES = {0: b.N_DORMS, 2: b.NE_DORMS, 10: b.S_DORMS, 16: b.NW_DORMS}
SIDE_BAYS = {
    1: ((2.28, 1.30), (6.65, 1.62), (11.16, 2.18), (17.91, 1.28)),
    3: ((2.15, 1.16), (6.72, 1.96)),
    4: ((3.48, 2.6), (8.18, 1.1), (12.68, 1.35)),
    5: ((2.82, 2.75), (6.03, 1.39)),
    6: ((3.16, 1.38), (8.54, 1.28), (11.87, 2.68)),
    7: ((2.37, 1.39), (6.06, 1.81), (9.43, 1.44)),
    8: ((2.83, 2.46), (7.83, 2.5), (13.04, 2.50), (18.09, 2.45), (23.29, 2.48), (28.14, 2.5)),
    9: ((2.41, 1.80), (6.12, 1.50)),
    11: ((3.61, 1.36), (8.01, 1.93), (12.12, 1.81), (16.39, 1.63)),
    12: ((3.12, 1.44),),
    13: ((2.58, .84), (5.75, .84)),
    14: ((2.94, 1.25),),
    15: ((2.92, 1.75), (6.47, 1.74)),
    17: ((4.49, 1.16), (7.90, 1.01), (12.38, 1.22), (18.62, .91)),
}


def outline_edge(index, ring=b.OUTLINE):
    count = len(ring)
    a = ring[(index+1) % count]
    last = ring[index]
    previous = ring[(index+2) % count]
    following = ring[(index-1) % count]
    frame = Frame(a, last)
    turn_start = (a[0]-previous[0])*frame.dy - (a[1]-previous[1])*frame.dx
    turn_end = frame.dx*(following[1]-last[1]) - frame.dy*(following[0]-last[0])
    return frame, (1 if turn_start > 0 else -1, -1 if turn_end > 0 else 1)


def station_x(frame, x):
    return (x-frame.origin[0])*frame.dx


def station_y(frame, y):
    return (y-frame.origin[1])*frame.dy


def interval(frame, x0, x1):
    return tuple(sorted((station_x(frame, x0), station_x(frame, x1))))


def window_parts(parts, frame, low, high, sill, head, face=.12, kind="window"):
    """Separate stone stop, frame, moving sash and infill in the actual wall void."""
    width, height = high-low, head-sill
    lining = .062
    left, right = low+lining, high-lining
    bottom, top = sill+lining, head-lining
    fs = Parts()
    for lo, hi in ((low, left), (right, high)):
        fs.box(lo, hi, face, face+.095, sill, head, "aluminum")
    fs.box(left, right, face, face+.092, sill, bottom, "aluminum")
    fs.box(left, right, face, face+.092, top, head, "aluminum")
    panes = 2 if width < 2.30 else 3
    stops = [left + i*(right-left)/panes for i in range(panes+1)]
    vertical = .027 if kind == "window" else .039
    for offset, (start, end) in enumerate(zip(stops, stops[1:])):
        x0, x1 = start+(.0 if offset == 0 else vertical), end-(.0 if offset == panes-1 else vertical)
        track = face+.028+(.018 if offset % 2 else 0)
        if kind == "sliding" and offset == panes-1:
            x0, x1 = left+.035, left+.035+(end-start)-2*vertical
        fs.box(x0, x1, track, track+.019, bottom, top, "glass")
        if offset > 0:
            fs.box(start-vertical, start+vertical, face+.012, face+.087, bottom, top, "aluminum")
    if kind == "window":
        lower = sill + height*.42
        fs.box(left, right, face+.004, face+.041, lower-.022, lower+.025, "aluminum")
        fs.box(low-.048, high+.048, face-.17, face+.16, sill-.064, sill-.003, "white")
    else:
        for sx in stops[1:-1]:
            fs.box(sx+.070, sx+.097, face-.026, face+.011, sill+.85, sill+1.09, "metal")
    parts.join(fs.transformed(frame))


def open_portal(hole, frame, double=True):
    low, high, sill, head = hole
    inside = Parts()
    inside.box(low, low+.072, .07, .27, sill, head, "aluminum")
    inside.box(high-.072, high, .07, .27, sill, head, "aluminum")
    inside.box(low+.072, high-.072, .07, .24, head-.089, head, "aluminum")
    open_width = min(.78,(high-low)/2-.085) if double else min(.92,high-low-.112)
    for sx in ([low+.085, high-.133] if double else [low+.09]):
        inside.box(sx, sx+.043, .255, .255+open_width, sill+.024, head-.104, "glass")
        inside.box(sx-.007, sx+.05, .252, .281, sill+.025, head-.108, "aluminum")
        inside.box(sx-.006, sx+.050, .229+open_width, .255+open_width, sill+.026, head-.106, "aluminum")
        inside.box(sx-.006, sx+.05, .28, .229+open_width, head-.158, head-.105, "aluminum")
        inside.box(sx-.006, sx+.05, .28, .229+open_width, sill+.026, sill+.086, "aluminum")
        for edge in (-.039, .043):
            inside.tube([(sx+edge, .208+open_width, sill+.76),
                         (sx+edge, .208+open_width, sill+1.02)], .013, "metal", 10)
    return inside.transformed(frame)


def bay_openings(index, frame, z, top, bays):
    holes = [(*interval(frame, bay.x0+.135, bay.x1-.135), z+.91, top-.39) for bay in bays]
    if index == 16:
        holes.append((*interval(frame, .95, 3.94), z+.79, top-.41))
    return holes


def ground_openings(index, frame, z, top):
    if index == 1:
        return side_windows(index,z,top,ground=True)
    if index == 9:
        values = [(1.61,5.78,z,z+2.34),(6.11,7.06,z+.015,z+2.22)]
        return [(*sorted((station_y(frame,a),station_y(frame,c))),d,e) for a,c,d,e in values]
    if index == 10:
        windows=[(*interval(frame,x-1.19,x+1.19),z+.74,z+2.13)
                 for x in (26.24,31.36,36.88,42.08,48.45,52.80)]
        return [(*interval(frame,19.94,22.22),z,z+2.42), *windows]
    if index in (0, 2, 16):
        short = {0:(31.6,40.3,46.5,51.8),2:(29.0,36.5,44.0,51.0),16:(8.0,13.3)}
        bays = bay_openings(0,frame,z,top,b.L1_DORMS) if index==0 else []
        return [*bays,*[(*interval(frame,x-1.39,x+1.39),z+1.02,z+2.37) for x in short[index]]]
    if index == 17:
        return [(*sorted((station_y(frame,y0),station_y(frame,y1))),z+.255,z+2.70)
                for y0,y1 in ((39.02,41.12),(42.05,44.23),(45.12,47.24),(53.08,54.28))]
    return side_windows(index, z, top, ground=True)


def side_windows(index, z, top, ground=False):
    holes = []
    for mid, width in SIDE_BAYS.get(index, ()):
        if ground and index in (4, 7, 11, 15):
            width *= .76
        low = .82 if index not in (3, 6, 13, 15, 17) else 1.06
        high = min(top-z-.52, 2.24 if ground else 2.27)
        holes.append((mid-width/2, mid+width/2, z+low, z+high))
    return holes


def balcony_wall(building, level, bay, z, top):
    center = bay.center
    frame = Frame((0, bay.balcony_line), (1, bay.balcony_line))
    door = (center-.10, center+1.22, z+.026, z+2.25)
    window = (bay.x0+.38, center-.22, z+.82, z+2.25)
    holes = [window, door]
    n0, n1 = (-.185, 0) if bay.outside == 1 else (0, .185)
    key = f"{level}/balcony.{bay.wing}.{bay.number:02}"
    walls = pierced_wall(frame, bay.x0, bay.x1, n0, n1, z+.004, top-.225, holes, "blush", "plaster")
    building.mesh(key+".wall", f"{level} {bay.wing}{bay.number} 阳台退入墙", "wall", walls, level=level,
                  sources=("AIR-2021", "DORM-351", "DESIGN-351"), state="photo_estimated", walk="obstacle")
    fit = Parts()
    window_parts(fit, frame, *window, face=n0+.043)
    window_parts(fit, frame, *door, face=n0+.042, kind="sliding")
    building.mesh(key+".glazing", f"{level} {bay.wing}{bay.number} 铝合金推拉门窗", "window", fit, level=level,
                  sources=("DORM-351", "AIR-2021", "DESIGN-351"), walk="obstacle")


def balcony_dividers(building, level, bays, z, top):
    group = bays[0].wing
    outer, inner = sorted((bays[0].facade, bays[0].balcony_line))
    a = Parts()
    for bay in bays[:-1]:
        xx = bay.x1
        a.box(xx-.052, xx+.052, outer+.207, inner-.010, z, top-.38, "ivory")
    building.mesh(f"{level}/balcony.{group}.returns", f"{level} {group} 阳台分隔与回墙", "wall", a, level=level,
                  sources=("AIR-2021", "DESIGN-351"), state="photo_estimated", walk="obstacle")


def wall_finish(index, base):
    if base:
        return "smalltile" if index==17 else "ivory" if index != 13 else "blush"
    return "ivory" if index in (1,3,7,8,9,11,13,15,17) else "blush"


def upper_shell(building):
    for level, z in b.LEVELS.items():
        if level == "B1":
            continue
        top = b.next_level(level)
        for index, label in enumerate(EDGE_LABELS):
            frame, ends = outline_edge(index)
            base = level == "L1"
            bays = b.L1_DORMS if base and index==0 else BAY_EDGES.get(index,()) if not base else ()
            balcony = bool(bays)
            bal_slots=bay_openings(index,frame,z,top,bays) if balcony else []
            holes = (ground_openings(index, frame, z, top) if base else
                     bal_slots if balcony else side_windows(index, z, top))
            strip = pierced_wall(frame, 0, frame.length, 0, b.WALL, z-.017, top-.205,
                                  holes, wall_finish(index, base), "plaster", ends)
            component = f"{level}/shell.{label}"
            building.mesh(component, f"{level} {label} 外墙和实洞", "wall", strip, level=level,
                          sources=("AIR-2021", "LOC-351", "DESIGN-351"), state="photo_estimated", walk="obstacle")

            edge_detail = pierced_wall(frame, 0, frame.length, -.086, .093, top-.227, top+.052,
                                       (), "ivory", "concrete", ends)
            if balcony:
                coping = Parts()
                for p, q, sill, _ in bal_slots:
                    if sill > z+.60:
                        coping.box(p-.009, q+.009, -.016, .325, sill-.045, sill+.024, "white")
                        coping.tube([(p-.028,.072,sill+.142),(q+.028,.072,sill+.142)],.016,"aluminum",10)
                        for a in (p+.11,(p+q)/2,q-.11):
                            coping.cylinder(a,.072,sill+.011,sill+.137,.013,"metal",10)
                            coping.cylinder(a,.072,sill+.018,sill+.044,.026,"metal",10)
                edge_detail.join(coping.transformed(frame))
                for bay in bays:
                    balcony_wall(building, level, bay, z, top)
                balcony_dividers(building, level, bays, z, top)
            frames, portals = Parts(), Parts()
            for hole in holes:
                if hole in bal_slots:
                    continue
                if base and hole[2] < z+.07:
                    portals.join(open_portal(hole,frame,double=hole[1]-hole[0]>1.48))
                else:
                    window_parts(frames,frame,*hole,face=.12)
            if base and index==17:
                bars=Parts()
                for p,q,sill,head in holes:
                    for f in (.08,.195,.31,.425,.54,.655,.77,.885):
                        a=p+(q-p)*f
                        bars.cylinder(a,-.030,sill+.027,head-.027,.0114,"aluminum",10)
                    for h in (sill+.07,(sill+head)/2,head-.068):
                        bars.box(p-.022,q+.022,-.044,-.015,h-.019,h+.019,"aluminum")
                frames.join(bars.transformed(frame))
            if frames.faces:
                building.mesh(component+".window", f"{level} {label} 窗框与玻璃", "window", frames,
                              level=level, state="inferred", sources=("AIR-2021", "DESIGN-351"), walk="obstacle")
            if portals.faces:
                building.mesh(component+".entry", f"{level} 临街门扇和收口", "door", portals, level=level,
                              state="inferred", sources=("SHOP-GROUND-2019", "JOURNEY-2024", "DESIGN-351"), walk="obstacle")
            building.mesh(component+".edge", f"{level} {label} 楼板鼻口与阳台压条", "trim", edge_detail,
                          level=level, state="photo_estimated", sources=("AIR-2021", "DESIGN-351"), walk="obstacle")


def postal_portal(building, frame, holes):
    lo,hi,z,head=holes[0]
    middle=(lo+hi)/2
    left,right=lo+(hi-lo)/3,hi-(hi-lo)/3
    crossbar=z+1.904
    fixtures=Parts()
    absolute_sides=(lo+.058,lo+(hi-lo)/6,lo+(hi-lo)/3,hi-(hi-lo)/3,hi-(hi-lo)/6,hi-.058)
    for a in absolute_sides:
        fixtures.box(a-.023,a+.023,.094,.183,z,head,"aluminum")
    fixtures.box(lo+.012,left,.090,.187,z,z+.064,"metal")
    fixtures.box(right,hi-.012,.090,.187,z,z+.064,"metal")
    fixtures.box(left,right,.060,.217,z-.009,z+.014,"metal")
    fixtures.box(lo+.012,hi-.012,.090,.187,head-.058,head,"metal")
    fixtures.box(lo+.012,hi-.012,.084,.189,crossbar-.025,crossbar+.025,"aluminum")
    for a,c in zip((lo+.059,lo+(hi-lo)/3,hi-(hi-lo)/3),(lo+(hi-lo)/3,hi-(hi-lo)/3,hi-.059)):
        fixtures.box(a+.025,c-.026,.130,.157,crossbar+.025,head-.059,"glass")
    for a,c in zip(absolute_sides,absolute_sides[1:]):
        if a < middle < c:
            continue
        fixtures.box(a+.025,c-.026,.126,.154,z+.066,crossbar-.026,"glass")
        fixtures.box(a+.024,c-.024,.115,.126,z+.913,z+.986,"orange")
    frames = open_portal((left,right,z+.002,crossbar-.025),frame)
    leaf_trim=Parts()
    front_depth=.255+min(.78,(right-left)/2-.085)
    for outer in (left+.085,right-.133):
        leaf_trim.box(outer-.012,outer+.003,.286,front_depth-.032,z+.914,z+.986,"orange")
        leaf_trim.tube([(outer+.035,front_depth-.15,z+.766),(outer+.068,front_depth-.15,z+.79),
                        (outer+.079,front_depth-.15,z+.827),(outer+.079,front_depth-.15,z+1.172),
                        (outer+.069,front_depth-.15,z+1.209),(outer+.035,front_depth-.15,z+1.238)],.0182,"metal",12)
    frames.join(leaf_trim.transformed(frame))
    building.mesh("B1/post.portal", "快递口 · 前坪齐平玻璃双门、三块亮窗和两侧固定扇", "door",
                  fixtures.transformed(frame).join(frames),level="B1",
                  sources=("POST-GROUND-HIST","POST-351","DESIGN-351"),state="photo_estimated",walk="obstacle")

    closed=Parts()
    for a,c in ((left+.045,middle-.009),(middle+.009,right-.045)):
        closed.box(a,c,.132,.156,z+.064,crossbar-.073,"glass")
        closed.box(a,c,.115,.132,z+.913,z+.986,"orange")
        closed.box(a,c,.095,.174,z+.022,z+.063,"aluminum")
        closed.box(a,c,.095,.175,crossbar-.075,crossbar-.042,"aluminum")
    for x in (left+.052,middle-.013,middle+.013,right-.052):
        closed.box(x-.014,x+.014,.093,.174,z+.021,crossbar-.043,"aluminum")
    for x in (middle-.081,middle+.081):
        closed.tube([(x,.126,z+.733),(x,.086,z+.76),(x,.049,z+.798),(x,.049,z+1.154),
                     (x,.086,z+1.196),(x,.126,z+1.219)],.0192,"metal",12)
    vintage=building.mesh("ref/post.2017.closed","聚宝屋旧照所示的闭合玻璃扇及实体拉手", "door",
                          closed.transformed(frame),level="B1",context=True,
                          sources=("POST-GROUND-HIST",),state="photo_estimated")
    vintage.hide_render=True
    vintage.hide_set(True)

    p,q,base,ceiling=holes[1]
    sidemid=(p+q)/2
    frame_parts=Parts()
    for x in (p,q-.05):
        frame_parts.box(x,x+.05,.104,.196,base,ceiling,"aluminum")
    frame_parts.box(p,q,.104,.196,ceiling-.046,ceiling,"aluminum")
    building.mesh("B1/post.utility_frame", "快递口旁 · 金属双门固定框", "door",
                  frame_parts.transformed(frame),level="B1",
                  sources=("POST-GROUND-HIST","DESIGN-351"),state="photo_estimated",walk="obstacle")
    side=Parts()
    side.box(p+.055,sidemid-.010,.113,.178,base+.014,ceiling-.046,"metal")
    side.box(sidemid+.010,q-.055,.113,.177,base+.014,ceiling-.046,"metal")
    for x in (sidemid-.081,sidemid+.081):
        side.tube([(x,.115,base+.757),(x,.080,base+.779),(x,.056,base+.811),(x,.056,base+1.097),
                   (x,.079,base+1.128),(x,.115,base+1.152)],.014,"aluminum",10)
    building.mesh("B1/post.utility_door", "快递口旁 · 独立金属双门、压框与执手", "door",
                  side.transformed(frame),level="B1",
                  sources=("POST-GROUND-HIST","DESIGN-351"),state="photo_estimated",walk="obstacle")


def lower_shell(building):
    z, top = b.LEVELS["B1"], b.LEVELS["L1"]
    for index in range(len(b.BASEMENT)):
        frame, ends = outline_edge(index, b.BASEMENT)
        holes = []
        if abs(frame.origin[0]) < .01 and frame.dy < -.90:
            holes.append((*sorted((station_y(frame,39.85),station_y(frame,44.31))),z,z+2.419))
            holes.append((*sorted((station_y(frame,37.98),station_y(frame,39.33))),z+.198,z+2.01))
        foot = pierced_wall(frame,0,frame.length,0,.333,z-.29,top-.010,holes,
                            "smalltile" if holes else "stone","plaster",ends)
        building.mesh(f"B1/shell.{index:02}", f"下层挡土外墙 {index+1}", "wall", foot, level="B1",
                      sources=("POST-351", "SHOP-351", "WALK-SITE-351"), walk="obstacle")
        if holes:
            postal_portal(building,frame,holes)

    # The visible plinth of the south wing and the retail side continues below L1.
    for index in (0, 1, 2, 7, 8, 9, 10, 11):
        frame, ends = outline_edge(index)
        stations = [(0., frame.length)]
        if index == 0:
            stations = [(0., b.EAST_FACE-b.BASEMENT_EAST)]
        elif index == 2:
            stations = [(b.BASEMENT_EAST-b.EAST_SPINE, frame.length)]
        lo = 13.40 if index in (8, 9, 10) else 12.80
        for s0, s1 in stations:
            solid = pierced_wall(frame, s0, s1, 0, .31, lo, top, (), "stone", "concrete", ends)
            building.mesh(f"site/plinth.{index:02}", f"{EDGE_LABELS[index]} 接地勒脚", "foundation", solid,
                          sources=("WALK-SITE-351", "DESIGN-351"), walk="obstacle")


def piers_and_drains(building):
    z0 = b.LEVELS["L2"] - .16
    for idx, color in ((0,"rose"), (1,"ivory"), (2,"rose"), (5,"blush"), (8,"ivory"),
                       (9,"ivory"), (10,"rose"), (13,"ivory"), (16,"rose"), (17,"ivory")):
        frame, _ = outline_edge(idx)
        rail = Parts()
        points = [(.21,.55), (frame.length-.55,frame.length-.21)]
        if idx in (0, 2, 10, 16):
            for bay in BAY_EDGES[idx][1:]:
                s = station_x(frame, bay.x0)
                if .66 < s < frame.length-.66:
                    points.append((s-.090, s+.090))
        for p, q in points:
            rail.box(p, q, -.11, .016, z0, b.ROOF+.045, color)
        rail.transformed(frame)
        building.mesh(f"shell/verticals.{EDGE_LABELS[idx]}", f"{EDGE_LABELS[idx]} 竖向墙肋和转角边柱", "trim", rail,
                      state="photo_estimated", sources=("AIR-2021", "DESIGN-351"), walk="obstacle")

    for ix, (x, y, direction) in enumerate(((2.0, 58.21, 1), (53.89, 58.21, 1), (52.11, -1.43, -1),
                                            (26.33, 36.51, -1), (35.4, 18.74, -1))):
        pipe = Parts().tube([(x,y-.155*direction,b.ROOF-.21), (x,y-.035*direction,b.ROOF-.34),
                             (x,y,b.ROOF-.48), (x,y,15.12), (x,y+.018*direction,14.89),
                             (x,y+.091*direction,14.74), (x,y+.24*direction,14.67)], .049, "white", 12)
        for z in (16.00, 19.83, 23.78, 27.68, 31.65, 35.60, 39.47):
            pipe.cylinder(x, y, z-.025, z+.025, .057, "metal", 12)
            pipe.bar((x, y-.053*direction, z), (x, y-.225*direction, z), .043,.044,"aluminum")
        building.mesh(f"shell/drain.{ix+1}", "接墙雨水管 · 连续弯口与卡箍", "drain", pipe,
                      sources=("AIR-2021", "DESIGN-351"), walk="obstacle")


def lettering(building, key, phrase, position, direction, size, finish, level, *, context=False,
              sources=("JOURNEY-2024", "SHOP-351", "POST-351", "DESIGN-351"), width_scale=1.0):
    curve = bpy.data.curves.new(key, "FONT")
    curve.body, curve.size, curve.extrude = phrase, size, .011
    path = Path("C:/Windows/Fonts/msyh.ttc")
    if path.is_file():
        curve.font = bpy.data.fonts.load(str(path), check_existing=True)
    curve.align_x = "CENTER"
    temporary = bpy.data.objects.new(key, curve)
    building.lights.objects.link(temporary)
    bpy.context.view_layer.update()
    geometry = temporary.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    x, y, z = position
    formulas = {
        "east": lambda a, c, h: (x+h, y+a, z+c),
        "west": lambda a, c, h: (x-h, y-a, z+c),
        "south": lambda a, c, h: (x+a, y-h, z+c),
    }
    xyz = [formulas[direction](vertex.co.x*width_scale,vertex.co.y,vertex.co.z) for vertex in geometry.vertices]
    faces = [tuple(p.vertices) for p in geometry.polygons]
    temporary.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    bpy.data.objects.remove(temporary, do_unlink=True)
    bpy.data.curves.remove(curve)
    if faces:
        obj=building.mesh(key,phrase,"sign",Parts().add(xyz,faces,finish),level=level,context=context,sources=sources)
        if context:
            obj.hide_render=True
            obj.hide_set(True)


def shopfront(building):
    z=b.LEVELS["L1"]
    fascia=Parts().box(54.94,55.55,-.68,7.163,z+2.38,z+2.992,"dark")
    fascia.box(54.52,55.566,-.68,7.163,z+2.281,z+2.385,"ivory")
    fascia.box(55.477,55.579,-.68,7.163,z+2.327,z+2.384,"dark")
    for i in range(87):
        y=-.639+i*.089
        fascia.box(55.550,55.575,y,y+.063,z+2.389,z+2.981,"dark")
    for y in (.48,1.84,3.10,4.42,5.77,6.77):
        fascia.cylinder(55.21,y,z+2.265,z+2.296,.061,"aluminum",16)
        fascia.cylinder(55.21,y,z+2.258,z+2.265,.048,"light",16)
    jamb=Parts()
    for y0,y1 in ((1.41,1.598),(5.80,6.095)):
        jamb.box(54.98,55.364,y0,y1,z,z+2.305,"dark")
        jamb.box(55.35,55.384,y0+.027,y1-.027,z+1.19,z+1.46,"aluminum")
    building.mesh("L1/entry.shop.soffit", "南窄翼东端 · 实证浅出檐、白色灯顶及深灰竖条招牌底",
                  "canopy",fascia.join(jamb),level="L1",state="photo_estimated",
                  sources=("SHOP-GROUND-2019","SHOP-OSM","SHOP-351","DESIGN-351"),walk="obstacle")
    lettering(building,"L1/shop.letters","顺客隆 MART",(55.586,3.73,z+2.549),"east",.451,"white","L1",
              sources=("SHOP-351","SHOP-2024-PREVIEW","DESIGN-351"),width_scale=1.21)
    logo=building.box("ref/shop.2019.plate","旧照左侧酷铺底板","sign",
                      (55.582,55.621,1.20,3.22,z+2.51,z+2.92),"red",level="L1",context=True,
                      sources=("SHOP-GROUND-2019",),state="photo_estimated")
    logo.hide_render=True
    logo.hide_set(True)
    lettering(building,"ref/shop.2019.mark","酷铺",(55.632,2.21,z+2.59),"east",.386,"orange","L1",
              context=True,sources=("SHOP-GROUND-2019",))
    lettering(building,"ref/shop.2019.letters","CCOOP",(55.586,4.76,z+2.684),"east",.352,"red","L1",
              context=True,sources=("SHOP-GROUND-2019",))
    lettering(building,"ref/shop.2019.name","顺客隆",(55.586,5.16,z+2.483),"east",.167,"red","L1",
              context=True,sources=("SHOP-GROUND-2019",))
    lettering(building,"L1/dorm.letters","351  学生宿舍",(21.08,-1.264,z+2.56),"south",.227,"dark","L1")

    b1=b.LEVELS["B1"]
    postal=Parts().box(-.367,.018,37.78,46.14,b1+2.435,b1+3.23,"dark")
    postal.box(-.373,.015,37.78,46.14,b1+2.391,b1+2.454,"ivory")
    for y0,y1 in ((37.61,37.974),(39.336,39.79)):
        postal.box(-.074,.001,y0,y1,b1+.007,b1+.395,"brick_skirt")
    postal.box(-.074,.001,44.37,46.23,b1+.007,b1+.395,"brick_skirt")
    for y in (39.54,42.12,45.31):
        postal.cylinder(-.201,y,b1+2.390,b1+2.422,.065,"aluminum",16)
        postal.cylinder(-.201,y,b1+2.384,b1+2.390,.050,"light",16)
    building.mesh("B1/post.sign_band","后侧快递 · 贴墙招牌外壳、檐底及砖裙", "canopy",postal,level="B1",
                  sources=("POST-GROUND-HIST","POST-2026","DESIGN-351"),state="photo_estimated",walk="obstacle")
    lettering(building,"B1/post.letters","校园快递服务中心",(-.384,42.202,b1+2.666),"west",.396,"white","B1",
              sources=("POST-2026","DESIGN-351"),width_scale=1.14)
    posters=Parts()
    for y0,y1,top in ((44.55,45.12,b1+2.347),(39.37,39.804,b1+2.327)):
        posters.box(-.053,.004,y0,y1,b1+.488,top,"brick_skirt")
        posters.box(-.059,-.052,y0+.022,y1-.022,b1+.523,top-.033,"white")
        posters.box(-.066,-.059,y0+.024,y1-.023,top-.379,top-.045,"red")
        for n in range(5):
            line=b1+.835+n*.144
            posters.box(-.066,-.058,y0+.06,y1-.048,line,line+.022,"stone")
    building.mesh("B1/post.wall-posters","旧照门框两侧 · 张贴牌、背板和内容区", "sign",posters,level="B1",
                  state="photo_estimated",sources=("POST-GROUND-HIST","DESIGN-351"))
    old=building.box("ref/post.2017.fascia","留档照片对应聚宝屋橙色门头","sign",
                     (-.385,-.367,37.78,46.14,b1+2.435,b1+3.23),"orange",level="B1",context=True,
                     sources=("POST-GROUND-HIST",),state="photo_estimated")
    old.hide_render=True
    old.hide_set(True)
    y0,z0=44.80,b1+2.821
    ring=[(-.326,-.022),(-.310,.107),(-.205,.208),(-.040,.318),(.042,.337),(.141,.287),
          (.301,.161),(.341,.064),(.329,-.090),(.240,-.158),(.114,-.218),(.068,-.306),(.008,-.315),
          (-.039,-.246),(-.219,-.191),(-.304,-.102)]
    badge=Parts().prism([(-.430,y0-a,z0+c) for a,c in reversed(ring)],
                        [(-.461,y0-a,z0+c) for a,c in reversed(ring)],"white")
    for shift in (-.109,.113):
        badge.tube([(-.467,y0+shift+.058,z0+.057),(-.467,y0+shift+.029,z0+.080),
                    (-.467,y0+shift-.009,z0+.087),(-.467,y0+shift-.046,z0+.075)],.020,"orange",8)
    badge.tube([(-.467,y0+.113,z0-.016),(-.467,y0+.058,z0-.081),(-.467,y0,z0-.091),
                (-.467,y0-.063,z0-.083),(-.467,y0-.114,z0-.019)],.026,"orange",10)
    badge.transformed(lambda x,y,z:(x+.048,y,z))
    mark=building.mesh("ref/post.2017.symbol","旧照牌面白色聚宝屋标识", "sign",badge,level="B1",context=True,
                       sources=("POST-GROUND-HIST",),state="photo_estimated")
    mark.hide_render=True
    mark.hide_set(True)
    lettering(building,"ref/post.2017.wordmark","聚宝屋",(-.396,42.93,b1+2.586),"west",.671,"white","B1",
              context=True,sources=("POST-GROUND-HIST",),width_scale=1.59)
    lettering(building,"ref/post.2017.label1","中山大学南校区",(-.396,39.58,b1+2.953),"west",.229,"white","B1",
              context=True,sources=("POST-GROUND-HIST",),width_scale=1.17)
    lettering(building,"ref/post.2017.label2","校园服务站",(-.396,39.50,b1+2.621),"west",.339,"white","B1",
              context=True,sources=("POST-GROUND-HIST",),width_scale=1.18)


def roof(building, triangles):
    deck = Parts().slab(triangles, b.ROOF-.235, b.ROOF, "roof", "concrete")
    building.mesh("roof/deck", "三翼屋面 · 连续板和分段内凹", "roof", deck, level="RF",
                  state="photo_estimated", sources=("AIR-2021", "LOC-351", "DESIGN-351"), walk="support")
    for index, label in enumerate(EDGE_LABELS):
        frame, ends = outline_edge(index)
        wall = pierced_wall(frame, 0, frame.length, -.01, .20, b.ROOF-.015, b.COPING-.088,
                            (), "ivory", "concrete", ends)
        wall.join(pierced_wall(frame, 0, frame.length, -.056, .247, b.COPING-.088, b.COPING,
                               (), "white", "white", ends))
        building.mesh(f"roof/parapet.{label}", f"屋面 {label} 女儿墙与压顶", "roof", wall, level="RF",
                      state="photo_estimated", sources=("AIR-2021", "DESIGN-351"), walk="obstacle")

    for i, (x0, x1, y0, y1) in enumerate(b.SUNKS):
        bottom = Parts().box(x0, x1, y0, y1, b.ROOF-.69, b.ROOF-.53, "roof")
        curb = Parts()
        for lo, hi in ((x0-.21,x0), (x1,x1+.21)):
            curb.box(lo, hi, y0-.20, y1+.20, b.ROOF-.56, b.ROOF+.18, "concrete")
            curb.box(lo-.025, hi+.025, y0-.225, y1+.225, b.ROOF+.18, b.ROOF+.234, "white")
        for lo, hi in ((y0-.19,y0), (y1,y1+.19)):
            curb.box(x0, x1, lo, hi, b.ROOF-.56, b.ROOF+.18, "concrete")
            curb.box(x0+.001, x1-.001, lo-.023, hi+.023, b.ROOF+.18, b.ROOF+.234, "white")
        drain = Parts().box(x1-.36, x1-.12, y0+.12, y0+.36, b.ROOF-.529, b.ROOF-.505, "dark")
        for j in range(5):
            drain.box(x1-.355, x1-.125, y0+.127+j*.048, y0+.144+j*.048,
                      b.ROOF-.503, b.ROOF-.489, "metal")
        building.mesh(f"roof/well.{i+1}.tray", "北翼浅凹屋面底板与收水点", "roof", bottom.join(drain),
                      level="RF", sources=("LOC-351", "AIR-2021", "DESIGN-351"), state="photo_estimated", walk="support")
        building.mesh(f"roof/well.{i+1}.curb", "浅凹屋面四边收口及内返", "roof", curb,
                      level="RF", sources=("LOC-351", "AIR-2021", "DESIGN-351"), state="photo_estimated", walk="obstacle")

    vents = Parts()
    for x,y in ((4.22,50.82),(25.35,51.08),(47.03,51.51),(47.87,51.51),(27.10,41.89),
                (18.82,24.89),(35.30,3.43),(48.55,3.48)):
        vents.box(x-.28, x+.28, y-.25, y+.25, b.ROOF-.015, b.ROOF+.147, "concrete")
        vents.cylinder(x,y,b.ROOF+.133,b.ROOF+1.01,.137,"ivory")
        vents.cylinder(x,y,b.ROOF+.90,b.ROOF+1.045,.204,"aluminum")
        vents.cylinder(x,y,b.ROOF+1.045,b.ROOF+1.09,.198,"metal")
    building.mesh("roof/vent.bases", "支承、通风立管及滴水盖", "equipment", vents, level="RF",
                  sources=("AIR-2021", "DESIGN-351"), walk="obstacle")

    for i,x in enumerate((12.60, 14.29, 31.72, 33.37)):
        y = 53.27 if i < 2 else 52.98
        tanks = Parts()
        for dx in (-.44, .44):
            tanks.box(x+dx-.19, x+dx+.19, y-.57,y+.57,b.ROOF,b.ROOF+.15,"concrete")
            tanks.box(x+dx-.048,x+dx+.048,y-.40,y+.40,b.ROOF+.145,b.ROOF+.72,"aluminum")
        tanks.cylinder(x,y,b.ROOF+.54,b.ROOF+1.93,.585,"metal",20)
        tanks.cylinder(x,y,b.ROOF+1.92,b.ROOF+2.01,.510,"metal",20)
        tanks.tube([(x,y+.53,b.ROOF+.89),(x,y+.73,b.ROOF+.84),(x,y+.81,b.ROOF+.72),
                    (x,y+.81,b.ROOF+.25),(x+.12,y+.85,b.ROOF+.19)], .043,"aluminum",10)
        building.mesh(f"roof/water-tank.{i+1}", "蓄水容器、底托与连管", "equipment", tanks, level="RF",
                      sources=("AIR-2021", "DESIGN-351"), walk="obstacle")


def build(building, preparation):
    lower_shell(building)
    upper_shell(building)
    piers_and_drains(building)
    shopfront(building)
    roof(building, preparation["slabs"]["roof"])

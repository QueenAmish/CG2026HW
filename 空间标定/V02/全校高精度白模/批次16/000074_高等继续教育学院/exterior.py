"""Facade and roof meshes for the 2021 adaptation of Building 104."""
import math

from geometry import (
    ANNEX_TOP, EAST_GALLERY_SOURCES, NORTH_UPPER_OUTLINE, SOUTH_UPPER_EDGE,
    SOUTH_UPPER_OUTLINE, SOUTH_UPPER_RETURN, TERRACE_TOP, WEST_NORTH_FOLDS, WEST_SOUTH_FOLDS,
    Aperture, ENTRY, FACADE, Frame, Mesh, OUTLINE, WALL_TOP, Z, clip_polygon, lerp, text_mesh, wall_surface,
)

SOURCES_INFERRED = ("FRONT104", "AERIAL104", "SET104")
PORTAL_Y = (OUTLINE[2][1] + OUTLINE[1][1]) / 2
COURT_LEVEL = Z[0] - .09
COURT_WING_GATES = {"N":24.30, "S":25.68}
ARCADE_OFFSET = 1.01
CENTRAL_OFFSET = .66
RIBBON_OFFSET = 1.03
RECESS_OFFSET = -.33
CENTER_HALF_WIDTH = 3.12
RIBBON_SOFFIT = 29.54
WEST_PORTAL_X = 0.0
ENTRY_RISE = Z[1] - Z[0]
WEST_APRON_LEVEL = Z[1] - .45
GALLERY_X = (OUTLINE[2][0] + OUTLINE[1][0]) / 2
WEST_AXIS = ((0, -1, 0), (0, 0, 1), (-1, 0, 0))
CHINESE_FONT = "C:/Windows/Fonts/simhei.ttf"


def emit(b, name, mesh, role, state="photo_estimated", sources=ENTRY,
         level=None, walk=None, collection="Exterior", anchor=False):
    return b.piece(name, mesh, role, collection, state, sources, walk=walk,
                   level=level, anchor=anchor)


def emit_west_portal(b, name, mesh, role, state="photo_estimated", sources=ENTRY,
                     level=None, walk=None, collection="Exterior", anchor=False):
    mesh.vertices = [(x, y, z + ENTRY_RISE) for x, y, z in mesh.vertices]
    return emit(b, name, mesh, role, state, sources,
                None if level is None else level + 1, walk, collection, anchor)


def split_frame(frame, a, b):
    return Frame(frame.xyz(a, 0)[:2], frame.xyz(b, 0)[:2], (frame.nx, frame.ny))


def trim_strip(frame, bottom, top, outset, material="trim"):
    mesh = Mesh()
    frame.rect(mesh, 0, frame.length, bottom, top, outset, -.023, material)
    return mesh


def ring(frame, slot, width, out, inside, material="reveal", segments=None):
    result = Mesh()
    ps = slot.contour()
    center_t = (slot.t1 + slot.t2) / 2
    center_z = slot.bottom if slot.curve == "round" else slot.top[0]

    def outer(p):
        dt = p[0] - center_t
        dz = p[1] - center_z
        if slot.curve == "arch":
            dz = max(0.0, dz)
        length = max(1e-8, math.hypot(dt, dz))
        return p[0] + width * dt / length, p[1] + width * dz / length

    for p, q in zip(ps, ps[1:] + ps[:1]):
        if slot.curve == "arch" and p[1] == q[1] == slot.bottom:
            continue
        if segments and not segments(p, q):
            continue
        po, qo = outer(p), outer(q)
        if math.dist(p, po) > 1e-8 and math.dist(q, qo) > 1e-8:
            frame.poly(result, [p, po, qo, q], out, inside, material)
    return result


def aperture_glass(frame, slot, bars, rows, depth, diagonal=None):
    slab, fittings = Mesh(), Mesh()
    for t1, t2 in zip(slot.cuts, slot.cuts[1:]):
        z1, z2 = slot.profile(t1)
        z3, z4 = slot.profile(t2)
        pp = [(t1, z1 + .012), (t1, max(z1 + .012, z2 - .012)),
              (t2, max(z3 + .012, z4 - .012)), (t2, z3 + .012)]
        points = []
        for p in pp:
            if not points or math.dist(p, points[-1]) > 1e-8:
                points.append(p)
        if math.dist(points[0], points[-1]) < 1e-8:
            points.pop()
        if len(points) >= 3:
            frame.poly(slab, points, depth, depth - .026, "glass")
    t_min, t_max = slot.t1, slot.t2
    if slot.curve is None:
        for side in (t_min, t_max - .052):
            frame.rect(fittings, side, side + .052, slot.bottom, slot.top, depth + .048, depth - .045, "frame")
        for z in (slot.bottom, slot.top - .055):
            frame.rect(fittings, t_min, t_max, z, z + .055, depth + .048, depth - .045, "frame")
    else:
        ps = slot.contour()
        for (t, z), (t2, z2) in zip(ps, ps[1:] + ps[:1]):
            fittings.rod(frame.xyz(t, z, depth + .014), frame.xyz(t2, z2, depth + .014), .029, "frame", 6)
    for i in range(1, bars):
        t = lerp(t_min, t_max, i / bars)
        z1, z2 = slot.profile(t)
        frame.rect(fittings, t - .026, t + .026, z1, z2, depth + .043, depth - .028, "frame")
    if rows and slot.curve != "round":
        tallest = slot.profile((t_min + t_max) / 2)[1]
        for frac in rows:
            z = lerp(slot.bottom, tallest, frac)
            for a, c in zip(slot.cuts, slot.cuts[1:]):
                if min(slot.profile(a)[1], slot.profile(c)[1]) > z + .018:
                    frame.rect(fittings, a, c, z - .022, z + .022, depth + .04, depth - .02, "frame")
    if diagonal:
        center_t, center_z = (t_min + t_max) / 2, slot.bottom
        for i in range(diagonal):
            angle = math.tau * i / diagonal
            t = center_t + .485 * (t_max - t_min) * math.cos(angle)
            z = center_z + .97 * slot.top * math.sin(angle)
            fittings.rod(frame.xyz(center_t, center_z, depth + .045), frame.xyz(t, z, depth + .045),
                         .022, "frame", 7)
        for radius in (.22, .62):
            pts = [frame.xyz(center_t + radius * (t_max - t_min) / 2 * math.cos(math.tau * i / 20),
                             center_z + radius * slot.top * math.sin(math.tau * i / 20), depth + .046)
                   for i in range(20)]
            for q, p in zip(pts, pts[1:] + pts[:1]):
                fittings.rod(q, p, .019, "frame", 7)
    return slab, fittings


def regular_window(b, name, frame, slot, bars, level, state="inferred", sources=SOURCES_INFERRED,
                   *, west_portal=False):
    surround = Mesh()
    a, c = slot.t1, slot.t2
    frame.rect(surround, a - .09, c + .09, slot.bottom - .10, slot.bottom + .014,
               .084, -.24, "trim")
    for t in (a, c - .048):
        frame.rect(surround, t, t + .048, slot.bottom + .016, slot.top - .04, .023, -.24, "reveal")
    frame.rect(surround, a - .02, c + .02, slot.top - .042, slot.top + .04, .054, -.22, "reveal")
    glass, grid = aperture_glass(frame, slot, bars, (.68,), -.188)
    attach = emit_west_portal if west_portal else emit
    attach(b, name + "-LINING", surround, "window_reveal", state, sources, level)
    attach(b, name + "-GLASS", glass, "window", state, sources, level, "obstacle")
    attach(b, name + "-FRAME", grid, "window_frame", state, sources, level, "obstacle")


def conventional_face(b, name, frame, story_count, widths, *, kind="regular",
                      photo=False, anchor=False, start_level=0):
    state = "photo_estimated" if photo else "inferred"
    sources = FACADE if photo else SOURCES_INFERRED
    L = frame.length
    if start_level == 0:
        foundation = trim_strip(frame, 14.65, Z[0] + .22, .060, "stone")
        emit(b, f"{name}-BASIS", foundation, "foundation", state, sources, walk="obstacle", anchor=anchor)
    for level in range(start_level, story_count):
        base, top = Z[level], Z[level + 1] if level < 6 else WALL_TOP
        end_inset = .74 if L > 14 else .42
        spacing = L / (len(widths) + 1)
        slots = []
        for j, w in enumerate(widths, 1):
            t = j * spacing
            if kind == "west" and j % 4 == 0:
                w *= .67
            bottom = base + (.78 if kind in {"north", "court"} else .92)
            a = max(t - w * .5, end_inset)
            c = min(t + w * .5, L - end_inset)
            if c - a > .43:
                slots.append(Aperture(a, c, bottom, min(top - .44, base + 2.62)))
        if kind == "octagon" and level == 0:
            slots = []
        stem = f"{name}-L{level + 1}"
        emit(b, stem + "-MASONRY", wall_surface(frame, base, top, .32, slots), "wall",
             state, sources, level, "obstacle")
        for j, slot in enumerate(slots, 1):
            regular_window(b, f"{stem}-W{j:02}", frame, slot,
                           bars=3 if slot.t2 - slot.t1 >= 1.5 else 2, level=level,
                           state=state, sources=sources)
        band_levels = {0, 2, 4, 6} if kind in {"north", "south", "octagon"} else {0, 3, 5}
        if level in band_levels:
            emit(b, stem + "-COURSE", trim_strip(frame, top - .16, top - .083, .049),
                 "stringcourse", state, sources, level)


def ground_entry(b, face):
    span, z = face.length, Z[0]
    middle = span * .5
    door = Aperture(middle - 2.92, middle + 2.92, z, 20.32)
    flank = (Aperture(1.20, 4.11, z, (18.51, 1.42), "arch", 24),
             Aperture(5.02, 7.98, z, (18.51, 1.45), "arch", 24),
             Aperture(span - 7.98, span - 5.02, z, (18.51, 1.45), "arch", 24),
             Aperture(span - 4.11, span - 1.20, z, (18.51, 1.42), "arch", 24))
    emit_west_portal(b, "W-ARCADE-WALL", wall_surface(face, z, 20.63, .57, (*flank, door)),
         "wall", walk="obstacle", level=0, anchor=True)
    for j, arc in enumerate(flank, 1):
        emit_west_portal(b, f"W-ARCADE-ARCH-{j}-OUTER", ring(face, arc, .15, .067, -.044),
             "arch_subassembly", level=0)
        emit_west_portal(b, f"W-ARCADE-ARCH-{j}-INNER", ring(face, arc, .082, -.514, -.59),
             "arch_subassembly", level=0)
        joints = Mesh()
        median, rx = (arc.t1 + arc.t2) / 2, (arc.t2 - arc.t1) / 2
        for i in range(1, 29):
            angle = math.pi * i / 29
            t = median + rx * math.cos(angle)
            zz = arc.top[0] + arc.top[1] * math.sin(angle)
            joints.rod(face.xyz(t, zz, .069), face.xyz(t + .138 * math.cos(angle),
                        zz + .138 * math.sin(angle), .069), .005, "masonry", 6)
        emit_west_portal(b, f"W-ARCADE-ARCH-{j}-VOUSSOIR-JOINTS", joints, "arch_detail", level=0)
        balustrade = Mesh()
        a, c = arc.t1 + .035, arc.t2 - .035
        face.rect(balustrade, a, c, z, z + .14, -.15, -.44, "stone")
        face.rect(balustrade, a, c, z + .81, z + .92, -.13, -.43, "stone")
        for i in range(7):
            t = lerp(a + .18, c - .18, i / 6)
            face.rect(balustrade, t - .055, t + .055, z + .23, z + .76, -.19, -.36, "stone")
            face.rect(balustrade, t - .078, t + .078, z + .14, z + .24, -.17, -.39, "stone")
            face.rect(balustrade, t - .076, t + .076, z + .75, z + .82, -.17, -.39, "stone")
        emit_west_portal(b, f"W-ARCADE-BALUSTRADE-{j}", balustrade, "balustrade", level=0, walk="obstacle")

    backing = Frame(face.xyz(0, 0, -1.5-ARCADE_OFFSET)[:2], face.xyz(span, 0, -1.5-ARCADE_OFFSET)[:2], (face.nx, face.ny))
    slots = [Aperture(t - .86, t + .86, z + .83, z + 2.85)
             for t in (2.57, 6.33, span - 6.33, span - 2.57)]
    ground = Aperture(middle - 2.76, middle + 2.76, z, 20.39)
    emit_west_portal(b, "W-FOYER-RECESSED-WALL", wall_surface(backing, z, 20.63, .29, (*slots, ground)),
         "wall", walk="obstacle", level=0)
    for j, slot in enumerate(slots, 1):
        regular_window(b, f"W-ARCADE-RECESSED-W{j}", backing, slot, 3, 0, "photo_estimated", ENTRY, west_portal=True)
    glass, frame, leaves = Mesh(), Mesh(), Mesh()
    edges = (-2.75, -2.13, -1.47, -.78, .78, 1.47, 2.13, 2.75)
    for a, c in zip(edges, edges[1:]):
        backing.rect(glass, middle + a, middle + c, z + (2.28 if a == -.78 else .05), 20.35,
                     -.10, -.13, "glass")
    for a in edges:
        backing.rect(frame, middle + a - .034, middle + a + .034, z, 20.39, -.057, -.151, "frame")
    for h in (z + 2.25, z + 3.11, 20.345):
        backing.rect(frame, middle - 2.76, middle + 2.76, h - .037, h + .037, -.056, -.151, "frame")
    for side in (-1, 1):
        jamb = middle + side * .77
        t = jamb - side * .153
        for height in (z + .06, z + 2.226):
            leaves.rod(backing.xyz(jamb, height, -.10), backing.xyz(t, height, -.845), .024, "frame")
        leaves.rod(backing.xyz(t, z + .067, -.845), backing.xyz(t, z + 2.235, -.845), .024, "frame")
        leaves.rod(backing.xyz(t, z + .92, -.88), backing.xyz(t, z + 1.26, -.88), .023, "frame")
        sails = [backing.xyz(jamb, z + .075, -.10), backing.xyz(t, z + .075, -.828),
                 backing.xyz(t, z + 2.215, -.828), backing.xyz(jamb, z + 2.215, -.10)]
        leaves.extrude(sails, (.025 * face.nx, .025 * face.ny, 0), "glass")
    emit_west_portal(b, "W-FOYER-LOWER-GLASS", glass, "window", level=0, walk="obstacle")
    emit_west_portal(b, "W-FOYER-LOWER-CURTAIN-FRAME", frame, "door_frame", level=0, walk="obstacle")
    emit_west_portal(b, "W-FOYER-OPEN-TWO-GLAZED-LEAVES", leaves, "door", level=0, walk="obstacle")
    soffit = Mesh()
    for t0, t1 in ((0, middle - 2.94), (middle + 2.94, span)):
        face.rect(soffit, t0, t1, 20.21, 20.46, .012, -1.51-ARCADE_OFFSET, "trim")
    for t in (middle - 2.94, middle + 2.94):
        face.rect(soffit, t - .095, t + .095, z + .20, 20.21, -.01, -1.51-ARCADE_OFFSET, "masonry")
    for t in (4.60,span-4.60):
        face.rect(soffit,t-.17,t+.17,z,20.22,-.33,-1.71,"masonry")
    emit_west_portal(b, "W-ARCADE-CROSS-WALLS-AND-SOFFIT", soffit, "supporting_wall", level=0, walk="obstacle")
    stone = Mesh()
    for t in (4.565, 8.46, middle + 3.15, span - 4.565):
        face.rect(stone, t - .375, t + .375, Z[0] - .61, z + .64, .105, -.102, "stone")
        face.rect(stone, t - .40, t + .40, z + .64, z + .756, .132, -.10, "trim")
    emit_west_portal(b, "W-ARCADE-STONE-PIER-FEET", stone, "pedestal", level=0, walk="obstacle")


def detail_parapet(b, face, canopy_face):
    span = face.length
    middle = span * .5
    for side, (a, c) in enumerate(((0.0, middle - 2.97), (middle + 2.97, span)), 1):
        par = split_frame(face, a, c)
        pockets = [Aperture(t - .32, t + .32, 20.86, 21.23)
                   for t in (2.42, 3.39, 4.36, 5.45, 6.42, 7.39) if t + .32 < par.length - .18]
        emit_west_portal(b, f"W-PARAPET-{side}-WALL", wall_surface(par, 20.61, 21.53, .42, pockets),
             "parapet", level=1, walk="obstacle")
        lip = trim_strip(par, 21.46, 21.56, .102)
        par.rect(lip, 0, par.length, 20.65, 20.758, .077, -.051, "trim")
        emit_west_portal(b, f"W-PARAPET-{side}-CAP-COURSE", lip, "parapet_trim", level=1)
        for j, pocket in enumerate(pockets, 1):
            mesh = Mesh()
            for i in range(2):
                for k in range(2):
                    t = pocket.t1 + .16 + .31 * i
                    z = 20.957 + .171 * k
                    pts = [(t + .122 * math.cos(q * math.tau / 12),
                            z + .066 * math.sin(q * math.tau / 12)) for q in range(12)]
                    for u, v in zip(pts, pts[1:] + pts[:1]):
                        mesh.rod(par.xyz(*u, -.050), par.xyz(*v, -.050), .013, "trim", 7)
                    for direction in (-1, 1):
                        mesh.rod(par.xyz(t - .115, z + direction * .061, -.05),
                                 par.xyz(t + .115, z - direction * .061, -.05), .0105, "stone", 7)
            for t in (pocket.t1 + .021, pocket.t1 + .318, pocket.t2 - .021):
                par.rect(mesh, t - .016, t + .016, 20.86, 21.23, -.019, -.142, "stone")
            emit_west_portal(b, f"W-PARAPET-{side}-LATTICW-{j:02}", mesh, "perforated_screen", level=1)
    canopy, braces = Mesh(), Mesh()
    for n in range(7):
        a, c = lerp(middle - 2.96, middle + 2.96, n / 7), lerp(middle - 2.96, middle + 2.96, (n + 1) / 7)
        canopy.extrude([canopy_face.xyz(a + .014, 20.58, -.18), canopy_face.xyz(c - .014, 20.58, -.18),
                        canopy_face.xyz(c - .014, 20.45, 1.63), canopy_face.xyz(a + .014, 20.45, 1.63)],
                       (0, 0, .035), "glass")
    for n in range(8):
        t = lerp(middle - 2.96, middle + 2.96, n / 7)
        braces.rod(canopy_face.xyz(t, 20.55, -.24), canopy_face.xyz(t, 20.43, 1.65), .033, "frame")
        if n not in (0, 7):
            braces.rod(canopy_face.xyz(t, 20.12, -.24), canopy_face.xyz(t, 20.43, 1.45), .024, "frame")
            canopy_face.rect(braces, t - .065, t + .065, 20.07, 20.21, -.12, -.30, "frame")
    braces.rod(canopy_face.xyz(middle - 3.0, 20.435, 1.668), canopy_face.xyz(middle + 3.0, 20.435, 1.668),
               .051, "frame", 8)
    emit_west_portal(b, "W-ENTRANCW-CANOPY-GLASS", canopy, "canopy", level=1)
    emit_west_portal(b, "W-ENTRANCW-CANOPY-STRUTS", braces, "canopy_bracing", level=1)

def offset_frame(frame,depth):
    return Frame(frame.xyz(0,0,depth)[:2],frame.xyz(frame.length,0,depth)[:2],(frame.nx,frame.ny))


def mark_spanning(obj):
    obj["spans_levels"] = "L3,L4,L5"
    return obj


def middle_elevation(b, baseline):
    span, mid = baseline.length, baseline.length * .5
    center = offset_frame(baseline,CENTRAL_OFFSET)
    recess = offset_frame(baseline,RECESS_OFFSET)
    ribbon_face = offset_frame(baseline,RIBBON_OFFSET)
    central_bay = split_frame(center,mid-CENTER_HALF_WIDTH,mid+CENTER_HALF_WIDTH)
    center_x = central_bay.length * .5

    upper = Aperture(center_x - 2.79, center_x + 2.79, 20.78, (21.95, 2.76), "arch", 48)
    oculus = Aperture(center_x - .70, center_x + .70, 27.96, .69, "round", 40)
    mass = wall_surface(central_bay,20.55,RIBBON_SOFFIT,.415,(upper,oculus))
    for side in (.0, central_bay.length-.184):
        # Full-height returns close the step between the central brick face and the window recess.
        central_bay.rect(mass,side,side+.184,20.55,RIBBON_SOFFIT,-.414,
                         RECESS_OFFSET-CENTRAL_OFFSET-.032,"masonry")
    mark_spanning(emit_west_portal(b,"W-CENTRAL-PROJECTING-MASONRY",mass,"wall",
                       level=1,walk="obstacle",anchor=True))
    for tag,slot,width,bars,rows,spokes,lev in (
        ("UPPER-ARCH",upper,.16,8,(.35,.67),None,1),
        ("OCULUS",oculus,.108,1,(),12,3),
    ):
        mark_spanning(emit_west_portal(b,f"W-{tag}-MASONRY-LINING",ring(central_bay,slot,width,.076,-.245),
                           "arched_reveal",level=lev))
        glass,grid=aperture_glass(central_bay,slot,bars,rows,-.207,spokes)
        mark_spanning(emit_west_portal(b,f"W-{tag}-GLAZING",glass,"window",level=lev,walk="obstacle"))
        mark_spanning(emit_west_portal(b,f"W-{tag}-MULLIONS",grid,"window_frame",level=lev,walk="obstacle"))
    for label,tag,z,size,font in (
        ("艺术学院","CN",25.91,.48,CHINESE_FONT),("SCHOOL OF ART","EN",25.57,.255,None),
    ):
        mm=text_mesh(label,central_bay.xyz(center_x,z,.026),size,"frame",WEST_AXIS,font=font)
        emit_west_portal(b,f"W-PORTAL-SIGN-{tag}",mm,"signage",level=2)

    for side,a,c,window_pairs,piers in (
        ("S",0.,mid-CENTER_HALF_WIDTH,((.91,.30),(4.19,.91),(7.02,.91)),(2.54,5.61)),
        ("N",mid+CENTER_HALF_WIDTH,span,((span-7.02,.91),(span-4.19,.91),(span-.91,.30)),
         (span-5.61,span-2.54)),
    ):
        wing=split_frame(recess,a,c)
        abut=Mesh()
        start,end=(-.026,.172) if side=="S" else (wing.length-.172,wing.length+.026)
        wing.rect(abut,start,end,20.55,RIBBON_SOFFIT,-RECESS_OFFSET+.028,-.367,"masonry")
        mark_spanning(emit_west_portal(b,f"W-RECESSED-{side}-WING-RETURN",abut,"wall",
                           level=1,walk="obstacle"))
        for level in range(1,4):
            bottom=20.55 if level==1 else Z[level]
            top=RIBBON_SOFFIT if level==3 else Z[level+1]
            z=Z[level]
            slots=[Aperture(t-a-width,t-a+width,z+(1.48 if level==1 else 1.09),
                            min(top-.19,z+2.98)) for t,width in window_pairs]
            stem=f"W-RECESSED-{side}-L{level+1}"
            emit_west_portal(b,stem+"-WALL",wall_surface(wing,bottom,top,.345,slots),"wall",
                 level=level,walk="obstacle",anchor=level==1)
            for j,slot in enumerate(slots,1):
                regular_window(b,f"{stem}-WINDOW-{j}",wing,slot,4 if j==2 else 3,level,"photo_estimated",ENTRY,west_portal=True)
        for j,t in enumerate(piers,1):
            # One masonry core with a fluted brick edge, visible between the lower arcade and the top soffit.
            pier=Mesh()
            tb=t-a
            prof=[wing.xyz(tb+d,20.55,depth) for d,depth in (
                (-.263,-.065),(.263,-.065),(.263,.141),(.218,.141),
                (.218,.230),(-.218,.230),(-.218,.141),(-.263,.141),
            )]
            pier.extrude(prof,(0,0,RIBBON_SOFFIT-20.55),"masonry")
            obj=emit_west_portal(b,f"W-RECESSED-{side}-CONTINUOUS-PIER-{j}",pier,"pilaster",
                     level=1,walk="obstacle",anchor=True)
            mark_spanning(obj)
            cap=Mesh()
            wing.rect(cap,tb-.292,tb+.292,RIBBON_SOFFIT-.132,RIBBON_SOFFIT+.011,
                      .257,-.07,"stone")
            emit_west_portal(b,f"W-RECESSED-{side}-BEAM-BEARING-{j}",cap,"bearing_block",level=3)
        roof_platform=Mesh()
        wing.rect(roof_platform,0,wing.length,20.57,20.77,ARCADE_OFFSET-RECESS_OFFSET+.013,
                  -.45,"masonry")
        emit_west_portal(b,f"W-RECESSED-{side}-ARCADE-DECK-TO-PIER",roof_platform,"supported_ledge",level=1)

    soffit=Mesh()
    ribbon_face.rect(soffit,0,span,RIBBON_SOFFIT,29.737,.031,-1.67,"masonry")
    ribbon_face.rect(soffit,0,span,RIBBON_SOFFIT-.033,RIBBON_SOFFIT+.023,.031,-1.40,"reveal")
    volume=emit_west_portal(b,"W-RIBBON-PROJECTING-CONTINUOUS-BEAM",soffit,"transfer_beam",
                level=3,walk="obstacle",anchor=True)
    mark_spanning(volume)
    landing=Mesh()
    ribbon_face.rect(landing,0,span,29.735,Z[4],.014,-1.016,"deck")
    emit_west_portal(b,"W-RIBBON-L5-FORWARD-SLAB",landing,"floor",level=4,walk="support")
    windows=[Aperture(.72,1.85,30.86,32.23),
             Aperture(2.92,span-2.92,30.80,32.28),
             Aperture(span-1.85,span-.72,30.86,32.23)]
    emit_west_portal(b,"W-RIBBON-SOLID-GLAZING-BODY",wall_surface(ribbon_face,Z[4],Z[5],.39,windows),
         "wall",level=4,walk="obstacle",anchor=True)
    for j,slot in enumerate(windows,1):
        regular_window(b,f"W-RIBBON-WINDOW-{j}",ribbon_face,slot,22 if j==2 else 2,4,"photo_estimated",ENTRY,west_portal=True)
    outer=Mesh()
    for t in (.09,span-.09):
        ribbon_face.rect(outer,t-.09,t+.09,Z[4],Z[5],.018,-1.31,"masonry")
    emit_west_portal(b,"W-RIBBON-END-RETURNS",outer,"wall",level=4,walk="obstacle")
    emit_west_portal(b,"W-RIBBON-EAVE-COURSE",trim_strip(ribbon_face,32.91,33.03,.117),
         "stringcourse",level=4)


def gallery_railing(frame, z, runs, *, picket_pitch, panel_width, end_guard):
    """Continuous narrow cap over dark open rectangular sections."""
    rail=Mesh()
    for a,c in runs:
        length=c-a
        if length<=.26:
            continue
        # A masonry cap follows the balcony edge. Posts terminate at the cap.
        frame.rect(rail,a,c,z+.965,z+1.026,.052,-.107,"masonry")
        frame.rect(rail,a,c,z+.177,z+.239,.024,-.068,"frame")
        frame.rect(rail,a,c,z+.538,z+.559,.012,-.054,"frame")
        frame.rect(rail,a,c,z+.903,z+.944,.031,-.078,"frame")
        divisions=max(1,round(length/panel_width))
        for panel in range(divisions+1):
            t=lerp(a,c,panel/divisions)
            pa,pc=max(a,t-.027),min(c,t+.027)
            frame.rect(rail,pa,pc,z+.025,z+.968,.035,-.085,"frame")
        bars=max(2,math.ceil(length/picket_pitch))
        for index in range(1,bars):
            t=lerp(a,c,index/bars)
            frame.rect(rail,t-.011,t+.011,z+.235,z+.908,.015,-.054,"frame")
        if end_guard:
            frame.rect(rail,a,c,z+.078,z+.156,.031,-.091,"frame")
    return rail


def north_upper_guardrail(frame, z, panel_width, picket_pitch):
    """Separate framed rectangles beneath the narrow cap seen in the 2021 flight."""
    mesh=Mesh()
    a,c=.08,frame.length-.08
    mesh_height=z+.965
    frame.rect(mesh,a,c,mesh_height,z+1.026,.052,-.107,"masonry")
    # Panel seams are visible in the photograph, while the coping is continuous.
    count=round((c-a)/panel_width)
    for index in range(count):
        left,right=lerp(a,c,index/count),lerp(a,c,(index+1)/count)
        if index%3==1:
            right-=.03
        seam=.031
        lo,hi=left+seam,right-seam
        frame.rect(mesh,lo,hi,z+.163,z+.241,.033,-.073,"frame")
        frame.rect(mesh,lo,hi,z+.885,z+.938,.039,-.079,"frame")
        frame.rect(mesh,lo,hi,z+.538,z+.556,.026,-.062,"frame")
        frame.rect(mesh,lo,lo+.065,z+.058,mesh_height,.045,-.092,"frame")
        frame.rect(mesh,hi-.065,hi,z+.058,mesh_height,.045,-.092,"frame")
        frame.rect(mesh,lo+.067,hi-.067,z+.252,z+.329,-.019,-.054,"frame")
        divisions=max(2,round((hi-lo)/picket_pitch))
        for j in range(1,divisions):
            t=lerp(lo+.026,hi-.026,j/divisions)
            frame.rect(mesh,t-.010,t+.010,z+.240,z+.887,.010,-.061,"frame")
    return mesh


def east_court_wing_door(b, frame, side):
    """The assumed lower east courtyard access leads into the side gallery."""
    x=COURT_WING_GATES[side]
    station=(x-frame.xyz(0,0)[0])/frame.ux
    start,end=(0.,station+1.44) if side=="N" else (station-1.44,frame.length)
    gate=split_frame(frame,start,end)
    z=Z[0]
    local_station=station-start
    opening=Aperture(local_station-.80,local_station+.80,z,z+2.19)
    def register(mesh, suffix, role):
        emit(b,f"E-{side}-COURT-L1-{suffix}",mesh,role,"inferred",
             EAST_GALLERY_SOURCES,0,"obstacle",anchor=suffix=="MASONRY-OPENING")

    register(wall_surface(gate,z,Z[1]-.233,.26,(opening,),material="wall"),"MASONRY-OPENING","wall")
    trim, leaf=Mesh(),Mesh()
    for t in (opening.t1,opening.t2-.044):
        gate.rect(trim,t,t+.044,z,z+2.17,.04,-.22,"frame")
    gate.rect(trim,opening.t1,opening.t2,z+2.14,z+2.19,.04,-.22,"frame")
    register(trim,"FRAME","door_frame")
    bottom=z+.025
    jamb=opening.t1+.05
    leaf.extrude([gate.xyz(jamb,bottom,-.08),gate.xyz(jamb+.10,bottom,-.80),
                  gate.xyz(jamb+.10,z+2.107,-.80),gate.xyz(jamb,z+2.107,-.08)],
                 (.042*gate.ux,.042*gate.uy,0),"wood")
    register(leaf,"OPEN-LEAF","door")


def gallery_face(b, name, frame, stories=7, *, southern_auditorium=False, terminal=False):
    span=frame.length
    middle=span/2
    for level in range(stories):
        z=Z[level]
        top=Z[level+1] if level<6 else WALL_TOP
        stem=f"{name}-L{level+1}"
        if southern_auditorium and level==1:
            columns=1 if terminal else 7
            half_width=min(.69,span/(columns+1)*.34)
            slots=[Aperture(t-half_width,t+half_width,z+.86,z+2.55)
                   for t in (span*j/(columns+1) for j in range(1,columns+1))]
            emit(b,stem+"-AUDITORIUM-WALL",wall_surface(frame,z,top,.31,slots),
                 "wall","inferred",EAST_GALLERY_SOURCES,level,"obstacle")
            for j,slot in enumerate(slots,1):
                regular_window(b,f"{stem}-AUDITORIUM-W{j}",frame,slot,3,level,
                               "inferred",EAST_GALLERY_SOURCES)
            continue

        fascia=Mesh()
        frame.rect(fascia,0,span,z-.202,z+.017,.049,-.185,"masonry")
        frame.rect(fascia,0,span,z-.258,z-.206,.066,-.127,"trim")
        if level==0:
            frame.rect(fascia,0,span,COURT_LEVEL-.40,z-.17,.036,-.22,"stone")
        emit(b,stem+"-EDGE-BEAM",fascia,"stringcourse",sources=EAST_GALLERY_SOURCES,
             level=level,anchor=level in (0,3))

        # The north reference has long free balcony edges. Return masonry is
        # near the rear circulation line and stays clear of the walking lane.
        returns=Mesh()
        end_inset=.12 if terminal else .22
        rear = {"E-N-GALLERY":2.65,"E-S-GALLERY":3.01,"E-C-GALLERY":3.00}.get(name,.86)
        for a,c in ((0.,end_inset),(span-end_inset,span)):
            frame.rect(returns,a,c,z-.013,top-.14,-rear+.31,-rear-.04,"masonry")
        emit(b,stem+"-RECESSED-END-RETURNS",returns,"pilaster","photo_estimated",
             EAST_GALLERY_SOURCES,level,"obstacle")

        rail_runs=[(.08,span-.08)]
        if name=="E-C-GALLERY" and level==4:
            # The historical fifth floor has two separated corridors.
            # The present construction beneath the obscured wall is inferred.
            partition=Mesh()
            frame.rect(partition,middle-.79,middle+.87,z,top-.17,.012,-.34,"masonry")
            emit(b,stem+"-CENTRAL-CLOSED-BAY",partition,"wall","inferred",
                 EAST_GALLERY_SOURCES,level,"obstacle")
            rail_runs=[(.08,middle-.79),(middle+.87,span-.08)]
        if name=="E-C-GALLERY" and level in (1,2,3,5):
            ending=1.32 if level in (1,2) else .94
            partition=Mesh()
            for a,c in ((0.,ending),(span-.72,span)):
                frame.rect(partition,a,c,z+.007,top-.17,-.22,-.46,"wall")
            emit(b,stem+"-SHORT-SOLID-RETURNS",partition,"wall","inferred",
                 EAST_GALLERY_SOURCES,level,"obstacle")
            rail_runs=[(ending-.08,span-.65)]
        if name=="E-S-GALLERY" and level==6:
            for i,(a,c,mullions) in enumerate(((.45,7.85,14),(8.04,17.62,18),(17.81,span-1.0,15)),1):
                slot=Aperture(a,c,z+.908,top-.27)
                glass,fittings=aperture_glass(frame,slot,mullions,(.67,),-.24)
                emit(b,f"{stem}-UPPER-GLAZED-BAY-{i}",glass,"window",
                     sources=EAST_GALLERY_SOURCES,level=level,walk="obstacle")
                emit(b,f"{stem}-UPPER-GLAZED-FRAME-{i}",fittings,"window_frame",
                     sources=EAST_GALLERY_SOURCES,level=level,walk="obstacle")
        if level>0 or terminal:
            northerly = ((.195,1.85),(.173,1.58),(.164,1.71),(.162,1.64),
                         (.147,1.48),(.135,1.68),(.151,1.61))
            southerly = ((.19,1.88),(.18,1.87),(.22,2.04),(.197,1.86),
                         (.178,2.08),(.196,1.93),(.164,1.86))
            crossbar = ((.183,1.96),(.193,2.13),(.179,2.08),(.188,2.14),
                        (.171,1.66),(.173,2.22))
            specifications={"E-N-GALLERY":northerly,"E-S-GALLERY":southerly,"E-C-GALLERY":crossbar}
            pitch,width=specifications[name][level] if name in specifications else (.165,1.73)
            if name=="E-N-GALLERY" and level>=4:
                rail=north_upper_guardrail(frame,z,width,pitch)
            else:
                rail=gallery_railing(frame,z,rail_runs,picket_pitch=pitch,panel_width=width,end_guard=terminal)
            emit(b,stem+"-GUARDRAIL",rail,"guardrail",sources=EAST_GALLERY_SOURCES,
                 level=level,walk="obstacle")


def build_facade(b):
    faces = {
        4: ("S-WING", "south", (1.04, 1.05, 1.13, 1.08, 1.09, 1.07), True),
        5: ("S-NECK-E", "octagon", (), True),
        6: ("S-OCT-E", "octagon", (1.05,), True),
        7: ("S-OCT-SE", "octagon", (), True),
        8: ("S-OCT-S", "octagon", (), True),
        9: ("S-OCT-SW", "octagon", (), True),
        10: ("S-OCT-W", "octagon", (), True),
        11: ("S-NECK-W", "octagon", (), True),
        12: ("S-RETURN", "south", (1.12,), True),
        14: ("N-RETURN", "north", (1.31,), False),
        15: ("N-CHAMFER", "north", (1.13,), False),
        16: ("N-WING", "north", (1.42, 1.32, 1.42, 1.37, 1.41, 1.38, 1.39), False),
    }
    for index, (start, end) in enumerate(zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1])):
        frame = Frame(start, end)
        if index in (0, 1, 2):
            stem = ("E-N-GALLERY", "E-C-GALLERY", "E-S-GALLERY")[index]
            gallery_face(b, stem, frame, 6 if index == 1 else 7, southern_auditorium=index == 2)
            if index in (0,2):
                east_court_wing_door(b,frame,"N" if index==0 else "S")
        elif index == 3:
            split = start[1] - 8.45
            gallery_face(b, "E-S-END-GALLERY", split_frame(frame, 0, split),
                         southern_auditorium=True, terminal=True)
            conventional_face(b, "E-S-END", split_frame(frame, split, frame.length), 7,
                              (1.02, 1.15), kind="south", anchor=True)
        elif index == 13:
            south, north = OUTLINE[2][1], OUTLINE[1][1]
            for side, folds in (("S", WEST_SOUTH_FOLDS),("N", WEST_NORTH_FOLDS)):
                for j, (a, c) in enumerate(zip(folds, folds[1:]),1):
                    frame = Frame(a,c,(-1,0))
                    length = frame.length
                    windows = (1.14,1.14) if length>3.2 else (.78,) if length>1.32 else ()
                    conventional_face(b, f"W-{side}-FOLD-{j}", frame, 7, windows,
                                      kind="south" if side=="S" else "north",
                                      photo=True, anchor=j==2)
                addition = [pt for pt in folds if pt[0] != 0 or pt in (folds[0],folds[5])]
                for level,z in enumerate(Z):
                    slab = Mesh().prism(addition, z-.245, z, "deck")
                    emit(b,f"W-{side}-FOLD-SUPPORT-L{level+1}",slab,"floor","photo_estimated",
                         FACADE,level,"support")
            face = Frame((WEST_PORTAL_X, south), (WEST_PORTAL_X, north), (-1, 0))
            podium = wall_surface(face, 14.65, Z[1], .35, (), material="stone")
            emit(b, "W-MAIN-FOYER-LOWER-PODIUM", podium, "foundation", "inferred",
                 FACADE, level=0, walk="obstacle", anchor=True)
            arcade = offset_frame(face, ARCADE_OFFSET)
            ground_entry(b, arcade)
            detail_parapet(b, arcade, offset_frame(face, CENTRAL_OFFSET))
            middle_elevation(b, face)
        elif index == 17:
            split = start[1] - 37.34
            conventional_face(b, "E-N-END", split_frame(frame, 0, split), 7,
                              (1.26, 1.32), kind="north")
            gallery_face(b, "E-N-END-GALLERY", split_frame(frame, split, frame.length), terminal=True)
        else:
            tag, kind, widths, photo = faces[index]
            conventional_face(b, tag, frame, 2 if 5 <= index <= 11 else 7, widths,
                              kind=kind, photo=photo, anchor=index in (4, 8, 16))

    for stem, a, c, direction, widths in (
        ("S-ABOVE-ANNEX-RETURN", OUTLINE[11], SOUTH_UPPER_RETURN, (1, 0), ()),
        ("S-ABOVE-ANNEX", SOUTH_UPPER_RETURN, SOUTH_UPPER_EDGE, (0, -1), (1.18, 1.22, 1.15, 1.20)),
    ):
        conventional_face(b, stem, Frame(a, c, direction), 7, widths,
                          kind="south", photo=True, start_level=2)

    for tag, y, normal in (("South", OUTLINE[2][1], (0, 1)), ("North", OUTLINE[1][1], (0, -1))):
        frame = Frame((0, y), (GALLERY_X, y), normal)
        slots = [Aperture(5.48, 6.96, Z[6], Z[6]+2.18)]
        emit(b, f"WING-{tag}-L7-TERRACE-RETURN", wall_surface(frame, Z[6], WALL_TOP, .30, slots),
             "wall", "photo_estimated", FACADE, 6, "obstacle")
        trim = Mesh()
        for t in (5.49, 6.92):
            frame.rect(trim, t, t+.043, Z[6], Z[6]+2.17, .045, -.06, "frame")
        frame.rect(trim, 5.49,6.963,Z[6]+2.13,Z[6]+2.21,.045,-.06,"frame")
        emit(b, f"WING-{tag}-L7-TERRACE-DOOR-FRAME", trim, "door_frame",
             "inferred", FACADE, 6, "obstacle")


def roof_offset(plan, distance):
    """Intersect adjoining offset eave segments at the real roof turns."""
    clockwise = sum(a[0]*c[1]-a[1]*c[0] for a,c in zip(plan,plan[1:]+plan[:1])) < 0
    outward = []
    for a,c in zip(plan,plan[1:] + plan[:1]):
        tx,ty=c[0]-a[0],c[1]-a[1]
        length=math.hypot(tx,ty)
        if length < .0001:
            raise ValueError("Roof outline has a repeated adjacent vertex")
        outward.append((-ty/length, tx/length) if clockwise else (ty/length,-tx/length))
    result=[]
    for i,(x,y) in enumerate(plan):
        a,b=outward[i-1],outward[i]
        weight=distance/max(.32, 1+a[0]*b[0]+a[1]*b[1])
        result.append((x+weight*(a[0]+b[0]),y+weight*(a[1]+b[1])))
    return result


def terrace_roof(b, component, plan, height, *, level=None, skirt_depth=.95, rise=.62):
    # The flat deck remains an independent assembly behind the sloping eave.
    clean=[]
    for point in plan:
        if not clean or math.dist(point,clean[-1])>.045:
            clean.append(point)
    if math.dist(clean[0],clean[-1])<=.045:
        clean.pop()
    plan = tuple(clean)
    deck=Mesh().prism(plan,height-.205,height,"deck")
    emit(b,component+"-FLAT-DECK",deck,"roof",sources=FACADE,level=level,
         walk="support",collection="Roofs",anchor=True)
    outer, inner = roof_offset(plan,.23), roof_offset(plan,-skirt_depth)
    tiles, pitched, rails, ridge = Mesh(), Mesh(), Mesh(), Mesh()
    low, high = height-.30, height-.30+rise
    for i,(a,c) in enumerate(zip(outer,outer[1:]+outer[:1])):
        p,q=inner[i],inner[(i+1)%len(inner)]
        pitched.extrude([(*a,low),(*c,low),(*q,high),(*p,high)],(0,0,.085),"roof")
        pitched.rod((*a,low+.043),(*c,low+.043),.050,"trim",8)
        ridge.rod((*p,high+.115),(*q,high+.115),.061,"tile",10)
        length=math.dist(p,q)
        if length>.052:
            normal=(.090*(q[1]-p[1])/length,-.090*(q[0]-p[0])/length,0)
            rails.extrude([(*p,height-.045),(*q,height-.045),(*q,height+.67),(*p,height+.67)],
                          normal,"masonry")
        divisions=max(2,math.ceil(math.dist(a,c)/.23))
        for j in range(1,divisions):
            t=j/divisions
            start=tuple(lerp(a[k],c[k],t) for k in range(2))
            finish=tuple(lerp(p[k],q[k],t) for k in range(2))
            tiles.rod((*start,low+.10),(*finish,high+.10),.033,"tile",7)
    for suffix,mesh,role in (
        ("PITCHED-TILE-SKIRT",pitched,"eave"), ("TILE-COURSES",tiles,"roof_tile"),
        ("RIDGE-TILE-RETURN",ridge,"roof_ridge"), ("TERRACE-PARAPET",rails,"parapet"),
    ):
        emit(b,component+"-"+suffix,mesh,role,sources=FACADE,level=level,collection="Roofs",
             walk="obstacle" if suffix=="TERRACE-PARAPET" else None,anchor=role=="eave")


def rooftop_room(b, name, x1, x2, y1, y2, height):
    plan = ((x1, y1), (x2, y1), (x2, y2), (x1, y2))
    walls = Mesh()
    for a, c in zip(plan, plan[1:] + plan[:1]):
        frame = Frame(a, c)
        length = frame.length
        frame.rect(walls, 0, length, WALL_TOP-.05, height-.12, .04, -.24, "masonry")
    emit(b, name+"-WALL", walls, "wall", "photo_estimated", FACADE, collection="Roofs")
    terrace_roof(b, name, plan, height, skirt_depth=.57)


def build_roofs(b):
    terrace_roof(b, "ROOF-S", SOUTH_UPPER_OUTLINE, WALL_TOP)
    terrace_roof(b, "ROOF-N", NORTH_UPPER_OUTLINE, WALL_TOP)
    annex = tuple(clip_polygon(list(OUTLINE), 1, 3.765, False))
    annex = tuple(clip_polygon(list(annex), 0, OUTLINE[11][0]+.028, True))
    terrace_roof(b, "ROOF-S-OCT", annex, ANNEX_TOP, skirt_depth=.60,rise=.39)

    bridge = ((-.91,OUTLINE[2][1]), (GALLERY_X,OUTLINE[2][1]),
              (GALLERY_X,OUTLINE[1][1]), (-.91,OUTLINE[1][1]))
    # The plate is the L7 walking surface over the lower transverse building volume.
    emit(b, "ROOF-WEST-TERRACE-FLAT-DECK", Mesh().prism(bridge,TERRACE_TOP-.22,TERRACE_TOP,"deck"),
         "floor", sources=FACADE, level=6, walk="support", collection="Roofs", anchor=True)
    visible_west_edge = Frame((-.94,OUTLINE[2][1]), (-.94,OUTLINE[1][1]), (-1,0))
    tile = Mesh()
    # Sloped tiled skirt above the ribbon, continuous where the front photograph shows one piece.
    west_span = visible_west_edge.length
    cover = Mesh().extrude([visible_west_edge.xyz(0,TERRACE_TOP-.12,.37),
                            visible_west_edge.xyz(west_span,TERRACE_TOP-.12,.37),
                            visible_west_edge.xyz(west_span,TERRACE_TOP+.71,-1.02),
                            visible_west_edge.xyz(0,TERRACE_TOP+.71,-1.02)],(0,0,.09),"roof")
    for i in range(1, math.ceil(west_span/.24)):
        if i*.24 < west_span-.03:
            tile.rod(visible_west_edge.xyz(i*.24,TERRACE_TOP-.025,.37),
                     visible_west_edge.xyz(i*.24,TERRACE_TOP+.807,-1.02),.038,"tile",7)
    ridge = Mesh().rod(visible_west_edge.xyz(0,TERRACE_TOP+.824,-1.03),
                       visible_west_edge.xyz(west_span,TERRACE_TOP+.824,-1.03),.073,"tile",10)
    emit(b,"ROOF-WEST-EAVE-RIDGE",ridge,"roof_ridge",sources=FACADE,collection="Roofs")
    emit(b, "ROOF-WEST-EAVE", cover, "eave", sources=FACADE, collection="Roofs")
    emit(b, "ROOF-WEST-EAVE-TILE-COURSES", tile, "roof_tile", sources=FACADE, collection="Roofs")
    rail = Mesh()
    for x in (.06, GALLERY_X-.04):
        rail.box(x-.064,x+.064,OUTLINE[2][1],OUTLINE[1][1],TERRACE_TOP,TERRACE_TOP+.77,"masonry")
        rail.box(x-.088,x+.088,OUTLINE[2][1],OUTLINE[1][1],TERRACE_TOP+.77,TERRACE_TOP+.852,"trim")
    emit(b, "ROOF-WEST-TERRACE-EDGE-RAILS", rail, "guardrail", sources=FACADE, level=6,
         walk="obstacle", collection="Roofs")
    for name, bounds in (
        ("ROOF-S-ACCESS", (19.15,22.36,4.25,7.42,41.42)),
        ("ROOF-N-ACCESS", (26.80,30.88,38.50,41.74,41.38)),
    ):
        rooftop_room(b,name,*bounds)

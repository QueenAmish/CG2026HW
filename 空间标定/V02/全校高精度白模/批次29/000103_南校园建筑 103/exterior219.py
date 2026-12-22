"""Masonry envelope and roof measured against the 219 reference views."""

from math import cos, pi, sin

import basis219 as b
from geometry219 import MeshParts, wall_with_openings
from site219 import WEST_DOOR


FRAMES = [7.62 + 5.38 * i for i in range(38)]
THICKNESS = 0.12
WEST_CONTROL_DOOR = 1.44
WEST_HALL_SERVICE_DOOR = -2.49
WEST_ROOM_DOORS = [(WEST_CONTROL_DOOR, 1.07), (WEST_HALL_SERVICE_DOOR, 1.10)]
HALL_DOOR_HEAD = b.FLOOR + 2.16


def opening(center, width, bottom, head):
    return (center - width / 2, center + width / 2, bottom, head)


def side_windows(north):
    windows = []
    blank = {0, 13, 14, 36} if north else {2, 17, 18, 29, 34}
    single = {8, 24, 35} if north else {0, 6, 25, 35}
    widths = (1.60, 1.56) if north else (1.53, 1.57)
    for bay, (p, q) in enumerate(zip(FRAMES, FRAMES[1:])):
        if bay in blank:
            continue
        center = (p + q) / 2
        top = 19.72 if north else 19.67
        foot = 18.78 if north else 18.79
        if bay in single:
            windows.append(opening(center, widths[0], foot, top))
        else:
            windows.append(opening(center - 1.04, widths[0], foot, top))
            windows.append(opening(center + 1.07, widths[1], foot, top))
    return windows


def oriented_box(parts, station0, station1, normal0, normal1, z0, z1, finish, axis):
    if axis == "x":
        parts.box(station0, station1, normal0, normal1, z0, z1, finish)
    else:
        parts.box(normal0, normal1, station0, station1, z0, z1, finish)


def windows(building, key, windows_list, normal_min, normal_max, external_sign, axis):
    joinery = MeshParts()
    glass = MeshParts()
    trim = MeshParts()
    center = (normal_min + normal_max) / 2
    n0, n1 = center - 0.036, center + 0.036
    outside = normal_max if external_sign > 0 else normal_min
    pointed = sorted((outside - 0.092 * external_sign, outside + 0.127 * external_sign))
    glass_plane = center - 0.015 * external_sign
    for a, c, lo, hi in windows_list:
        t = 0.049
        oriented_box(trim, a - 0.037, c + 0.037, *pointed, lo - 0.044, lo, "sill", axis)
        oriented_box(trim, a - 0.036, c + 0.036, *sorted((outside, outside + 0.039 * external_sign)), hi,
                     hi + 0.052, "sill", axis)
        for left, right in ((a, a + t), (c - t, c)):
            oriented_box(joinery, left, right, n0, n1, lo, hi, "frame", axis)
        for floor, head in ((lo, lo + t), (hi - t, hi)):
            oriented_box(joinery, a + t, c - t, n0, n1, floor, head, "frame", axis)
        mid_s = (a + c) / 2
        mid_z = lo + 0.43
        oriented_box(joinery, mid_s - 0.018, mid_s + 0.018, n0, n1, lo + t, hi - t, "frame", axis)
        for left, right in ((a + t, mid_s - 0.018), (mid_s + 0.018, c - t)):
            oriented_box(joinery, left, right, n0, n1, mid_z - 0.017, mid_z + 0.017, "frame", axis)
            for floor, head in ((lo + t, mid_z - 0.017), (mid_z + 0.017, hi - t)):
                oriented_box(glass, left, right, glass_plane - 0.004, glass_plane + 0.004, floor, head, "glass", axis)
        grille = sorted((outside - 0.071 * external_sign, outside - 0.048 * external_sign))
        count = round((c - a) / 0.105)
        for j in range(1, count):
            at = a + j * (c - a) / count
            oriented_box(joinery, at - 0.008, at + 0.008, *grille, lo + 0.014, hi - 0.014, "frame", axis)
        for level in (lo + 0.010, hi - 0.026):
            oriented_box(joinery, a, c, grille[0] - .002, grille[1] + .002, level, level + 0.018, "frame", axis)

    building.mesh(f"{key}.window-frames", f"{key} · 窗框、中梃、护杆", "window", joinery,
                  state="inferred", sources=("HALL-2024", "AIR-2024", "PLAN-219"), layer="facade")
    building.mesh(f"{key}.window-sills", f"{key} · 窗台与洞口线脚", "window", trim,
                  sources=("HALL-2024", "AIR-2024", "PLAN-219"), layer="facade")
    building.mesh(f"{key}.window-glass", f"{key} · 窗玻璃", "glazing", glass,
                  sources=("HALL-2024", "PLAN-219"), layer="glass")


def steel_hinged_y(building, key, label, x, y, width, *, interior=False):
    z = b.FLOOR
    jamb = MeshParts()
    for side in (-1, 1):
        at = y + side * (width / 2 - 0.030)
        jamb.box(x - 0.15, x + 0.15, at - 0.030, at + 0.030, z, HALL_DOOR_HEAD, "frame")
    jamb.box(x - 0.15, x + 0.15, y - width / 2 + 0.060, y + width / 2 - 0.060, HALL_DOOR_HEAD - 0.07,
             HALL_DOOR_HEAD, "frame")
    # Door stops open ninety degrees at the side of the clear opening.
    hinge_y = y - width / 2 + 0.055
    leaf_x = x - width + 0.090
    jamb.box(leaf_x, x - 0.014, hinge_y - 0.025, hinge_y + 0.024,
             z + 0.016, HALL_DOOR_HEAD - 0.096, "trim")
    for height in (z + 0.30, z + 1.78):
        jamb.round_sweep([(x - 0.016, hinge_y, height), (x - 0.016, hinge_y, height + 0.105)], 0.025, "rail")
    jamb.round_sweep([(leaf_x + 0.09, hinge_y - 0.025, z + 0.98),
                      (leaf_x + 0.09, hinge_y - 0.066, z + 0.98),
                      (leaf_x + 0.23, hinge_y - 0.066, z + 0.98)], 0.014, "white-metal")
    jamb.round_sweep([(leaf_x + 0.09, hinge_y + 0.024, z + 0.98),
                      (leaf_x + 0.09, hinge_y + 0.066, z + 0.98),
                      (leaf_x + 0.23, hinge_y + 0.066, z + 0.98)], 0.014, "white-metal")
    building.mesh(key, label, "door", jamb, walk="obstacle", interior=interior, layer="facade",
                  sources=("CAD21-219", "PLAN-219"))


def roller_door(building):
    lo, hi, foot, head = opening(b.ENTRY_Y, b.ENTRY_WIDTH, b.FLOOR, b.ENTRY_HEAD)
    guider = MeshParts()
    for y in (lo + 0.035, hi - 0.035):
        pts = [(y-0.035, foot), (y+0.035, foot), (y+0.035, head), (y-0.035, head)]
        guider.along_x(b.EAST - 0.31, b.EAST + 0.029, pts, "frame")
        for z in (foot + 0.31, foot + 1.03, foot + 1.86, head - 0.18):
            guider.round_sweep([(b.EAST - 0.020, y, z), (b.EAST + 0.040, y, z)], 0.013, "rail", 8)
    guider.box(b.EAST - 0.327, b.EAST + 0.028, lo + 0.064, hi - 0.064, head - 0.077, head, "trim")
    building.mesh("entry.east-guides", "东端卷门 · 导轨、上框与锚点", "door", guider,
                  state="photo_estimated", sources=("MEET-2024", "PLAN-219"), walk="obstacle", layer="facade")
    winding = MeshParts()
    center_x, center_z = b.EAST - 0.145, head + 0.112
    winding.round_sweep([(center_x, lo - 0.084, center_z), (center_x, hi + 0.082, center_z)],
                        0.135, "frame", 24)
    for z in [head - 0.039, head + 0.004, head + 0.047, head + 0.090]:
        winding.box(center_x - 0.138, center_x - 0.107, lo + 0.014, hi - 0.014, z, z + 0.030, "white-metal")
    for left, right in ((lo - .080, lo - .023), (hi + .023, hi + .080)):
        winding.box(center_x - .154, b.EAST + .004, left, right, head - .018, head + .255, "trim")
    winding.box(center_x - .12, center_x + .10, hi + .078, hi + .237, head + .034, head + .203, "car")
    building.mesh("entry.east-roller", "东端卷门 · 卷轴、帘片与机座", "door", winding,
                  state="photo_estimated", sources=("MEET-2024", "PLAN-219"), walk="obstacle", layer="facade")


def walls(building):
    for direction, y0, y1, sign in (("north", b.NORTH - b.WALL, b.NORTH, 1),
                                   ("south", b.SOUTH, b.SOUTH + b.WALL, -1)):
        lights = side_windows(sign == 1)
        wall = wall_with_openings(b.JOIN, b.EAST, y0, y1, b.WALL_FOOT, b.EAVE_BEARING,
                                  lights, outer="plus" if sign > 0 else "minus", plinth_to=16.50)
        building.mesh(f"wall.hall.{direction}", f"长厅 · {direction} 实洞砖墙", "wall", wall, walk="obstacle",
                      sources=("AIR-2024", "HALL-2024", "PLAN-219"), layer="facade")
        windows(building, direction, lights, y0, y1, sign, "x")
        outer_y = y1 if sign > 0 else y0
        base, trim = MeshParts(), MeshParts()
        for x in FRAMES:
            y_foot = sorted((outer_y, outer_y + 0.129 * sign))
            y_column = sorted((outer_y, outer_y + 0.095 * sign))
            base.box(x - 0.260, x + 0.260, *y_foot, b.WALL_FOOT, 16.55, "concrete")
            base.box(x - 0.202, x + 0.202, *y_column, 16.55, 20.12, "brick")
            base.box(x - 0.229, x + 0.229, *y_foot, 20.12, 20.40, "sill")
        trim.box(b.JOIN, b.EAST, *sorted((outer_y, outer_y + 0.058 * sign)), 20.40, 20.48, "sill")
        building.mesh(f"wall.hall.{direction}.piers", f"{direction} · 砖墩、脚座、帽石", "pier", base,
                      walk="obstacle", sources=("AIR-2024", "HALL-2024", "PLAN-219"), layer="facade")
        building.mesh(f"wall.hall.{direction}.eaves-band", f"{direction} · 砖墙檐线", "trim", trim,
                      sources=("AIR-2024", "PLAN-219"), layer="roof")

    east_open = opening(b.ENTRY_Y, b.ENTRY_WIDTH, b.FLOOR - b.SLAB, b.ENTRY_HEAD)
    east_windows = [opening(-3.61, 1.12, 18.52, 19.35), opening(3.59, 1.09, 18.72, 19.48)]
    end = wall_with_openings(b.SOUTH + b.WALL, b.NORTH - b.WALL, b.EAST - b.WALL, b.EAST,
                             b.WALL_FOOT, b.EAVE_BEARING, [east_open, *east_windows], axis="y", plinth_to=16.50)
    building.mesh("wall.hall.east", "长厅 · 东端山墙与卷门实洞", "wall", end, walk="obstacle",
                  sources=("AIR-2024", "MEET-2024", "PLAN-219"), layer="facade")
    windows(building, "east", east_windows, b.EAST - b.WALL, b.EAST, 1, "y")
    roller_door(building)

    passages = [opening(center, span, b.FLOOR - b.SLAB, HALL_DOOR_HEAD) for center, span in WEST_ROOM_DOORS]
    end = wall_with_openings(b.SOUTH + b.WALL, b.NORTH - b.WALL, b.JOIN, b.JOIN + b.WALL,
                             b.WALL_FOOT, b.EAVE_BEARING, passages, axis="y", outer="minus", plinth_to=16.50)
    building.mesh("wall.hall.west", "长厅 · 西侧山墙与附房门洞", "wall", end,
                  walk="obstacle", sources=("CAD21-219", "PLAN-219"), layer="facade")
    for key, (center, span) in zip(("control", "service"), WEST_ROOM_DOORS):
        steel_hinged_y(building, f"entry.west-{key}-hall", f"长厅 · 西间 {key} 门", b.JOIN + 0.075,
                       center, span, interior=True)


def annex(building):
    lights = {
        "annex-north": ([opening(0.36, 1.42, 17.52, 18.55)], b.ANNEX_NORTH - b.WALL, b.ANNEX_NORTH, 1),
        "annex-south": ([opening(-0.98, 1.02, 17.74, 18.51)], b.SOUTH, b.SOUTH + b.WALL, -1),
    }
    for key, (win, n0, n1, sign) in lights.items():
        body = wall_with_openings(b.WEST, b.JOIN, n0, n1, b.WALL_FOOT, 19.36, win,
                                  outer="plus" if sign > 0 else "minus", plinth_to=16.50)
        body.along_y(n0, n1, [(b.WEST, 19.36), (b.JOIN, 19.36), (b.JOIN, b.annex_z(b.JOIN) - 0.085),
                              (b.WEST, b.annex_z(b.WEST) - 0.085)], "brick")
        building.mesh(f"wall.{key}", f"西附房 · {key} 实洞砖墙", "wall", body,
                      walk="obstacle", sources=("CAD21-219", "PLAN-219"), layer="facade")
        windows(building, key, win, n0, n1, sign, "x")
    west_win = [opening(1.03, 1.22, 17.74, 18.66)]
    service = opening(WEST_DOOR, 1.28, b.FLOOR - b.SLAB, HALL_DOOR_HEAD)
    end = wall_with_openings(b.SOUTH + b.WALL, b.ANNEX_NORTH - b.WALL, b.WEST, b.WEST + b.WALL,
                             b.WALL_FOOT, 19.395, [service, *west_win], axis="y", outer="minus", plinth_to=16.5)
    end.along_y(b.SOUTH + b.WALL, b.ANNEX_NORTH - b.WALL,
                [(b.WEST,19.395),(b.WEST+b.WALL,19.395),(b.WEST+b.WALL,b.annex_z(b.WEST+b.WALL)-.085)],"brick")
    building.mesh("wall.annex-west", "西附房 · 外墙与实洞", "wall", end, walk="obstacle",
                  sources=("CAD21-219", "PLAN-219"), layer="facade")
    windows(building, "annex-west", west_win, b.WEST, b.WEST + b.WALL, -1, "y")
    # The leaf opens out into the small exterior landing while leaving the path midline free.
    steel_hinged_y(building, "entry.west-exterior", "附房 · 西侧检修门", b.WEST + 0.08, WEST_DOOR, 1.28)

    keep = MeshParts()
    keep.along_y(b.SOUTH - 0.27, b.ANNEX_NORTH + 0.25,
                 [(x, b.annex_z(x) - dz) for x, dz in ((b.WEST - 0.2, 0.085), (b.JOIN, 0.085),
                                                        (b.JOIN, 0.0), (b.WEST - 0.2, 0.0))], "roof")
    keep.along_y(b.SOUTH - 0.27, b.ANNEX_NORTH + 0.25,
                 [(b.WEST - 0.22, 19.28), (b.WEST - 0.14, 19.28), (b.WEST - 0.14, 19.48),
                  (b.WEST - 0.22, 19.46)], "trim")
    rows = 17
    for row in range(1, rows):
        y = (b.SOUTH - 0.27) + row * (b.ANNEX_NORTH - b.SOUTH + 0.52) / rows
        keep.along_y(y - 0.011, y + 0.011,
                     [(b.WEST - 0.2, b.annex_z(b.WEST - 0.2)), (b.JOIN, b.annex_z(b.JOIN)),
                      (b.JOIN, b.annex_z(b.JOIN) + 0.023), (b.WEST - 0.2, b.annex_z(b.WEST - 0.2) + 0.023)], "roof")
    building.mesh("roof.annex", "西端退进附房 · 低坡屋面", "roof", keep,
                  sources=("CAD21-219", "AIR-2024", "PLAN-219"), layer="roof")


def sheet_roof():
    parts = MeshParts()
    stations = [(b.ROOF_START, 0.0)]
    seam_count = round((b.ROOF_END - b.ROOF_START) / 0.64)
    for i in range(1, seam_count):
        x = b.ROOF_START + i * (b.ROOF_END - b.ROOF_START) / seam_count
        stations.extend([(x - 0.024, 0.0), (x - 0.011, 0.026), (x + 0.011, 0.026), (x + 0.024, 0.0)])
    stations.append((b.ROOF_END, 0.0))
    v = (-b.ROOF_HALF, 0.0, b.ROOF_HALF)
    for x, lift in stations:
        parts.vertices.extend([(x, y, b.roof_z(y) + lift) for y in v])
        parts.vertices.extend([(x, y, b.roof_z(y) - THICKNESS) for y in reversed(v)])
    for k in range(len(stations) - 1):
        a, c = k * 6, (k + 1) * 6
        for j in range(6):
            j1 = (j + 1) % 6
            parts.faces.append((a + j, a + j1, c + j1, c + j))
            parts.finishes.append("plaster" if j in (3, 4) else "roof")
    parts.faces.extend([tuple(range(6)), tuple((len(stations) - 1) * 6 + j for j in range(5, -1, -1))])
    parts.finishes.extend(("trim", "trim"))
    return parts


def roof(building, ground):
    building.mesh("roof.hall.sheet", "长厅 · 连续双坡折边金属顶", "roof", sheet_roof(),
                  state="photo_estimated", sources=("AIR-2024", "HALL-2024", "PLAN-219"), layer="roof")
    cap = MeshParts()
    cap.along_x(b.ROOF_START - .008, b.ROOF_END + .008,
                [(-0.30, b.roof_z(-0.30) + .012), (0, b.RIDGE + .025), (0.30, b.roof_z(.30) + .012),
                 (0.278, b.roof_z(.30) + .045), (0, b.RIDGE + .051), (-.278, b.roof_z(-.30) + .045)], "roof")
    building.mesh("roof.hall.ridge", "长脊 · 折弯金属盖板", "roof", cap, state="photo_estimated",
                  sources=("AIR-2024", "HALL-2024"), layer="roof")

    eaves, heads, gutters, drain, brackets = (MeshParts() for _ in range(5))
    for sign in (-1, 1):
        y0, y1 = 5.34 - b.WALL, 5.34
        pts = [(y0, b.EAVE_BEARING), (y1, b.EAVE_BEARING), (y1, b.roof_z(y1) - THICKNESS),
               (y0, b.roof_z(y0) - THICKNESS)]
        eaves.along_x(b.JOIN, b.EAST, [(sign * y, z) for y, z in pts], "sill")
        section = [(5.633,20.499),(5.708,20.472),(5.759,20.423),(5.898,20.423),(5.972,20.485),
                   (5.972,20.555),(5.950,20.555),(5.950,20.492),(5.890,20.446),(5.766,20.446),
                   (5.719,20.492),(5.633,20.521)]
        gutters.along_x(b.ROOF_START, b.ROOF_END, [(sign*y,z) for y,z in section], "trim")
        for i, x in enumerate(FRAMES):
            brackets.box(x - .025, x + .025, *sorted((5.34 * sign, 5.80 * sign)), 20.396, 20.423, "frame")
            if i not in (0, 9, 19, 29, 37):
                continue
            z_shoe = ground.at(x - .08, sign * 5.58) + .071
            pts = [(x-.082, sign*5.842, 20.424), (x-.082, sign*5.842, 20.321),
                   (x-.082, sign*5.825, 20.252), (x-.082, sign*5.782, 20.201),
                   (x-.082, sign*5.678, 20.150), (x-.082, sign*5.609, 20.083),
                   (x-.082, sign*5.577, 20.011), (x-.082, sign*5.577, z_shoe+.23),
                   (x-.082, sign*5.596, z_shoe+.146), (x-.082, sign*5.649, z_shoe+.090),
                   (x-.082, sign*5.723, z_shoe+.052)]
            drain.round_sweep(pts, .044, "trim", 12)
            for z in (18.20, 19.21, 16.66):
                drain.box(x - .111, x - .051, *sorted((5.434*sign, 5.56*sign)), z -.020, z+.020, "frame")
                drain.round_sweep([(x-.082,5.577*sign,z-.024),(x-.082,5.577*sign,z+.024)], .054, "frame", 12)

    edge = b.NORTH - b.WALL
    for left, right in ((b.JOIN, b.JOIN + b.WALL), (b.EAST - b.WALL, b.EAST)):
        yz = [(-edge,b.EAVE_BEARING),(edge,b.EAVE_BEARING), (edge,b.roof_z(edge)-THICKNESS),
              (0,b.RIDGE-THICKNESS),(-edge,b.roof_z(edge)-THICKNESS)]
        heads.along_x(left, right, yz, "brick")
    for key, title, part, role in (("eave-bearing", "檐口墙顶压梁", eaves, "trim"), ("gable", "山墙三角封顶", heads, "wall"),
                                   ("gutters", "两侧实体檐沟", gutters, "trim"),
                                   ("drainage", "收弯雨水立管与挂箍", drain, "drain"),
                                   ("gutter-brackets", "檐沟托架", brackets, "trim")):
        building.mesh(f"roof.hall.{key}", title, role, part, sources=("AIR-2024", "HALL-2024", "PLAN-219"), layer="roof")

    # Light rain cover at the east door, anchored to the wall above the coil.
    shade = MeshParts()
    slope = [(b.EAST + .006, 19.557), (b.EAST_RAIN_END, 19.29),
             (b.EAST_RAIN_END, 19.361), (b.EAST+.006, 19.632)]
    shade.along_y(-2.24, 2.38, slope, "roof")
    shade.along_y(-2.24, 2.38,
                  [(b.EAST_RAIN_END-.058,19.220),(b.EAST_RAIN_END+.018,19.220),
                   (b.EAST_RAIN_END+.018,19.365),(b.EAST_RAIN_END-.058,19.365)], "trim")
    for y in (-2.07, 2.21):
        shade.box(b.EAST, b.EAST+.058, y-.084, y+.084, 18.72,19.578,"white-metal")
        shade.strut((b.EAST+.056,y,18.86),(b.EAST_RAIN_END-.23,y,19.34),.094,.076,"frame")
        shade.strut((b.EAST+.042,y,19.555),(b.EAST_RAIN_END-.026,y,19.301),.071,.066,"frame")
    building.mesh("roof.entry.east", "东端装卸门 · 盖板、滴水与墙托", "roof", shade,
                  sources=("AIR-2024", "MEET-2024", "PLAN-219"), layer="roof")

"""Geometry transcribed from the March 2026 389-L3 drawing's 301 furniture symbols."""

from math import pi

from forms_389 import rounded
from plan_389 import u
from teaching_389 import seat


SOURCE = "CCGP-389-301-PLAN-2026"
HISTORY = "SESE-389-301-EVENT-2024"
DOOR_PX = 610.0
SOFA_U = u(583.0)
SEATS = (
    (u(582.0), 3.08, -pi / 2),
    (u(605.3), 2.75, pi / 2),
    (u(605.3), 3.65, pi / 2),
)


def office_301(parts):
    bases = parts.part("301-desk-supports", "steel")
    top = parts.part("301-L-shaped-desktop", "desk_surface")
    storage = parts.part("301-drawers", "desk_surface")
    runners = parts.part("301-drawer-hardware", "steel")
    sofa_feet = parts.part("301-sofa-feet", "steel")
    sofa_frame = parts.part("301-sofa-shell", "cloth")
    sofa_cushions = parts.part("301-sofa-cushions", "upholstery")
    desktop_items = parts.part("301-workstation-accessories", "screen", "equipment")

    x0, x1, wing = u(587.2), u(597.8), u(571.4)
    y0, y1, wing_y = 2.39, 4.18, 3.76
    outline = [
        (x0 + .014, y0), (x1 - .013, y0), (x1, y0 + .013), (x1, y1 - .013),
        (x1 - .013, y1), (wing + .013, y1), (wing, y1 - .013), (wing, wing_y + .014),
        (wing + .013, wing_y), (x0, wing_y), (x0, y0 + .014),
    ]
    top.slab(outline, .716, .754)
    for x, y in ((x0 + .093, y0 + .112), (x1 - .109, y0 + .112),
                 (x1 - .102, y1 - .111), (wing + .125, wing_y + .103),
                 (wing + .125, y1 - .098), (x0 + .095, y1 - .108)):
        bases.slab(rounded(x, y, .092, .088, .012), 0, .035)
        bases.slab(rounded(x, y, .044, .047, .009), .035, .716)
    bases.box(x0 + .097, x1 - .095, y0 + .097, y0 + .133, .643, .715)
    bases.box(wing + .127, x1 - .098, y1 - .129, y1 - .091, .645, .715)
    bases.box(x1 - .128, x1 - .085, y0 + .108, y1 - .108, .651, .716)

    drawer_l, drawer_r = wing + .21, x0 - .083
    storage.box(drawer_l, drawer_l + .019, wing_y + .07, y1 - .069, .405, .715)
    storage.box(drawer_r - .019, drawer_r, wing_y + .07, y1 - .069, .405, .715)
    storage.box(drawer_l + .019, drawer_r - .019, y1 - .089, y1 - .069, .405, .715)
    for height in (.42, .518, .616):
        storage.box(drawer_l + .020, drawer_r - .020, wing_y + .058, wing_y + .081,
                    height, height + .086)
        mid = (drawer_l + drawer_r) / 2
        runners.pipe((mid - .078, wing_y + .058, height + .042),
                     (mid - .078, wing_y + .025, height + .042), .007, 12)
        runners.pipe((mid + .078, wing_y + .058, height + .042),
                     (mid + .078, wing_y + .025, height + .042), .007, 12)
        runners.pipe((mid - .078, wing_y + .025, height + .042),
                     (mid + .078, wing_y + .025, height + .042), .007, 12)

    desktop_items.slab(rounded(x1 - .20, 3.32, .155, .37, .019), .754, .777)
    desktop_items.pipe((x1 - .202, 3.32, .774), (x1 - .202, 3.32, .998), .020, 16)
    desktop_items.slab(rounded(x1 - .207, 3.32, .051, .475, .016), .934, 1.217)
    desktop_items.slab(rounded(x0 + .153, 3.31, .146, .373, .021), .754, .778)

    x, y, span, depth = SOFA_U, .55, 1.76, .68
    for direction in (-1, 1):
        for side in (-1, 1):
            a, b = x + direction * .707, y + side * .221
            sofa_feet.slab(rounded(a, b, .106, .113, .024), 0, .025)
            sofa_feet.slab(rounded(a, b, .077, .083, .013), .023, .143)
        sofa_frame.slab(rounded(x + direction * .839, y+.024, .143, depth-.018, .066), .225, .645)
    sofa_frame.slab(rounded(x, y, span, depth, .087), .123, .375)
    sofa_frame.slab(rounded(x, y-.267, span-.095, .144, .045), .342, .789)
    for i in (-1, 0, 1):
        centre = x + i * .499
        sofa_cushions.slab(rounded(centre, y + .057, .485, .432, .059), .371, .458)
        points = rounded(centre, y-.182, .486, .154, .064)
        sofa_cushions.edge_slab(points, lambda a,b: .419, lambda a,b: .751 + (y-b)*.13)

    for x, y, turn in SEATS:
        seat(parts, x, y, style="office", turn=turn)
    return len(SEATS)


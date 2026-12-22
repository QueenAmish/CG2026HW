"""One accessible lift and its adjacent re-cut wall from the 2026 389 floor plans."""
from geometry import Geometry
from plan_389 import SOURCE_PLAN, u, v
from survey_389 import COURT_GRADE, GROUND, RISE

PLAN_LIFT = "CCGP-389-ACCESS-LIFT-2026"
LIFT_DETAIL = "389-ACCESS-LIFT-DETAIL"
STOP_LEVELS = (1, 2, 3)

# Shaft rectangle read on the rotated whole-page drawing in 842 x 595 pt.
# The established plan basis was surveyed from an 1813 x 1281 px raster.
X0 = u(380.45 * 1813 / 842)
Y0 = v(355.59 * 1281 / 595)
THICK = .20
X1 = X0 + 2.40 + 2 * THICK
Y1 = Y0 + 2.20 + 2 * THICK
CENTER = (X0 + X1) / 2
DOOR_LEFT, DOOR_RIGHT = CENTER - .81, CENTER + .81
DOOR_HEAD = 2.36
CALL_X = DOOR_RIGHT + .156
COURT_WALL = v(763)
CAP_Z = GROUND + (STOP_LEVELS[-1] - 1) * RISE + 3.12


def opening_on_court_edge(level, zone, axis, lo, hi, line, z):
    if level not in STOP_LEVELS or zone != "court" or axis != "x" or abs(line - COURT_WALL) > .003:
        return None
    if not lo < X0 < X1 < hi:
        return None
    return DOOR_LEFT, DOOR_RIGHT, z, z + DOOR_HEAD


def flank_windows(z):
    return [(u(x * 1813 / 842) - .45, u(x * 1813 / 842) + .45, z + .86, z + 2.36)
            for x in (372.75,409.01)]


def add_lift(rig, level, z):
    if level not in STOP_LEVELS:
        return
    prefix = f"L{level}-access-lift"
    walls, trim, sill, leaves, controls = [Geometry() for _ in range(5)]
    low = z if level > 1 else GROUND - .016
    top = z + RISE if level < 3 else CAP_Z + .014
    walls.box(X0, X0 + THICK, Y0, Y1, low, top)
    walls.box(X1 - THICK, X1, Y0, Y1, low, top)
    walls.box(X0 + THICK, X1 - THICK, Y1 - THICK, Y1, low, top)
    rig.wall_bands(walls, X0 + THICK, X1 - THICK, Y0, Y0 + THICK, low, top,
                   [(DOOR_LEFT, DOOR_RIGHT, z, z + DOOR_HEAD)])
    door_plane = Y0 - .037
    for x in (DOOR_LEFT, DOOR_RIGHT - .049):
        trim.chamfer_box(x, x + .049, door_plane, Y0 + .252, z, z + DOOR_HEAD, corner=.009)
    trim.chamfer_box(DOOR_LEFT+.025, DOOR_RIGHT-.025, door_plane, Y0+.237, z+DOOR_HEAD-.086,
                     z+DOOR_HEAD-.007, corner=.013)
    threshold_floor=sill
    threshold_floor.chamfer_box(DOOR_LEFT-.016, DOOR_RIGHT+.016, Y0-.246, Y0+.276,
                                z-.033, z+.003, corner=.010)
    for offset in (.067,.123,.180):
        threshold_floor.box(DOOR_LEFT+.035, DOOR_RIGHT-.035, Y0+offset, Y0+offset+.009,
                            z+.002, z+.005)
    if level == 1:
        for x in (X0 + .225, X1 - .567):
            for y in (Y0+.238,Y0+.278):
                leaves.chamfer_box(x, x+.337, y, y+.023, z+.010, z+DOOR_HEAD-.093,corner=.009)
    else:
        for x0, x1 in ((DOOR_LEFT+.051, CENTER-.009),(CENTER+.009, DOOR_RIGHT-.051)):
            leaves.chamfer_box(x0, x1, Y0+.127, Y0+.161, z+.009, z+DOOR_HEAD-.090,corner=.009)
    host_interior = COURT_WALL - .38
    controls.chamfer_box(CALL_X-.075,CALL_X+.075,host_interior-.049,host_interior+.012,
                        z+.91,z+1.24,corner=.011)
    for h in (1.010,1.135):
        controls.tube((CALL_X,host_interior-.056,z+h),(CALL_X,host_interior-.042,z+h),.026,12)
    sources=[SOURCE_PLAN,PLAN_LIFT,LIFT_DETAIL]
    for name,geom,role,mat,walk in (
            ("well-walls",walls,"wall","plaster","obstacle"),
            ("door-reveals",trim,"door","steel","obstacle"),
            ("sill",sill,"floor","metal","support"),
            ("separate-door-leaves",leaves,"door","metal","obstacle"),
            ("call-controls",controls,"equipment","window","obstacle")):
        obj, coords=rig.add(f"{prefix}-{name}",geom,role,mat,src=sources,walk=walk)
        if name in ("well-walls","sill"):
            rig.add_checks(obj,coords,[0])
    if level == 1:
        base,cab,car_floor=Geometry(),Geometry(),Geometry()
        base.box(X0+.005,X1-.005,Y0+.009,Y1-.006,COURT_GRADE-.012,GROUND-.014)
        car_floor.box(CENTER-.926,CENTER+.926,Y0+.179,Y0+2.215,z-.059,z-.001)
        for x in (CENTER-.915,CENTER+.849):
            cab.box(x,x+.069,Y0+.275,Y0+2.222,z-.010,z+2.43)
        cab.box(CENTER-.923,CENTER+.921,Y0+2.177,Y0+2.243,z-.010,z+2.43)
        cab.box(CENTER-.925,CENTER+.923,Y0+.261,Y0+2.243,z+2.397,z+2.461)
        cab.tube((CENTER-.825,Y0+2.142,z+.865),(CENTER+.815,Y0+2.142,z+.865),.028,12)
        rig.create("F-access-lift-support",base,"foundation","base",src=sources,walk="obstacle")
        rig.create(f"{prefix}-cabin-shell",cab,"equipment","steel",src=sources,walk="obstacle")
        rig.create(f"{prefix}-cabin-floor",car_floor,"floor","floor",src=sources,walk="support")
    if level == STOP_LEVELS[-1]:
        cap=Geometry()
        cap.chamfer_box(X0-.075,X1+.075,Y0-.068,Y1+.073,CAP_Z-.018,CAP_Z+.202,corner=.033)
        rig.create(f"{prefix}-display-cap",cap,"roof","roof",src=sources)


def lift_manifest():
    return {"id":"389-COURT-ACCESS-LIFT", "description":"2026采购平面图的中庭南侧无障碍电梯",
            "modelled_accessible_landings":[f"L{k}" for k in STOP_LEVELS],
            "source_ids":[SOURCE_PLAN,PLAN_LIFT,LIFT_DETAIL],"visible_plan_state":"documented",
            "level_suffix_above_l3":"unverified", "as_built_contract_match":"unverified",
            "clear_well_size_m":[2.40,2.20], "landing_direction":"south",
            "external_well_bounds_uv_m":[X0,Y0,X1,Y1],"door_width_and_cap":"inferred",
            "L1_cabin":"inferred static visualization"}
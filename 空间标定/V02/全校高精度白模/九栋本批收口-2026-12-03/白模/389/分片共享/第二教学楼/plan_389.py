"""389 teaching plans from procurement attachment 2, March 2026 export.

Plan row and column coordinates refer to the same 1813 x 1281 rendering for
L1–L3. The 76.70 m by 61.50 m dimension chains set scale. Registration to
V01 is translation only in the existing local building basis.
"""

PX_PER_METRE = 15.90
PX_ZERO = (276.85, 1192.52)
SOURCE_PLAN = "CCGP-389-PLANS-2026"


def u(px):
    return round((px-PX_ZERO[0])/PX_PER_METRE, 6)


def v(py):
    return round((PX_ZERO[1]-py)/PX_PER_METRE, 6)


def xy(px, py):
    return u(px), v(py)


def ring_pixels(points):
    return [xy(*p) for p in (*points, points[0])]


def rect_pixels(bounds):
    l,t,r,b = bounds
    return u(l),v(b),u(r),v(t)


EXTERIOR = ring_pixels((
    (315,1104),(789,1104),(789,865),(896,865),(896,979),(1430,979),
    (1430,951),(1486,951),(1486,817),(1430,817),(1430,670),(1482,670),
    (1482,287),(1498,287),(1498,125),(1272,125),(1272,168),(558,168),
    (558,194),(503,194),(503,325),(558,325),(558,503),(610,503),
    (610,864),(315,864),(315,941),(257,941),(257,1077),(315,1077),
))

COURT_PLAN = ring_pixels((
    (789,506),(670,506),(670,409),(1209,409),(1209,474),
    (1233,474),(1233,736),(895,736),(895,763),(789,763),
))
COURT = rect_pixels((793,414,1226,730))

WEST_WALL = u(610)
WEST_ENTRY_V = v(631)
WEST_CLAD_FRONT = u(555)
WEST_STAIR_FRONT = u(346)
WEST_TOUCH = u(220)
WEST_LOWER_GRADE = 7.02
WEST_UPPER_GRADE = 7.43

# Stair wells follow the four enclosed edge stacks and the core west of the court.
STAIRS = {
    "main": (rect_pixels((505,197,556,323)), "east", False),
    "north_east": (rect_pixels((1210,174,1268,282)), "south", False),
    "south_west": (rect_pixels((260,946,313,1074)), "east", True),
    "south_east": (rect_pixels((1433,820,1483,949)), "west", True),
    "court_link": (rect_pixels((674,766,785,821)), "east", False),
}
UPPER_RECT = rect_pixels((503,168,907,327))
UPPER_PLAN = ring_pixels(((503,325),(907,325),(907,168),(558,168),(558,194),(503,194)))

# name, dimensions, wall at corridor, approximate room approach door on that edge.
# These sectors are used directly to position each room rather than mapping by old bay number.
ROOMS_BY_BAY = {
    "N1": ((558,170,796,282), "south", 585),
    "N2": ((796,170,1033,282), "south", 820),
    "N3": ((1033,170,1207,282), "south", 1059),
    "N4": ((1272,127,1481,282), "south", 1302),
    "NW": ((558,326,620,411), "north", 585),
    "NWC":((670,324,852,407), "north", 761),
    "NI": ((854,324,1090,407), "north", 872),
    "NI2":((1090,324,1208,407), "north", 1121),
    "NI_LONG":((854,324,1208,407), "north", 874),
    "E1": ((1273,403,1479,669), "north", 1309),
    "E2": ((1273,355,1431,516), "east", 392),
    "E3": ((1273,516,1431,669), "east", 548),
    "EWC":((1311,671,1427,822), "south", 1404),
    "C1": ((896,737,1129,823), "south", 918),
    "C2": ((1129,737,1192,823), "south", 1158),
    "C3": ((1192,737,1252,823), "south", 1221),
    "C_LONG":((896,737,1252,823), "south", 918),
    "S1": ((896,865,1076,978), "north", 921),
    "S2": ((1076,865,1253,978), "north", 1101),
    "S3": ((1253,865,1430,978), "north", 1279),
    "SVC":((1254,738,1426,823), "south", 1281),
    "W2": ((670,505,787,760), "west", 521),
    "A1": ((316,989,553,1102), "north", 338),
    "A2": ((553,989,786,1102), "north", 577),
    "A3": ((315,865,491,947), "south", 473),
    "A4": ((491,865,552,947), "south", 536),
    "AWC":((671,865,787,947), "south", 694),
    "U1": ((558,173,759,280), "south", 585),
    "U2": ((759,173,904,280), "south", 786),
}

PLAN_PROGRAM = {
    1: {"N1":("102","classroom",72),"N2":("103","classroom",72),"N3":("104","classroom",68),
        "N4":("105","classroom",84),"NW":("100","office",0),"NWC":("NWC","toilet",0),
        "NI":("108","classroom",40),"NI2":("107","office",0),"E1":("106","lecture_tiered",165),
        "EWC":("108A","toilet",0),"C1":("109","classroom",40),"C2":("110","office",0),
        "C3":("111","equipment",0),"S1":("114","classroom",60),"S2":("113","classroom",60),
        "S3":("112","classroom",60),"A1":("116","classroom",72),"A2":("115","classroom",72),
        "A3":("117","seminar",40),"A4":("118","property",0),"AWC":("AWC","toilet",0)},
    2: {"N1":("202","classroom",72),"N2":("203","classroom",72),"N3":("204","classroom",68),
        "N4":("205","lecture",54),"NW":("201","office",0),"NWC":("NWC","toilet",0),
        "NI_LONG":("209","classroom",64),"E2":("206","classroom",54),"E3":("207","classroom",54),
        "C_LONG":("211","classroom",62),"SVC":("212","toilet",0),"S1":("215","classroom",60),
        "S2":("214","classroom",60),"S3":("213","seminar",36),"W2":("210","lecture",54),
        "A1":("217","classroom",72),"A2":("216","classroom",72),"A3":("218","classroom",40),
        "A4":("219","office",0),"AWC":("AWC","toilet",0)},
    3: {"N1":("302","classroom",72),"N2":("303","classroom",72),"N3":("304","classroom",68),
        "NW":("301","office",0),"NWC":("NWC","toilet",0),"NI_LONG":("305","drawing",48),
        "C_LONG":("307","drawing",48),"SVC":("308","toilet",0),"S1":("311","classroom",60),
        "S2":("310","classroom",60),"S3":("309","classroom",60),"W2":("306","lecture",54),
        "A1":("313","classroom",72),"A2":("312","classroom",72),"A3":("314","classroom",40),
        "A4":("315","office",0),"AWC":("AWC","toilet",0)},
}

"""Single-level bed and study furniture, with walkable shared wet rooms."""

from south_fittings import toilet_ceramic
from white_mesh import Geometry, frame_opening
from yard_fittings import furniture, open_bowl


def single_bed():
    g = Geometry()
    for a in (.055, .87):
        for d in (.085, 1.945):
            height = .72 if d < 1. else 1.01
            g.chamfer_box(a-.023, a+.023, d-.028, d+.028, 0., height, .009)
        g.chamfer_box(a-.024, a+.024, .085, 1.945, .275, .383, .008)
    g.chamfer_box(.067, .856, 1.911, 1.976, .302, .982, .018)
    g.chamfer_box(.067, .856, .055, .118, .278, .642, .017)
    g.chamfer_box(.043, .881, .111, 1.912, .347, .396, .016)
    g.chamfer_box(.04, .898, .134, 1.898, .396, .559, .043)
    g.chamfer_box(.112, .812, 1.402, 1.811, .559, .663, .052)
    g.chamfer_box(.067, .874, .176, 1.298, .559, .588, .036)
    g.chamfer_box(.071, .865, 1.199, 1.305, .588, .614, .021)
    return g


class SingleRoomFittings:
    def __init__(self):
        self.bed = single_bed()
        self.study = furniture("resident-fit")[1:]

    def place(self, builder, key, left, right, z, bed_y, study_y):
        rows = [(self.bed, "bed", "bed", left+.135, bed_y, 1)]
        rows.extend((mesh, kind, mat, right-.146, study_y, -1) for mesh, kind, mat in self.study)
        made = []
        for template, kind, mat, x, y, sign in rows:
            g = Geometry()
            g.add_mirrored(template, lambda p: (x+sign*p[0], y+p[1], z+p[2]), sign < 0)
            cid = key+"-"+kind
            builder.create(cid, g, "furniture", mat, walk="obstacle", room=key, fixture=kind,
                           bed_slot=1 if kind == "bed" else None,
                           src=[builder.tag+"-FIT", builder.tag+"-DESIGN"])
            made.append(cid)
        return made


def outlet(builder, key, x, y, z):
    g = Geometry()
    g.chamfer_box(x-.021, x+.004, y-.059, y+.059, z-.044, z+.045, .006)
    g.box(x-.027, x-.021, y-.025, y+.025, z-.016, z+.016)
    for side in (-1, 1):
        g.box(x-.028, x-.027, y+side*.014-.003, y+side*.014+.003, z-.010, z+.01)
    cid = key+"-network-outlet"
    builder.create(cid, g, "equipment", "structure", room=key, fixture="network_outlet", src=[builder.tag+"-FIT", builder.tag+"-DESIGN"])
    return cid


def open_door_leaf(frame, opening, hinge_at_right, facing, slab_z):
    """Join an opened leaf and hinge to an x-run frame."""
    left, right, _, top = opening
    x = right-.046 if hinge_at_right else left+.044
    y0, y1 = sorted((facing, facing-.67))
    frame.chamfer_box(x-.016, x+.023, y0, y1, slab_z+.012, top-.074, .007)
    for height in (.217, 1.82):
        frame.tube((x, facing-.016, slab_z+height), (x, facing-.016, slab_z+height+.084), .018, 10)
    frame.tube((x-.034, y0+.067, slab_z+.988), (x+.045, y0+.067, slab_z+.988), .016)


def toilet_fixture(geometry, x, y, z, facing):
    unit = Geometry()
    toilet_ceramic(unit, 0., 0., 0.)
    unit.chamfer_box(-.16,.16,.132,.293,.38,.733,.021)
    unit.tube((.076,.236,.733),(.076,.236,.752),.019)
    geometry.add_mirrored(unit, lambda p: (x-facing*p[1], y+facing*p[0], z+p[2]))


def shower_fixture(geometry, x, y, z):
    geometry.tube((x,y,z+.132),(x,y,z+2.145),.014,14)
    geometry.tube((x,y,z+2.145),(x-.285,y,z+2.145),.014,12)
    geometry.tube((x-.286,y,z+2.100),(x-.286,y,z+2.146),.061,18)
    geometry.tube((x,y-.118,z+1.065),(x,y+.118,z+1.065),.033)
    geometry.chamfer_box(x-.548,x-.418,y-.065,y+.065,z+.001,z+.006,.009)
    for i in range(5):
        u = x-.537+i*.024
        geometry.box(u,u+.006,y-.051,y+.051,z+.006,z+.010)


def basin_fixture(geometry, x, y, z):
    geometry.chamfer_box(x-.22,x+.20,y-.28,y+.28,z,z+.778,.024)
    open_bowl(geometry,(x,y),(.29,.344),(.214,.268),(z+.905,z+.777),"rectangle")
    geometry.tube((x-.208,y,z+.892),(x-.208,y,z+1.093),.013,14)
    geometry.tube((x-.208,y,z+1.094),(x-.01,y,z+1.094),.013,14)
    geometry.chamfer_box(x-.313,x-.286,y-.327,y+.327,z+1.12,z+1.666,.012)


def shared_bath(builder, key, left, right, hall_y, z, cap):
    parts, doors, sinks, toilets, showers, utility = [Geometry() for _ in range(6)]
    center = (left+right)*.5
    opening = (center-.532, center+.532, z, z+2.177)
    builder.wall_bands(parts, left, right, hall_y-.127, hall_y, z, cap, [opening])
    frame_opening(doors, opening, hall_y-.126, .124, open_floor=True)
    open_door_leaf(doors, opening, True, hall_y-.088, z)
    wc_end, shower_begin = left+1.50, right-1.51
    routes = {}
    for is_shower, edge, x0, x1 in ((False,wc_end,left+.052,wc_end),(True,shower_begin,shower_begin,right-.011)):
        for n, y0 in enumerate((.267,1.537), 1):
            y1, yc = y0+1.265,y0+.6325
            parts.box(x0,x1,y1-.041,y1,z+.061,z+2.161)
            for a,b in ((y0,y0+.177),(y1-.175,y1-.041)):
                parts.box(edge-.037,edge+.039,a,b,z+.061,z+2.188)
            extent = (edge+.033,edge+.889) if is_shower else (edge-.887,edge-.034)
            doors.chamfer_box(*extent,y0+.065,y0+.098,z+.043,z+2.122,.007)
            doors.tube((extent[0]+.16,y0+.054,z+1.01),(extent[0]+.23,y0+.054,z+1.01),.011)
            role = "shower" if is_shower else "toilet"
            direction = 1 if is_shower else -1
            routes[f"{role}-{n}"] = [(center,hall_y+.93,z),(center,hall_y-.27,z),(center,yc,z),(edge+direction*.22,yc,z)]
            if is_shower:
                shower_fixture(showers,right-.124,yc,z)
            else:
                toilet_fixture(toilets,left+.351,yc,z,facing=1)
    for y in (3.278,4.143):
        basin_fixture(sinks,left+.395,y,z)
    utility.tube((right-.295,3.255,z+1.66),(right-.295,4.357,z+1.66),.214,18)
    for y in (3.417,4.163):
        utility.tube((right-.25,y,z+1.52),(right-.25,y,z+.902),.018)
        utility.tube((right-.25,y,z+.902),(right-.054,y,z+.902),.018)
    utility.chamfer_box(right-.073,right-.03,4.57,5.091,cap-.443,cap-.177,.013)
    for i in range(7):
        a=cap-.410+i*.03
        utility.box(right-.079,right-.073,4.599,5.062,a,a+.01)
    items=[]
    for g, k, role, mat, walk in (
        (parts,"privacy_partitions","wall","interior","obstacle"),
        (doors,"cubicle_doors","door","door","obstacle"),
        (sinks,"wash_basin_bank","equipment","ceramic","obstacle"),
        (toilets,"toilet_bank","equipment","ceramic","obstacle"),
        (showers,"shower_bank","equipment","metal",None),
        (utility,"shared_hot_water","equipment","structure","obstacle"),
    ):
        cid=key+"-"+k
        builder.create(cid,g,role,mat,walk=walk,room=key,fixture=k,src=[builder.tag+"-FIT",builder.tag+"-DESIGN"])
        items.append(cid)
    return items, routes

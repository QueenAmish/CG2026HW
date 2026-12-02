"""Construct the documented entry form and the provisional public-route geometry."""

import math
from collections import Counter
from itertools import pairwise

import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

WHITE, MOULDING, RECESS, PROVISIONAL = "#e6e1d7", "#f1eee6", "#a2aaa7", "#bac9cc"


def profile_prism(geometry, lo, hi, xz=False):
    points, triangles, lookup = [], [], {}
    polys = list(geometry.geoms) if geometry.geom_type == "MultiPolygon" else [geometry]
    for region in polys:
        for triangle in shapely.constrained_delaunay_triangles(region).geoms:
            if triangle.area < 1e-9:
                continue
            ring = triangle.exterior
            pts = list(ring.coords)[:-1]
            if not ring.is_ccw:
                pts.reverse()
            face = []
            for x, y in pts:
                key = (round(x, 8), round(y, 8))
                if key not in lookup:
                    lookup[key] = len(points)
                    points.append((x, y))
                face.append(lookup[key])
            triangles.append(face)
    n = len(points)
    incidence = Counter(tuple(sorted(e)) for f in triangles for e in pairwise([*f, f[0]]))
    side = [[a, b, b+n, a+n] for f in triangles for a, b in pairwise([*f, f[0]])
            if incidence[tuple(sorted((a, b)))] == 1]
    faces = [f[::-1] for f in triangles] + [[j+n for j in f] for f in triangles] + side
    vertices = [(x, y, h) for h in (lo, hi) for x, y in points]
    if xz:
        vertices = [(x, z, y) for x, y, z in vertices]
        faces = [face[::-1] for face in faces]
    return {"vertices": vertices, "faces": faces}


def weld(parts):
    v, f = [], []
    for item in parts:
        offset = len(v)
        v.extend(item["vertices"])
        f.extend([[offset + i for i in face] for face in item["faces"]])
    return {"vertices": v, "faces": f}


def solid(x0, y0, x1, y1, z0, z1):
    return profile_prism(box(x0, y0, x1, y1), z0, z1)


def arch(center, radius, bottom, spring, segments=28):
    cap = [(center + radius * math.cos(a), spring + radius * math.sin(a))
           for a in np.linspace(0, math.pi, segments + 1)]
    return Polygon([(center - radius, bottom), (center + radius, bottom), *cap])


def entry_profile(config, f2):
    half = config["entry_clear_width_m_provisional"] / 2
    return box(-half, f2-.10, half, f2+config["entry_clear_height_m_provisional"])


def visible_profile(width, f2, config):
    """Measured station is the registered plan width; the photograph constrains the topology."""
    wing = width * .345
    axis = width * .151
    centres = [-wing, -axis, 0., axis, wing]
    observed = []
    for i, c in enumerate(centres):
        radius = 2.34 if i not in (0, 4) else 2.09
        observed.append(arch(c, radius, f2, f2 + 3.22))
    top = f2 + 7.18
    rear = profile_prism(box(-width/2, f2-.20, width/2, top).difference(unary_union(observed + [
        box(c + q - .58, f2+5.94, c+q+.58, f2+6.76)
        for c in centres for q in (-1.15, .32, 1.44)
    ])), .76, 1.24, xz=True)
    bands = []
    for c, inner in zip(centres, observed, strict=True):
        radius = (inner.bounds[2] - inner.bounds[0])/2
        curved = arch(c, radius+.19, f2+2.87, f2+3.22).difference(arch(c, radius, f2+2.70, f2+3.22))
        bands.append(profile_prism(curved, .65, .86, xz=True))
        for s in (-1, 1):
            colx = c + s*(radius+.075)
            bands.append(solid(colx-.112, .62, colx+.112, .82, f2, f2+3.27))
    mould = [solid(-width/2-.15, .53, width/2+.15, .80, top-.15, top + .06)]
    for c in centres:
        for q in (-1.15, .32, 1.44):
            mould.append(solid(c+q-.62, .62, c+q+.62, .83, f2+5.85, f2+5.98))
    fronts = []
    for i, c in enumerate(centres):
        r = 1.90 if i not in (0, 4) else 1.72
        topf = f2+3.61
        panel = arch(c, r, f2+.15, topf)
        if i == 2:
            panel = panel.difference(entry_profile(config, f2))
        fronts.append(profile_prism(panel, 1.46, 1.54, xz=True))
    return rear, weld(bands + mould), weld(fronts), centres, top


def bottom_shell(terrain_mesh, ceiling):
    source, tris = terrain_mesh["vertices"], terrain_mesh["faces"]
    n = len(source)
    counts = Counter(tuple(sorted(e)) for f in tris for e in pairwise([*f, f[0]]))
    levels = source + [[x, y, ceiling] for x, y, z in source]
    sides = [[a,b,b+n,a+n] for f in tris for a,b in pairwise([*f,f[0]]) if counts[tuple(sorted((a,b)))]==1]
    return {"vertices": levels, "faces": [f[::-1] for f in tris] + [[i+n for i in f] for f in tris] + sides}


def lower_windows(width, f2, lowest):
    holes = [
        box(c-0.56, f2-1.73, c+.56, f2-.61) for c in (-15.7,-12.9,-9.1,-5.7,5.7,9.1,12.9,15.7)
    ]
    panel = box(-width/2, lowest, width/2, f2-.19).difference(unary_union(holes))
    facade = profile_prism(panel,.76,1.22,xz=True)
    lids = [solid(h.bounds[0]-.13,.62,h.bounds[2]+.13,.80,h.bounds[1]-.09,h.bounds[1]+.02) for h in holes]
    belt = solid(-width/2-.1,.60,width/2+.1,.98,f2-.26,f2-.10)
    return weld([facade, belt, *lids])


def stair_parts(config, foot, base):
    count = config["entry_stair_riser_count"]
    pitch, dz = config["step_run_m_provisional"], config["step_rise_m_provisional"]
    low, high = config["stair_width_at_foot_m_provisional"], config["stair_width_at_landing_m_provisional"]
    plan, steps = [], []
    for i in range(count):
        y0, y1 = foot + i*pitch, foot + (i+1)*pitch
        a, b = [high+(low-high)*(1-u/count)**1.40 for u in (i,i+1)]
        g = Polygon([(-a/2,y0), (a/2,y0), (b/2,y1), (-b/2,y1)])
        plan.append(g)
        steps.append(profile_prism(g, base-1.08, base+(i+1)*dz))
    return weld(steps), unary_union(plan)


def roof(width, depth, eaves):
    a, b = width/2+.95, depth/2+1.02
    mid = depth/2+.32
    ridge = width/2 - depth*.47
    points = [(-a,mid-b,eaves), (a,mid-b,eaves), (a,mid+b,eaves), (-a,mid+b,eaves),
              (-ridge, mid, eaves+2.21), (ridge,mid,eaves+2.21)]
    slope = {"vertices":points, "faces":[[0,1,5,4],[1,2,5],[2,3,4,5],[3,0,4]]}
    fascia = solid(-a,mid-b,a,mid+b,eaves-.15,eaves)
    return weld((slope, fascia))


def octagonal(center, radius, h):
    return [[center[0]+radius*math.cos(x*math.tau/8+math.pi/8),
             center[1]+radius*math.sin(x*math.tau/8+math.pi/8), h] for x in range(8)]


def clock_tower(depth, primary_eave):
    center = (0., depth/2+.69)
    Z = primary_eave+1.77
    root = Polygon([p[:2] for p in octagonal(center,2.11,Z)])
    drum = profile_prism(root, Z, Z+2.36)
    ledge = profile_prism(Polygon([p[:2] for p in octagonal(center,2.42,Z)]), Z+2.22, Z+2.47)
    crowns = octagonal(center,2.47,Z+2.44)+octagonal(center,.34,Z+3.88)
    top = {"vertices":crowns,"faces":[[i,(i+1)%8,(i+1)%8+8,i+8] for i in range(8)]+[list(range(8,16))]}
    dials = []
    for s in [-1,1]:
        plaque = Point(0,Z+1.27).buffer(.58, quad_segs=21)
        y = center[1]+s*(2.11*math.cos(math.pi/8)+.025)
        dials.append(profile_prism(plaque,min(y,y+s*.08),max(y,y+s*.08),xz=True))
    finial=profile_prism(Point(*center).buffer(.17,quad_segs=6),Z+3.87,Z+4.04)
    return weld([drum, ledge, top, finial]), weld(dials)


def foyer(config, f2):
    width, depth, clearance = (config[k] for k in ("foyer_width_m_provisional","foyer_depth_m_provisional","foyer_height_m_provisional"))
    front, rear, half = 1.55, 1.55+depth, width/2
    head = f2+clearance
    # A real aperture in the portal, sized provisionally and used by both exterior and interior views.
    portal = box(-half,f2,half,head).difference(entry_profile(config, f2))
    posts = [profile_prism(portal,front-.06,front+.11,xz=True)]
    for x in (-half,half):
        for y in (2.73, 5.91):
            posts.append(solid(x-.26,y-.29,x+.26,y+.29,f2,head-.08))
    # Behind the central display the photographed vestibule has flanking clearances.
    back = box(-half,f2,half,head)
    back = back.difference(unary_union([box(-3.4,f2-.01,-.93,f2+3.00),box(.93,f2-.01,3.4,f2+3.00)]))
    posts.append(profile_prism(back,rear,rear+.25,xz=True))
    sidewalls = [solid(-half-.23,front,-half,rear,f2,head)]
    for v0,v1 in ((front,4.78),(6.69,rear)):
        sidewalls.append(solid(half,v0,half+.22,v1,f2,head))
    # The right-hand short stairs are a visual observation. Their next level is not identified.
    side_stair = [solid(half+.16+i*.29,4.84,half+.16+(i+1)*.29,6.56,f2-.2,f2+(i+1)*.162) for i in range(5)]
    recesses = unary_union([box(-2.70,v0,2.70,v0+1.48) for v0 in (2.25, 4.51)])
    lid = profile_prism(box(-half,front,half,rear).difference(recesses), head-.23, head)
    # Representative volume only, reproducing the central alignment of the visible plinth.
    marker = [solid(-.48,rear-.92,.48,rear-.27,f2,f2+.89),
              solid(-.37,rear-.83,.37,rear-.37,f2+.89,f2+1.43),
              solid(-.15,rear-.72,.15,rear-.48,f2+1.43,f2+1.75)]
    return {"f2":f2,"front":front,"rear":rear,"head":head,"walls":weld(posts+sidewalls),
            "ceiling":lid,"right_short_preview":weld(side_stair),"centre_reference":weld(marker)}


def gallery_trial(y, z):
    # This is just a geometry-test room beyond the left clearance, not a recorded plan.
    room = box(-12.30,y+.48,-1.02,y+7.33)
    front = [solid(-12.30,y+.47,-3.72,y+.70,z,z+3.3),solid(-1.12,y+.47,-1.02,y+.71,z,z+3.3)]
    sides = [solid(-12.30,y+.55,-12.05,y+7.32,z,z+3.3),
             solid(-1.28,y+.70,-1.02,y+7.32,z,z+3.3),
             solid(-12.30,y+7.08,-1.02,y+7.33,z,z+3.3)]
    return weld(front+sides), room

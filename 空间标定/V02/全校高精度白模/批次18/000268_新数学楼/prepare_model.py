"""Prepare 266 plan solids and route stations from reviewed geometry."""
from collections import deque
import gzip
import json
from math import ceil, hypot
from pathlib import Path
import shutil

import numpy as np
from shapely import constrained_delaunay_triangles, contains_xy
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree
from matplotlib.tri import LinearTriInterpolator, Triangulation

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
INPUT = V02 / "全校高精度白模/批次18/000268_新数学楼"
CAMPUS = V02 / "M2-全校园体量"
PLAN = json.loads((HERE / "预审方案.json").read_text(encoding="utf-8"))
BASIS = PLAN["local_sketch_basis"]
ORIGIN = np.array(BASIS["origin_xy_m"])
AXES = np.array([BASIS["u"], BASIS["v"]])
WINGS = ["north_wing", "southeast_wing", "southwest_wing", "center_east"]
NEIGHBOR_SURFACES = {"000071":"site-terrain-and-xichang-court-transition","000273":"site-v01-adjustment"}
SEAM_BLEND_M = 3.2
ZONES = {name: Polygon((np.array(PLAN["world_xy_m"][name]) - ORIGIN) @ AXES.T) for name in WINGS}
SHELL = orient(unary_union(list(ZONES.values())).simplify(.50))
FIRST = PLAN["levels"][0]["floor_z_m"]
COURSE = .25
WEST_ENTRY_WIDTH = 2.56


def coords(point):
    return [round(float(v), 5) for v in point]


def polygons(geom):
    return [orient(p) for p in getattr(geom, "geoms", [geom])
            if p.geom_type == "Polygon" and p.area > 1e-5]


def triangles(geom):
    faces = []
    for polygon in polygons(geom):
        for tri in constrained_delaunay_triangles(polygon).geoms:
            if tri.area > 1e-7:
                faces.append([coords(pt) for pt in orient(tri).exterior.coords[:-1]])
    return faces


def loc(pt):
    return (np.asarray(pt) - ORIGIN) @ AXES.T


def globe(pt):
    return ORIGIN + np.asarray(pt) @ AXES


def make_shell():
    edges = []
    ends = list(SHELL.exterior.coords)
    for i, (a, b) in enumerate(zip(ends, ends[1:])):
        dx, dy = np.array(b) - a
        length = hypot(dx, dy)
        tau = np.array([dx, dy]) / length
        ins = np.array([-tau[1], tau[0]])
        outward = -ins @ AXES
        face = ("east" if outward[0] > .707 else "west" if outward[0] < -.707
                else "north" if outward[1] > 0 else "south")
        midpoint = Point((np.array(a) + b) / 2)
        owner = min(WINGS, key=lambda key: midpoint.distance(ZONES[key].exterior))
        use = "edge"
        if i == 1:
            use = "brick_ribs"
        elif i == 18:
            use = "east_link"
        elif i in (13, 12, 11):
            use = "entry_wing"
        elif i == 6:
            use = "gallery"
        elif i in (2, 4):
            use = "north_end"
        elif i in (15, 17):
            use = "southern_tower"
        elif i in (5, 9, 10, 14, 3):
            use = "rib_end"
        count = {1:8,2:4,3:6,4:3,5:3,6:5,9:2,10:2,11:4,12:2,13:3,14:4,15:7,16:0,17:7,18:13}.get(i, 0)
        edges.append({"id":i, "a":coords(a), "b":coords(b), "tau":coords(tau), "inside":coords(ins),
                      "len":round(length, 5), "face":face, "zone":owner, "use":use, "bays":count})
    return edges


def segment_access(level, rooms):
    stairs = [s for s in PLAN["stairs"] if level in s["level_access"]]
    objects = rooms + stairs
    footprint = unary_union([box(*r["rect_uv_m"]) for r in objects])
    free = SHELL.buffer(-.64).difference(footprint.buffer(.43))
    u = np.arange(-1, 41, COURSE)
    v = np.arange(0, 64, COURSE)
    uu, vv = np.meshgrid(u, v)
    allowed = set(zip(*np.where(contains_xy(free, uu, vv))))
    start = (84, 111)
    assert start in allowed, f"No principal circulation at {level}"
    queue = deque([start])
    trail = {start:None}
    while queue:
        row, column = queue.popleft()
        for dy, dx in ((0,1),(0,-1),(1,0),(-1,0)):
            adjacent = row + dy, column + dx
            if adjacent in allowed and adjacent not in trail:
                trail[adjacent] = row, column
                queue.append(adjacent)
    return trail, stairs


def door_route(room, trail, shrink=.0):
    x0, y0, x1, y1 = room["rect_uv_m"]
    side = room["door_side"]
    anchor = {"n":((x1+x0)/2,y1),"s":((x1+x0)/2,y0),
              "e":(x1,(y1+y0)/2),"w":(x0,(y1+y0)/2)}[side]
    nx, ny = {"n":(0,1),"s":(0,-1),"e":(1,0),"w":(-1,0)}[side]
    normal = np.array([nx,ny])
    tangent = np.array([-ny,nx])
    possibilities = []
    for distance in (.67,.91,1.16):
        for shift in (0,-.25,.25,-.5,.5,-.75,.75,-1,1,-1.5,1.5):
            door = np.array(anchor) + shift * tangent
            outside = door + distance * normal
            node = round(outside[1]/COURSE), round((outside[0]+1)/COURSE)
            if node in trail:
                possibilities.append((door, outside, node))
        if possibilities:
            break
    if not possibilities:
        raise ValueError(f"Unable to align door {room['id']}")
    door, outside, node = possibilities[0]
    backtrack = []
    while node is not None:
        backtrack.append((node[1]*COURSE-1,node[0]*COURSE))
        node = trail[node]
    backtrack.reverse()
    result = [*backtrack, tuple(outside), tuple(door-.72*normal)] if not shrink else [tuple(outside), tuple(door-.66*normal)]
    return {"point":coords(door),"normal":coords(normal),"path":[coords(pt) for pt in simplify_route(result)]}


def simplify_route(sequence):
    result = []
    for point in sequence:
        if result and hypot(point[0]-result[-1][0], point[1]-result[-1][1]) < 1e-6:
            continue
        if len(result) >= 2:
            u = np.array(result[-1]) - result[-2]
            v = np.array(point) - result[-1]
            if abs(u[0]*v[1]-u[1]*v[0]) < 1e-7 and np.dot(u,v) > 0:
                result[-1] = point
                continue
        result.append(point)
    return result


def stair_shaft(stair):
    x0, y0, x1, y1 = stair["rect_uv_m"]
    if stair["id"] == "ST-A":
        return box(x0+1.18,y0+.10,x1-.09,y1-.10)
    return box(x0+.09,y0+.09,x1-.09,y1-1.23)


def room_sections(row):
    a,b,c,d = row["rect_uv_m"]
    mass = SHELL.buffer(-.335)
    edges = {"s":[(a,b),(c,b)],"e":[(c,b),(c,d)],"n":[(c,d),(a,d)],"w":[(a,d),(a,b)]}
    sample = {}
    for side, pts in edges.items():
        line = LineString(pts).intersection(mass)
        sample[side] = [[coords(pt) for pt in part.coords]
                        for part in getattr(line, "geoms", [line])
                        if part.geom_type == "LineString" and part.length > .22]
    return sample


def prepare_levels(edges):
    result = []
    entry_edge = edges[13]
    entry_origin = np.array(entry_edge["a"]) + np.array(entry_edge["tau"]) * 2.63
    entry_inside = np.array(entry_edge["inside"])
    for j, level in enumerate(PLAN["levels"][:-1]):
        key = level["id"]
        z = level["floor_z_m"]
        rooms = [dict(room) for room in level["rooms"]]
        trail, stairs = segment_access(key, rooms)
        slab = SHELL.buffer(-.015)
        if j:
            slab = slab.difference(unary_union([stair_shaft(row) for row in stairs]))
        for room in rooms:
            room["door"] = door_route(room, trail)
            room["edges"] = room_sections(room)
            room["wall_z"] = [z, PLAN["levels"][j+1]["floor_z_m"] - .21]
            room["room_outline"] = [coords(pt) for pt in max(polygons(box(*room["rect_uv_m"])
                                      .intersection(SHELL)),key=lambda p:p.area).exterior.coords[:-1]]
            if room["id"] == "1A":
                room["foyer_entry"] = [room["rect_uv_m"][0],round(float(entry_origin[1]+.05),5)]
            if room["id"] == "415":
                room["second_door"] = [room["rect_uv_m"][2],15.5]
        result.append({"id":key,"floor_z_m":z,"slab":triangles(slab),"rooms":rooms,
                       "stairs":[dict(row,door=door_route(row,trail),edges=room_sections(row)) for row in stairs]})
    lane = {"edge_id":13,"station_m":2.63,"point":coords(entry_origin),"inside":coords(entry_inside),
            "tangent":entry_edge["tau"],"clear_width_m":WEST_ENTRY_WIDTH,"height_m":3.05}
    result[-1]["roof_cut"] = True
    return result, lane


def neighbor_surfaces():
    path = HERE/"邻栋保存面复核输入.json.gz"
    with gzip.open(path,"rt",encoding="utf-8") as stream:
        records = json.load(stream)
    result=[]
    for row in records:
        ident=row["part_id"][-6:]
        if ident not in NEIGHBOR_SURFACES:
            continue
        coords_xyz=row["site_triangles_xyz"][NEIGHBOR_SURFACES[ident]]
        xyz=np.array([[[*loc(p[:2]),p[2]] for p in tri] for tri in coords_xyz])
        polys=[Polygon(tri[:,:2]) for tri in xyz]
        planes=np.linalg.solve(np.concatenate([xyz[:,:,:2],np.ones((len(xyz),3,1))],axis=2),xyz[:,:,2,None])[:,:,0]
        result.append({"id":ident,"area":unary_union(polys),"tree":STRtree(polys),"planes":planes})
    if len(result)!=2:
        raise ValueError("The two accepted neighbor ground meshes must be available")
    return result


def seam_grade(seams, point, z):
    p=Point(*point)
    for seam in seams:
        separation=seam["area"].distance(p)
        if separation>SEAM_BLEND_M:
            continue
        target=nearest_points(seam["area"],p)[0]
        height=float(np.dot(seam["planes"][seam["tree"].nearest(target)],[target.x,target.y,1]))
        r=min(1.0,separation/SEAM_BLEND_M)
        weight=1-r*r*(3-2*r)
        return z+(height-z)*weight
    return z


def extract_site():
    with gzip.open(CAMPUS/"校园场景数据.json.gz","rt",encoding="utf-8") as handle:
        mesh = json.load(handle)["terrain_mesh"]
    vtx = np.asarray(mesh["vertices"])
    faces = np.asarray(mesh["faces"])
    local_geom = SHELL.buffer(11.5, join_style="round")
    route = LineString(PLAN["candidate_entrance"]["route_uv_m"][:4]).buffer(4.3,cap_style="round")
    local_geom = local_geom.union(route)
    rows = json.loads((CAMPUS/"校内空间数据.json").read_text(encoding="utf-8"))["mass_outlines"]
    nearby = []
    for row in rows:
        ident = row["part_id"][-6:]
        if ident not in {"000071","000273","000111"}:
            continue
        g = shape(row["shape"])
        neighbor = Polygon([loc(pt) for pt in g.exterior.coords])
        local_geom = local_geom.difference(neighbor.buffer(1.25))
        nearby.append({"part_id":row["part_id"],"minimum_footprint_clearance_m":round(neighbor.distance(SHELL),3)})
    seams=neighbor_surfaces()
    addition=[]
    before_clip=local_geom.area
    for seam in seams:
        separation=local_geom.distance(seam["area"])
        if .0005 < separation < 9.5:
            a,b=nearest_points(local_geom,seam["area"])
            d=np.array(b.coords[0])-a.coords[0]
            direction=d/separation
            bridge_points=[coords(np.asarray(a.coords[0])-direction*.75),
                           coords(np.asarray(b.coords[0])+direction*.75)]
            local_geom=local_geom.union(LineString(bridge_points).buffer(2.2,cap_style="round"))
            addition.append(seam["id"])
    before_cut=local_geom.area
    for seam in seams:
        local_geom=local_geom.difference(seam["area"])
    corners = np.asarray([globe(pt) for pt in local_geom.envelope.exterior.coords])
    lo = corners.min(axis=0)-.4
    hi = corners.max(axis=0)+.4
    tri = vtx[faces, :2]
    usable = np.all(tri.max(axis=1) >= lo,axis=1) & np.all(tri.min(axis=1) <= hi,axis=1)
    selected = faces[usable]
    indices = np.unique(selected)
    raw = vtx[indices]
    terrain = Triangulation(raw[:,0],raw[:,1],np.searchsorted(indices,selected))
    grade = LinearTriInterpolator(terrain, raw[:,2])
    xyz = []
    adjustments=[]
    for face in selected:
        region = local_geom.intersection(Polygon([loc(pt) for pt in vtx[face,:2]]))
        for ring in triangles(region):
            world = np.array([globe(pt) for pt in ring])
            zs = grade(world[:,0],world[:,1])
            values = []
            for [u,v],[x,y],z in zip(ring,world,zs):
                if np.ma.is_masked(z):
                    # The clipping lies exactly on the facet edge. Solve its plane explicitly.
                    facet = vtx[face]
                    slope = np.linalg.solve(np.column_stack([facet[:,:2],np.ones(3)]),facet[:,2])
                    z = np.dot([x,y,1],slope)
                new_z=seam_grade(seams,(u,v),float(z))
                values.append([u,v,round(new_z,5)])
            area=Polygon(ring).area
            reference=[]
            for x,y in world:
                facet = vtx[face]
                bounds_xyz = np.column_stack([facet[:,:2],np.ones(3)])
                reference.append(float(np.dot([x,y,1],np.linalg.solve(bounds_xyz,facet[:,2]))))
            errors=[p[2]-h for p,h in zip(values,reference)]
            adjustments.append({"area_m2":area,"max_m":max(errors),"min_m":min(errors),
                                "cut_m3":area*sum(max(0.,-x) for x in errors)/3,
                                "fill_m3":area*sum(max(0.,x) for x in errors)/3})
            xyz.append(values)
    stats={"frozen_context_area_before_m2":round(before_clip,3),
           "connection_area_m2":round(before_cut-before_clip,3),"tied_to_accepted_site": [s["id"] for s in seams],
           "removed_duplicate_terrain_m2":round(before_cut-local_geom.area,3),"bridge_targets":addition,
           "blend_width_m":SEAM_BLEND_M,"largest_fill_m":round(max(v["max_m"] for v in adjustments),5),
           "lowest_cut_m":round(min(v["min_m"] for v in adjustments),5),
           "piecewise_cut_m3":round(sum(i["cut_m3"] for i in adjustments),5),
           "piecewise_fill_m3":round(sum(i["fill_m3"] for i in adjustments),5)}
    return xyz,nearby,grade,local_geom,seams,stats


def local_grade(grade, point):
    return float(grade(*globe(point)))


def prep():
    for name in ("campus_input.json","terrain_input.json.gz"):
        source = INPUT / name
        path = HERE / name
        if path.is_file() and source.read_bytes() != path.read_bytes():
            raise ValueError(f"Frozen source copy changed: {name}")
        if not path.is_file():
            shutil.copyfile(source, path)
    exterior = make_shell()
    levels, entrance = prepare_levels(exterior)
    roof = []
    existing = Polygon()
    dimensions = {"north_wing":39.70,"center_east":38.65,"southeast_wing":39.40,"southwest_wing":39.60}
    for name in WINGS:
        plate = ZONES[name].intersection(SHELL).difference(existing)
        existing = existing.union(plate)
        if name == "center_east":
            plate = plate.difference(box(30.21,26.98,35.45,33.73))
        roof.append({"id":name,"z":dimensions[name],"triangles":triangles(plate),
                     "boundary":[[coords(pt) for pt in poly.exterior.coords] for poly in polygons(plate)]})
    surface,nearby,grade,available_ground,seams,terrain_stats=extract_site()
    p = np.array(entrance["point"]); inward = np.array(entrance["inside"])
    outside = p - 7.1*inward
    contacts_local = [
        ("NW",(3.0,26.15)),("SW",(9.0,1.55)),("SE",(33,2.1)),
        ("NE",(35.72,52.8)),("north_entry",(24,63.5)),("east",(38.1,24.4)),
    ]
    contacts=[]
    support_space=available_ground.buffer(-.12).difference(SHELL.buffer(.19))
    for name,pt in contacts_local:
        target=Point(*pt)
        if not support_space.contains(target):
            target=nearest_points(support_space,target)[0]
        xy=tuple(target.coords[0])
        new_z=seam_grade(seams,xy,local_grade(grade,xy))
        contacts.append({"id":name,"uvz":[*coords(xy),round(new_z,5)]})
    tangent = np.array(entrance["tangent"])
    landing_samples = [local_grade(grade,p-inward*d+tangent*t) for d in (7.10, 8.2, 9.25)
                       for t in (-2.9,-1.86,0,2.8)]
    outside_z = max(landing_samples)+.016
    entrance["outside_grade_xyz"] = [*coords(outside),round(outside_z,5)]
    entrance["approach_edge_z_m"] = round(local_grade(grade,p-inward*10.65+tangent*(-1.86))+.031,5)
    entrance["frozen_grade_under_wall_m"] = round(local_grade(grade,p),5)
    entrance["grade_context_samples"] = [[*coords(p-inward*d),round(local_grade(grade,p-inward*d),5)] for d in [1.5,2.9,4.5,6.1,7.1,8.4,10.4]]
    entrance["route_foyer_uv"] = [coords(p+.64*inward),[2.85,round(float(p[1]+.05),5)],
                                      [7.9,17.0],[7.9,11.2],[7.9,10.07]]
    support = {"input":"V02 frozen campus triangular surface","display_adjustment":"paving and entrance works over original grade",
               "retained_frozen_grade_at_untouched_edges":True,"triangles":surface,"contacts":contacts,
               "neighbor_outline_comparison":nearby,"seam_blend":terrain_stats}
    output = {"outline":[coords(pt) for pt in SHELL.exterior.coords[:-1]],"area_m2":SHELL.area,
              "section_projection_delta_m2":unary_union(list(ZONES.values())).area-SHELL.area,
              "edges":exterior,"floors":levels,"roof":roof,"entrance":entrance,"site":support,
              "foundation_triangles":triangles(SHELL.buffer(-.025))}
    with gzip.open(HERE/"geometry_input.json.gz","wt",encoding="utf-8") as handle:
        json.dump(output,handle,ensure_ascii=False,separators=(",",":"))
    print(json.dumps({"candidate_area_m2":SHELL.area,"floors":len(levels),
                      "rooms":sum(len(level["rooms"]) for level in levels),
                      "terrain_triangles":len(surface),"neighbor_outline_comparison":nearby,"seam_blend":terrain_stats,
                      "entry_grade":entrance["outside_grade_xyz"][2]},ensure_ascii=False))


if __name__ == "__main__":
    prep()

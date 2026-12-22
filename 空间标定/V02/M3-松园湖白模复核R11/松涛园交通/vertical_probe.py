"""Audit the saved Songtao Garden geometry, with an optional local repair overlay."""

import hashlib
from itertools import pairwise
from functools import lru_cache
from heapq import heappop, heappush
import json
from math import ceil, hypot
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R10 = V02 / "M3-松园湖精修R10" / "松园湖_实景样板R10.blend"
EXPECTED_SOURCE = "974ec07cb1ea08c6929f386b9a2b139435dee206d21b3864cfefe44de50339c7"
MODEL = V02 / "全校高精度白模" / "批次17" / "000278_松涛园" / "model.json"
PART = "SYSU-SC-DRAFT-PART-000278"
LEVEL = {"B1":9.05,"L1":13.45,"L2":17.60,"L3":21.55,"L4":25.50,"L5":29.40}
ESCALATORS = {
    ("L1","L2"): (388.63,390.69),
    ("L2","L3"): (389.74,391.80),
    ("L3","L4"): (390.70,392.76),
}
ESCALATOR_BOTTOM_Y, ESCALATOR_TOP_Y = 328.63, 337.54
STAIR_WEST, STAIR_EAST = 438.50,441.10
STAIR_FRONT, STAIR_BACK, STAIR_TURN = 337.18,341.83,342.32
STAIR_DOOR_X, STAIR_DOOR_Y = 439.80,334.62


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def xyz(vec):
    return [round(value,5) for value in vec]


def bounds(obj):
    points = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    return [xyz(fn(p[i] for p in points) for i in range(3)) for fn in (min,max)]


def by_id(scene):
    return {obj.get("component_id",obj.name):obj for obj in scene.objects
            if obj.type == "MESH" and obj.get("part_id") == PART}


class Probe:
    def __init__(self, scene):
        graph = bpy.context.evaluated_depsgraph_get()
        vertices, faces, keys = [], [], []
        for original in scene.objects:
            key = original.get("component_id", original.name)
            if original.type != "MESH" or original.hide_render or original.hide_get():
                continue
            if original.get("part_id") != PART and key not in {
                "R10/SITE/GROUND","R11/SITE/GROUND/359-BASEMENT-CLIP"
            }:
                continue
            obj = original.evaluated_get(graph)
            matrix = obj.matrix_world
            offset = len(vertices)
            vertices.extend(tuple(matrix @ point.co) for point in obj.data.vertices)
            faces.extend(tuple(offset+index for index in poly.vertices) for poly in obj.data.polygons)
            keys.extend([key]*len(obj.data.polygons))
        self.mesh = BVHTree.FromPolygons(vertices, faces)
        self.keys = keys

    def ray(self, origin, direction, length):
        loc,_,index,_ = self.mesh.ray_cast(origin, direction, length)
        return (xyz(loc), self.keys[index]) if loc is not None else (None,None)

    def floor(self, point, drop=.32, start=.095):
        x,y,z = point
        hit,key = self.ray((x,y,z+start),(0,0,-1),start+drop)
        return {"target":xyz(point),"hit":hit,"component":key,
                "delta_m":round(hit[2]-z,5) if hit else None}

    def volume(self, points, radius=.245, levels=(.43,1.08,1.72,1.91)):
        rows, total = [],0
        for i,(a,b) in enumerate(pairwise(points)):
            delta = Vector(b)-Vector(a)
            if delta.length < 1e-6:
                continue
            xy = Vector((-delta.y,delta.x,0)).normalized()
            for side in (-radius,0,radius):
                for height in levels:
                    origin = Vector(a)+xy*side+Vector((0,0,height))
                    pos,key = self.ray(origin,delta.normalized(),delta.length)
                    total += 1
                    if pos:
                        rows.append({"segment":i,"side_m":side,"height_m":height,"hit":pos,"component":key})
        return {"test_count":total,"hit_count":len(rows),"hits":rows}

    def headroom(self, points, minimum=1.94):
        rows = []
        nearest = None
        for i,(x,y,z) in enumerate(points):
            hit,key = self.ray((x,y,z+.063),(0,0,1),4.4)
            if hit:
                gap = round(hit[2]-z,5)
                nearest = gap if nearest is None else min(nearest,gap)
                if gap < minimum:
                    rows.append({"station":i,"headroom_m":gap,"component":key,"world_xyz":hit})
        return {"test_count":len(points),"minimum_returned_m":nearest,
                "below_probe_height_count":len(rows),"below_probe_height":rows}


def exact_support(probe, points, offsets=(0,), tolerance=.029):
    measurements = []
    for x,y,z in points:
        for offset in offsets:
            measurements.append(probe.floor((x+offset,y,z)))
    failures = [q for q in measurements if q["delta_m"] is None or abs(q["delta_m"])>tolerance]
    maximum = max((abs(q["delta_m"]) for q in measurements if q["delta_m"] is not None),default=None)
    return {"test_count":len(measurements),"max_delta_m":maximum,"failures":failures,
            "by_component":sorted({q["component"] for q in measurements if q["component"]})}


def path_detail(probe, path, support_tolerance=.029):
    return {"stations":[xyz(p) for p in path],
            "support":exact_support(probe,path,tolerance=support_tolerance),
            "body":probe.volume(path),"headroom":probe.headroom(path)}


def stairs(probe, objects):
    result = {}
    for low,high in pairwise(LEVEL):
        key = f"stairs-{low}-{high}"
        lo,hi = LEVEL[low],LEVEL[high]
        mid = (lo+hi)*.5
        count = ceil((mid-lo)/.17)
        first = [(STAIR_WEST,STAIR_FRONT+(STAIR_BACK-STAIR_FRONT)*(i+.5)/count,
                  lo+(mid-lo)*(i+1)/count) for i in range(count)]
        second = [(STAIR_EAST,STAIR_BACK+(STAIR_FRONT-STAIR_BACK)*(i+.5)/count,
                   mid+(hi-mid)*(i+1)/count) for i in range(count)]
        lower = (STAIR_WEST,336.91,lo)
        turn = [(STAIR_WEST,STAIR_TURN,mid),(STAIR_EAST,STAIR_TURN,mid)]
        upper = (STAIR_EAST,336.91,hi)
        route = [lower,*first,*turn,*second,upper]
        result[key] = {
            "treads_by_flight":[count,count],
            "tread_depth_m":(STAIR_BACK-STAIR_FRONT)/count,
            "riser_height_m":(hi-lo)/(2*count),
            "lowest_highest_landing": [xyz(lower),xyz(upper)],
            "platform_mid_xyz": [xyz(q) for q in turn],
            "geometry_bounds":bounds(objects[key]),
            "stations":[xyz(q) for q in route],
            "support":exact_support(probe,route,(-.23,0,.23)),
            "body":probe.volume(route),
            "headroom":probe.headroom(route),
        }
    return result


def approach_floor(probe, level):
    z = LEVEL[level]
    outside = (STAIR_DOOR_X,333.72,z)
    threshold = (STAIR_DOOR_X,STAIR_DOOR_Y,z)
    safe = (STAIR_DOOR_X,336.40,z)
    west = (STAIR_WEST,336.40,z)
    east = (STAIR_EAST,336.40,z)
    return {
        "outside_to_threshold":path_detail(probe,[outside,threshold,safe]),
        "west_flight_approach":path_detail(probe,[safe,west,(STAIR_WEST,336.91,z)]),
        "east_flight_arrival":path_detail(probe,[(STAIR_EAST,336.91,z),east,safe]),
    }


def escalators(probe, objects):
    result = {}
    for (low,high),lanes in ESCALATORS.items():
        lo,hi = LEVEL[low],LEVEL[high]
        n = ceil((hi-lo)/.174)
        for i,x in enumerate(lanes,1):
            key = f"escalator-{low}-{high}-{i}"
            ya,yb = ESCALATOR_BOTTOM_Y,ESCALATOR_TOP_Y
            route = [(x,ya-.51,lo),(x,ya-.26,lo)]
            route += [(x,ya+(yb-ya)*(j+.5)/n,lo+(hi-lo)*(j+1)/n) for j in range(n)]
            route += [(x,yb+.26,hi),(x,yb+.51,hi)]
            result[key] = {
                "treads":n,"geometry_bounds":bounds(objects[key+"-treads"]),
                "stations":[xyz(q) for q in route],
                "support":exact_support(probe,route,(-.23,0,.23)),
                "body":probe.volume(route),
                "headroom":probe.headroom(route),
            }
    return result


def lifts(probe, objects):
    result = {}
    for level,z in LEVEL.items():
        key = f"{level}-lift-doors"
        obj = objects[key]
        lo,hi = bounds(obj)
        through = []
        for y in (341.24,341.54,341.85):
            pos,hit = probe.ray((442.87,y,z+1.10),(1,0,0),2.3)
            through.append({"station_y":y,"hit":pos,"component":hit})
        result[level] = {"object_bounds":[lo,hi],"lobby_to_door_rays":through,
                         "mesh_polygons":len(obj.data.polygons)}
    result["shaft_or_car_candidate_ids"] = [
        key for key in sorted(objects) if any(k in key.lower() for k in ("carriage","lift","elevator","shaft"))
    ]
    return result


def paths_from_manifest(probe):
    manifest = json.loads(MODEL.read_text(encoding="utf-8"))
    chosen = {p["id"]: p["points"] for p in manifest["paths"] if p["id"] in {
        "north-court-to-L1-core","south-court-to-L1-lobby","main-stair-to-L5",
        "main-stair-to-B1","room-case-B1-HOT",
        "room-case-L5-PASTRY","room-case-L5-PASTRY-OVENS","room-case-L5-ROOM-A",
        "atrium-gallery-return-L2","atrium-gallery-return-L3",
    }}
    return {key:path_detail(probe, points) for key,points in chosen.items()}


def find_flat_route(probe, a, b):
    z = a[2]
    pitch = .32
    focus = ((364,304),(453,365))
    steps = ((0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1))

    def xy(point):
        return tuple(round(x/pitch) for x in point[:2])

    def metric(point):
        return (point[0]*pitch,point[1]*pitch,z)

    @lru_cache(maxsize=None)
    def floor(point):
        res = probe.floor(point,drop=.055,start=.08)
        if res["delta_m"] is None or abs(res["delta_m"])>.024:
            return False
        hit,_ = probe.ray((point[0],point[1],z+.060),(0,0,1),1.88)
        return hit is None

    def connective(p, q):
        scale = max(1,ceil((Vector(q)-Vector(p)).length/pitch))
        if not all(floor(tuple(Vector(p).lerp(Vector(q),i/scale))) for i in range(scale+1)):
            return False
        return probe.volume([p,q],radius=.245,levels=(.43,1.08,1.72,1.91))["hit_count"] == 0

    start,finish = xy(a),xy(b)
    if not connective(a,metric(start)) or not connective(metric(finish),b):
        return {"found":False,"reason":"end-station did not connect to test grid",
                "start":xyz(a),"end":xyz(b),"grid_endpoints":[xyz(metric(start)),xyz(metric(finish))]}
    came = {start:None}
    cost = {start:0.0}
    queue = [(0,start)]
    while queue:
        _,p = heappop(queue)
        if p==finish:
            break
        for dx,dy in steps:
            q = p[0]+dx,p[1]+dy
            target = metric(q)
            if not(focus[0][0]<target[0]<focus[1][0] and focus[0][1]<target[1]<focus[1][1]):
                continue
            length = cost[p]+hypot(dx,dy)
            if length+1e-6>=cost.get(q,1e9):
                continue
            if not floor(target) or not connective(metric(p),target):
                continue
            came[q],cost[q] = p,length
            heappush(queue,(length+hypot(finish[0]-q[0],finish[1]-q[1]),q))
    if finish not in came:
        return {"found":False,"reason":"no route with the chosen test width","start":xyz(a),"end":xyz(b)}
    chain = [b]
    at = finish
    while at is not None:
        chain.append(metric(at))
        at = came[at]
    points = [a,*reversed(chain)]
    simple = [a]
    i = 0
    while i < len(points)-1:
        last = max(j for j in range(i+1,min(len(points),i+54)) if connective(points[i],points[j]))
        simple.append(points[last])
        i = last
    dense = []
    for p,q in pairwise(simple):
        sizes = max(1,ceil((Vector(q)-Vector(p)).length/.21))
        dense.extend(tuple(Vector(p).lerp(Vector(q),i/sizes)) for i in range(sizes))
    dense.append(b)
    row = path_detail(probe,dense)
    row["map_points"] = [xyz(p) for p in simple]
    row["length_m"] = sum((Vector(q)-Vector(p)).length for p,q in pairwise(simple))
    row["found"] = True
    return row


def horizontal_connections(probe):
    return {
        "L1_north_internal_to_east_stair": find_flat_route(
            probe,(402.,364.8,13.45),(439.8,333.72,13.45)),
        "L4_escalator_to_east_stair": find_flat_route(
            probe,(392.76,338.05,25.5),(439.8,332.78,25.5)),
        "L5_east_stair_to_pastry_door": find_flat_route(
            probe,(439.8,332.78,29.4),(390.15,349.32,29.4)),
        "L5_east_stair_to_room_A": find_flat_route(
            probe,(439.8,332.78,29.4),(432.10,346.62,29.4)),
    }


def object_tree(obj):
    return BVHTree.FromPolygons([tuple(obj.matrix_world@v.co) for v in obj.data.vertices],
                                [tuple(f.vertices) for f in obj.data.polygons])


def basement_ground_readback(scene,repair):
    from vertical_repair import GROUND, RETAINING, _inside, lookup
    old = lookup(scene,"R10/SITE/GROUND")
    new = lookup(scene,GROUND)
    liner = lookup(scene,RETAINING)
    old_state = old.hide_get()
    old.hide_set(False)
    bpy.context.view_layer.update()
    try:
        original_tree = object_tree(old)
        replacement_tree = object_tree(new)
        wall_tree = object_tree(liner)
        basement = object_tree(lookup(scene,"slab-B1"))
    finally:
        old.hide_set(old_state)
        bpy.context.view_layer.update()
    outline = [Vector(p) for p in repair["basement"]["outline_world_xy"]]
    polygon = list(zip(outline,outline[1:]+outline[:1]))
    intrusions = []
    same_outside = []
    still_inside = 0
    cells = 0
    for x in range(344,460):
        for y in range(301,367):
            point = (x+.37,y+.23)
            p = (*point,18.)
            old_hit = original_tree.ray_cast(p,(0,0,-1),14.)[0]
            new_hit = replacement_tree.ray_cast(p,(0,0,-1),14.)[0]
            if not _inside(point,polygon):
                if old_hit is not None and new_hit is not None:
                    same_outside.append(abs(old_hit.z-new_hit.z))
                continue
            if basement.ray_cast((*point,9.30),(0,0,-1),.50)[0] is None:
                continue
            cells += 1
            if old_hit is not None and 9.08<=old_hit.z<=13.18:
                intrusions.append(xyz(old_hit))
            still_inside += new_hit is not None
    feet = []
    old_liner_hits = []
    pts = [liner.matrix_world@v.co for v in liner.data.vertices]
    for i in range(0,len(pts)-3,28):
        a,b = pts[i:i+2]
        blend = a.lerp(b,.6)
        lower = wall_tree.ray_cast((blend.x,blend.y,8.5),(0,0,1),1.8)[0]
        if lower is not None:
            floor = basement.ray_cast((blend.x,blend.y,9.15),(0,0,-1),.5)[0]
            if floor is not None:
                feet.append(abs(lower.z-floor.z))
        surface = original_tree.ray_cast((blend.x,blend.y,18),(0,0,-1),13.)[0]
        top = wall_tree.ray_cast((blend.x,blend.y,14),(0,0,-1),6.)[0]
        if surface is not None and top is not None and 9.08<surface.z<13.40:
            old_liner_hits.append(abs(top.z-surface.z))
    return {
        "grid_spacing_m":1.0,"basement_floor_grid_samples":cells,
        "original_intrusions_between_B1_and_L1_underside":len(intrusions),
        "original_intrusion_xyz":intrusions,"remaining_ground_inside_grid_samples":still_inside,
        "outside_reference_pairs":len(same_outside),"outside_max_delta_m":max(same_outside,default=None),
        "liner_foot_pairs":len(feet),"liner_foot_max_delta_m":max(feet,default=None),
        "liner_top_reference_pairs":len(old_liner_hits),
        "liner_top_max_delta_m":max(old_liner_hits,default=None),
    }


def saved_meshes(objects):
    kinds = ("stairs-", "service-stair-", "atrium-guard-", "-lift-doors", "escalator-", "slab-")
    return {key: {"bounds_world":bounds(obj),"vertices":len(obj.data.vertices),
                  "role":obj.get("role"),"evidence_state":obj.get("evidence_state"),
                  "source_ids":obj.get("source_ids_json")}
            for key,obj in objects.items() if any(k in key for k in kinds)}


def brief(audit):
    for name in ("stairs","escalators","existing_paths"):
        for key,row in audit[name].items():
            counts = {tag:sum(hit["component"]==tag for hit in row["body"]["hits"])
                      for tag in sorted({hit["component"] for hit in row["body"]["hits"]})}
            print(name,key,"support_fail",len(row["support"]["failures"]),
                  "body_hit",row["body"]["hit_count"],counts,"low_head",row["headroom"]["below_probe_height_count"],
                  "headroom",row["headroom"]["minimum_returned_m"],
                  "problem",row["support"]["failures"][:2],flush=True)
    for level,area in audit["stairs_floor_connections"].items():
        for key,row in area.items():
            print("floor approach",level,key,"support_fail",len(row["support"]["failures"]),
                  "body_hit",row["body"]["hit_count"],"low_head",row["headroom"]["below_probe_height_count"],
                  row["body"]["hits"][:2],flush=True)


def main():
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    source = digest(R10)
    if source != EXPECTED_SOURCE:
        raise ValueError(f"Unexpected R10 input {source}")
    bpy.ops.wm.open_mainfile(filepath=str(R10))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    if "--repair" in args:
        sys.path.insert(0,str(HERE))
        from vertical_repair import apply
        repair = apply(scene)
        bpy.context.view_layer.update()
    else:
        repair = None
    copy_digest = None
    if "--reopen" in args:
        output = HERE / "取证暂存"
        output.mkdir(exist_ok=True)
        scratch = output / "松涛园交通修正独立副本.blend"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(scratch),compress=True,relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(scratch))
        copy_digest = digest(scratch)
        bpy.context.view_layer.update()
        scene = bpy.context.scene
    probe = Probe(scene)
    objects = by_id(scene)
    audit = {
        "source_sha256":source,"source_sha256_after":digest(R10),"repair":repair,
        "probe_scope":"R10 saved mesh viewed from model centreline and a 0.49 m test body",
        "derived_copy_reopened_sha256":copy_digest,
        "levels_z_m":LEVEL,
        "stairs":stairs(probe,objects),
        "stairs_floor_connections":{floor:approach_floor(probe,floor) for floor in LEVEL},
        "escalators":escalators(probe,objects),"lifts":lifts(probe,objects),
        "existing_paths":paths_from_manifest(probe),
        "mesh_index":saved_meshes(objects),
    }
    if "--corridors" in args:
        audit["horizontal_connections"] = horizontal_connections(probe)
    if repair and "--basement-survey" in args:
        audit["basement_ground_grid"] = basement_ground_readback(scene,repair)
    suffix = "_修正" if repair else "_原版逐段"
    (HERE / f"保存版通行回读{suffix}.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
    brief(audit)
    for key,row in audit.get("horizontal_connections",{}).items():
        print("horizontal",key,row.get("found"),row.get("length_m"),row.get("reason"),
              row.get("body",{}).get("hit_count"),flush=True)
    if "basement_ground_grid" in audit:
        print("basement ground", {k:v for k,v in audit["basement_ground_grid"].items()
                                  if k!="original_intrusion_xyz"},flush=True)


if __name__=="__main__":
    main()

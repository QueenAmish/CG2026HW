"""Non-destructive assembly and independent saved-mesh audit for campus props."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from prop_assets162 import contact_points, make, yaw


PREFIX = "R162/PROPS/"
COLLECTION = "R16.2 · 生活细节"
REVISION = "R162-PROP-R01"
ORIGIN = "EPSG:32649 / V01 E734809.838419 N2556389.194633; X east, Y north, Z up; EGM2008 display metres"
CONTACT_TOLERANCE = .03


def read_json(name):
    return json.loads((HERE / name).read_text(encoding="utf-8-sig"))


def rows():
    return read_json("落位.json")["placements"]


def object_id(obj):
    return obj.get("component_id") or obj.name


def world_box(obj):
    coords = np.asarray([tuple(obj.matrix_world @ Vector(co)) for co in obj.bound_box])
    return coords.min(axis=0), coords.max(axis=0)


class SavedSurfaces:
    def __init__(self, scene, records):
        self.deps = bpy.context.evaluated_depsgraph_get()
        self.objects = defaultdict(list)
        keys = {key for row in records for key in row["support"]}
        for obj in scene.objects:
            if obj.type != 'MESH' or not obj.data.polygons or obj.hide_render:
                continue
            oid = object_id(obj)
            if oid in keys:
                lo, hi = world_box(obj)
                self.objects[oid].append((obj, obj.matrix_world.inverted(), lo, hi))

    def height(self, row, x, y, around):
        part = row.get("support_part", row["part"] if row["part"].startswith("SYSU-SC-DRAFT-PART") else "")
        z0, z1 = around
        found = []
        for name in row["support"]:
            for obj, inverse, lo, hi in self.objects[name]:
                if part and obj.get("part_id", "") != part:
                    continue
                if not (lo[0]-.001 <= x <= hi[0]+.001 and lo[1]-.001 <= y <= hi[1]+.001
                        and lo[2] <= z1 and hi[2] >= z0):
                    continue
                start = inverse @ Vector((x,y,z1))
                stop = inverse @ Vector((x,y,z0))
                vector = stop - start
                hit, location, normal, face = obj.ray_cast(
                    start, vector, distance=vector.length, depsgraph=self.deps
                )
                if hit:
                    z = (obj.matrix_world @ location).z
                    n = (inverse.to_3x3().transposed() @ normal).normalized()
                    if n.z > .72:
                        found.append((float(z), name, int(face), float(n.z)))
        return max(found, default=None, key=lambda hit: hit[0])


def seat(row, surfaces):
    center = row["center_m"]
    turn = yaw(row["yaw_degrees"])
    contacts = contact_points(row)
    window = row["probe_m"]
    samples = []
    for u, v in contacts:
        d = turn @ Vector((u,v,0.))
        x, y = center[0]+d.x, center[1]+d.y
        hit = surfaces.height(row, x, y, window)
        if hit is None:
            raise ValueError(f"{row['id']} contact cannot find its support at ({x:.3f}, {y:.3f}), z {window}")
        samples.append(hit)
    values = np.array([sample[0] for sample in samples])
    a = np.column_stack((np.asarray(contacts), np.ones(len(contacts))))
    slope_x, slope_y, elevation = np.linalg.lstsq(a, values, rcond=None)[0]
    tilt = math.hypot(slope_x,slope_y)
    residual = float(np.max(abs(a @ [slope_x,slope_y,elevation] - values)))
    default_slope = .034 if row["support_type"] == "desktop" else .115
    if tilt > row.get("max_grade", default_slope) or residual > .016:
        raise ValueError(f"{row['id']} support slopes {tilt:.3f} m/m with {residual:.3f} m residual")
    shape = make(row)
    # Only feet conform. Tops remain level and posts stay plumb when set on frogged paving.
    if row["support_type"] == "desktop":
        conform_top = max(.012, max(v[2] for v in shape.vertices)*.55)
        inset = .0004
    else:
        conform_top = .138
        inset = .0018
    shape.vertices = [(u,v,z + (slope_x*u + slope_y*v)*max(0.,1.-max(0.,z)/conform_top))
                      for u,v,z in shape.vertices]
    obj = shape.object("R16.2 · " + row["label"])
    obj.location = (center[0], center[1], elevation-inset)
    obj.rotation_euler = turn.to_euler()
    obj["component_id"] = PREFIX + row["id"]
    obj["entity_id"] = "SYSU-SC-R162-PROP-" + row["id"].replace("/", "-")
    obj["part_id"] = row["part"]
    obj["geometry_revision"] = REVISION
    obj["role"] = "furniture" if row["kind"] in {"bench","cart","rack"} else "equipment"
    obj["evidence_state"] = row["evidence_state"]
    obj["source_record_id"] = ", ".join(row["evidence"])
    obj["support_components"] = ", ".join(dict.fromkeys(s[1] for s in samples))
    obj["mounting_basis"] = row["support_type"]
    obj["site_scope"] = row["area"]
    if row.get("level"):
        obj["level_id"] = row["level"]
    if row.get("room"):
        obj["room_id"] = row["room"]
    return obj


def remove_objects(items):
    for obj in items:
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data and data.users == 0:
            bpy.data.meshes.remove(data)


def apply(scene, records=None):
    """Generate all props in a separate collection using active saved triangles as support."""
    records = rows() if records is None else records
    by_id = {row["id"]: row for row in records}
    if len(by_id) != len(records):
        raise ValueError("Duplicate source placement identifier")
    coll = bpy.data.collections.get(COLLECTION)
    if coll is not None and coll.name not in scene.collection.children:
        raise RuntimeError(f"Existing collection {COLLECTION} is not attached to the target scene root")
    surface = SavedSurfaces(scene, records)
    new = []
    try:
        for row in records:
            new.append(seat(row, surface))
    except Exception:
        remove_objects(new)
        raise
    if coll is None:
        coll = bpy.data.collections.new(COLLECTION)
        scene.collection.children.link(coll)
    prior = [o for o in coll.objects if object_id(o).startswith(PREFIX)
             and object_id(o)[len(PREFIX):] in by_id]
    remove_objects(prior)
    for obj, row in zip(new, records):
        obj.name = "R16.2 · " + row["label"]
        coll.objects.link(obj)
    scene.view_layers[0].update()
    return {"collection":coll.name,"revision":REVISION,"coordinate_system":ORIGIN,"components":len(new),
            "faces":sum(len(obj.data.polygons) for obj in new),
            "regions":dict(Counter(row["area"] for row in records)),
            "represented_views":sorted({view for row in records for view in row.get("views", [])})}


def point_segment(p,a,b):
    d = b-a
    alpha = float(np.clip(np.dot(p-a,d) / max(np.dot(d,d),1e-13),0.,1.))
    return float(np.linalg.norm(p-a-alpha*d))


def convex_outline(points):
    def cross(o,a,b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])

    def half(vertices):
        shell = []
        for p in vertices:
            while len(shell)>1 and cross(shell[-2],shell[-1],p) <= 1e-10:
                shell.pop()
            shell.append(p)
        return shell

    points = sorted({tuple(x) for x in points})
    return np.asarray(half(points)[:-1] + half(reversed(points))[:-1])


def distance_to_hull(segment, hull):
    a, b = segment
    edges = np.roll(hull, -1, axis=0) - hull
    ba = b-a
    near = float('inf')
    def cross(u,v):
        return float(u[0]*v[1]-u[1]*v[0])
    if all(cross(v,a-o)>=0 for o,v in zip(hull,edges)) or all(cross(v,b-o)>=0 for o,v in zip(hull,edges)):
        return 0.
    for o, edge in zip(hull,edges):
        test = cross(ba,edge)
        if abs(test) > 1e-10:
            r = o-a
            t, u = cross(r,edge)/test, cross(r,ba)/test
            if 0. <= t <= 1. and 0. <= u <= 1.:
                return 0.
        c = o+edge
        near = min(near,point_segment(a,o,c),point_segment(b,o,c),point_segment(o,a,b))
    return near


def clearance(obj, row, paths):
    lo, hi = world_box(obj)
    boundary = np.asarray([tuple(obj.matrix_world @ Vector(pt))[:2] for pt in obj.bound_box])
    envelope = convex_outline(boundary)
    visits = []
    for route in paths:
        if route["group"] not in row.get("route_groups", []):
            continue
        points = np.asarray(route["points"], dtype=float)
        right_height = ((points[:-1,2].max(initial=-9999.) < lo[2]-1.8)
                        or (points[1:,2].min(initial=9999.) > hi[2]+.035))
        if right_height:
            continue
        need = route["clearance_m"]
        delta = 9999.
        for a,b in zip(points[:-1],points[1:]):
            if max(a[2],b[2]) < lo[2]-1.8 or min(a[2],b[2]) > hi[2]+.035:
                continue
            outside_box = (max(a[0],b[0]) < lo[0]-10. or min(a[0],b[0]) > hi[0]+10.
                           or max(a[1],b[1]) < lo[1]-10. or min(a[1],b[1]) > hi[1]+10.)
            if outside_box:
                continue
            delta = min(delta,distance_to_hull((a[:2],b[:2]),envelope))
        if delta < 9999.:
            visits.append({"id":route["id"],"distance_m":round(delta,4),"reserved_m":need})
    visits.sort(key=lambda item:item["distance_m"]-item["reserved_m"])
    return visits


def ray_foot(obj, inverse, x, y, expected, depsgraph):
    start = inverse @ Vector((x,y,expected-.045))
    stop = inverse @ Vector((x,y,expected+.045))
    delta = stop-start
    hit, co, _, face = obj.ray_cast(start,delta,distance=delta.length,depsgraph=depsgraph)
    return ((obj.matrix_world @ co).z,int(face)) if hit else None


def near_roots(scene):
    roots = []
    for obj in scene.objects:
        if obj.type!='EMPTY' or obj.hide_render:
            continue
        key = object_id(obj)
        woody_groups = ("R16/TREES/", "R151/LANDSCAPE/TREE/", "R151/LANDSCAPE/SHORE-PALM/",
                        "R152/SHORE/LOW-PALM/", "R10-T-", "R10-U-")
        song_tree = key.startswith("R12/PLANT/") and "/TREE-" in key.upper()
        if obj.get("role")=="tree_root" or key.startswith(woody_groups) or song_tree:
            x,y,z = obj.matrix_world.translation
            diameter = obj.get("dbh_m", .70)
            reserve = max(.45,float(diameter)*.64) + .30
            roots.append((key,np.asarray((x,y)),z,reserve))
    return roots


def review(scene, records=None):
    """On an independently opened save, cast through the actual feet and support meshes."""
    all_records = records is None
    records = rows() if all_records else records
    controls = read_json("通行控制.json")
    paths = controls["routes"]
    catalog = {row["id"] for row in records}
    source_ids = {record["id"] for record in read_json("evidence.json")["sources"]}
    surfaces = SavedSurfaces(scene, records)
    roots = near_roots(scene)
    live = defaultdict(list)
    faults = []
    detail = []
    for obj in scene.objects:
        key = object_id(obj)
        if key.startswith(PREFIX):
            live[key[len(PREFIX):]].append(obj)
    if all_records:
        faults.extend([f"Unexpected saved prop {key}" for key in sorted(set(live)-catalog)])
    physical = []
    for row in records:
        key = row["id"]
        found = live[key]
        if len(found) != 1 or found[0].type != 'MESH' or not found[0].data.polygons:
            faults.append(f"{key}: expected one editable saved mesh, found {len(found)}")
            continue
        obj = found[0]
        lo, hi = world_box(obj)
        detail.append(item := {"id":PREFIX+key,"area":row["area"],"faces":len(obj.data.polygons),
                               "room":row.get("room"),"source":row["evidence"],
                               "bounds_m":[lo.tolist(),hi.tolist()],"feet":[]})
        physical.append((row,obj))
        if scene.collection.children.get(COLLECTION) not in obj.users_collection:
            faults.append(f"{key}: mesh outside the prop collection")
        expected_meta = {"part_id":row["part"],"geometry_revision":REVISION,
                         "evidence_state":row["evidence_state"],"source_record_id":", ".join(row["evidence"])}
        if row.get("level"):
            expected_meta["level_id"] = row["level"]
        if row.get("room"):
            expected_meta["room_id"] = row["room"]
        if (any(obj.get(k)!=v for k,v in expected_meta.items()) or obj.hide_render
                or not obj.data.materials or not obj.data.attributes.get("局部使用痕迹")
                or not set(row["evidence"]) <= source_ids):
            faults.append(f"{key}: saved metadata or surface finish missing")
        if np.linalg.norm(np.array(tuple(obj.matrix_world.translation)[:2])-row["center_m"])>.012:
            faults.append(f"{key}: saved XY differs from placement")
        inverse = obj.matrix_world.inverted()
        for u,v in contact_points(row):
            x,y,_ = obj.matrix_world @ Vector((u,v,0.))
            seat_hit = surfaces.height(row,x,y,row["probe_m"])
            if seat_hit is None:
                faults.append(f"{key}: saved support triangle disappeared near [{x:.3f}, {y:.3f}]")
                continue
            z,owner,face,nz = seat_hit
            bottom = ray_foot(obj,inverse,x,y,z,surfaces.deps)
            if bottom is None:
                faults.append(f"{key}: saved foot mesh does not intersect contact ray near [{x:.3f}, {y:.3f}]")
                continue
            error = round(bottom[0]-z, 6)
            item["feet"].append({"xy_m":[round(x,5),round(y,5)],"owner":owner,"owner_face":face,
                                 "normal_z":round(nz,5),"prop_face":bottom[1],"gap_m":error})
            if abs(error)>CONTACT_TOLERANCE:
                faults.append(f"{key}: gap {error:.4f} m at [{x:.3f}, {y:.3f}]")
        visits = clearance(obj,row,paths)
        item["routes_checked"] = len(visits)
        item["nearest_routes"] = visits[:4]
        faults.extend(f"{key}: enters reserved walking space on {visit['id']}"
                      for visit in visits if visit["distance_m"]<visit["reserved_m"])
        if row.get("route_groups") and not visits:
            faults.append(f"{key}: nearby passage control missing")
        reserves = [a for a in controls.get("open_areas", []) if a["group"] in row.get("route_groups", [])
                    and a["height"][0] <= hi[2] and a["height"][1] >= lo[2]]
        if reserves:
            envelope = convex_outline([tuple(obj.matrix_world @ Vector(pt))[:2] for pt in obj.bound_box])
            item["activity_spaces_checked"] = len(reserves)
            for region in reserves:
                outline = convex_outline(region["outline"])
                # Check both directions to cover a footprint enclosed by the reserve.
                def touches(a,b):
                    return any(distance_to_hull((x,y),b)<.001 for x,y in zip(a,np.roll(a,-1,axis=0)))
                if touches(outline,envelope) or touches(envelope,outline):
                    faults.append(f"{key}: enters reserved activity space {region['id']}")
        if row["support_type"]=="outdoor_ground":
            envelope = convex_outline([tuple(obj.matrix_world @ Vector(pt))[:2] for pt in obj.bound_box])
            checks = []
            for root_id, xy, z, reserve in roots:
                if abs(z-lo[2])>2.5 or np.linalg.norm(xy-np.asarray(row["center_m"]))>7.5:
                    continue
                distance = distance_to_hull((xy,xy),envelope)
                checks.append({"id":root_id,"distance_m":round(distance,4),"reserve_m":round(reserve,4)})
                if distance<reserve:
                    faults.append(f"{key}: overlaps root clearance {root_id}")
            item["roots_checked"] = sorted(checks,key=lambda vote:vote["distance_m"])[:4]

    # Distinct small props should occupy distinct footprints. Declared rack/bicycle pairs
    # have individual tyre/foot checks and are checked in close-up for their physical interlock.
    for j,(a,first) in enumerate(physical):
        lo,hi = world_box(first)
        for b,second in physical[j+1:]:
            if a.get("assembly") and a["assembly"]==b.get("assembly"):
                continue
            bl,bh = world_box(second)
            overlap = np.minimum(hi,bh)-np.maximum(lo,bl)
            if np.all(overlap>.012):
                faults.append(f"{a['id']} and {b['id']}: saved object envelopes overlap")
    max_error = max((abs(foot["gap_m"]) for item in detail for foot in item["feet"]),default=0.)
    return {"passed":not faults,"faults":faults,"collection":COLLECTION,"revision":REVISION,
            "coordinate_system":ORIGIN,"tested":len(detail),"triangle_contacts":sum(len(x["feet"]) for x in detail),
            "max_abs_gap_m":max_error,"tolerance_m":CONTACT_TOLERANCE,"placements":detail}

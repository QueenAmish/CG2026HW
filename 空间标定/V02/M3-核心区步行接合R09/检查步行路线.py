"""Probe foot support and body clearance along the actual saved walk lines."""

from math import ceil
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
import blender_m31 as r08
from blender_campus_environment import DOWN, EAST, PAVING, PILOT, SURFACE, bounds_from_objects, overlap, read


def route_samples(points, spacing):
    result = [np.asarray(points[0])]
    for start, end in zip(np.asarray(points[:-1]), np.asarray(points[1:]), strict=True):
        length = np.linalg.norm(end[:2] - start[:2])
        if length < .0001:
            continue
        steps = ceil(length / spacing)
        result.extend(start + (end-start) * step/steps for step in range(1, steps+1))
    return np.asarray(result)


def bvh(objects, box, minimum_z, maximum_z):
    positions, triangles = [], []
    offset = 0
    low, high = np.asarray([box[0],box[1],minimum_z]), np.asarray([box[2],box[3],maximum_z])
    for obj in sorted(set(objects), key=lambda item: item.name):
        if obj.type != "MESH":
            continue
        data = obj.data
        data.calc_loop_triangles()
        if not len(data.loop_triangles):
            continue
        raw = np.empty(len(data.vertices) * 3, dtype=np.float32)
        ids = np.empty(len(data.loop_triangles) * 3, dtype=np.int32)
        data.vertices.foreach_get("co", raw)
        data.loop_triangles.foreach_get("vertices", ids)
        flat = ids.reshape(-1,3)
        matrix = np.asarray(obj.matrix_world)
        world = raw.reshape(-1,3) @ matrix[:3,:3].T + matrix[:3,3]
        point_set = world[flat]
        intersects = ((point_set.min(axis=1) <= high) & (point_set.max(axis=1) >= low)).all(axis=1)
        keep = flat[intersects]
        if not len(keep):
            continue
        used, remap = np.unique(keep.ravel(), return_inverse=True)
        positions.extend(world[used].tolist())
        triangles.extend((remap.reshape(-1,3)+offset).tolist())
        offset += len(used)
    if not triangles:
        return None
    return BVHTree.FromPolygons(positions, triangles, all_triangles=True)


def nearby(items, box):
    return [obj for obj in items if obj.type == "MESH" and overlap(bounds_from_objects([obj]), box)]


def sweep(objects, line, spec):
    observations = []
    failed = []
    support_tree, collision_tree = objects
    length = np.insert(np.cumsum(np.linalg.norm(np.diff(line[:,:2], axis=0), axis=1)), 0, 0.)
    previous = None
    names = ("left", "mid", "right")
    offsets = np.asarray([-spec["body_radius_m"], 0., spec["body_radius_m"]])
    for i, (x,y,expected) in enumerate(line):
        derivative = line[min(i+1,len(line)-1),:2] - line[max(0,i-1),:2]
        normal = np.asarray((-derivative[1],derivative[0])) / np.linalg.norm(derivative)
        hits = []
        reverse_winding = 0
        for offset in offsets:
            xy = np.asarray([x,y]) + normal*offset
            plane, n, _, _ = support_tree.ray_cast(Vector((*xy,expected+.43)), DOWN, 1.13)
            z = float(plane.z) if plane is not None and n.z > .35 else None
            reverse_winding += int(plane is not None and n.z < -.35)
            hits.append((xy,z))
        ground = hits[1][1]
        events = []
        if ground is None or any(z is None for _,z in hits):
            events.append("missing_support")
        if ground is not None:
            if previous is not None and abs(ground-previous[1]) > spec["max_adjacent_rise_m"]:
                events.append("unexpected_vertical_jump")
            if collision_tree is not None:
                for side, (xy,z) in zip(names,hits,strict=True):
                    if z is None:
                        continue
                    point = Vector((*xy,z+.065))
                    up = collision_tree.ray_cast(point, -DOWN, spec["headroom_test_m"]-.065)[0]
                    if up is not None:
                        events.append(f"overhead_{side}")
                if previous is not None:
                    for side, last, now in zip(names,previous[2],hits,strict=True):
                        a, z_a = last
                        b, z_b = now
                        if z_a is None or z_b is None:
                            continue
                        for height in (.40, .95, 1.58):
                            p = Vector((*a,z_a+height))
                            q = Vector((*b,z_b+height))
                            direction = q-p
                            if direction.length > .001 and collision_tree.ray_cast(p,direction.normalized(),direction.length)[0] is not None:
                                events.append(f"body_{side}_{height:.2f}")
            previous = (i, ground, hits)
        if events:
            failed.append({"station_m": float(length[i]), "xyz": [x,y,expected], "events": events})
        foot = [z for _,z in hits]
        observations.append({"station_m": float(length[i]), "xy": [x,y], "prior_guide_z": expected,
                             "visible_feet_z": foot, "eye_z": None if ground is None else ground + spec["eye_height_m"],
                             "reversed_winding_hits": reverse_winding})
    return observations, failed


def inspect_routes(root):
    terrain = bpy.data.collections[SURFACE].children
    _, detail = r08.active_buildings()
    index = read(root / "R09场景装配索引.json")
    authored = index["local_exterior_overrides"]
    bounds = {p: (authored[p]["bounds"] if p in authored else [*row["bounds_xyz"][0][:2], *row["bounds_xyz"][1][:2]])
              for p in detail for row in [read(root / "装配记录" / f"{p}.json")]}
    all_routes = []
    for route in read(root / "步行路线.json"):
        line = route_samples(route["points"], route["spacing_m"])
        lo, hi = line.min(axis=0), line.max(axis=0)
        box = (*list(lo[:2]-2.), *list(hi[:2]+2.))
        base = [obj for col in terrain if overlap(col["bounds_xy"], box) for obj in col.objects]
        base += nearby([obj for k in (PAVING,EAST,PILOT) for obj in bpy.data.collections[k].objects],box)
        configured = set(route["support_ids"])
        area_objects = []
        building_support = []
        for part in detail:
            if part == route["part"]:
                building_support = [o for o in detail[part].all_objects if o.get("component_id") in configured]
                if {o["component_id"] for o in building_support} != configured:
                    raise ValueError(f"缺失路线承托构件 {route['id']} {configured - {o['component_id'] for o in building_support}}")
            if overlap(bounds[part], box):
                area_objects.extend(nearby(detail[part].all_objects, box))
        floor = bvh(base+building_support, box,lo[2]-1.2,hi[2]+1.)
        envelope = bvh(area_objects+base,box,lo[2]+.05,hi[2]+2.2)
        samples, failures = sweep((floor,envelope),line,route)
        all_routes.append({"id": route["id"], "title": route["title"], "length_m": samples[-1]["station_m"],
                           "passed": not failures, "probes": len(samples), "samples": samples,
                           "reversed_winding_hits": sum(row["reversed_winding_hits"] for row in samples),
                           "flags": failures, "endpoint_xy_z": [line[-1][0],line[-1][1],samples[-1]["visible_feet_z"][1]]})
        print("WALK", route["id"], len(samples), len(failures), failures[:2], flush=True)
    return all_routes

"""Read the actual meshes of 117's rear window from a separate Blender process."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yard_layout import YardPlan


TOLERANCE = .0002
FACADE = "D117-L3-south-wall"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(folder, name):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def open_building(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False)
    meshes = [o for o in bpy.data.collections["Campus_Model"].all_objects if o.type == "MESH"]
    by_id = {o["component_id"]: o for o in meshes}
    require(len(meshes) == len(by_id), "Duplicate component IDs in saved collection")
    return by_id


def world_vertices(obj):
    return [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]


def fingerprint(obj):
    signature = sha256()
    coords = world_vertices(obj)
    signature.update(pack("<II", len(coords), len(obj.data.polygons)))
    for point in coords:
        signature.update(pack("<3f", *point))
    for poly in obj.data.polygons:
        ids = tuple(poly.vertices)
        signature.update(pack("<I", len(ids)))
        signature.update(pack("<" + "I" * len(ids), *ids))
    return signature.hexdigest()


def island_bounds(obj, frame):
    points = [(*frame.uv(p.x, p.y), p.z) for p in world_vertices(obj)]
    use_count = Counter(edge for poly in obj.data.polygons for edge in poly.edge_keys)
    require(all(n == 2 for n in use_count.values()), f"Open shell in {obj.name}")
    neighbors = [[] for _ in points]
    for edge in obj.data.edges:
        a, b = edge.vertices
        neighbors[a].append(b)
        neighbors[b].append(a)
    pending = set(range(len(points)))
    result = []
    while pending:
        queue = [pending.pop()]
        vertices = []
        while queue:
            i = queue.pop()
            vertices.append(points[i])
            for neighbor in neighbors[i]:
                if neighbor in pending:
                    pending.remove(neighbor)
                    queue.append(neighbor)
        lo = tuple(min(x) for x in zip(*vertices))
        hi = tuple(max(x) for x in zip(*vertices))
        result.append((lo, hi))
    return sorted(result)


def tree(obj):
    faces = [tuple(poly.vertices) for poly in obj.data.polygons]
    return BVHTree.FromPolygons(world_vertices(obj), faces)


def through(object_tree, frame, u, z):
    start = Vector(frame.xyz((u, -.055, z)))
    end = Vector(frame.xyz((u, .385, z)))
    along = end - start
    return object_tree.ray_cast(start, along.normalized(), along.length)[0] is not None


def verify(folder, baseline):
    model = read_json(folder, "model.json")
    detail = model["representative_rear_window"]
    frame = YardPlan(read_json(folder, "campus_input.json")["frozen_plan"])
    a, b, floor, head = detail["aperture_local_x_and_world_z_m"]
    target = floor + (head - floor) * detail["crossrail_height_fraction"]
    if baseline:
        base = open_building(baseline)
        old_ids = set(base)
        old_hashes = {name: fingerprint(obj) for name, obj in base.items()}
        old_frame = island_bounds(base[FACADE + "-profile-frames"], frame)
        old_rails = [(lo, hi) for lo, hi in old_frame
                     if abs(lo[0] - (a + .043)) < TOLERANCE
                     and abs(hi[0] - (b - .043)) < TOLERANCE
                     and abs((hi[2] + lo[2]) / 2 - (head - .35)) < TOLERANCE]
        require(len(old_rails) == 1, "Cannot find baseline transom in saved mesh")
        old_lo, old_hi = old_rails[0]

    after = open_building(folder)
    frame_id, glazing_id = detail["profile_component_ids"]
    if baseline:
        expected_changes = {FACADE + "-" + s for s in ("glazing", "profile-frames", "sills-heads")}
        changes = {name for name in old_ids & after.keys() if old_hashes[name] != fingerprint(after[name])}
        require(changes == expected_changes, f"Unexpected changes in saved world meshes: {changes}")
        require(set(after) - old_ids == {frame_id, glazing_id} and not old_ids - after.keys(),
                "Unexpected saved component additions or deletions")
        require(read_json(baseline, "model.json")["paths"] == model["paths"], "Route definitions changed")
    room = next(r for r in model["rooms"] if r["id"] == detail["room_id"])
    for cid in (frame_id, glazing_id):
        obj = after[cid]
        require(cid in room["fixture_ids"] and obj["room_id"] == room["id"],
                "Saved window attachment does not point to sample room")
        require(obj["evidence_state"] == "photo_estimated" and
                detail["source_ids"][0] in json.loads(obj["source_ids_json"]),
                "Window evidence state or reference missing")
    profiles = island_bounds(after[frame_id], frame)
    panes = island_bounds(after[glazing_id], frame)
    require(len(profiles) == 15 and len(panes) == 4, "Unexpected number of closed profile or glass meshes")
    new_rails = [(lo, hi) for lo, hi in profiles
                 if hi[0] - lo[0] > (b - a) * .9 and abs((lo[2] + hi[2]) / 2 - target) < TOLERANCE]
    require(len(new_rails) == 1, "Cannot find the new full-span transom")
    new_lo, new_hi = new_rails[0]
    zmid = (new_lo[2] + new_hi[2]) / 2
    require(abs(new_hi[2] - new_lo[2] - detail["crossrail_width_m"]) < TOLERANCE,
            "Wrong crossrail thickness in saved mesh")
    transom_ends = ((new_lo[0], a, new_lo[1], new_hi[1]),
                    (new_hi[0], b, new_lo[1], new_hi[1]))
    for joint, outer, depth_lo, depth_hi in transom_ends:
        wanted_lo, wanted_hi = sorted((joint, outer))
        require(any(max(abs(lo[0] - wanted_lo), abs(hi[0] - wanted_hi),
                        abs(lo[1] - depth_lo), abs(hi[1] - depth_hi)) < TOLERANCE
                    and lo[2] < new_lo[2] and hi[2] > new_hi[2] for lo, hi in profiles),
                "Transom end does not touch full-height jamb")
    midpoint = (a + b) / 2
    mullions = [(lo, hi) for lo, hi in profiles
                if abs((lo[0] + hi[0]) / 2 - midpoint) < TOLERANCE
                and abs(hi[0] - lo[0] - detail["mullion_width_m"]) < TOLERANCE
                and hi[2] - lo[2] > .40]
    require(len(mullions) == 2, "Saved mullion pieces missing")
    require(abs(mullions[0][1][2] - new_lo[2]) < TOLERANCE and
            abs(mullions[1][0][2] - new_hi[2]) < TOLERANCE, "Mullion does not meet the transom")

    frame_tree, glass_tree = tree(after[frame_id]), tree(after[glazing_id])
    shell_tree = tree(after[FACADE])
    ordinary_frame = tree(after[FACADE + "-profile-frames"])
    ordinary_glass = tree(after[FACADE + "-glazing"])
    interior_glass_rays = 0
    glass_edge_rays = 0
    for lo, hi in panes:
        require(abs(hi[1] - lo[1] - .012) < TOLERANCE, "Wrong glass thickness in the saved file")
        require(hi[0] - lo[0] > 1.0 and hi[2] - lo[2] > .4, "Glazing has insufficient clear area")
        for i in range(1, 6):
            for j in range(1, 6):
                x = lo[0] + (hi[0] - lo[0]) * i / 6
                z = lo[2] + (hi[2] - lo[2]) * j / 6
                require(through(glass_tree, frame, x, z), "Glass absent inside opening")
                require(not through(frame_tree, frame, x, z), "Unexpected obstructing window frame")
                require(not through(shell_tree, frame, x, z), "Wall does not contain a real opening")
                require(not through(ordinary_frame, frame, x, z) and
                        not through(ordinary_glass, frame, x, z), "A generic window survived in the same hole")
                interior_glass_rays += 1
        u_center, z_center = (lo[0] + hi[0]) * .5, (lo[2] + hi[2]) * .5
        for x, z in ((lo[0] + .001, z_center), (hi[0] - .001, z_center),
                     (u_center, lo[2] + .001), (u_center, hi[2] - .001)):
            require(through(glass_tree, frame, x, z) and through(frame_tree, frame, x, z),
                    "Glass edge is not seated in its profile")
            glass_edge_rays += 1
    positions = [(int((lo[0] + hi[0]) * .5 > midpoint), int((lo[2] + hi[2]) * .5 > zmid))
                 for lo, hi in panes]
    require(sorted(positions) == [(0, 0), (0, 1), (1, 0), (1, 1)], "Incorrect window grid")
    for i in range(1, 40):
        x = a + (b - a) * i / 40
        require(through(frame_tree, frame, x, zmid), "Gap along transom and perimeter")
        require(not through(glass_tree, frame, x, zmid), "Glass occupies center of solid transom")
    require(all(through(shell_tree, frame, x, z) for x, z in (
        (a - .012, zmid), (b + .012, zmid), (midpoint, floor - .012), (midpoint, head + .012),
    )), "Wall edges around opening missing")

    def rail(lo, hi):
        return {
            "fraction_up_from_sill": round(((lo[2] + hi[2]) / 2 - floor) / (head - floor), 6),
            "center_z_m": round((lo[2] + hi[2]) / 2, 6),
            "profile_height_m": round(hi[2] - lo[2], 6),
        }

    result = {
        "passed": True,
        "part_id": model["part_id"],
        "design_id": model["display_design_id"],
        "saved_sha256": sha256((folder / "model.blend").read_bytes()).hexdigest(),
        "sample_room": room["id"],
        "aperture_local_x_and_world_z_m": [a, b, floor, head],
        "closed_profile_islands": len(profiles),
        "closed_glass_islands": len(panes),
        "new_crossrail": rail(new_lo, new_hi),
        "clear_glass_rays": interior_glass_rays,
        "glass_edge_contact_rays": glass_edge_rays,
        "continuous_transom_rays": 39,
        "original_wall_reveal_edge_rays": 4,
    }
    if baseline:
        result.update({
            "baseline_sha256": sha256((baseline / "model.blend").read_bytes()).hexdigest(),
            "old_crossrail": rail(old_lo, old_hi),
            "changed_existing_components": sorted(changes),
            "added_components": sorted({frame_id, glazing_id}),
            "identical_existing_world_meshes": len(old_ids) - len(changes),
            "route_definitions_unchanged": True,
        })
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("baseline", type=Path, nargs="?")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    result = verify(args.building.resolve(), args.baseline.resolve() if args.baseline else None)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


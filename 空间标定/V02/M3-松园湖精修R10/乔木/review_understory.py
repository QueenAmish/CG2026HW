"""Read back the saved supplemental woodland and render the actual garden joint."""

import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent / "园林"
sys.path.insert(0, str(HERE))

from build_trees import R09_GRID
from build_understory import Arc
from surface import Ground
from verify_trees import world_bvh


DOWN = Vector((0, 0, -1))
EAST = Vector((1, 0, 0))
VIEWS_NORTH = {"北岸棕榈与后排树冠": ((284.85, 364.8, 13.5), (272.0, 395.4, 15.90), 36.5)}


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def append(path, label, scene):
    with bpy.data.libraries.load(str(path), link=False) as (src, data):
        if label not in src.collections:
            raise RuntimeError(f"{label} missing in {path.name}")
        data.collections = [label]
    scene.collection.children.link(data.collections[0])
    return data.collections[0]


def terrain_ray(bvh, x, y):
    return bvh.ray_cast(Vector((x, y, 60)), DOWN, 100)[0]


def bvh_for(obj, world=False):
    matrix = obj.matrix_world if world else None
    vertices = [(matrix @ v.co if world else v.co.copy()) for v in obj.data.vertices]
    return BVHTree.FromPolygons(vertices, [tuple(p.vertices) for p in obj.data.polygons])


def hedge_instances(depsgraph, design):
    boxes = []
    branch_sources = {}
    sources = set()
    seats = design["arc_hedge"]["id"]
    counts = Counter()
    for entry in depsgraph.object_instances:
        obj = entry.object.original
        if not entry.is_instance or entry.parent is None:
            continue
        origin = entry.parent.original
        if not (origin.get("entity_id") or "").startswith("R10-U-"):
            continue
        counts[origin.get("entity_id")] += 1
        sources.add(obj)
        if origin.get("entity_id") != seats:
            continue
        if obj.name not in branch_sources:
            branch_sources[obj.name] = bvh_for(obj)
        matrix = entry.matrix_world.copy()
        points = np.array([tuple(matrix @ Vector(corner)) for corner in obj.bound_box])
        boxes.append((points.min(0), points.max(0), matrix, matrix.inverted(), branch_sources[obj.name]))
    return boxes, counts, sources


def hedge_checks(dress, boxes, bench, soil_mesh):
    limits_low = np.array([entry[0] for entry in boxes])
    limits_high = np.array([entry[1] for entry in boxes])

    def shade_ray(x, y):
        ids = np.flatnonzero(np.all((limits_low[:, :2] <= [x, y]) & (limits_high[:, :2] >= [x, y]), axis=1))
        highest = None
        origin = Vector((x, y, 13.0))
        for i in ids:
            low, high, matrix, inverse, bvh = boxes[i]
            start = inverse @ origin
            direction = (inverse.to_3x3() @ DOWN).normalized()
            hit = bvh.ray_cast(start, direction, 4.0)[0]
            if hit is not None:
                z = (matrix @ hit).z
                highest = z if highest is None else max(z, highest)
        return highest

    dirt = []
    for s, id_, point in dress["existing_stems"]:
        hit = terrain_ray(soil_mesh, point[0], point[1])
        dirt.append({"base": id_, "height_delta_m": round(hit.z - dress["soil_top_m"], 7) if hit is not None else None})
    guide = Arc(dress["centerline_xy_m"])
    probes = []
    for start, stop in dress["leafed_intervals_along_arc_m"]:
        for s in np.linspace(start + .074, stop - .074, 25):
            c, along, across = guide.basis(s)
            for cross in (-.175, -.087, 0, .087, .175):
                p = c + across * cross
                q = shade_ray(p.x, p.y)
                probes.append(q - dress["soil_top_m"] if q is not None else None)
    hits = [v for v in probes if v is not None]
    bench.data.calc_loop_triangles()
    furniture = []
    for face in bench.data.loop_triangles:
        if face.normal.z < .9:
            continue
        tri = [bench.matrix_world @ bench.data.vertices[i].co for i in face.vertices]
        center = (tri[0] + tri[1] + tri[2]) / 3
        if center.z <= 11.0:
            continue
        foliage = shade_ray(center.x, center.y)
        furniture.append({"xyz_m": list(center), "leaf_above_seat": foliage is not None and foliage > center.z})
    return {
        "saved_parent_stems_against_soil": dirt, "top_ray_count": len(probes), "top_ray_hits": len(hits),
        "top_height_above_fill_quantiles_m": np.round(np.quantile(hits, [.05, .5, .95]), 5).tolist(),
        "requested_open_bench_arc_m": dress["bench_clear_interval_m"],
        "seat_and_back_near_horizontal_faces_checked": len(furniture),
        "upper_seat_probes_intercepted_by_leaves": sum(row["leaf_above_seat"] for row in furniture),
        "hedge_bounds_m": [limits_low.min(0).tolist(), limits_high.max(0).tolist()],
    }


def verify(scene, additions, garden, design):
    geo = {o.get("component_id"): o for o in garden.all_objects if o.type == "MESH"}
    support = bvh_for(geo[design["arc_hedge"]["soil_component"]], world=True)
    bench = geo["R10.GARDEN.pavilion.rest_bench"]
    ground = world_bvh(Ground.load(R09_GRID, (184, 303, 307, 414)).tris)
    deps = bpy.context.evaluated_depsgraph_get()
    boxes, instances, sources = hedge_instances(deps, design)
    old_hidden = {o.name for o in scene.objects if o in sources}
    rows = []
    failure = []
    for row in design["plants"]:
        id_ = row["id"]
        obj = additions.all_objects.get(f"{id_} · wood")
        shoot = additions.all_objects.get(f"{id_} · leaves")
        origin = obj.parent.matrix_world.translation
        hit = terrain_ray(ground, origin.x, origin.y)
        residual = abs(hit.z - origin.z) if hit is not None else None
        inside = obj.ray_cast(Vector((-1.5, 0, 0)), EAST, distance=3.0)
        crosses = inside[0] and inside[1].x < 0
        if residual is None or residual > .03 or not crosses or instances[id_] != len(shoot.data.vertices):
            failure.append(id_)
        rows.append({"id": id_, "xyz_m": list(origin), "independent_ray_residual_m": residual,
                     "grounded_wood": bool(crosses), "leaf_shoots": instances[id_],
                     "route_clearance_m": row["route_clearance_to_root_m"]})
    data = [*additions.children_recursive, *additions.all_objects, *sources]
    data += [o.data for o in sources] + [m for o in sources for m in o.data.materials]
    linked = [item.name for item in data if item.library is not None]
    hedge = hedge_checks(design["arc_hedge"], boxes, bench, support)
    if hedge["top_ray_hits"] / hedge["top_ray_count"] < .92 or hedge["upper_seat_probes_intercepted_by_leaves"]:
        failure.append("hedge cover or seat intrusion")
    if any(not isinstance(r["height_delta_m"], float) or abs(r["height_delta_m"]) > .03
           for r in hedge["saved_parent_stems_against_soil"]):
        failure.append("hedge soil")
    if linked or old_hidden:
        failure.append("external dependencies or visible shoot originals")
    report = {
        "library": "understory.blend", "sha256": sha(HERE / "understory.blend"),
        "unchanged_tree_library_sha256": sha(HERE / "trees.blend"),
        "garden_support_library_sha256": sha(GARDEN / "garden.blend"),
        "local_wooded_specimens": len(rows), "shoot_instances": sum(instances.values()),
        "max_saved_ground_residual_m": max(r["independent_ray_residual_m"] or 0 for r in rows),
        "minimum_root_clearance_to_buffered_route_m": min(r["route_clearance_m"] for r in rows),
        "external_datablocks": linked, "visible_shoot_originals": sorted(old_hidden), "hedge": hedge,
        "failure": failure, "plants": rows,
    }
    (HERE / "understory_review.json").write_text(json.dumps(report, indent=2, allow_nan=False, ensure_ascii=False) + "\n",
                                               encoding="utf-8")
    print({k: v for k, v in report.items() if k != "plants"})
    if failure:
        raise SystemExit(1)


def render(scene, views):
    sys.path.insert(0, str(GARDEN))
    from review_garden import VIEWS, context

    camera = context(scene, with_forest=True)
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.adaptive_threshold = .085
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = 960, 632
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .55
    folder = HERE / "验收图"
    for name in views:
        position, target, lens = (VIEWS | VIEWS_NORTH)[name]
        camera.location = position
        camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        camera.data.clip_end = 325
        scene.render.filepath = str(folder / ("林下_" + name + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", nargs="*", choices=["亭柱瓦面与退台", "湖亭与善思堂", *VIEWS_NORTH])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    design = json.loads((HERE / "understory_placement.json").read_text(encoding="utf-8"))
    scene = bpy.context.scene
    garden = append(GARDEN / "garden.blend", "R10_Garden", scene)
    added = append(HERE / "understory.blend", "R10_Understory", scene)
    bpy.context.view_layer.update()
    verify(scene, added, garden, design)
    if args.render is not None:
        render(scene, args.render or ["亭柱瓦面与退台", "湖亭与善思堂", *VIEWS_NORTH])

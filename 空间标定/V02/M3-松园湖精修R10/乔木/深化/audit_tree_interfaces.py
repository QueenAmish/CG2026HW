"""Use saved evaluated meshes to check tree contact at the two building entries."""

from collections import defaultdict
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
WHITE = V02 / "全校高精度白模"
UP = Vector((0, 0, 1))
CASES = {
    "386": {"model": "批次19/000287_善思堂/model.json", "camera": "04_善思堂南门", "path": "campus_arc_to_l2",
            "width": 2.10, "end_y": 358.01, "pixels": [(78, 179), (384, 272), (381, 265), (390, 274),
                                                    (472, 268), (275, 299), (132, 264)],
            "box": ((186, 306, 7), (246, 362, 24))},
    "371": {"model": "批次20/000274_校友之家/model.json", "camera": "06_同舟轩西廊", "path": "west_to_hall",
            "width": 1.60, "end_x": 336.24, "pixels": [(175, 180), (186, 255), (384, 241), (366, 262),
                                                    (271, 259), (222, 218), (238, 290)],
            "box": ((316, 358, 7), (350, 384, 22))},
}


def xyz(values):
    return [round(x, 5) for x in values]


def box_of(obj, matrix):
    corners = [matrix @ Vector(c) for c in obj.bound_box]
    return tuple(tuple(f(p[i] for p in corners) for i in range(3)) for f in (min, max))


def box_of_points(points):
    return tuple(tuple(f(p[i] for p in points) for i in range(3)) for f in (min, max))


def overlaps(a, b):
    return all(a[0][i] <= b[1][i] + .001 and b[0][i] <= a[1][i] + .001 for i in range(3))


def local_tree_name(entry):
    if entry.is_instance:
        owner = entry.parent.original if entry.parent else None
        if owner is None or owner.parent is None:
            return None, None
        return owner.parent.get("entity_id"), "shoot"
    owner = entry.object.original
    if owner.type != "MESH" or owner.parent is None:
        return None, None
    entity = owner.parent.get("entity_id")
    if owner.modifiers and any(m.type == "NODES" for m in owner.modifiers):
        return None, None
    return entity, "wood" if "wood" in owner.name else "frond"


def part_match(code, obj):
    cid = obj.get("component_id", obj.name)
    if code == "386":
        return cid.startswith(("entry.arc_stair.", "entry.west_side_step.", "entry.landing"))
    return cid.startswith(("west-deck-", "west-step-", "west-timber-rail", "west-walk"))


def build_bvh(objects):
    vertices = []
    polygons = []
    labels = []
    for obj in objects:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        for f in obj.data.polygons:
            polygons.append(tuple(i + offset for i in f.vertices))
            labels.append(obj.get("component_id", obj.name))
    return BVHTree.FromPolygons(vertices, polygons, epsilon=.0001), labels, box_of_points(vertices)


def path_data(code):
    case = CASES[code]
    model = json.loads((WHITE / case["model"]).read_text(encoding="utf-8"))
    path = next(row["points"] for row in model["paths"] if row["id"] == case["path"])
    if code == "386":
        path = [row for row in path if row[1] <= case["end_y"]]
    else:
        path = [[323.9, 366.255, 9.445], *[row for row in path if row[0] <= case["end_x"]]]
    return [Vector(p) for p in path]


def path_prisms(path, width):
    vertices = []
    faces = []
    for a, b in zip(path, path[1:]):
        x = (b - a).cross(UP).normalized() * width * .5
        lo = [a - x + UP * .07, a + x + UP * .07, b + x + UP * .07, b - x + UP * .07]
        first = len(vertices)
        vertices.extend(lo + [v + UP * 1.98 for v in lo])
        for quad in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            faces.append(tuple(first + i for i in quad))
    return BVHTree.FromPolygons(vertices, faces, epsilon=.0001), box_of_points(vertices)


def ray_vector(camera, scene, pixel):
    frame = camera.data.view_frame(scene=scene)
    minima, maxima = box_of_points(frame)
    x, y = ((pixel[0] + .5) / 544., 1 - (pixel[1] + .5) / 340.)
    toward = Vector((minima[0] + x * (maxima[0] - minima[0]),
                     minima[1] + y * (maxima[1] - minima[1]), frame[0].z))
    return camera.matrix_world.translation, (camera.matrix_world.to_3x3() @ toward).normalized()


def may_hit_ray(box, origin, direction):
    entry = 0
    exit_ = 200
    for low, high, start, axis in zip(box[0], box[1], origin, direction):
        if abs(axis) < 1.e-8:
            if not low <= start <= high:
                return False
            continue
        a = (low - start) / axis
        b = (high - start) / axis
        entry, exit_ = max(entry, min(a, b)), min(exit_, max(a, b))
        if exit_ < entry:
            return False
    return True


def audit(scene, output, moves):
    deps = bpy.context.evaluated_depsgraph_get()
    settings = {}
    for code, row in CASES.items():
        parts = [obj for obj in scene.objects if obj.type == "MESH" and part_match(code, obj)]
        if not parts:
            raise ValueError(f"Saved scene is missing building {code} geometry")
        construction, labels, span = build_bvh(parts)
        path = path_data(code)
        boundary, coverage = path_prisms(path, row["width"])
        camera = scene.objects[row["camera"]]
        probes = []
        for pixel in row["pixels"]:
            start, line = ray_vector(camera, scene, pixel)
            actual = scene.ray_cast(deps, start, line, distance=180.)
            from_tree = None
            if actual[0]:
                from_tree = {
                    "component": actual[4].get("component_id", actual[4].name),
                    "hit_xyz": xyz(actual[1]), "distance_m": (actual[1] - start).length,
                }
            probes.append({"pixel": pixel, "start": start, "line": line, "actual_scene_first": from_tree, "tree_first": None})
        settings[code] = {"construction": construction, "labels": labels, "building_box": span,
                          "trace": boundary, "trace_box": coverage, "path": path,
                          "collisions": defaultdict(lambda: defaultdict(int)),
                          "walk_encroachment": defaultdict(int), "probes": probes,
                          "parts": [obj.get("component_id", obj.name) for obj in parts], "candidate_bounds": {}}
    local_cache = {}
    for entry in deps.object_instances:
        origin = entry.object.original
        entity, kind = local_tree_name(entry)
        if not entity or not entity.startswith(("R10-T-", "R10-U-")):
            continue
        matrix = entry.matrix_world.copy()
        bounds = box_of(origin, matrix)
        for code, data in settings.items():
            if not overlaps(bounds, CASES[code]["box"]):
                continue
            base_label = f"{entity}:{kind}"
            existing = data["candidate_bounds"].get(base_label)
            data["candidate_bounds"][base_label] = bounds if existing is None else tuple(
                tuple(f(existing[j][i], bounds[j][i]) for i in range(3)) for j, f in enumerate((min, max)))
            build_overlap = overlaps(bounds, data["building_box"])
            walking_overlap = overlaps(bounds, data["trace_box"])
            rays = [p for p in data["probes"] if may_hit_ray(bounds, p["start"], p["line"])]
            if build_overlap or walking_overlap:
                world = BVHTree.FromPolygons([matrix @ v.co for v in origin.data.vertices],
                                             [tuple(f.vertices) for f in origin.data.polygons], epsilon=.0001)
                if build_overlap:
                    for i, j in data["construction"].overlap(world):
                        data["collisions"][base_label][data["labels"][i]] += 1
                if walking_overlap:
                    hits = data["trace"].overlap(world)
                    if hits:
                        data["walk_encroachment"][base_label] += len(hits)
            if not rays:
                continue
            if origin.data.name not in local_cache:
                local_cache[origin.data.name] = BVHTree.FromPolygons([v.co for v in origin.data.vertices],
                    [tuple(f.vertices) for f in origin.data.polygons])
            iv = matrix.inverted()
            local = local_cache[origin.data.name]
            for p in rays:
                hit = local.ray_cast(iv @ p["start"], (iv.to_3x3() @ p["line"]).normalized(), 1500.)[0]
                if hit is None:
                    continue
                point = matrix @ hit
                distance = (point - p["start"]).length
                if p["tree_first"] is None or distance < p["tree_first"]["distance_m"]:
                    p["tree_first"] = {"tree": entity, "geometry": kind, "hit_xyz": xyz(point), "distance_m": distance}
    record = {}
    for code, row in settings.items():
        record[code] = {
            "built_parts": row["parts"], "bounds_m": row["building_box"], "walk_width_m": CASES[code]["width"],
            "walk_points_m": [xyz(q) for q in row["path"]],
            "real_surface_contacts": row["collisions"], "route_crossings": row["walk_encroachment"],
            "sight_probes": [{k: v for k, v in q.items() if k not in ("start", "line")} for q in row["probes"]],
            "plant_bounds_m": row["candidate_bounds"],
        }
        print(code, "collisions", {k: list(v) for k, v in row["collisions"].items()}, "route", dict(row["walk_encroachment"]), flush=True)
        for q in record[code]["sight_probes"]:
            print(q, flush=True)
    if moves:
        record["refit_moves"] = moves
    output.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if moves and any(row["real_surface_contacts"] or row["route_crossings"] for code, row in record.items()
                     if code in CASES):
        raise SystemExit("entry tree contact remains after refit")


def previews(scene, names):
    selected = {
        "04_善思堂南门": ((212.80, 326.00, 13.00), (217.00, 358.30, 20.90), 23.5),
        "06_同舟轩西廊": ((326.0, 366.80, 11.00), (338.25, 370.93, 12.24), 28.0),
    }
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x, scene.render.resolution_y = 720, 450
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    for name, (eye, aim, lens) in selected.items():
        if names and name not in names:
            continue
        camera = scene.objects[name]
        camera.location = eye
        camera.rotation_euler = (Vector(aim) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.lens = lens
        scene.camera = camera
        scene.render.filepath = str(HERE / (name + "_复拟机位.png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "初版树木接合回读.json")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--preview", nargs="*", choices=("04_善思堂南门", "06_同舟轩西廊"))
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    moves = []
    if options.apply:
        sys.path.insert(0, str(HERE))
        from tree_refit import refine
        moves = refine(bpy.context.scene)
        bpy.context.view_layer.update()
    audit(bpy.context.scene, options.output, moves)
    if options.preview is not None:
        previews(bpy.context.scene, options.preview)

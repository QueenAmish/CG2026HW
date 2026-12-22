"""Add or unstage the signed 301 east-entry support without modifying the source."""

from itertools import chain
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
ASSET = HERE / "301东门接地增量.blend"
GROUP = "R17.1 · 301 东门局部接地"
REVISION = "301-east-support-r171-01"
PART = "SYSU-SC-DRAFT-PART-000295"
ENTITY = "SYSU-SC-DRAFT-BLDG-000295"
PACKED = "R17/DISPLAY/R17_Out_000295_000"
TILE = "CAMPUS/TERRAIN/2/-1/0"
PREFIX = "R171/000295/EAST/"
KINDS = ("NORTH-BEARING", "SOUTH-BEARING", "APPROACH-BED", "APPROACH-TIE")
ORIGINALS = {
    "L1.floor.00": (20178, 180),
    "site.east.landing.00": (63275, 8),
    "site.east.road-approach": (63283, 6),
    "site.east.entry-step.1": (66713, 6),
    "site.east.entry-step.2": (66719, 6),
}
WING_LIMITS = {"NORTH-BEARING": (8.18, 14.035, 14.663), "SOUTH-BEARING": (27.25, 21.165, 20.587)}
AXIS_ORIGIN = Vector((537.4, -16.35))
AXIS_EAST = Vector((0.9945218953682733, 0.10452846326765347))
AXIS_SOUTH = Vector((0.10452846326765347, -0.9945218953682733))


def world(u, s, z):
    xy = AXIS_ORIGIN + AXIS_EAST * u + AXIS_SOUTH * s
    return Vector((xy.x, xy.y, z))


def rim(s):
    return 40.120693 + (s - 4.786238) * (41.633105 - 40.120693) / (47.917601 - 4.786238)


def slab_bottom(u):
    return 15.216 + (u - 43.) * .015 / 14.53


def slab_top(u):
    return slab_bottom(u) + .111


def component(obj):
    return obj.get("component_id") or obj.get("feature_id")


def local_vertical(obj, origin_z, u, s, upward=False):
    direction = Vector((0., 0., 1. if upward else -1.))
    position = world(u, s, origin_z)
    inverse = obj.matrix_world.inverted()
    direction = (inverse.to_3x3() @ direction).normalized()
    hit, point, normal, index = obj.ray_cast(inverse @ position, direction, distance=1.5)
    if not hit:
        return None
    return (obj.matrix_world @ point).z, index


def ground_at(ground, u, s):
    sample = local_vertical(ground, 15.86, u, s)
    if sample is None:
        raise ValueError(f"No public ground at local ({u:.3f}, {s:.3f})")
    attribute = ground.data.attributes.get("source_surface_code")
    return sample[0], attribute.data[sample[1]].value if attribute is not None else None


def face_tree(obj, faces):
    indices = sorted(set(chain.from_iterable(face.vertices for face in faces)))
    vertex_index = {value: index for index, value in enumerate(indices)}
    vertices = [obj.matrix_world @ obj.data.vertices[i].co for i in indices]
    polygons = [tuple(vertex_index[i] for i in face.vertices) for face in faces]
    return BVHTree.FromPolygons(vertices, polygons)


def tree_z(tree, u, s, origin_z, upward=False):
    direction = Vector((0., 0., 1. if upward else -1.))
    point, _, _, _ = tree.ray_cast(world(u, s, origin_z), direction, 2.)
    return point.z if point is not None else None


def original_trees(scene):
    """Accept the signed packed exterior or its individually editable source pieces."""
    candidates = {component(obj): obj for obj in scene.objects if obj.type == "MESH" and obj.get("part_id") == PART}
    packed = candidates.get(PACKED)
    if packed is not None and packed.get("preserves_faces"):
        mesh = packed.data
        return {name: face_tree(packed, list(mesh.polygons[start:start + count]))
                for name, (start, count) in ORIGINALS.items() if start + count <= len(mesh.polygons)}
    return {name: face_tree(candidates[name], list(candidates[name].data.polygons))
            for name in ORIGINALS if name in candidates}


def base_inputs(scene):
    scene.view_layers[0].update()
    ground = [obj for obj in scene.objects if component(obj) == TILE and obj.type == "MESH" and not obj.hide_render]
    if len(ground) != 1:
        raise ValueError(f"Expected one active saved tile {TILE}, found {len(ground)}")
    trees = original_trees(scene)
    if set(trees) != set(ORIGINALS):
        raise ValueError("The 301 exterior carrying the signed slab, landing, stairs and approach is required")
    return ground[0], trees


def wing_controls():
    for kind, (outside, corner, interior) in WING_LIMITS.items():
        outer = outside + (0.14 if outside < corner else -0.14)
        for i in range(19):
            s = outer + (corner - outer) * i / 18
            yield kind, rim(s) - .10, s, "L1.floor.00", 15.410
        for u in (40.98, 41.12, 41.28) if kind == "SOUTH-BEARING" else (40.76, 41.02, 41.28):
            yield kind, u, (corner + interior) * .5, "site.east.landing.00", 15.430


def input_checks(ground, trees):
    defects = []
    for kind, u, s, source, expected in wing_controls():
        base = tree_z(trees[source], u, s, 15.20, upward=True)
        z, code = ground_at(ground, u, s)
        if base is None or abs(base - expected) > .012 or base - z < .18 or code != 40:
            defects.append((kind, u, s, base, z, code))
    checks = {
        "site.east.landing.00": (41.10, 17.44, 15.680),
        "site.east.entry-step.2": (41.70, 17.44, 15.560),
        "site.east.entry-step.1": (42.70, 17.44, 15.445),
        "site.east.road-approach": (52., 17.44, slab_top(52.)),
    }
    passage = {}
    for cid, (u, s, z) in checks.items():
        seen = tree_z(trees[cid], u, s, 16.)
        passage[cid] = None if seen is None else round(seen, 6)
        if seen is None or abs(z - seen) > .012:
            defects.append((cid, u, s, seen, z))
    return defects, passage


def measurements(scene, ground, trees, assets):
    defects, passage = input_checks(ground, trees)
    checks = {"bearing": [], "approach_bed": [], "approach_tie": []}
    for kind, u, s, source, expected in wing_controls():
        public_z, _ = ground_at(ground, u, s)
        bottom = local_vertical(assets[kind], 14.94, u, s, upward=True)
        top = local_vertical(assets[kind], 15.55, u, s)
        foot = None if bottom is None else public_z - bottom[0]
        bearing = None if top is None else top[0] - expected
        checks["bearing"].append((kind, round(u, 5), round(s, 5), round(public_z, 6), foot, bearing))
        if foot is None or bearing is None or not .012 <= foot <= .053 or not .007 <= bearing <= .050:
            defects.append(("wing", kind, u, s, foot, bearing))
    source = trees["site.east.road-approach"]
    for u, stairs in ((41.48, "site.east.entry-step.2"), (41.93, "site.east.entry-step.2"),
                      (42.53, "site.east.entry-step.1"), (42.91, "site.east.entry-step.1")):
        for s in (14.72, 17.50, 20.51):
            grade, code = ground_at(ground, u, s)
            bottom = local_vertical(assets["APPROACH-BED"], 14.94, u, s, upward=True)
            top = local_vertical(assets["APPROACH-BED"], 15.29, u, s)
            original = tree_z(trees[stairs], u, s, 15.09, upward=True)
            foot = None if bottom is None else grade - bottom[0]
            bearing = None if top is None or original is None else top[0] - original
            checks["approach_bed"].append((u, s, round(15.19 - grade, 6), foot, bearing))
            if code != 40 or (15.19 - grade > .020 and (foot is None or bearing is None
                    or not .012 <= foot <= .055 or not .004 <= bearing <= .020)):
                defects.append(("existing_step_cheek", u, s, foot, bearing))
    for u in (43.08, 43.75, 44.5, 46., 48., 50., 53., 56., 57.45):
        for s in (14.74, 15.22, 16.4, 17.5, 18.7, 19.8, 20.5):
            grade, code = ground_at(ground, u, s)
            void = slab_bottom(u) - grade
            original = tree_z(source, u, s, 15.8)
            bottom = local_vertical(assets["APPROACH-BED"], 14.94, u, s, upward=True)
            top = local_vertical(assets["APPROACH-BED"], 15.29, u, s)
            foot = None if bottom is None else grade - bottom[0]
            bearing = None if top is None else top[0] - slab_bottom(u)
            checks["approach_bed"].append((u, s, round(void, 6), foot, bearing))
            if code != 40 or original is None or abs(original - slab_top(u)) > .012:
                defects.append(("approach_source", u, s, code, original))
            if void > .020 and (foot is None or bearing is None or not .012 <= foot <= .055 or not .004 <= bearing <= .020):
                defects.append(("approach_bed", u, s, void, foot, bearing))
    for s in (14.69, 15.3, 16.4, 17.5, 18.7, 19.7, 20.18):
        public_end, code = ground_at(ground, 58.14, s)
        start = local_vertical(assets["APPROACH-TIE"], 15.55, 57.536, s)
        end = local_vertical(assets["APPROACH-TIE"], 15.55, 58.14, s)
        dz_start = None if start is None else slab_top(57.53) - start[0]
        dz_end = None if end is None else end[0] - public_end
        checks["approach_tie"].append((s, dz_start, dz_end, code))
        if code != 40 or dz_start is None or abs(dz_start) > .010 or dz_end is None or abs(dz_end) > .014:
            defects.append(("approach_tie", s, dz_start, dz_end, code))
    return defects, passage, checks


def audit_mesh(obj):
    edges = {}
    for face in obj.data.polygons:
        for edge in face.edge_keys:
            edges[edge] = edges.get(edge, 0) + 1
    return {"vertices": len(obj.data.vertices), "faces": len(obj.data.polygons),
            "open_edges": sum(value != 2 for value in edges.values()),
            "materials": [slot.material.name for slot in obj.material_slots if slot.material],
            "revision_ok": obj.get("geometry_revision") == REVISION,
            "is_editable": not (obj.library or obj.data.library),
            "visible": not obj.hide_render and not obj.hide_viewport}


def review(scene):
    try:
        ground, trees = base_inputs(scene)
        candidates = {key: [obj for obj in scene.objects if component(obj) == PREFIX + key] for key in KINDS}
        unexpected = {key: len(objects) for key, objects in candidates.items() if len(objects) != 1}
        if unexpected:
            return {"passed": False, "missing_or_duplicate": unexpected}
        assets = {key: objects[0] for key, objects in candidates.items()}
        defects, passage, checks = measurements(scene, ground, trees, assets)
        mesh = {key: audit_mesh(obj) for key, obj in assets.items()}
        for key, report in mesh.items():
            if (not report["revision_ok"] or report["open_edges"] or not report["visible"]
                    or not report["is_editable"] or not report["materials"]):
                defects.append(("asset", key))
        return {"passed": not defects, "revision": REVISION, "objects": mesh, "protected_passage_z_m": passage,
                "touch_checks": checks, "defects": defects}
    except ValueError as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    existing = {component(obj) for obj in scene.objects if str(component(obj)).startswith(PREFIX)}
    if existing:
        return {"created": 0, **review(scene)}
    try:
        ground, trees = base_inputs(scene)
        defects, passage = input_checks(ground, trees)
        if defects:
            return {"passed": False, "created": 0, "defects": defects}
    except ValueError as error:
        return {"passed": False, "created": 0, "error": str(error)}
    collection = next((item for item in bpy.data.collections if item.get("r171_entry301") == REVISION), None)
    if collection is None:
        with bpy.data.libraries.load(str(ASSET), link=False) as (available, selected):
            if GROUP not in available.collections:
                return {"passed": False, "created": 0, "error": f"Missing collection {GROUP}"}
            selected.collections = [GROUP]
        collection = selected.collections[0]
    scene.collection.children.link(collection)
    report = review(scene)
    if not report["passed"]:
        scene.collection.children.unlink(collection)
    return {"created": len(KINDS) if report["passed"] else 0, **report}


def rollback(scene):
    owned = [item for item in scene.collection.children if item.get("r171_entry301") == REVISION]
    for collection in owned:
        scene.collection.children.unlink(collection)
    remaining = [component(obj) for obj in scene.objects if str(component(obj)).startswith(PREFIX)]
    return {"passed": not remaining, "removed_collections": len(owned), "remaining": remaining}

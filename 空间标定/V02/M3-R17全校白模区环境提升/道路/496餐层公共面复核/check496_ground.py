"""Reopen an independently saved local environment and recast actual 496 passages."""

from hashlib import sha256
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit496_ground as audit
import b1ground496 as repair


WORK = HERE / "工作"
LOCAL = WORK / "496真网和公共局部复开.blend"
REPORT = HERE / "496独立重开与通路回读.json"
DOWN = Vector((0., 0., -1.))


def checksum(obj):
    mesh = obj.data
    digest = sha256()
    for items, field, dimensions, kind in ((mesh.vertices, "co", 3, "f4"),
                                           (mesh.loops, "vertex_index", 1, "i4"),
                                           (mesh.polygons, "material_index", 1, "i4")):
        digest.update(repair.vec(items, field, (len(items), dimensions), kind).tobytes())
    if attr := mesh.attributes.get("source_surface_code"):
        digest.update(repair.vec(attr.data, "value", len(attr.data), "i4").tobytes())
    digest.update(np.asarray(obj.matrix_world).tobytes())
    digest.update(repr([(slot.link, slot.material.name if slot.material else None) for slot in obj.material_slots]).encode("utf8"))
    return digest.hexdigest()


def protected_geometry(scene):
    return {audit.cid(obj): checksum(obj) for obj in scene.objects if obj.type == "MESH"
            and (audit.cid(obj).endswith("000272_000") or audit.cid(obj) == audit.ID1)}


def original_slot_signature(obj):
    return [[slot.link, slot.material.name if slot.material else None] for slot in obj.material_slots]


def original_piece_tree(piece):
    obj = piece.obj
    base = piece.first_vertex
    world = obj.matrix_world
    vertices = [world @ v.co for v in obj.data.vertices[base:base + piece.vertices]]
    faces = [tuple(i - base for i in face.vertices) for face in obj.data.polygons[piece.first_face:piece.first_face + piece.faces]]
    if min(i for face in faces for i in face) < 0 or max(i for face in faces for i in face) >= len(vertices):
        raise ValueError(f"The packed part spans a different mesh: {piece.component}")
    return BVHTree.FromPolygons(vertices, faces)


def check_wall_support(native):
    refs = [(-1., 5.36, 0, -1), (2.37, 2.5, -1, 0), (19.7, .64, 0, -1), (23.85, 18.5, 1, 0),
            (11.5, 34.69, 0, 1), (-7.8, 25., -1, 0), (-6.4, 18.01, 0, -1), (-3.91, 9.6, -1, 0)]
    targets = [(f"496.B1.BasementEdge{i + 1:02d}.Wall", point) for i, point in enumerate(refs)]
    exterior = "496.Site.B1RetainingWallsStairCheeks"
    targets += [(exterior, point) for point in ((4.13, -3.8, -1, 0), (22.72, -3.8, 1, 0), (13.5, -5.54, 0, -1),
                                                (17.42, -8.6, -1, 0), (20.08, -8.6, 1, 0))]
    trees = {component: original_piece_tree(native[component]) for component in {x[0] for x in targets}}
    measured = []
    for component, (u, v, du, dv) in targets:
        direction = audit.mounts.U * du + audit.mounts.V * dv
        for z in (12.32, 13.38):
            where, _, face, distance = trees[component].ray_cast(audit.mounts.xyz(u, v, z), direction, .70)
            measured.append({"component": component, "u_v_z": (u, v, z), "natively_closed": where is not None,
                             "distance_to_actual_wall_m": distance})
    return measured


def check_paths(scene):
    _, native = audit.mounts.inventory(scene)
    stair = original_piece_tree(native["496.Site.B1OutdoorStair"])
    indoor_flight = original_piece_tree(native["496.Stair.B1.L1.TreadsLanding"])
    details = []
    for v in (-9.95, -9.60, -9.20, -8.80, -8.40, -8.0, -7.6, -7.2, -6.8, -6.4, -6.0, -5.8):
        known = stair.ray_cast(audit.mounts.xyz(18.73, v, 13.85), DOWN, 3.)[0]
        actual = audit.scene_cast(scene, 18.73, v, 13.85)
        details.append({"route": "saved south outdoor staircase", "u_v": [18.73, v],
                        "old_native_z": known.z if known else None, "actual": actual,
                        "passed": bool(known and actual and abs(actual["z"] - known.z) < .007)})
    for v in (-5.4, -4.1, -2.0, -.48, -.11, .11, .38, .56, 1.20):
        actual = audit.scene_cast(scene, 13.5, v, 13.48)
        details.append({"route": "B1 path via original court and door", "u_v": [13.5, v], "actual": actual,
                        "passed": bool(actual and actual["id"].startswith("R17/DISPLAY/R17_") and 11.36 <= actual["z"] <= 11.52)})
    for u, v in ((18.45, 28.0), (18.45, 30.1), (21.8, 28.65), (21.8, 31.5)):
        known = indoor_flight.ray_cast(audit.mounts.xyz(u, v, 14.23), DOWN, 3.)[0]
        actual = audit.scene_cast(scene, u, v, min(14.23, known.z + 1.40) if known else 14.23)
        details.append({"route": "native B1–L1 core stair", "u_v": [u, v], "old_native_z": known.z if known else None,
                        "actual": actual, "passed": bool(known and actual and abs(actual["z"] - known.z) < .009)})
    shoulders = repair.active(scene)
    safe = audit.ground_cast(shoulders, 18.73, -10.19)
    join = stair.ray_cast(audit.mounts.xyz(18.73, -10.09, 13.85), DOWN, 3.)[0]
    details.append({"route": "kept south hard-paving and top stair", "known_native_stair": join.z if join else None,
                    "public": safe, "passed": bool(safe and join and safe["code"] == 76 and abs(safe["z"] - join.z) < .010)})
    return details, check_wall_support(native)


def light_samples(scene):
    rows = []
    for f in audit.mounts.interior_layout():
        if f.room != audit.mounts.B1:
            continue
        for du in (-.40, 0., .40):
            for dv in (-.053, 0., .053):
                point = (f.center[0] + du, f.center[1] + dv)
                first = audit.scene_cast(scene, *point, f.underside - .009)
                rows.append({"lamp": f.uid, "offset_u_v": [du, dv], "first": first,
                             "passed": bool(first and first["id"] == "R17/DISPLAY/R17_In_000272_000" and first["clear_m"] > 1.6)})
    return rows


def start():
    WORK.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    audit.partial(scene, with_building=False)
    obj = repair.active(scene)
    original = checksum(obj)
    materials = original_slot_signature(obj)
    output = repair.apply(scene)
    if not output["passed"]:
        raise ValueError(output)
    assert repair.apply(scene)["changed"] == 0 and original_slot_signature(obj) == materials
    fingerprint = checksum(obj)
    assert repair.rollback(scene)["passed"] and checksum(obj) == original
    assert repair.apply(scene)["passed"] and checksum(obj) == fingerprint
    with bpy.data.libraries.load(str(audit.SIGNED), link=False) as (available, selected):
        selected.collections = [name for name in available.collections if name in ("R17_Out_000272", "R17_In_000272")]
    for collection in selected.collections:
        scene.collection.children.link(collection)
    scene.view_layers[0].update()
    buildings = protected_geometry(scene)
    positions = light_samples(scene)
    if not all(row["passed"] for row in positions):
        raise ValueError([row for row in positions if not row["passed"]])
    paths, walls = check_paths(scene)
    audit.save(WORK / "496地表独立复开前控制.json", {"original": original, "result": fingerprint,
               "untouched": buildings, "materials": materials, "paths": paths, "walls": walls,
               "environment_source": audit.sha(audit.SOURCE), "building_source": audit.sha(audit.SIGNED)})
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(LOCAL), compress=True)


def reopen(scene):
    values = audit.read(WORK / "496地表独立复开前控制.json")
    obj = repair.active(scene)
    details = repair.review(scene)
    paths, walls = check_paths(scene)
    lights = light_samples(scene)
    floor_original = values["result"] == checksum(obj)
    rest = values["untouched"] == protected_geometry(scene)
    slots = values["materials"] == original_slot_signature(obj)
    after = floor_original and rest and slots and details["passed"]
    assert repair.rollback(scene)["passed"] and checksum(obj) == values["original"]
    assert repair.apply(scene)["passed"] and checksum(obj) == values["result"]
    report = {"passed": bool(after and all(x["passed"] for x in paths) and all(x["natively_closed"] for x in walls)
                             and all(x["passed"] for x in lights)), "originals": {"public_sha256": values["environment_source"],
                               "building_sha256": values["building_source"]}, "local_saved_sha256": audit.sha(LOCAL),
              "native_building_and_road_unchanged": rest, "mesh_save_reopen_identical": floor_original, "material_slots_unchanged": slots,
              "report": details, "lights": lights, "passage": paths, "original_side_support": walls,
              "reapply_and_rollback": True}
    audit.save(REPORT, report)
    paths_failed = [row for row in paths if not row["passed"]]
    walls_failed = [row for row in walls if not row["natively_closed"]]
    if not report["passed"]:
        raise ValueError({"paths_failed": paths_failed, "walls_failed": walls_failed})


if __name__ == "__main__":
    cmd = sys.argv[sys.argv.index("--") + 1]
    if cmd == "start":
        start()
    else:
        reopen(bpy.context.scene)

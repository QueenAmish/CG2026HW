"""Verify the public-only apply, signed paths, and saved reconstruction independently."""

from hashlib import sha256
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit278 as audit
import b1songtao278 as change


WORK = HERE / "工作"
LOCAL = WORK / "松涛园公共局部与实网重开.blend"
PROOF = HERE / "松涛园独立重开与通路复验.json"
DOWN = Vector((0., 0., -1.))
UP = Vector((0., 0., 1.))


def arrays(mesh, indices):
    begins = change.vec(mesh.polygons, "loop_start", len(mesh.polygons), "i4")[indices]
    n = change.vec(mesh.polygons, "loop_total", len(mesh.polygons), "i4")[indices]
    loops = change.vec(mesh.loops, "vertex_index", len(mesh.loops), "i4")
    indices_loop = (np.repeat(begins, n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n))
    vertices = change.vec(mesh.vertices, "co", (len(mesh.vertices), 3), "f4")
    slots = change.vec(mesh.polygons, "material_index", len(mesh.polygons), "i4")[indices]
    smooth = change.vec(mesh.polygons, "use_smooth", len(mesh.polygons), "?")[indices]
    attr = mesh.attributes.get("source_surface_code")
    flags = change.vec(attr.data, "value", len(attr.data), "i4")[indices] if attr is not None else np.array([], dtype="i4")
    return n, loops[indices_loop], vertices[loops[indices_loop]], slots, smooth, flags


def mesh_digest(obj, keep=None):
    mesh = obj.data
    selected = np.arange(len(mesh.polygons)) if keep is None else keep
    digest = sha256(np.asarray(obj.matrix_world, dtype="f8").tobytes())
    for value in arrays(mesh, selected):
        digest.update(np.ascontiguousarray(value).tobytes())
    digest.update(repr([tuple((s.link, s.material.name if s.material else None)) for s in obj.material_slots]).encode("utf8"))
    return digest.hexdigest()


def fixed_meshes(scene):
    result = {}
    for obj in scene.objects:
        key = audit.cid(obj)
        if obj.type == "MESH" and (key == audit.ROAD or key.startswith(("R17/DISPLAY/R17_Out_000278_", "R17/DISPLAY/R17_In_000278_"))):
            result[key] = mesh_digest(obj)
    return result


def native_hit(part, x, y, start):
    location, _, face, distance = part.ray_cast(Vector((x, y, start)), DOWN, 18.)
    return None if location is None else float(location.z)


def recast_walks(scene):
    probes = audit.read(WORK / "松涛园真实楼板墙与穿入测点.json")
    native = audit.inventory(scene)
    entities = {}
    for name, row in native.items():
        obj, v, count, f, size, role, room = row
        entities.setdefault(audit.cid(obj), []).append((f, f + size, name))
    rows = []
    for record in probes["working_paths"]:
        x, y, z = record["world"]
        old = record["first"]
        head = z + (min(1.45, 13.155 - z) if z < 12.3 else .65)
        actual = audit.scene_hit(scene, (x, y, head))
        if actual:
            actual["component"] = next((k for f, stop, k in entities.get(actual["id"], ())
                                         if f <= actual["face"] < stop), None)
        inside = record["level"] == "B1" and old is not None and old["id"] == audit.RECEIVER
        preserved = old is not None and actual is not None and old["id"] == actual["id"] and abs(old["z"] - actual["z"]) < .001
        if inside:
            okay = actual is not None and actual["id"].startswith("R17/DISPLAY/R17_In_000278_") and abs(actual["z"] - z) < .035
        else:
            okay = preserved
        rows.append({"path": record["path"], "level": record["level"], "i": record["i"], "xyz": [x, y, z],
                     "before": old, "after": actual, "recovered_stair_or_room": inside, "passed": bool(okay)})
    return rows


def occupied(scene):
    native = audit.inventory(scene)
    slab = audit.piece_tree(native["slab-B1"])
    preserved = audit.piece_tree(native["slab-L1"])
    records = audit.read(WORK / "松涛园真实楼板墙与穿入测点.json")
    outcome = []
    for probe in records["fixtures"]:
        x, y, z = probe["world_floor"]
        old = probe["first"]
        seen = audit.scene_hit(scene, (x, y, 13.155))
        floor = native_hit(slab, x, y, 9.18)
        above, _, fi, _ = preserved.ray_cast(Vector((x, y, 12.92)), UP, .45)
        result = seen is not None and not seen["id"].startswith("CAMPUS/TERRAIN/") and floor is not None and abs(floor - 9.05) < .007
        outcome.append({"xyz": (x, y, z), "old_first": old, "new_first": seen, "signed_floor_z": floor,
                        "ceiling_B1_z": above.z if above is not None else None, "passed": result})
    return outcome


def roof_guides(scene):
    host = change.tile(scene, audit.RECEIVER)
    plan = audit.read(change.PLAN)
    above = [row for row in audit.read(WORK / "松涛园真实楼板墙与穿入测点.json")["grid"]
             if row[4] and row[3] is not None and row[4]["z"] > plan["remove_only_in_z_m"][1] + .004]
    spared = []
    for x, y, floor, ceiling, old in above:
        level = audit.ray(host, x, y, 16.)
        guarded = bool(level is not None and level["code"] == old["code"] and abs(level["z"] - old["z"]) < .002)
        spared.append({"xy": [x, y], "original_upper_grade": old["z"], "saved_upper_grade": level["z"] if level else None,
                       "signed_ceiling_z": ceiling, "passed": guarded})
    return spared


def below_grade_side(scene):
    plan = audit.read(change.PLAN)
    side = next(obj for obj in scene.objects if audit.cid(obj) == change.SIDE)
    host = change.tile(scene, audit.RECEIVER)
    underside = plan["remove_only_in_z_m"][1]
    controls = []
    for face in side.data.polygons:
        points = [side.matrix_world @ side.data.vertices[j].co for j in face.vertices]
        top = max(p.z for p in points)
        signed_lower_wall = min(p.z for p in points)
        if top > underside + .0002 or plan["foundation_top_z_m"] - signed_lower_wall > .043:
            controls.append((face.index, top, signed_lower_wall))
    public_edge = []
    boundary = np.asarray(plan["outline"])
    for p, q in zip(boundary, np.roll(boundary, -1, axis=0), strict=True):
        if np.linalg.norm(q - p) < .45:
            continue
        d = (q - p) / np.linalg.norm(q - p)
        outward = np.array((d[1], -d[0]))
        x, y = (p + q) * .5 + outward * .045
        mark = audit.ray(host, x, y, 16.)
        public_edge.append({"xy": [float(x), float(y)], "ground": mark})
    return {"side_mesh_faces": len(side.data.polygons), "wrong_buried_sections": controls,
            "preserved_outer_seam_probes": public_edge,
            "passed": not controls and all(row["ground"] for row in public_edge)}


def sections(scene):
    """Extract actual vertical and grade sections from the reopened local mesh."""
    host = change.tile(scene, audit.RECEIVER)
    previous = bpy.data.objects.new("Temporary archived grade section", host[change.BACKUP])
    previous.matrix_world = host.matrix_world
    scene.collection.objects.link(previous)
    scene.view_layers[0].update()
    native_draw = audit.inventory(scene)
    original_trees = {name: audit.piece_tree(native_draw[name]) for name in ("slab-B1", "slab-L1", "stairs-B1-L1")}
    wall = next(obj for obj in scene.objects if audit.cid(obj) == change.SIDE)
    sections = []
    for label, x, limits in (("屋内与南北原地表", 402.0, (297., 374.)), ("B1−L1原楼梯西梯段", 438.5, (331., 348.9))):
        values = []
        for y in np.linspace(*limits, 420):
            old = audit.ray(previous, x, y, 17.)
            new = audit.ray(host, x, y, 17.)
            floor = native_hit(original_trees["slab-B1"], x, y, 10.0)
            top, _, _, _ = original_trees["slab-L1"].ray_cast(Vector((x, y, 12.92)), UP, .6)
            stair = native_hit(original_trees["stairs-B1-L1"], x, y, 13.70)
            values.append([float(y), old["z"] if old else None, new["z"] if new else None, floor,
                           top.z if top is not None else None, stair])
        sides = []
        for face in wall.data.polygons:
            points = [wall.matrix_world @ wall.data.vertices[i].co for i in face.vertices]
            hits = []
            for a, b in zip(points, points[1:] + points[:1]):
                if min(a.x, b.x) < x <= max(a.x, b.x):
                    fraction = (x - a.x) / (b.x - a.x)
                    cut = a.lerp(b, fraction)
                    hits.append([cut.y, cut.z])
            if len(hits) == 2:
                sides.append(hits)
        sections.append({"name": label, "x": x, "values": values, "side_edges_yz": sides})
    bpy.data.objects.remove(previous, do_unlink=True)
    audit.save(WORK / "真网南北与原梯间切线.json", sections)


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    audit.append_env(scene)
    host = change.tile(scene, audit.RECEIVER)
    plan = audit.read(change.PLAN)
    inputs = change.mask_and_trim(host, plan)[0]
    altered = np.unique([inputs[3][i] for i in inputs[4]])
    kept = np.flatnonzero(~np.isin(np.arange(len(host.data.polygons)), altered))
    original_slice, before = mesh_digest(host, kept), mesh_digest(host)
    existing = change.apply(scene)
    if not existing["passed"]:
        raise ValueError(existing)
    after = mesh_digest(host)
    assert change.apply(scene)["changed"] == 0
    assert mesh_digest(host, np.arange(len(kept))) == original_slice
    assert change.rollback(scene)["passed"] and mesh_digest(host) == before
    assert change.apply(scene)["passed"] and mesh_digest(host) == after
    audit.append_building(scene)
    audit.save(WORK / "重开前278场地控制.json", {"before": before, "after": after, "unchanged_slice": original_slice,
               "untouched_count": len(kept), "fixed_meshes": fixed_meshes(scene), "source_ground": audit.sha(audit.PUBLIC),
               "source_359": audit.sha(audit.BUILDING)})
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(LOCAL), compress=True)


def reopen(scene):
    previous = audit.read(WORK / "重开前278场地控制.json")
    host = change.tile(scene, audit.RECEIVER)
    originals_ok = fixed_meshes(scene) == previous["fixed_meshes"]
    terrain_ok = mesh_digest(host) == previous["after"]
    exterior_exact = mesh_digest(host, np.arange(previous["untouched_count"])) == previous["unchanged_slice"]
    patch = change.review(scene)
    passages, kitchen, covers, soil = recast_walks(scene), occupied(scene), roof_guides(scene), below_grade_side(scene)
    okay = (originals_ok and terrain_ok and exterior_exact and patch["passed"] and soil["passed"]
            and all(row["passed"] for row in passages + kitchen + covers))
    result = {"passed": okay, "source_ground": previous["source_ground"], "source_359": previous["source_359"],
              "local_saved_sha256": audit.sha(LOCAL), "outside_faces_material_and_vertex_digest_exact": exterior_exact,
              "native_building_and_road_exact": originals_ok, "saved_terrain_exact": terrain_ok,
              "reapply_and_rollback": True, "patch": patch, "working_routes": passages, "kitchen_fixture_readback": kitchen,
              "preserved_grade_above_B1": covers, "soil_side_below_existing_grade": soil}
    audit.save(PROOF, result)
    if not okay:
        raise ValueError({"routes": [row for row in passages if not row["passed"]], "fixtures": [row for row in kitchen if not row["passed"]],
                          "retained_cover": [row for row in covers if not row["passed"]], "check": patch, "soil": soil["passed"]})


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1]
    if mode == "start":
        start()
    elif mode == "reopen":
        reopen(bpy.context.scene)
    else:
        sections(bpy.context.scene)

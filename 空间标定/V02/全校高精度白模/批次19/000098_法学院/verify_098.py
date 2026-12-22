"""Check saved apertures, site contacts and a separated rebuild of the 505 geometry."""

from array import array
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from plan_098 import FLOORS, N, PORT, S, world


def open_meshes(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    return {obj["component_id"]: obj for obj in bpy.data.collections["Campus_Model"].all_objects}


def geometry_fingerprints(objects):
    output = {}
    for key, obj in objects.items():
        mesh = obj.data
        xyz = array("f", [0.]) * (len(mesh.vertices) * 3)
        loops = array("i", [0]) * len(mesh.loops)
        face_starts = array("i", [0]) * len(mesh.polygons)
        material_slots = array("i", [0]) * len(mesh.polygons)
        mesh.vertices.foreach_get("co", xyz)
        mesh.loops.foreach_get("vertex_index", loops)
        mesh.polygons.foreach_get("loop_start", face_starts)
        mesh.polygons.foreach_get("material_index", material_slots)
        digest = hashlib.sha256()
        for part in (xyz, loops, face_starts, material_slots):
            digest.update(part.tobytes())
        digest.update(repr(tuple(tuple(row) for row in obj.matrix_world)).encode())
        output[key] = digest.hexdigest()
    return output


def geometry_tree(obj):
    obj.data.calc_loop_triangles()
    vertices = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    faces = [tuple(face.vertices) for face in obj.data.loop_triangles]
    return BVHTree.FromPolygons(vertices, faces, all_triangles=True)


def verify(folder, rebuild):
    objects = open_meshes(folder)
    if rebuild:
        initial = geometry_fingerprints(objects)
        comparable = open_meshes(rebuild)
        assert geometry_fingerprints(comparable) == initial, "Saved mesh geometry changed on rebuild"
        assert (folder / "model.json").read_bytes() == (rebuild / "model.json").read_bytes()
        objects = comparable
    model = json.loads((folder / "model.json").read_text(encoding="utf8"))
    rooms = model["rooms"]
    assert len(rooms) == 32
    for room in rooms:
        assert room["state"] == "inferred"
        assert all(objects[key]["room_id"] == room["id"] and len(objects[key].data.polygons) >= 65
                   for key in room["fixture_ids"])
    front = geometry_tree(objects["north-step-portal-surround-and-open-timber-gates"])
    heading = Vector(world(0, -1, 0)) - Vector(world(0, 0, 0))
    z = FLOORS[1] + 1.17
    def entrance(x):
        return front.ray_cast(Vector(world(x, N + .26, z)), heading, 1.18)[0]
    assert entrance(PORT) is None and entrance(PORT - 1.015) is not None
    south = geometry_tree(objects["south-structural-masonry-with-openings"])
    assert south.ray_cast(Vector(world(2.6, S - .07, z + .15)), -heading, .60)[0] is None
    assert south.ray_cast(Vector(world(4.62, S - .07, z + .15)), -heading, .60)[0] is not None
    window_keys=("west-wood-sashes-and-pressed-brick-crowns","L2-room-walls-corridor-faces-and-true-apertures")
    view=Vector(world(1,0,0))-Vector(world(0,0,0))
    start=Vector(world(-.29,3.64,FLOORS[2]+1.39))
    sash=geometry_tree(objects[window_keys[0]]).ray_cast(start,view,1.7)[3]
    rooms_at_window=geometry_tree(objects[window_keys[1]]).ray_cast(start,view,1.7)[3]
    assert sash is not None and (rooms_at_window is None or sash < rooms_at_window)
    for level in ("L1", "L2", "L3"):
        deck = geometry_tree(objects[level + "-structural-deck-and-open-stair-shaft"])
        z = next(row["floor_z_m"] for row in model["levels"] if row["id"] == level)
        assert deck.ray_cast(Vector(world(20.1, 5.4, z + .18)), Vector((0, 0, -1)), .60)[0] is None
        assert deck.ray_cast(Vector(world(16.8, 5.4, z + .18)), Vector((0, 0, -1)), .60)[0] is not None
    assert model["ground_display_adjustment"]["clipped_site_overlap_m2"] <= 1e-7
    with (folder / "model.blend").open("rb") as stream:
        model_sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    return {
        "passed": True,
        "model_sha256": model_sha256,
        "isolated_geometry_fingerprints_equal": rebuild is not None,
        "components": len(objects),
        "verified_rooms": len(rooms),
        "real_entrance_aperture": True,
        "real_south_window_aperture_in_wall": True,
        "west_sash_clear_of_room_partition": True,
        "real_deck_cutouts": 3,
        "site": model["ground_display_adjustment"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", type=Path)
    parser.add_argument("--output", type=Path)
    values = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    result = verify(ROOT, values.rebuild)
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if values.output:
        values.output.write_text(payload, encoding="utf8")
    print(payload)

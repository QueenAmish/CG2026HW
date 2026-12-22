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
from plan_269 import ENTRY,FLOORS,STAIR,world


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
    rooms=model["rooms"]
    assert len(rooms)==68 and all(row["fixture_ids"] for row in rooms)
    ground=geometry_tree(objects["471-L4 structural deck with real stair openings"])
    seats=geometry_tree(objects["471-L4-south-01-112-display-seats-on-fixed-bases"])
    z=FLOORS[4]
    xy=((4.37+j*1.46,y) for j in range(8) for y in (1.82,2.44,3.06,3.68,5.11,5.73,6.35,6.97,7.59,9.02,9.64,10.26,10.88,11.50))
    count=0
    for x,y in xy:
        assert seats.ray_cast(Vector(world(x,y,z+.63)),Vector((0,0,-1)),.29)[0] is not None
        assert ground.ray_cast(Vector(world(x,y,z+.12)),Vector((0,0,-1)),.20)[0] is not None
        count+=1
    doors=geometry_tree(objects["471-court-entry-safety-glass-with-open-paired-leaves"])
    wall=geometry_tree(objects["L1-elevation-10-opened-masonry"])
    z=FLOORS[1]+1.40
    direction=Vector(world(0,1,0))-Vector(world(0,0,0))
    for x in (ENTRY-.87,ENTRY,ENTRY+.86):
        assert wall.ray_cast(Vector(world(x,29.93,z)),direction,2.1)[0] is None
        assert doors.ray_cast(Vector(world(x,29.93,z)),direction,2.1)[0] is None
    hole_checks=0
    for n,z in FLOORS.items():
        deck=geometry_tree(objects[f"471-L{n} structural deck with real stair openings"])
        for zone in ("north","south"):
            if n<=1 or (zone=="north" and n>5): continue
            a,c,b,d=STAIR[zone][:4]
            assert deck.ray_cast(Vector(world((a+c)/2,(b+d)/2,z+.15)),Vector((0,0,-1)),.35)[0] is None
            assert deck.ray_cast(Vector(world(a-.24,(b+d)/2,z+.15)),Vector((0,0,-1)),.35)[0] is not None
            hole_checks+=1
    with (folder/"model.blend").open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    return {"passed":True,"model_sha256":digest,"isolated_geometry_fingerprints_equal":rebuild is not None,
            "seats_and_floor_support_verified":count,"real_courtyard_gate_rays":3,
            "real_stair_voids":hole_checks,"specialist_outline":model["outline_comparison"],
            "grading":model["contact_grade"]}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--rebuild",type=Path)
    parser.add_argument("--output",type=Path)
    values=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    result=verify(ROOT,values.rebuild)
    payload=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    if values.output:
        values.output.write_text(payload, encoding="utf8")
    print(payload)

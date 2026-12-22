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
from plan_173 import E,EAST,FLOORS,MAIN,N,STAIRS,world
from skin_173 import NORTH_PIERS,photo_openings,span_shell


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
    assert len(rooms)==55 and all(room["fixture_ids"] for room in rooms)
    north=geometry_tree(objects["425-L1-north-wall-with-actual-cutouts"])
    east=geometry_tree(objects["425-L1-east-wall-with-actual-cutouts"])
    floor=FLOORS[1]
    forward=Vector(world(0,-1,0))-Vector(world(0,0,0))
    inward=Vector(world(-1,0,0))-Vector(world(0,0,0))
    north_pass=0
    east_pass=0
    for h in (.047,.66,1.5,2.13):
        for x in (MAIN-1.,MAIN,MAIN+1.):
            assert north.ray_cast(Vector(world(x,N+.34,floor+h)),forward,.91)[0] is None
            north_pass+=1
        for y in (EAST-.42,EAST,EAST+.42):
            assert east.ray_cast(Vector(world(E+.29,y,floor+h)),inward,.76)[0] is None
            east_pass+=1
    hole_checks=0
    for n,z in FLOORS.items():
        deck=geometry_tree(objects[f"L{n}-425-slab-with-in-place-stair-opening"])
        for kind in ("centre","west"):
            if n<=1 or n==6 and kind=="west": continue
            a,c,b,d=STAIRS[kind][:4]
            assert deck.ray_cast(Vector(world((a+c)/2,(b+d)/2,z+.12)),Vector((0,0,-1)),.31)[0] is None
            assert deck.ray_cast(Vector(world(a-.30,(b+d)/2,z+.12)),Vector((0,0,-1)),.31)[0] is not None
            hole_checks+=1
    face=span_shell((0,0,E,N))["north"]
    column=geometry_tree(objects["425-connected-north-brick-pilasters-and-elevation-bands"])
    shape_tests=0
    min_window_clearance=5
    for x,face_width in NORTH_PIERS:
        u=E-x
        for n,z in FLOORS.items():
            if n==6: continue
            for aperture in photo_openings("north",face,n,z):
                separation=max(aperture.left-(u+face_width*.55),(u-face_width*.55)-aperture.right)
                assert separation>=.025,(x,n,aperture,separation)
                min_window_clearance=min(min_window_clearance,separation)
            for h in (-.017,.041,1.55) if n>1 else (.21,1.55):
                for dx in (-face_width*.29,face_width*.29):
                    depth=column.ray_cast(Vector(world(x+dx,N+.59,z+h)),forward,.564)[3]
                    assert depth is not None and abs(depth-.342)<.006,(x,n,depth)
                    shape_tests+=1
        spring=FLOORS[6]-.582
        underside=column.ray_cast(Vector(world(x,N+.524,spring+.13)),Vector((0,0,-1)),.20)[3]
        assert underside is not None and abs(underside-.072)<.008
        shape_tests+=1
    names=[n for n in objects if "paired-tile-slopes" in n]
    assert len(names)==2 and all(len(objects[name].data.polygons)>12 for name in names)
    with (folder/"model.blend").open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    return {"passed":True,"model_sha256":digest,"isolated_geometry_fingerprints_equal":rebuild is not None,
            "northern_entrance_clear_rays":north_pass,"eastern_entrance_clear_rays":east_pass,
            "real_stair_voids":hole_checks,"roof_levels":len(names),
            "north_pier_clearance_and_eave_tests":shape_tests,"min_pier_to_window_xy_gap_m":min_window_clearance,
            "visible_north_brick_faces_m":[min(w for _,w in NORTH_PIERS),max(w for _,w in NORTH_PIERS)],
            "grading":model["grading"]}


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

"""Validate the physical vestibule, relief, atrium and guest rooms from original saved Mesh data."""

from array import array
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from plan_049 import LEVELS, local, world


def sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source,"sha256").hexdigest()


def fingerprint(obj):
    mesh=obj.data
    vertices=array("f",[0.])*(len(mesh.vertices)*3)
    loops=array("i",[0])*len(mesh.loops)
    materials=array("i",[0])*len(mesh.polygons)
    mesh.vertices.foreach_get("co",vertices)
    mesh.loops.foreach_get("vertex_index",loops)
    mesh.polygons.foreach_get("material_index",materials)
    h=hashlib.sha256()
    for entry in (vertices,loops,materials):
        h.update(entry.tobytes())
    return h.hexdigest()


def open_model(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return {o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}


def test(folder,comparison):
    blend=folder/"model.blend"
    model=json.loads((folder/"model.json").read_text(encoding="utf8"))
    old=open_model(blend)
    if comparison:
        hash_1={k:fingerprint(v) for k,v in old.items()}
        new=open_model(comparison/"model.blend")
        hash_2={k:fingerprint(v) for k,v in new.items()}
        assert hash_1==hash_2,"rebuild mesh mismatch"
        assert (folder/"model.json").read_bytes()==(comparison/"model.json").read_bytes()
        old=new
    rooms=[room for room in model["rooms"] if room["use"]=="guest_room"]
    assert len(rooms)==316
    for room in rooms:
        assert len(room["fixture_ids"])==1
        item=old[room["fixture_ids"][0]]
        assert item.get("room_id")==room["id"]
        assert len(item.data.polygons)>300 and len(item.data.materials)>=6,room["id"]
    meeting=[r for r in model["rooms"] if r["level"]=="L3" and r["use"] in {"meeting","theatre","banquet"}]
    assert len(meeting)==13
    dent=old["L6-deep-recess-returns-and-back-wall"]
    values=[local(*(dent.matrix_world@row.co)[:2])[0] for row in dent.data.vertices]
    depth=max(values)-min(values)
    assert depth>=5.9
    panel=old["L2-structural-floor"]
    points=[panel.matrix_world@p.co for p in panel.data.vertices]
    polygons=[tuple(poly.vertices) for poly in panel.data.polygons]
    tree=BVHTree.FromPolygons(points,polygons)
    z=LEVELS[2]
    def floor_hit(x,y):
        return tree.ray_cast(Vector(world(x,y,z+.40)),Vector((0,0,-1)),1.1)[0]
    assert floor_hit(16.5,67.4) is None and floor_hit(11.5,66.8) is not None
    routes={p["id"]:p for p in model["paths"]}
    leading=routes["lakeside paving and entrance to main lobby"]
    assert len(leading["points"])==25
    return {"passed":True,"model_sha256":sha(blend),"levels":len(model["levels"]),
            "saved_guest_room_fixture_sets":len(rooms),"saved_level_3_program_rooms":len(meeting),
            "recess_display_depth_readback_m":depth,"lobby_double_height_open_in_saved_floor":True,
            "exterior_portal_route_control_points":len(leading["points"]),
            "isolated_geometry_fingerprints_equal":bool(comparison),"signed_components":len(old)}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--rebuild",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    report=test(ROOT,args.rebuild)
    if args.output:
        args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report,ensure_ascii=False))


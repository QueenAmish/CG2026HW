"""Rebuild and save building 665 from its frozen project input."""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from model665 import *
from geometry665 import Mesh
from rooms665 import add_rooms,court_guard,stairs
from envelope665 import slab,facades,porch,roof
from site665 import surface,entry_steps,courtyard
from context665 import exterior_context


def initial_view(b):
    target=Vector(b.point((7.45,-12.18,20.04)))
    eye=Vector(b.point((54.5,-57.0,52.5)))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.clip_end=1600
                space.shading.color_type="MATERIAL"
                space.region_3d.view_location=target
                space.region_3d.view_rotation=(target-eye).to_track_quat("-Z","Y")
                space.region_3d.view_distance=56


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    campus=read(ROOT/"campus_input.json")
    bpy.ops.wm.read_factory_settings(use_empty=False)
    scene=bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for group in list(scene.collection.children):
        bpy.data.collections.remove(group)
    scene.name="665 方润华楼"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene["coordinate_reference"]="EPSG:32649 V01 local EGM2008 display"
    b=Building(scene,campus)
    foundation=Mesh()
    foundation.prism(RING,FIRST-1.38,FIRST-.217,"plinth")
    b.add("foundation-plinth-and-main-sole",foundation,"foundation","L1",P_FROZEN)
    levels=[("L1","入口、108与文体活动"),("L2","208阅览与210会议"),
            ("L3","304健身与312桌球"),("L4","上层文娱与休憩")]
    grade,site=surface(b,ROOT)
    for i,(level,label) in enumerate(levels):
        z=FLOORS[i]
        b.levels.append({"id":level,"floor_z_m":z,"state":"inferred","tier_state":"documented","name":label,
                         "source_ids":[P_HIST,P_ROOMS]})
        slab(b,level,z,cut=i>0)
        facades(b,i)
        add_rooms(b,i)
        if i>0:
            court_guard(b,level,z)
        if i<len(levels)-1:
            stairs(b,i,z)
    porch(b)
    courtyard(b)
    contacts=entry_steps(b,grade)
    roof(b)
    exterior_context(b,ROOT)
    for key,index in (("foundation-plinth-and-main-sole",0),("L1-concrete-slab",2),
                      ("L2-north-wall",1),("L4-south-main",3),
                      ("roof-main-exterior-slope-1-solid-substrate",2)):
        b.control(key,index)
    initial_view(b)
    write(output/"model.json",b.manifest(contacts))
    write(output/"接地剖面.json",site)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(output/"model.blend"),compress=True)


if __name__=="__main__":
    main()

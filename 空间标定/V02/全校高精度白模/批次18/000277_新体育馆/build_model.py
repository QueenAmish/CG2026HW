"""Generate the approved 369 gym proposal without reading private reference photos."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))

from gym_arena import build_arena
from gym_exterior import build_exterior
from gym_mesh import Model
from gym_rooms import room_geometry,room_manifest,routes
from render_model import camera

def main(folder):
    m=Model(folder)
    build_exterior(m)
    room_geometry(m)
    build_arena(m)
    routes(m)
    room_manifest(m)
    cam=camera(m.d["coordinates"],m.scene,(112,-149,78),(0,-5,21),157,32)
    for screen in __import__("bpy").data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active.region_3d
                space.view_location=m.w((0,-7,18))
                space.view_distance=140
                space.view_rotation=cam.rotation_euler.to_quaternion()
    import bpy
    for font in list(bpy.data.fonts):
        if font.name.startswith("369 Sign") and font.users==0:
            bpy.data.fonts.remove(font)
    m.save()
    print(f"GYM369 {len(m.mesh)} mesh components, {len(m.control)} controls, {len(m.rooms)} spaces")
    print(f"GYM369 {m.meta['seating']['fixed_model_count']} fixed and {m.meta['seating']['telescopic_modeled_positions']} telescopic")
    print(f"GYM369 grading {m.meta['site']}")

if __name__=="__main__":
    main(Path(sys.argv[sys.argv.index("--")+1]).resolve())


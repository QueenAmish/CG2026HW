"""Read the signed adjacent support for a terrain-obscured original camera and slight color edges."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from render_sports import SHOTS, environment, setup
from sports_common import HERE, PBR, put
from sports17 import cid


def describe(hit):
    found,place,normal,face,obj,_=hit
    if not found:
        return None
    index=obj.data.polygons[face].material_index
    s=obj.material_slots[index]
    return {"id":cid(obj) or obj.name,"hit_xyz":[round(v,5) for v in place],
            "normal_z":round(normal.z,5),"material":s.material.name if s.material else "",
            "face":face}


def main():
    bpy.ops.wm.open_mainfile(filepath=str(PBR))
    scene=bpy.context.scene
    context=environment(scene,False,["西大球场顶视","网球近景","E02原站位"])
    setup(scene)
    cam=scene.camera
    eye,target,lens=SHOTS["网球近景"]
    cam.location=eye
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.lens=lens
    scene.view_layers[0].update()
    tree=bpy.context.evaluated_depsgraph_get()
    where={}
    for coord in [(302,-20),(-237.0,-148.0),(-233.5,-143.),(-228.,-132.),(-236.8,-163.5)]:
        where[str(coord)]=describe(scene.ray_cast(tree,Vector((*coord,77)),Vector((0,0,-1)),distance=110))
    im=cam.data.view_frame(scene=scene)
    x0,x1=min(q.x for q in im),max(q.x for q in im)
    y0,y1=min(q.y for q in im),max(q.y for q in im)
    edge={}
    for px,py in [(596,375),(604,376),(611,377),(755,292),(747,296),(763,285),(657,392),(683,397)]:
        view=Vector((x0+(x1-x0)*(px+.5)/800,y1-(y1-y0)*(py+.5)/520,im[0].z))
        ray=(cam.matrix_world.to_3x3()@view).normalized()
        edge[str((px,py))]=describe(scene.ray_cast(tree,cam.matrix_world.translation,ray,distance=950))
    put(HERE/"相邻台基和原机位回读.json",{"context":context,"ray_xy":where,"tennis_edge_screen_ray":edge})
    print("SPORTS_CONTEXT",where,flush=True)


if __name__=="__main__":
    main()

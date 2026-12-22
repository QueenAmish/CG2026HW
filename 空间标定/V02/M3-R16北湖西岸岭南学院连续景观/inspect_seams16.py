from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import *
from check_region_r16 import mesh_tree,hit,surface_key,key
bpy.ops.wm.open_mainfile(filepath=str(WHITE),load_ui=False,use_scripts=False)
scene=bpy.context.scene
scene.render.resolution_x=824;scene.render.resolution_y=515
scene.view_layers[0].update()
floor=mesh_tree([o for o in scene.objects if surface_key(o) or key(o).startswith(("R16/WALK/","R16/WEST/"))])
arch=mesh_tree([o for o in scene.objects if o.type=="MESH" and o.get("part_id","").endswith("000011") and not o.hide_render and o.data.polygons and not surface_key(o)])
for k,pts in {"B03":[(787,y) for y in (469,478,481,483,484,485,486,487,488,492,495,502)],
              "B14":[(x,515*y/667.) for x in (545,554,567,574) for y in (479,485,490,495,500,506)]}.items():
    cam=next(o for o in scene.objects if o.name.startswith(k+"_") and o.type=="CAMERA")
    frame=cam.data.view_frame(scene=scene)
    for x,y in pts:
        v=frame[2]+(frame[0]-frame[3])*(x/824.)+(frame[3]-frame[2])*(1.-y/515.)
        if cam.data.type=="ORTHO":ori=cam.matrix_world@v;ray=cam.matrix_world.to_quaternion()@Vector((0,0,-1))
        else:ori=cam.location;ray=(cam.matrix_world.to_quaternion()@v).normalized()
        def measure(t):
            p,_,i,dis=t[0].ray_cast(ori,ray,610.)
            return ([round(z,2) for z in p],t[1][i][:45]) if p else None
        print(k,x,round(y,2),measure(floor),measure(arch))
for o in scene.objects:
 if o.get("part_id","").endswith("000011") and o.type=="MESH" and o.data.polygons:
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    if min(x.z for x in pts)<9.1 and max(x.x for x in pts)>94. and max(x.y for x in pts)>469.:
        print("F",key(o),[(round(min(x[i] for x in pts),2),round(max(x[i] for x in pts),2)) for i in range(3)])

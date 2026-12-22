"""Spot checks of visible Blender polygons using reopened collections and projected camera rays."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from white_views17 import cam,lib,WITH
from views17 import steps
def run():
    base=ROOT/'道路/R17道路片区白模复核.blend'
    bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    pro=bpy.data.collections.get('全校林荫 · 分枝树冠试配')
    if pro:pro.hide_viewport=pro.hide_render=True
    q=steps()['N05'];c=cam(s,'N05',q);s.view_layers[0].update()
    m=c.matrix_world.copy()
    dg=bpy.context.evaluated_depsgraph_get()
    for x,y in [(425,439),(417,439),(425,440),(420,435),(425,431),(430,434),(431,430),(435,425),(440,426),(420,445),(420,450)]:
        v=(m.to_3x3()@Vector(((x-528)/1056*36/q['lens'],(330-y)/1056*36/q['lens'],-1))).normalized()
        good,pt,normal,idx,o,mat=s.ray_cast(dg,m.translation,v)
        if not good:continue
        face=o.data.polygons[idx]
        print('PD',x,y,o.name,idx,face.material_index,o.material_slots[face.material_index].name,tuple(round(t,3)for t in pt),tuple(round(t,4)for t in normal),face.use_smooth,tuple(round(t,4)for t in face.normal[:]),[tuple(round(t,2)for t in o.data.vertices[j].normal)for j in face.vertices],flush=True)
    for k in ['CAMPUS/TERRAIN/0/1/0','CAMPUS/TERRAIN/1/1/0','CAMPUS/TERRAIN/-2/-2/0']:
        o=next(x for x in s.objects if cid(x)==k)
        print(k,o.name,tuple(o.location),tuple(o.scale),len(o.data.vertices),len(o.data.polygons),[(i.name,i.domain)for i in o.data.attributes],flush=True)
    lib(s,'000218',WITH);s.view_layers[0].update()
    for ob in s.objects:
        if code(ob)=='000218' and ('site-local' in cid(ob) or 'apron' in cid(ob)):
            print(ob.name,ob.get('component_id'),ob.hide_render,ob.hide_viewport,[s.name for s in ob.users_collection], [mat.name for mat in ob.material_slots])
if __name__=='__main__':run()

"""Protected real-mesh movie tests, with a local view volume. No changes to the original file."""
import sys,time,bpy,math
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import stream16
def local(s,v):
    # Real objects, no colour card/sky imitations. Cull distant unseen and subpixel assets only.
    cull=[];n=0;geom=0
    world=v.matrix_world.inverted()
    s.camera=v;s.frame_set(1)
    for o in s.objects:
        if o.type not in ("MESH","LIGHT","CURVE","FONT"):continue
        if o.type=="LIGHT" and o.data.type=="SUN":continue
        p=Vector(o.matrix_world.translation)
        if o.type!="LIGHT":
            a=o.matrix_world@Vector(o.bound_box[0]);b=o.matrix_world@Vector(o.bound_box[6])
            center=(a+b)*.5
            r=(a-b).length*.5
        else:center=p;r=1.
        delta=center-v.location
        d=delta.length-r
        lp=world@center
        keep=(abs(lp.x)<max(0,-lp.z)*.82+14.+r*1.4 and lp.z<r+14.) or d<24.
        k=key(o)
        if (o.get("role") in ("furniture","equipment","interior","ceiling","floor","sculpture") and d>18.):keep=False
        if d>118. and r<12.:keep=False
        if o.type=="LIGHT" and d>35.:keep=False
        if o.type=="MESH" and (not o.data.polygons and d>79):keep=False
        if o.hide_render:keep=False
        if not keep:cull.append(o)
        elif o.type=="MESH":geom+=len(o.data.polygons)
    parents=set(o.parent for o in s.objects if o.parent)
    bpy.data.batch_remove(ids=list(set(cull)-parents))
    bpy.data.orphans_purge(do_recursive=True)
    s.view_layers[0].update();print("local polys",geom,"culled",len(cull),flush=True)
    stream16.memory()
def run():
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene;v=next(o for o in s.objects if o.name.startswith("B12_"))
    local(s,v)
    s.render.resolution_percentage=100
    s.render.engine="BLENDER_EEVEE"
    s.eevee.taa_render_samples=3
    s.eevee.shadow_pool_size="512"
    s.render.image_settings.file_format="JPEG";s.render.image_settings.quality=93
    s.render.use_persistent_data=True
    print("EEVEE real scene test",flush=True)
    results=[]
    for i,w in enumerate((800,1280,1280,1920,1920)):
        t=time.time();s.render.resolution_x=w;s.render.resolution_y=round(w*9/16)
        v.location+=Vector((.01,.05,-.005))
        s.frame_set(1+i);s.view_layers[0].update()
        s.render.filepath=str(WORK/("光栅试验%02d.jpg"%i))
        bpy.ops.render.render(write_still=True)
        results.append([i,w,time.time()-t])
        print("time",results[-1],flush=True)
        write(CHECK/"光栅场景帧耗.json",results)
if __name__=="__main__":run()

"""Bake incident radiance for the film's lake material from the integrated geometry.
No photograph, camera overlay, or frame card is used. EXR is linear and used for reflections only."""
import bpy,sys,math,numpy as np,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from mathutils import Vector
from math import pi
DIR=ROOT/"光照缓存";DIR.mkdir(exist_ok=True)
PROBES=[(143.79,491.74,2.565),(146.95,507.20,2.565),(154.46,548.20,2.565),(164.55,599.0,2.565)]
def capture(master,indices):
    sfile=OUT if master=='final' else WORK/(master+".blend")
    bpy.ops.wm.open_mainfile(filepath=str(sfile),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.frame_set(1)
    c=bpy.data.cameras.new("北湖入射辐亮度");c.type='PANO';c.panorama_type='EQUIRECTANGULAR'
    o=bpy.data.objects.new("照明烘焙用临时光探针",c);s.collection.objects.link(o)
    o.rotation_euler=(pi/2,0.,-pi/2);c.clip_end=3500.;c.clip_start=.016
    # Everything above the water plane remains. Only remove interiors behind multiple walls,
    # and land well outside the path of rays from this open water surface.
    remove=[]
    for p in s.objects:
        if p.type not in ("LIGHT","MESH","CURVE","FONT"):continue
        if p.type=='LIGHT' and p.data.type=='SUN':continue
        k=key(p)
        if k.startswith(('R162/DISTANCE/','CAMPUS/R07/NORTH/')):continue
        if p.type=='LIGHT':v=p.location;r=1.
        else:
            a=p.matrix_world@Vector(p.bound_box[0]);b=p.matrix_world@Vector(p.bound_box[6]);v=(a+b)*.5;r=(a-b).length*.5
        near=(v-Vector((155.,546.,2.5))).length-r
        if p.get('role','') in ('furniture','equipment','ceiling','sculpture') and near>20.:remove.append(p)
        elif v.y+r<420. or near>245.:remove.append(p)
        elif p.type=='LIGHT' and near>37:remove.append(p)
        elif k.startswith(('R162/SOIL/','R13/TURF/','R16/PLANTING/TURF/')):remove.append(p)
        elif p.hide_render:remove.append(p)
    s.camera=o;parents={v.parent for v in s.objects if v.parent};bpy.data.batch_remove(ids=list(set(remove)-parents))
    bpy.data.orphans_purge(do_recursive=True)
    print("capture resident",len(s.objects),flush=True)
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.debug_use_compact_bvh=True
    s.cycles.samples=9;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False
    s.cycles.use_auto_tile=True;s.cycles.tile_size=512;s.cycles.adaptive_threshold=.052
    s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
    s.render.resolution_percentage=100;s.render.use_persistent_data=True
    s.render.resolution_x=3072;s.render.resolution_y=1536
    s.render.use_border=True;s.render.border_min_y=.49;s.render.border_max_y=1.
    s.render.border_min_x=0.;s.render.border_max_x=1.;s.render.use_crop_to_border=False
    m=DIR/"北湖光场.json";stamp=digest(sfile)
    rec=read(m) if m.exists() else {}
    if rec.get('sha')!=stamp:rec=dict(sha=stamp,source=sfile.name,engine='Cycles upper hemisphere 3072 × 1536',maps={})
    for i in indices:
        target=DIR/("北湖%02d.exr"%i)
        if target.exists() and rec['maps'].get(str(i),{}).get('hash')==digest(target):continue
        o.location=PROBES[i];s.frame_set(1);s.view_layers[0].update()
        t=time.time();settings=s.render.image_settings
        settings.file_format='OPEN_EXR';settings.color_depth="16";settings.exr_codec='ZIP';settings.color_mode='RGB'
        s.render.filepath=str(target)
        bpy.ops.render.render(write_still=True)
        settings.file_format='PNG';settings.color_depth='8'
        bpy.data.images['Render Result'].save_render(str(WORK/("光场检查%02d.png"%i)),scene=s)
        record=dict(file=target.name,origin=PROBES[i],angle=o.rotation_euler[:],hash=digest(target),time=time.time()-t)
        rec['maps'][str(i)]=record;write(m,rec)
        print('capture',record,flush=True)
def run():
    arg=sys.argv[sys.argv.index('--')+1:];capture(arg[0],list(map(int,arg[1:])) if len(arg)>1 else range(4))
if __name__=='__main__':run()

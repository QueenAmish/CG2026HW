"""Throughput on the approved 1:1 west colonnade, using real scene and motion."""
from pathlib import Path
import bpy,sys,numpy as np,time
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import stream16
def bench():
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    v=next(o for o in s.objects if o.type=="CAMERA" and o.name.startswith("B12_"))
    s.camera=v
    s.render.engine="CYCLES";s.render.use_persistent_data=True
    s.frame_set(1)
    s.cycles.device="CPU";s.cycles.debug_use_compact_bvh=True
    s.render.image_settings.file_format="PNG"
    s.render.image_settings.compression=8
    s.cycles.denoising_use_gpu=False;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.use_auto_tile=False;s.cycles.use_adaptive_sampling=False;s.cycles.max_bounces=4
    s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
    s.cycles.sample_clamp_indirect=3.5
    s.render.resolution_percentage=100
    prep=stream16.prepare(s,["B12"])
    s.camera=v
    report=[]
    for i,(w,n,dn) in enumerate([(960,2,True),(1280,2,True),(1920,1,True),(1920,2,True),(2560,1,True),(3840,1,True),(1280,3,True)]):
        v.location+=Vector((.009,.045,-.006))
        s.cycles.samples=n;s.cycles.use_denoising=dn
        s.render.resolution_x=w;s.render.resolution_y=w*9//16
        dest=WORK/("相机吞吐%d.png"%i);s.render.filepath=str(dest)
        s.view_layers[0].update()
        print("testing",w,n,flush=True)
        begin=time.time();bpy.ops.render.render(write_still=True)
        dt=time.time()-begin
        report.append({"width":w,"height":s.render.resolution_y,"spp":n,"image":dest.name,"seconds":dt,"fps24_cost_h_for_60s":dt*1440/3600})
        write(CHECK/"真实漫游采样耗时.json",report)
        print(report[-1],flush=True)
if __name__=="__main__":bench()

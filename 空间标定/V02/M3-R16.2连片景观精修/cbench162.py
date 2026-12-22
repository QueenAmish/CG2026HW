"""Measure full Cycles reflection and temporal stability at the actual display output size."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from movie162 import *
def run():
    opt=sys.argv[sys.argv.index('--')+1:]
    bpy.ops.wm.open_mainfile(filepath=str(WORK/'样板三修.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene;path=read(track.TRACK)['points']
    cam=track.camera(s);track.update(cam,path[int(opt[0])-1]);s.view_layers[0].update()
    tag=str(opt[0])
    keep=release(s,cam,path[int(opt[0])-1:int(opt[1]):7])
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.debug_use_compact_bvh=True
    s.cycles.samples=int(opt[2]);s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False
    s.cycles.use_auto_tile=False;s.cycles.use_adaptive_sampling=False
    s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
    s.cycles.transparent_max_bounces=7
    s.cycles.use_animated_seed=False
    s.render.use_motion_blur=False
    s.render.resolution_percentage=100;s.render.use_persistent_data=True
    s.render.image_settings.file_format="JPEG";s.render.image_settings.quality=98
    d=WORK/('离线吞吐_'+tag);d.mkdir(exist_ok=True)
    stats=[]
    for q in opt[3:]:
        i,w=map(int,q.split(':'));result=draw(s,cam,i,path[i-1],w,d/('%04d.jpg'%i))
        stats.append(result);write(d/'片段.json',stats)
if __name__=='__main__':run()

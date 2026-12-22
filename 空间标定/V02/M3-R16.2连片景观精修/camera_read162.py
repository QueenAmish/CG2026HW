"""Read the actual animation channels from the saved Blender camera, independently of the render handler."""
from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import cinema162
from mathutils import Vector,Euler
def extract():
    t=read(cinema162.TRACK)
    stamp=digest(OUT);assert stamp==read(CHECK/'完整母版.json')['sha']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(OUT),link=False) as (src,dst):
        dst.objects=[q for q in src.objects if q.startswith("M162_")]
    (o,)=dst.objects
    assert o.get('route_sha256')==digest(cinema162.TRACK)
    s=bpy.context.scene;s.collection.objects.link(o);s.camera=o
    s.render.fps=t['fps'];s.frame_start=1;s.frame_end=t['N'];s.render.resolution_x=3840;s.render.resolution_y=2160
    out=[]
    for i,p in enumerate(t['points'],1):
        s.frame_set(i);s.view_layers[0].update()
        render_cam=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        xyz=list(render_cam.matrix_world.translation)
        look=-(render_cam.matrix_world.to_3x3()@Vector((0,0,1)))
        d=np.linalg.norm(np.array(xyz)-p[:3]);lens=float(render_cam.data.lens)
        yaw=np.degrees(np.arctan2(look.x,look.y));tilt=np.degrees(np.arcsin(look.z))
        assert d<.000070 and abs(lens-p[5])<.001 and abs(yaw-p[3])<.001 and abs(tilt-p[4])<.001
        out.append([i,*xyz,float(yaw),float(tilt),lens])
    write(CHECK/'镜头曲线逐帧.json',dict(scene=stamp,camera=o.name,sensor_mm=o.data.sensor_width,read_mode="Blender frame_set / evaluated camera linked from the delivered file",fields=["frame","X","Y","Z","bearing","elevation","lens"],readings=out))
    print('independent animation',len(out),out[0],out[-1])
if __name__=='__main__':extract()

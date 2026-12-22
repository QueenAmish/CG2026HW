import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope19 import *
from mathutils import Vector
from math import sin,cos,pi
angles={'284':(-.44,-1,.7),'220':(1,-.58,.53),'135':(1,-.6,.64),'296':(1,-1,.72),'113':(.34,-1,.38),'102':(-.42,-1,.40),'273':(-1,-.38,.37),'065':(.4,-1,.4),'015':(-.42,-1,.42),'295':(1,.44,.62),'291':(-1,-.41,.6),'282':(.43,-1,.42),'283':(-.38,-1,.4)}
def sample(c,old,width,spp):
 root=OLD if old else OUT19;k=comp(c);source=root/file_for(k);s=op(source)
 name='原版'if old else'修订'
 v=np.vstack([np.array([o.matrix_world@Vector(a)for a in o.bound_box])for o in s.objects if o.type=='MESH' and not o.hide_render and len(o.data.vertices)])
 low=v.min(0);hi=v.max(0)
 loc=(hi+low)*.5
 # Project the original geometry into an orthographic sample. No proxy geometry.
 axis=Vector(angles.get(c,(.55,-1,.50))).normalized()
 data=bpy.data.cameras.new('诊断机位');data.type='ORTHO';data.clip_end=1800
 cam=bpy.data.objects.new('诊断机位',data);s.collection.objects.link(cam)
 cam.rotation_euler=(-axis).to_track_quat('-Z','Y').to_euler()
 mat=np.asarray(cam.rotation_euler.to_matrix())
 rx=np.vstack([xyz(o)@mat for o in s.objects if o.type=='MESH' and not o.hide_render and len(o.data.vertices)])
 w=width;h=int(round(w*.70));l=rx.max(0)-rx.min(0);loc=((rx.max(0)+rx.min(0))*.5)@mat.T
 data.ortho_scale=max(l[0],l[1]*w/h)*1.105
 cam.location=Vector(loc)+axis*360;s.camera=cam
 light=bpy.data.lights.new('侧日','SUN');lamp=bpy.data.objects.new('侧日',light);s.collection.objects.link(lamp)
 light.energy=2.18;light.angle=.115;light.color=(1.,.90,.78)
 lamp.rotation_euler=Vector((-1 if axis.x>0 else 1,.66,-1.38)).to_track_quat('-Z','Y').to_euler()
 wld=bpy.data.worlds.new('同向环境');wld.use_nodes=True;s.world=wld
 bg=wld.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.69,.807,1.,1.);bg.inputs[1].default_value=.67
 s.render.engine='CYCLES';s.cycles.samples=spp;s.cycles.max_bounces=5;s.cycles.transmission_bounces=5;s.cycles.use_denoising=True;s.cycles.device='CPU';s.cycles.sample_clamp_indirect=4.
 s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100;s.render.film_transparent=False
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 path=VIEW/'建筑对照'/f'{c}_{name}.png'
 path.parent.mkdir(exist_ok=True,parents=True)
 s.render.filepath=str(path);s.view_layers[0].update()
 bpy.ops.render.render(write_still=True)
 write(path.with_suffix('.json'),dict(input_sha=digest(source),world=np.array(cam.matrix_world),span=data.ortho_scale,samples=spp,xy=[w,h],source=source.relative_to(root).as_posix(),image=digest(path),note='源库同机位材质检查，独立环境灯光。不作总图接地判断。'))
 print('render',k,name,flush=True)
if __name__=='__main__':
 a=sys.argv[sys.argv.index('--')+1:]
 for x in a[3:]:sample(x,a[0]=='old',int(a[1]),int(a[2]))

import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from mathutils import Vector
import math
folder=PRE/'怀士堂构造'
folder.mkdir(exist_ok=True)
a=read(HALL/'model.json')['design_representation']['campus_basis_transform']
O=np.asarray(a['origin']);axes=np.array([a['x_hat'],a['y_hat']])
def loc(q):return Vector((*(np.asarray(q[:2])@axes+O),q[2]))
def batch(k,path,take):
 s=op(path);s.view_layers[0].update();before=len(s.objects)
 for ob in s.objects:ob.hide_render=(not ob.name.startswith('R17_Out_000129_')and not str(cid(ob)).startswith('R185/129/'))
 mat=bpy.data.materials.new('外壳读形');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.64,.623,.576,1.)
 s.view_layers[0].material_override=mat
 w=bpy.data.worlds.new('散射');w.use_nodes=True
 n=w.node_tree.nodes['Background'];n.inputs[0].default_value=(.62,.65,.69,1.);n.inputs[1].default_value=.92;s.world=w
 data=bpy.data.lights.new('挂面','SUN');data.energy=3.35;data.angle=.10;sun=bpy.data.objects.new('挂面',data);s.collection.objects.link(sun)
 cam=bpy.data.cameras.new('构造视图');o=bpy.data.objects.new('构造视图',cam);cam.clip_start=.017;cam.clip_end=1200.;cam.type='ORTHO'
 s.collection.objects.link(o);s.camera=o;s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.use_denoising=True
 s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False
 for key,eye,at,span in take:
    o.location=loc(eye);o.rotation_euler=(loc(at)-o.location).to_track_quat('-Z','Y').to_euler()
    sun.rotation_euler=(loc(at)-o.location+Vector((24.,-8.,-50.))).to_track_quat('-Z','Y').to_euler()
    cam.ortho_scale=span;s.render.resolution_x=1040;s.render.resolution_y=704 if key!='顶视'else 1080
    dest=folder/(key+'_'+k+'.png');s.render.filepath=str(dest)
    s.view_layers[0].update();bpy.ops.render.render(write_still=True)
    write(dest.with_suffix('.json'),dict(input_sha=digest(path),image=digest(dest),camera=np.array(o.matrix_world),span=span,mode='保存外壳独立重开；仅构造核对，无周边地表和植物'))
    print('view',key,flush=True)
if __name__=='__main__':
 north=[('正北',(0,49,25.55),(0,-4,25.55),36.),('檐托',(4,9.,30.72),(6.83,0.,30.61),11.5),('柱头',(-4.8,7.7,23.87),(-1.,-.3,25.68),8.79)]
 batch('旧',was(HUA),north)
 batch('新',HUA,north+[('正南',(0,-77,25.55),(0,-14,25.55),36.),('正西',(-66,-16,25.55),(0,-16,25.55),42.),('正东',(66,-16,25.55),(0,-16,25.55),42.),('顶视',(0,-15,88.),(0,-15,18.),42.5),('后斜',(36,-53,59.),(0,-15,24.),53.)])

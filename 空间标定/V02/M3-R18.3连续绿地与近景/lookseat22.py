import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
from mathutils import Vector
import math
def view(path,tag):
 s=op(path)
 if not bpy.context.scene.objects.get('R17_Out_000140_000'):raise RuntimeError
 for o in s.objects:o.hide_render='R17_Out' not in o.name
 # Only the shared supporting tile, no proxy made from a bounding box.
 d=np.load(TMP/'before/f0262.npz')
 v=d['v'];f=d['f'];use=f[(v[f][:,:,:2].max(1)>[-175,-484]).all(1)&(v[f][:,:,:2].min(1)<[-65,-441]).all(1)]
 m=bpy.data.meshes.new('原总图地形');m.from_pydata(v.tolist(),[],use.tolist());m.update()
 ground=bpy.data.objects.new(m.name,m);s.collection.objects.link(ground)
 mat=bpy.data.materials.new('中性受光面');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.58,.566,.522,1.)
 s.view_layers[0].material_override=mat
 w=bpy.data.worlds.new('柱座读形');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.46,.50,.55,1.);w.node_tree.nodes['Background'].inputs[1].default_value=.83;s.world=w
 light=bpy.data.lights.new('压脚轮廓','SUN');light.angle=.09;light.energy=3.45
 sun=bpy.data.objects.new(light.name,light);s.collection.objects.link(sun);sun.rotation_euler=Vector((.9,.45,-1.04)).to_track_quat('-Z','Y').to_euler()
 cam=bpy.data.cameras.new('接地斜视');cam.clip_start=.02;cam.lens=44.
 o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o)
 s.camera=o;s.render.engine='CYCLES';s.cycles.samples=7;s.cycles.max_bounces=4;s.cycles.use_denoising=True
 s.render.resolution_x=920;s.render.resolution_y=576;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False
 for k,eye,aim in [('415西侧踏步',(-160.51,-447.75,16.33),(-158.45,-448.99,15.76)),('415西南端',(-150.13,-466.87,15.86),(-151.09,-463.20,15.52)),('415南立面',(-129.15,-471.22,16.31),(-132.61,-465.36,15.91))]:
    if tag=='前' and k!='415西侧踏步' and (VIEWS/(k+'_'+tag+'.png')).exists():continue
    o.location=eye;o.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    s.view_layers[0].update();output=VIEWS/(k+'_'+tag+'.png')
    s.render.filepath=str(output);bpy.ops.render.render(write_still=True)
    write(output.with_suffix('.json'),dict(camera=np.array(o.matrix_world),lens=cam.lens,input_sha=digest(path),image=digest(output),tile=digest(TMP/'before/f0262.npz'),source='415 外壳与同坐标地表，去植被的中性材质检查'))
if __name__=='__main__':
 for p,tag in [(DIST,'前'),(OUT,'后')]:view(p/'装配/实网格/000140.blend',tag)

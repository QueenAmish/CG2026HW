"""Reopen contextual ground and link the coloured exterior in the identical frame; leave both files untouched."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from reference import *
import bpy
from mathutils import Vector
def run(n,mode='garden'):
 s=Site(n);md=read(s.home/'model.json')
 bpy.ops.wm.open_mainfile(filepath=str(s.home/'scene.blend'),load_ui=False)
 sc=bpy.context.scene
 with bpy.data.libraries.load(str(s.home/'model.blend'),link=False)as (src,dst):dst.objects=[k for k in src.objects if k.startswith('Ref.R17.')]
 for ob in dst.objects:
  sc.collection.objects.link(ob)
  material=bpy.data.materials.new('ground')
  material.use_nodes=True
  b=material.node_tree.nodes.get('Principled BSDF')
  b.inputs['Base Color'].default_value=(.126,.173,.097,1)if'grass'in ob.name else(.35,.312,.268,1)
  b.inputs['Roughness'].default_value=.964
  ob.data.materials[0]=material
 sc.render.engine='CYCLES';sc.cycles.device='CPU'
 sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.cycles.transparent_max_bounces=4
 sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.resolution_percentage=100;sc.render.resolution_x=1120;sc.render.resolution_y=784
 sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=95
 z=md['levels'][0]['floor_z_m'];h=md['levels'][-1]['floor_z_m']-z;x=s.loc(*read(s.home/'contacts_R172.json')['threshold_xyz'][:2])[0]
 cam=bpy.data.objects.new('review',bpy.data.cameras.new('review'));sc.collection.objects.link(cam);sc.camera=cam
 from_loc,tgt,lens={'garden':((21.8,-27.5,z+h+.92),(0,0,z+h*.47),33),'upper':((-15.2,29.0,z+h+4.5),(0,0,z+h*.48),33),'entry':((x+4.5,13.6,z+1.61),(x,5.5,z+2.16),38)}[mode]
 cam.location=s.w(*from_loc);cam.rotation_euler=(Vector(s.w(*tgt))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
 sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN'));sc.collection.objects.link(sun);sun.data.energy=3.3;sun.data.angle=.071
 sun.data.color=(1.,.887,.77)
 sun.rotation_euler=Vector((-.434,.616 if mode=='garden'else-.667,-.735)).to_track_quat('-Z','Y').to_euler()
 sc.world.use_nodes=True;nodes=sc.world.node_tree.nodes;bg=nodes.get('Background')
 bg.inputs[0].default_value=(.687,.815,1.0,1);bg.inputs[1].default_value=.741
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.render.filepath=str(s.home/f'visual/PBR_{mode}.jpg')
 bpy.ops.render.render(write_still=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:];run(int(args[0]),*args[1:])


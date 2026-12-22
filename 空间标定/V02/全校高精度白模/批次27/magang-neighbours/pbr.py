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
 z=next(v['floor_z_m']for v in md['levels']if v['id']=='L1');h=md['levels'][-1]['floor_z_m']-z;x=s.loc(*read(s.home/'contacts_R172.json')['threshold_xyz'][:2])[0]
 cam=bpy.data.objects.new('review',bpy.data.cameras.new('review'));sc.collection.objects.link(cam);sc.camera=cam
 from_loc,tgt,lens={
  'garden':((21.8,-27.5,z+h+.92),(0,0,z+h*.47),33),
  'upper':((19.77,30.215,z+2.081),(0.,0.,z+3.743),38),
  'entry':((x+3.83,12.793,z+1.51),(x,5.44,z+1.581),38),
  'gallery':((-13.55,-14.63,z+3.388),(-5.61,-6.731,z+3.592),39),
  'terrace':((9.07,17.103,z+1.362),(3.206,5.782,z+2.137),35),
  'seminar':((6.424,.21,z+1.758),(4.077,-3.735,z+1.24),19),
  'lounge':((-3.051,2.224,z+1.577),(-5.934,3.895,z+1.127),18),
  'living':((-.354,-3.234,z+1.548),(-3.822,-3.084,z+1.061),19)
 }[mode]
 if n==87 and mode=='garden':from_loc,tgt,lens=(-24.82,-25.44,z+3.88),(-1.328,-.623,z+3.653),40
 cam.location=s.w(*from_loc);cam.rotation_euler=(Vector(s.w(*tgt))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
 sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN'));sc.collection.objects.link(sun);sun.data.energy=3.3;sun.data.angle=.071
 sun.data.color=(1.,.887,.77)
 sun.rotation_euler=Vector((.434 if n==87 else -.434,.616 if n==87 or mode=='garden'else-.667,-.735)).to_track_quat('-Z','Y').to_euler()
 sc.world.use_nodes=True;nodes=sc.world.node_tree.nodes;bg=nodes.get('Background')
 bg.inputs[0].default_value=(.687,.815,1.0,1);bg.inputs[1].default_value=.741
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 if mode in ['seminar','lounge','living']:
  sc.cycles.samples=14
  placements={
   'seminar':[((4.266,-3.19,2.721),(4.24,-3.277,.77),88,2.12),((6.537,-3.564,2.134),(2.319,-3.21,.924),116,2.18)],
   'lounge':[((-5.112,3.13,2.681),(-5.179,3.561,.707),71,1.648),((-5.131,4.829,2.295),(-4.181,1.736,.841),85,1.59)],
   'living':[((-3.222,-3.108,2.476),(-3.386,-3.077,.832),54,1.39),((-2.614,-4.139,1.761),(-3.778,-1.923,.813),52,1.77)]
  }
  for j,(eye,aim,energy,span)in enumerate(placements[mode]):
   ob=bpy.data.objects.new('Review softbox',bpy.data.lights.new('review','AREA'));sc.collection.objects.link(ob)
   ob.data.energy=energy;ob.data.color=(1,.864,.704)if not j else(.817,.924,1.);ob.data.size=span
   ob.location=s.w(eye[0],eye[1],z+eye[2]);ob.rotation_euler=(Vector(s.w(aim[0],aim[1],z+aim[2]))-ob.location).to_track_quat('-Z','Y').to_euler()
 out=s.home/f'visual/PBR_{mode}.jpg';sc.render.filepath=str(out)
 bpy.ops.render.render(write_still=True)
 dest=s.home/'材质近景机位.json'
 bundle=read(dest)if dest.exists() else {}
 if bundle.get('scene_sha256')!=sha(s.home/'scene.blend'):
  bundle=dict(scene_sha256=sha(s.home/'scene.blend'),white_sha256=sha(s.home/'model.blend'),views={})
 bundle['views'][mode]=dict(from_xyz=s.w(*from_loc),aim_xyz=s.w(*tgt),lens=lens,samples=sc.cycles.samples,sha256=sha(out))
 save(dest,bundle)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:];run(int(args[0]),*args[1:])


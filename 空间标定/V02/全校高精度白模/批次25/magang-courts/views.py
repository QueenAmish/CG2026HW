"""Reopen final saved white meshes. Each cut is temporary and starts at the original BMesh."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
from types import SimpleNamespace
from mathutils import Vector
import bmesh, bpy, sys,runpy
from math import radians
from contextlib import contextmanager
def frame(n,picks=()):
 s=Site(n);a=SimpleNamespace(**runpy.run_path(str(s.home/'architecture.py')))
 md=read(s.home/'model.json')
 bpy.ops.wm.open_mainfile(filepath=str(s.home/'model.blend'),load_ui=False)
 scene=bpy.context.scene;objs=list(bpy.data.collections['Campus_Model'].all_objects)
 camera=bpy.data.objects.new('Review',bpy.data.cameras.new('Review'))
 scene.collection.objects.link(camera);scene.camera=camera
 scene.render.engine='BLENDER_WORKBENCH';scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_percentage=100
 scene.render.image_settings.compression=68;scene.render.image_settings.color_mode='BW';scene.render.image_settings.file_format='PNG'
 scene.display.render_aa='8';scene.display.shading.light='STUDIO'
 lights=bpy.context.preferences.studio_lights
 if not lights.get('residence.sl'):lights.load(str(HERE/'residence.sl'),'STUDIO')
 scene.display.shading.studio_light='residence.sl'
 scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='BOTH'
 scene.display.shading.curvature_ridge_factor=1.16;scene.display.shading.curvature_valley_factor=1.54
 scene.display.shading.cavity_ridge_factor=.79;scene.display.shading.cavity_valley_factor=1.50
 scene.display.shading.show_shadows=True;scene.display.shading.shadow_intensity=.34
 scene.display.light_direction=(-.357,.528,-.737)
 scene.view_settings.view_transform='Standard';scene.world.color=(.875,.891,.906)
 out=s.home/'visual';out.mkdir(exist_ok=True)
 cut=bpy.data.materials.new('Review.Section');cut.diffuse_color=(.36,.366,.358,1.)
 @contextmanager
 def setback(plane):
  bpy.context.view_layer.update()
  hidden=[];replaced=[]
  if plane:
   start=Vector(s.w(*plane[0]));normal=Vector((*s.mat.T@np.array(plane[1][:2]),plane[1][2])).normalized()
   for ob in objs:
    mm=ob.matrix_world
    dots=[(mm@Vector(c)-start).dot(normal)for c in ob.bound_box]
    if max(dots)<.0001:continue
    if min(dots)>-.0001:
     ob.hide_render=True;hidden.append(ob);continue
    tmp=ob.data.copy();replaced.append((ob,ob.data,tmp));ob.data=tmp;tmp.materials.append(cut)
    bm=bmesh.new();bm.from_mesh(tmp)
    result=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=1e-5,plane_co=mm.inverted()@start,plane_no=mm.to_3x3().transposed()@normal,clear_outer=True)
    edges=[u for u in result['geom_cut']if isinstance(u,bmesh.types.BMEdge)and u.is_valid and len(u.link_faces)==1]
    if edges:
     for f in bmesh.ops.holes_fill(bm,edges=edges,sides=0)['faces']:f.material_index=len(tmp.materials)-1
    bm.to_mesh(tmp);bm.free();tmp.update()
  try:yield
  finally:
   for ob,source,tmp in replaced:ob.data=source;bpy.data.meshes.remove(tmp)
   for ob in hidden:ob.hide_render=False
 records={}
 def shot(key,eye,aim,scale=None,wh=(1080,765),lens=30,plane=None):
  if picks and key not in picks:return
  origin=Vector(s.w(*eye));target=Vector(s.w(*aim));camera.location=origin
  if abs(origin.x-target.x)<1.e-3 and abs(origin.y-target.y)<1.e-3:
   camera.rotation_euler=(0,0,math.atan2(*s.e[::-1]))
  else:camera.rotation_euler=(target-origin).to_track_quat('-Z','Y').to_euler()
  camera.data.type='ORTHO'if scale else'PERSP'
  if scale:camera.data.ortho_scale=scale
  camera.data.lens=lens;camera.data.clip_start=.035;camera.data.clip_end=225.
  scene.render.resolution_x,scene.render.resolution_y=wh
  scene.render.filepath=str(out/(key+'.png'));scene.display.shading.show_shadows=key not in ['interior','furniture','kitchen','bedroom','landing']
  scene.display.shading.shadow_intensity=.19 if plane else .32
  with setback(plane):
   bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
  records[key]=dict(from_xyz=list(origin),aim_xyz=list(target),ortho_size=scale,lens=lens,section=plane)
 W=a.W;D=a.D;F=a.Z;R=md['levels'][-1]['floor_z_m'];M=.5*(F+R)+.94;CX=(a.CORE[0]+a.CORE[1])*.5
 foot=min(p['ground'][2] for p in md['perimeter'])
 C=.5*(R+2.984+foot)
 bound=max(W*2+4.,(R+3.036-foot+2.10)*1.42)
 eye=(a.ENTRY[0],D+10,F+3.47)
 contact=read(s.home/'contacts_R172.json')
 U,V=s.loc(*contact['threshold_xyz'][:2]);toex,toey=s.loc(*contact['toe_left_center_right_xyz'][1][:2])
 sign=1 if V>0 else -1
 main=(U+3.42,V+sign*7.02,F+2.17);target=(U,V+sign*.586,F+1.29)
 shot('exterior',(W+13,-D-23,R+6.18),(0,0,M),lens=32,wh=(1260,886))
 shot('north',(.0,45,C),(.0,0,C),bound)
 shot('south',(.0,-45,C),(.0,0,C),bound)
 shot('east',(45,.0,C),(.0,0,C),max(D*2+4,bound-.66))
 shot('west',(-45,.0,C),(.0,0,C),max(D*2+4,bound-.66))
 shot('entrance',main,target,lens=39)
 shot('wall_site',(toex-3.30,toey+sign*3.41,F+.97),(U-.52,toey-sign*.657,F+.38),lens=41)
 shot('roof',(-13,16,R+23.2),(0,0,R+.18),29.9)
 shot('corner_NE',(W+8,D+7,F+4.17),(W-2.374,D-1.718,F+4.81),lens=36)
 shot('corner_SW',(-W-6,-D-6,F+3.21),(-W+2.117,-D+1.247,F+3.81),lens=33)
 shot('aerial_match',(3.20,38.9,R+20.8),(0,0,M),lens=52,wh=(1080,738))
 shot('section',(CX-24,3,C),(CX,3,C),bound-.386,plane=((a.CORE[0]+.665,0,F),(-1,0,0)))
 shot('landing',(a.CORE[0]-5.44,1.866,F+4.12),(CX,2.554,F+2.81),lens=33,plane=((a.CORE[0]+.632,0,F),(-1,0,0)))
 for level in md['levels']:
  id=level['id'];z=level['floor_z_m'];top=z+1.304
  shot('floor_'+id,(0,0,z+28),(0,0,z),2*W+3.68,(1116,768),plane=((0,0,top),(0,0,1)))
 if n==58:
  shot('slope_SE',(14.1,-11.3,F-.54),(6.68,-4.581,F-.816),lens=34)
  shot('slope_cut',(25,-.966,F-.446),(5.41,-.966,F-.446),13.943,plane=((5.41,0,F),(1,0,0)))
  shot('base_pier',(25,-.173,F-1.221),(4.224,-.173,F-1.221),13.748,plane=((4.224,0,F),(1,0,0)))
  shot('slope_corner',(12.654,-7.43,F-.873),(8.415,-4.291,F-1.467),lens=40)
 if n==53:
  shot('interior',(-.103,-1.037,F+1.444),(-1.131,-3.298,F+1.324),lens=16)
  shot('bath',(-4.389,1.147,F+1.587),(-4.29,3.949,F+1.169),lens=14)
  shot('furniture',(-3.234,-1.338,F+1.67),(-4.468,-3.767,F+1.163),lens=19)
  shot('kitchen',(-.681,1.591,F+1.623),(-2.623,3.617,F+1.244),lens=18)
  shot('bedroom',(-6.161,-1.365,F+1.509),(-7.456,-3.558,F+.784),lens=20)
 else:
  for key,(eye,aim,lens)in a.VIEWS.items():shot(key,(*eye[:2],eye[2]+F),(*aim[:2],aim[2]+F),lens=lens)
 dest=s.home/'视图机位.json'
 if picks and dest.exists() and read(dest)['white_sha256']==sha(s.home/'model.blend'):
  records={**read(dest)['views'],**records}
 save(dest,{'white_sha256':sha(s.home/'model.blend'),'views':records})
if __name__=='__main__':
 arg=sys.argv[sys.argv.index('--')+1:];frame(int(arg[0]),arg[1:])


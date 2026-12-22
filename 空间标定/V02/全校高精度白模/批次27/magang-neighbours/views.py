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
def specific(shot,n,a,F,R):
 if n==100:
  shot('exterior',(19.77,30.215,F+2.881),(0.,0.,F+3.612),lens=39,wh=(1312,893))
  shot('entrance',(-8.005,14.74,F+1.141),(-.878,6.682,F+.987),lens=31)
  shot('wall_site',(-9.076,10.878,F-.131),(-4.217,6.535,F-.135),lens=40)
  shot('corner_NE',(15.926,12.321,F+3.093),(6.142,4.526,F+3.072),lens=35)
  shot('corner_SW',(-16.64,-9.586,F+2.732),(-5.681,-4.125,F+3.419),lens=35)
  shot('porch',(6.378,11.669,F+2.011),(-.209,6.284,F+2.028),lens=32)
  shot('balusters',(10.26,13.991,F+1.378),(5.033,6.605,F-.216),lens=36)
  shot('chimney',(9.698,5.855,29.141),(5.945,.272,26.432),lens=47)
  shot('dormer',(5.255,10.203,25.721),(3.47,3.835,24.94),lens=42)
  shot('interior',(-3.051,2.224,F+1.577),(-5.934,3.895,F+1.127),lens=18)
  shot('furniture',(8.936,-3.557,F+1.608),(4.677,-2.916,F+.933),lens=24)
  shot('bedroom',(-2.341,-2.463,R+1.496),(-5.49,-3.885,R+.943),lens=20)
  shot('kitchen',(-5.862,1.287,a['levels']['B1']+1.542),(-9.079,2.793,a['levels']['B1']+1.257),lens=23)
  shot('wet_room',(8.421,1.136,a['levels']['B1']+1.553),(8.676,3.56,a['levels']['B1']+.978),lens=17)
  shot('upper_bath',(8.336,1.142,R+1.609),(9.008,2.986,R+.97),lens=17)
  shot('triptych',(1.981,11.274,R+1.353),(3.409,5.361,R+1.64),lens=39)
  shot('gallery_base',(9.859,11.061,F-.448),(4.932,7.03,F-1.049),lens=30)
  shot('grade_return',(-11.384,8.415,F-.456),(-7.695,4.372,F-1.279),lens=39)
  shot('section_grade',(-18.415,4.472,15.249),(-7.531,4.472,15.249),3.256,plane=((-7.531,0,F),(-1,0,0)))
 else:
  shot('exterior',(-21.36,27.98,F+7.478),(0,.0,F+5.987),lens=33,wh=(1272,869))
  shot('entrance',(-3.868,11.978,F+1.731),(-.115,4.629,F+1.62),lens=35)
  shot('wall_site',(4.354,8.82,F+.884),(1.032,5.929,F+.62),lens=34)
  shot('corner_NE',(14.47,10.47,F+3.214),(6.625,2.784,F+4.486),lens=32)
  shot('corner_SW',(-15.94,-11.42,F+4.86),(-5.702,-3.938,F+5.11),lens=32)
  for key,(eye,at,lens)in a['views'].items():shot(key,(*eye[:2],eye[2]+F),(*at[:2],at[2]+F),lens=lens)
FINE=('rail_in','rail_out','return_1','return_2','balcony_1','balcony_2','faucet_1','faucet_2','rail_turn','rail_weld')
def closeup(shot,n,F,a):
 guards={
  87:[(.55,-7.96),(2.316,-9.688),(-.355,-7.061)],
  100:[(-2.185,7.576),(-3.865,9.764),(-2.806,6.612)],
  112:[(.798,5.97),(2.684,7.122),(-.411,5.121)]}
 (x,y),A,B=guards[n]
 shot('rail_out',(*A,F+1.718),(x,y,F+.738),lens=46)
 shot('rail_in',(*B,F+1.421),(x,y,F+.812),lens=41)
 x0,x1,y0,landing,stop=a.CORE if hasattr(a,'CORE')else read(root(n)/'构造放样.json')['core']
 c=(x0+x1)/2;z=(F+a.levels['L2'])/2
 shot('return_1',(c-1.032,stop+1.146,z+1.288),(c,stop-.081,z+.882),lens=43)
 shot('return_2',(c+.846,stop-.926,z+1.438),(c,stop-.094,z+.892),lens=38)
 shot('rail_turn',(c-.657,stop-.573,z+1.269),(c-.092,stop-.081,z+.91),lens=51)
 d=(landing-stop)/(9 if n in [87,100] else 8)
 t=(a.levels['L2']-F)/2/(10 if n in [87,100] else 9)
 shot('rail_weld',(c-.674,landing-.673,F+t+.978),(c-.156,landing-.5*d,F+t+.543),lens=42)
 if n==87:
  loc=(-3.82,-6.666,F+.675);poses=((-5.184,-8.113,F+1.19),(-2.922,-5.932,F+1.174))
  px,py,pz,sg=-7.121,-.299,F,1
 elif n==100:
  loc=(8.942,6.897,F+.543);poses=((10.314,8.492,F+1.294),(7.442,5.488,F+1.352))
  px,py,pz,sg=9.219,3.467,a.levels['L2'],-1
 else:
  loc=(3.647,-4.943,F+.793);poses=((4.482,-6.334,F+1.222),(2.115,-5.427,F+1.034))
  px,py,pz,sg=-4.591,1.377,F,1
 for j,pos in enumerate(poses):shot('balcony_'+str(j+1),pos,loc,lens=47)
 for j,dy in enumerate((-.412,.401)):
  shot('faucet_'+str(j+1),(px+sg*.541,py+dy,pz+1.265),(px,py,pz+.942),lens=41)
 if n==100:
  z=a.levels['B1']
  shot('stove_elbow',(-8.362,2.012,z+2.216),(-9.192,1.449,z+2.199),lens=42)
  shot('stove_joint',(-8.735,1.087,z+1.883),(-9.213,1.408,z+2.221),lens=43)
 elif n==112:
  shot('external_device',(-11.575,1.772,F+1.116),(-10.252,2.216,F+.536),lens=42)
  shot('ac_bracket',(-11.29,3.078,F+.19),(-10.28,2.381,F+.45),lens=45)
def frame(n,picks=(),reference_file=None,output_dir=None):
 s=Site(n);a=SimpleNamespace(**runpy.run_path(str(s.home/'architecture.py')))
 md=read(s.home/'model.json')
 source=Path(reference_file)if reference_file else s.home/'model.blend'
 bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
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
 out=Path(output_dir)if output_dir else s.home/'visual';out.mkdir(parents=True,exist_ok=True)
 cut=bpy.data.materials.new('Review.Section');cut.diffuse_color=(.36,.366,.358,1.)
 @contextmanager
 def setback(plane):
  bpy.context.view_layer.update()
  hidden=[];replaced=[];sections=[]
  if plane:
   start=Vector(s.w(*plane[0]));normal=Vector((*s.mat.T@np.array(plane[1][:2]),plane[1][2])).normalized()
   for ob in objs+[o for o in scene.objects if o.name.startswith('Ref.R17.') and not o.hide_render]:
    mm=ob.matrix_world
    dots=[(mm@Vector(c)-start).dot(normal)for c in ob.bound_box]
    if max(dots)<.0001:continue
    if min(dots)>-.0001:
     ob.hide_render=True;hidden.append(ob);continue
    tmp=ob.data.copy();replaced.append((ob,ob.data,tmp));ob.data=tmp;tmp.materials.append(cut)
    bm=bmesh.new();bm.from_mesh(tmp)
    result=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=1e-5,plane_co=mm.inverted()@start,plane_no=mm.to_3x3().transposed()@normal,clear_outer=True)
    edges=[u for u in result['geom_cut']if isinstance(u,bmesh.types.BMEdge)and u.is_valid and len(u.link_faces)==1]
    if ob.get('reference_only') and abs(normal.z)<1e-5 and edges:
     # Diagnostic profile only. Make the underside opaque along the real
     # terrain cut, so orthographic rays cannot see beneath the ground.
     v=[];polys=[]
     for e in edges:
      a,b=[mm@q.co for q in e.verts]
      if (a-b).length<.00002:continue
      if Vector((b.y-a.y,a.x-b.x,0)).dot(normal)<0:a,b=b,a
      k=len(v);v.extend([tuple(a),tuple(b),(b.x,b.y,0.),(a.x,a.y,0.)])
      polys.append((k+3,k+2,k+1,k))
     dbg=bpy.data.meshes.new('Review-only section below actual cut edge')
     dbg.from_pydata(v,[],polys);dbg.materials.append(cut);dbg.update()
     helper=bpy.data.objects.new('Review-only soil section',dbg)
     scene.collection.objects.link(helper);sections.append((helper,dbg))
    elif edges and not ob.get('reference_only'):
     for f in bmesh.ops.holes_fill(bm,edges=edges,sides=0)['faces']:f.material_index=len(tmp.materials)-1
    bm.to_mesh(tmp);bm.free();tmp.update()
  try:yield
  finally:
   for ob,source,tmp in replaced:ob.data=source;bpy.data.meshes.remove(tmp)
   for ob in hidden:ob.hide_render=False
   for helper,dbg in sections:bpy.data.objects.remove(helper,do_unlink=True);bpy.data.meshes.remove(dbg)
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
 W=a.W;D=a.D;F=a.levels['L1'];R=max(a.levels.values())
 heights={87:(24.192,30.295),100:(20.355,27.74),112:(24.737,32.894)}
 C=heights[n][0];hi=heights[n][1]
 w=(27.82 if n!=112 else 27.381);width=30.38 if n==100 else w
 center=-1.62 if n==87 else 0.
 for key,(x,y) in dict(south=(0,-45),north=(0,45),west=(-45,0),east=(45,0)).items():
  vx,vy=x/45,y/45
  extent=max(q[0]*vx+q[1]*vy for ob in objs for q in ob.bound_box)+.216
  shot(key,(x+center,y,C),(center,0,C),width,wh=(1140,835),plane=((vx*extent,vy*extent,C),(vx,vy,0)))
 if n==87:
  shot('exterior',(-24.82,-25.44,F+3.88),(-1.328,-.623,F+3.653),lens=40,wh=(1336,956))
  shot('aerial',(-14.51,31.2,R+16.99),(-1.4,.27,F+3.119),lens=36)
  shot('entrance',(-6.386,13.832,F+1.216),(-.753,6.403,F+1.107),lens=30)
  shot('wall_site',(-4.237,-12.384,F+1.731),(-.163,-7.442,F+.216),lens=33)
  shot('corner_SW',(-13.448,-11.706,F+3.329),(-6.319,-5.185,F+3.144),lens=28)
  shot('corner_SE',(11.724,-12.535,F+2.921),(5.652,-5.801,F+2.493),lens=28)
  for ob in scene.objects:
   if ob.get('reference_only'):ob.hide_render=True
  shot('section',(-41.,.286,F+4.19),(2.306,.286,F+4.19),24.464,plane=((2.306,0,F),(-1,0,0)))
  for ob in scene.objects:
   if ob.get('reference_only')and ob.name.startswith('Ref.R17.'):ob.hide_render=False
  shot('interior',(6.424,.21,F+1.758),(4.077,-3.735,F+1.24),lens=19)
  shot('furniture',(-2.117,-.416,F+1.515),(-3.784,-3.442,F+1.013),lens=21)
  shot('upper_gallery',(-6.803,-5.221,R+1.566),(-1.826,-5.851,R+1.422),lens=18)
  shot('archive',(5.891,-2.949,a.levels['B1']+1.597),(2.74,-5.26,a.levels['B1']+1.17),lens=18)
  shot('lantern',(-6.621,-3.348,30.95),(-4.077,.138,29.432),lens=50)
  shot('waist',(-8.943,-9.014,F+3.673),(-6.311,-6.676,F+3.382),lens=53)
  shot('arches',(2.754,-13.64,F+1.423),(4.463,-6.662,F+.977),lens=30)
  shot('front_bay',(-9.662,-13.365,F+3.661),(-2.038,-6.68,F+3.639),lens=32)
  shot('threshold',(-3.118,-5.643,F+1.349),(-.185,-4.291,F+1.238),lens=22)
  shot('relief',(2.343,-4.409,F+1.743),(4.312,-3.227,F+.898),lens=37)
  shot('section_waist',(-10.11,-6.693,F+3.571),(-3.302,-6.693,F+3.571),2.923,plane=((-3.302,0,F),(-1,0,0)))
  shot('section_lantern',(-19.34,.194,28.394),(-4.116,.194,28.394),6.131,plane=((-4.116,0,F),(-1,0,0)))
  shot('annex_joint',(-9.184,-12.,22.442),(-9.184,2.042,22.442),2.418,plane=((0,2.042,F),(0,-1,0)))
  shot('annex_reading',(-7.882,3.469,F+1.478),(-9.621,.847,F+1.143),lens=18)
  shot('section_entry',(-18.,-8.277,F-.008),(-.299,-8.277,F-.008),6.453,plane=((-.299,0,F),(-1,0,0)))
 else:
  specific(shot,n,vars(a),F,R)
  for ob in scene.objects:
   if ob.get('reference_only'):ob.hide_render=True
  cutx=-.841 if n==100 else -.821
  shot('section',(cutx-32,0,C),(cutx,0,C),24.638,plane=((cutx,0,F),(-1,0,0)))
  if n==100:
   shot('section_stack',(25,.053,25.338),(5.959,.053,25.338),9.368,plane=((5.959,0,F),(1,0,0)))
   shot('section_dormer',(25,3.362,24.981),(3.27,3.362,24.981),7.66,plane=((3.27,0,F),(1,0,0)))
  else:
   shot('section_head',(17,1.929,R+.131),(.691,1.929,R+.131),8.643,plane=((.691,0,F),(1,0,0)))
   shot('laundry',(-4.165,.204,F+1.612),(-3.978,3.928,F+.951),lens=24)
  for ob in scene.objects:
   if ob.get('reference_only')and ob.name.startswith('Ref.R17.'):ob.hide_render=False
  if n==100:shot('section_entry',(-3.312,21,F-.442),(-3.312,6.736,F-.442),8.321,plane=((0,6.736,F),(0,1,0)))
  else:shot('section_entry',(-21.,5.116,F+1.119),(-.036,5.116,F+1.119),6.795,plane=((-0.036,0,F),(-1,0,0)))
 closeup(shot,n,F,a)
 shot('roof',(-16,16,hi+23),(center,0,hi-2.116),36.91,wh=(1236,1028))
 shot('roof_top',(center,0,hi+34),(center,0,hi),28.79,wh=(1248,1104))
 for level in md['levels']:
  z=level['floor_z_m'];id=level['id']
  if id=='B1':
   for ob in scene.objects:
    if ob.get('reference_only'):ob.hide_render=True
  shot('floor_'+id,(center,0,hi+22),(center,0,z),26.82,wh=(1210,1024),plane=((0,0,z+1.228),(0,0,1)))
  for ob in scene.objects:
   if ob.get('reference_only')and ob.name.startswith('Ref.R17.'):ob.hide_render=False
 dest=(out if output_dir else s.home)/'视图机位.json'
 if picks and dest.exists() and read(dest)['white_sha256']==sha(source):
  records={**read(dest)['views'],**records}
 save(dest,{'white_sha256':sha(source),'views':records})
if __name__=='__main__':
 arg=sys.argv[sys.argv.index('--')+1:];frame(int(arg[0]),arg[1:])


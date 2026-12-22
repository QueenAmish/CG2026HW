"""Fresh append of the six .blend libraries, the two closest R17 finished exteriors and neighbouring readback meshes."""
import sys,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
import bpy
from mathutils import Vector
from check_room import area_tree
from math import sin,cos
def hull(q):
 q=sorted(set((float(x),float(y)) for x,y in q))
 def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 chain=[]
 for seq in (q,q[::-1]):
  side=[]
  for point in seq:
   while len(side)>1 and cross(side[-2],side[-1],point)<=0:side.pop()
   side.append(point)
  chain+=side[:-1]
 return chain
def append(path,keys):
 with bpy.data.libraries.load(str(path),link=False)as(src,dst):
  for key in keys:assert key in src.collections,(key,src.collections)
  dst.collections=keys
 for col in dst.collections:bpy.context.scene.collection.children.link(col)
 return list(dst.collections)
def dimensions(objects):
 # A conservative projection, using all final exterior vertices, including canopy and treads.
 ext=[];low=np.full(3,1.e6);high=-low;count=0
 for ob in objects:
  if ob.type!='MESH':continue
  m=ob.data;M=np.array(ob.matrix_world,dtype='d')
  v=np.empty(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',v)
  xyz=v.reshape(-1,3).astype('d')@M[:3,:3].T+M[:3,3]
  if not len(xyz):continue
  low=np.minimum(low,xyz.min(axis=0));high=np.maximum(high,xyz.max(axis=0))
  ext+=hull(xyz[:,:2]);count+=len(xyz)
 return dict(hull=hull(ext),minimum=low.tolist(),maximum=high.tolist(),out_vertices=count)
def raw(sc,k,vs,faces,tone):
 m=bpy.data.meshes.new(k);m.from_pydata(vs,[],faces);m.update()
 mat=bpy.data.materials.new(k);mat.diffuse_color=(*tone,1);m.materials.append(mat)
 o=bpy.data.objects.new(k,m);sc.collection.objects.link(o)
 return o
def main():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.0
 initial=read(HERE/'context.json');records={};old=[];new=[];idx=set()
 for id,e in initial['massing'].items():
  ob=raw(scene,'R17 mass '+id,e['vertices_world'],e['triangles'],(.469,.474,.447))
  if 53<=int(id)<=58:old.append(ob)
  else:
   records[id]=dimensions([ob]);records[id].update(source_kind='R17 saved mass',sha=e['geometry_fingerprint'])
 for n in [278,290]+list(range(53,59)):
  target=n<60
  keys=([f'R172_Out_{n:06d}',f'R172_In_{n:06d}']if target else[f'R17_Out_{n:06d}'])
  p=root(n)/'scene.blend' if target else R17/f'实景精修/装配/实网格/{n:06d}.blend'
  cols=append(p,keys);bpy.context.view_layer.update()
  records[str(n)]=dimensions(cols[0].all_objects)
  records[str(n)].update(source_kind='R17.2 appearance'if target else'R17 accepted exterior',sha=sha(p))
  if not target:continue
  obs={ob['component_id']:ob for col in cols for ob in col.all_objects};new.extend(list(cols[0].all_objects))
  assert idx.isdisjoint(obs);idx.update(obs)
  md=read(root(n)/'model.json')
  assert len(obs)==md['mesh_counts']['objects']
  errors=[]
  for anchor in md['control_points']:
   ob=obs[anchor['component_id']]
   world=ob.matrix_world@ob.data.vertices[anchor['vertex_index']].co
   errors.append((world-Vector(anchor['expected_xyz'])).length)
  assert max(errors)<.01
  records[str(n)].update(controls=len(errors),readback_error_m=max(errors),out_in_objects=len(obs))
  print('loaded',n,records[str(n)]['out_vertices'],flush=True)
 with np.load(HERE/'context.npz')as surface:
  for yes,label,color in [(True,'hard',(.455,.435,.382)),(False,'soil',(.224,.311,.219))]:
   tris=surface['tri'][surface['road']==yes];v=tris.reshape(-1,3)
   raw(scene,'R17 '+label,v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),color)
 # Test the complete approach in the presence of all six real exterior meshes.
 tree=area_tree(new);total=0;collisions=[]
 for n in range(53,59):
  q=read(root(n)/'model.json')['approach']
  width=.52
  for j,(a,b)in enumerate(zip(q,q[1:])):
   u,v,dz=np.subtract(b,a);L=math.hypot(u,v)
   for t in [-width,0,width]:
    pos=(a[0]+v*t/L,a[1]-u*t/L,a[2]+.23)
    p,k,d=tree(pos,(0,0,1),1.696);total+=1
    if p:collisions.append([n,j,k,p])
 assert not collisions,collisions[:5]
 save(HERE/'原位色库及近邻网格.json',dict(scene_sha256=initial['source_sha256'],buildings=records,approach_occupancy_rays=total,incidents=collisions))
 sc=scene;sc.render.engine='BLENDER_WORKBENCH';sc.render.threads_mode='FIXED';sc.render.threads=2;sc.display.render_aa='8'
 sc.world=bpy.data.worlds.new('Review sky');sc.world.color=(.812,.845,.877)
 lights=bpy.context.preferences.studio_lights
 if not lights.get('residence.sl'):lights.load(str(HERE/'residence.sl'),'STUDIO')
 shade=sc.display.shading;shade.light='STUDIO';shade.studio_light='residence.sl'
 shade.show_specular_highlight=False;shade.show_object_outline=False;shade.show_cavity=True;shade.cavity_type='BOTH';shade.shadow_intensity=.3
 shade.curvature_ridge_factor=1.1;shade.curvature_valley_factor=1.28;shade.show_shadows=True
 sc.display.light_direction=(-.5,.37,-.754)
 sc.view_settings.view_transform='Standard'
 cam=bpy.data.objects.new('contact camera',bpy.data.cameras.new('contact camera'));sc.collection.objects.link(cam);sc.camera=cam
 dest=HERE/'组验';dest.mkdir(exist_ok=True)
 def render(k,pos,aim,first=False,scale=None,match=False,colour=False):
  for o in old:o.hide_render=not first
  for o in [ob for ob in scene.objects if ob.name.startswith('MG')]:o.hide_render=first
  cam.location=pos
  cam.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
  cam.data.type='ORTHO' if scale else 'PERSP';cam.data.ortho_scale=scale or 100.
  cam.data.lens=940.01*36/568 if match else 36;cam.data.shift_x=(-71/568 if match else 0);cam.data.shift_y=(190/568 if match else 0)
  cam.data.clip_end=1000;cam.data.clip_start=.21
  sc.render.resolution_percentage=100;sc.render.resolution_x=1704 if match else 1520;sc.render.resolution_y=870 if match else 956
  sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=93;sc.render.image_settings.color_mode='RGB'if colour else'BW'
  shade.color_type='MATERIAL' if colour else'SINGLE';shade.single_color=(.69,.69,.69)
  sc.render.filepath=str(dest/(k+'.jpg'));bpy.context.view_layer.update()
  bpy.ops.render.render(write_still=True)
 eye=Vector((372.50,427.11,161.65));az=3.18;pitch=.84
 aim=eye+Vector([sin(az)*cos(pitch),cos(az)*cos(pitch),-sin(pitch)])*230
 for first,prefix in [(True,'A'),(False,'B')]:
  render(prefix+'01_0712',eye,aim,first,match=True)
  render(prefix+'02_SSE',(434.,124.,86.),(386.,235.,22.),first,scale=143.4)
 render('C01_NW',(344.,342.,86.),(385.,236.,21.),False,scale=148.,colour=True)
 render('C02_Top',(377.,235.,225.),(377.,235.,22.),False,scale=146.,colour=True)
 save(dest/'机位.json',dict(eye_0712=list(eye),focus_0712=list(aim),width=1704,height=870,crop=[285,25,853,315],source='BV1Y3411i7wY 07:12',scope='235m邻域内不含树冠的白模对位，斜视镜头为拟合值。原片不外发。'))
if __name__=='__main__':main()


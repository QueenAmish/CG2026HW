from pathlib import Path
import bpy,sys,math,json,bmesh,numpy as np
from mathutils import Vector
d=Path(sys.argv[-1]);q=json.loads((d/'model.json').read_text('utf8'))
bpy.ops.wm.open_mainfile(filepath=str(d/'model.blend'),load_ui=False,use_scripts=False)
s=bpy.context.scene
camp=json.loads((d/'campus_input.json').read_text('utf8'))
pts=np.array(camp['frozen_plan']['coordinates'][0][:-1]);o=pts.mean(0);a=pts[1]-pts[0];a/=np.linalg.norm(a);b=np.array([-a[1],a[0]])
def V(x,y,z):return Vector([*(o+a*x+b*y),z])
I=camp['part_id'].endswith('089')
c=bpy.data.cameras.new('取景');cam=bpy.data.objects.new('取景',c);s.collection.objects.link(cam);s.camera=cam;c.clip_start=.028
world=bpy.data.worlds.new('中性环境');world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.75,.795,.856,1);world.node_tree.nodes['Background'].inputs[1].default_value=.9;s.world=world
s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=True;s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.transparent_max_bounces=3
s.render.resolution_x=896;s.render.resolution_y=640;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.use_compositing=False
s.render.use_persistent_data=True
for m in bpy.data.materials:
 if 'glass'in m.name:
    m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.275,.334,.352,1)
sun=bpy.data.lights.new('sun','SUN');sun.energy=2.25;sun.angle=.24
light=bpy.data.objects.new('日光',sun);s.collection.objects.link(light);light.rotation_euler=(.45,-.38,.66)
out=d/'visual';out.mkdir(exist_ok=True)
def shot(n,eye,aim,w,l=31):
    cam.location=V(*eye);direction=V(*aim)-cam.location
    cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    c.type='ORTHO' if w else 'PERSP';c.lens=l
    if w:c.ortho_scale=w
    s.render.filepath=str(out/(n+'.png'));bpy.ops.render.render(write_still=True)
for n,x,y in [('north',0,48),('south',0,-48),('west',-48,0),('east',48,0)]:
 shot(n,(x,y,25.37),(0,0,25.37),23 if I else (29 if x==0 else 20.5))
shot('roof',(0,0,64),(0,0,20),25 if I else 31)
shot('exterior',(-25,19,36)if I else (28,23,33),(0,0,25),26.7 if I else 33.6)
shot('corner_1',(-17,-12,25)if I else (18,-14,25),(0,0,25),0,30 if I else 22)
shot('corner_2',(14,15,24)if I else (-20,16,25),(0,0,25),0,29 if I else 22)
shot('wall_site',(-8.78,12.66,22.24)if I else (4.4,13.45,22),(-1,7.3,22.8)if I else (0,4.6,22.36),0,25)
shot('entry',(1.42,12.15,22.469)if I else (0,14.5,22.5),(1.43,5.99,23.815)if I else (0,4.35,22.8),0,27)
shot('ref_NW',(-12.71,13.46,22.513)if I else (-14.92,17.88,22.28),(-1.96,2.73,24.93)if I else (-5.57,4.32,24.54),0,24)
indoor=bpy.data.lights.new('补光','POINT');indoor.energy=190;indoor.shadow_soft_size=1.
light1=bpy.data.objects.new('室内检查灯',indoor);s.collection.objects.link(light1)
light1.location=V(1.,3.65,24.32)if I else V(-4,.22,23.63)
shot('interior',(-1.05,2.89,23.14)if I else (-1.92,2.51,22.59),(2.6,3.85,22.61)if I else (-5.31,.6,21.99),0,20)
light1.location=V(.55,3.19,27.72)if I else V(-4,1.29,27.18)
shot('upper_room',(-1.60,3.12,26.65)if I else (-5.99,2.72,26.47),(2.89,4.01,25.84)if I else (-2.11,.39,26.02),0,20)
if not I:
    light1.location=V(.8,-3.24,27.05)
    shot('loggia',(-6.63,-3.12,26.48),(6.4,-3.785,26.17),0,24)
light1.location=V(-.52,.1,24.17)if I else V(.39,.3,23.53)
shot('stairs',(-3.4,-.4,23.08)if I else (.2,3.05,22.64),(1.48,-.31,22.94)if I else (.37,-1.4,22.64),0,20)
indoor.energy=0
def cut(axis,h,reverse=False):
 for ob in list(s.objects):
    if ob.type!='MESH' or ob.hide_render:continue
    pos=Vector(h);n=Vector(axis)
    bounds=[(ob.matrix_world@Vector(t)-pos).dot(n)for t in ob.bound_box]
    if max(bounds)<=0.:continue
    if min(bounds)>0:ob.hide_render=True;continue
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=pos,plane_no=n,clear_outer=True,dist=1.e-5)
    bm.to_mesh(ob.data);bm.free();ob.data.update()
before=[(ob,ob.data)for ob in s.objects if ob.type=='MESH']
for ob,m in before:ob.data=m.copy()
s.view_layers[0].update();cut((*(-b),0),V(0,-.847 if I else -1.451,20))
shot('section',(0,-33,26),(-1,0,25.27),23.6 if I else 28.)
for ob,m in before:ob.data=m;ob.hide_render=False
for lev in reversed(q['levels']):
 z=lev['floor_z_m']
 s.view_layers[0].update();cut((0,0,1),(0,0,z+1.31))
 shot('floor_'+lev['id'],(0,-.01,z+48),(0,0,z),19.8 if I else 26.9)

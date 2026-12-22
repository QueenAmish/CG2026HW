"""Read only the saved pieces and photograph them separately. No studio is written to the campus."""
from pathlib import Path
import sys,bpy,numpy as np,collections,math
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context197 import *
from probe19 import xyz
from base19 import note
s=bpy.context.scene
shots=['A01','B01','M03','M04','H10','H11','R01','R02']
refs=load197('细部实面复核')
assert refs['sha']==sha(target197)
names=[r['title']for r in refs['objects']if r['key'].split('/')[1]in shots]
for o in list(s.objects):bpy.data.objects.remove(o,do_unlink=True)
with bpy.data.libraries.load(str(target197),link=False)as (src,to):
 assert all(name in src.objects for name in names)
 to.objects=names
for o in to.objects:s.collection.objects.link(o)
s.view_layers[0].update()
def obj(n,d):
 x=bpy.data.objects.new(n,d);s.collection.objects.link(x);return x
camera=s.camera=obj('检视',bpy.data.cameras.new('检视'));camera.data.type='ORTHO';camera.data.clip_end=200.
s.world=bpy.data.worlds.new('中性棚景');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.74,.81,.86,1)
s.world.node_tree.nodes['Background'].inputs[1].default_value=.61
lamps=[]
for j in range(3):
 l=obj('箱',bpy.data.lights.new('光','AREA'));l.data.shape='DISK';lamps.append(l)
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=9;s.cycles.max_bounces=4;s.cycles.use_denoising=True
s.render.resolution_x=720;s.render.resolution_y=480;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA'
s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.35
f=shots197/'构件';f.mkdir(exist_ok=True)
out=[]
def boundary(o):
 m=o.data;hist=collections.Counter();u=np.empty(len(m.loops),'i');m.loops.foreach_get('edge_index',u)
 counts=np.bincount(u,minlength=len(m.edges));bd={int(v):int(np.sum(counts==v))for v in np.unique(counts)}
 return dict(component=key(o),faces=len(m.polygons),edge_face_counts=bd,lines=o.name)
for j,k in enumerate(shots):
 obs=[]
 for o in to.objects:
    show=key(o).startswith('R197/'+k+'/');o.hide_render=not show
    if show:obs.append(o)
 s.view_layers[0].update()
 mat=obs[0].matrix_world.to_3x3()
 vec=mat@Vector([(.78,-1,.38),(-.69,-1,.47),(.28,-1,.22),(.57,-1,.37),(.5,-1,.32),(-.38,-1,.59),(-.19,-1,.67),(.22,-1,.74)][j]).normalized()
 rot=(-vec).to_track_quat('-Z','Y');verts=np.concatenate([xyz(q)for q in obs])
 a=verts@np.asarray(rot.to_matrix());h=a.max(0)-a.min(0)
 span=max(h[0],h[1]*1.5)*1.13
 center=rot@Vector(.5*(a.min(0)+a.max(0)))
 camera.data.ortho_scale=span;camera.location=center+vec*9;camera.rotation_euler=rot.to_euler()
 for i,(delta,k0,d0)in enumerate([((-.9,-.91,1.32),86,1.32),((.71,.81,.88),69,1.1),((.98,-.87,.14),21,.73)]):
    l=lamps[i];l.location=center+mat@Vector(delta)*span;l.rotation_euler=(center-l.location).to_track_quat('-Z','Y').to_euler()
    l.data.energy=k0*span**2;l.data.size=d0*span
 fp=f/(k+'.png');s.render.filepath=str(fp);bpy.ops.render.render(write_still=True)
 out.append(dict(item=k,sha=sha(fp),parts=[boundary(o) for o in obs],width=span))
log197('独立构件',dict(source=refs['sha'],shots=out))
note('parts',len(out))

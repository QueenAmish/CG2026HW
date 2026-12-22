import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
import sky17
from depth162 import paint,cluster,group_tree,shoots_on_points
from mathutils.bvhtree import BVHTree
import random,math
p=active24(DELIVERY/'装配/日照与远岸.blend')
s=op(DELIVERY/'装配/日照与远岸.blend')
G='R18.6 · 校界之外 · 远景参考'
c=bpy.data.collections.new(G);bpy.data.collections[sky17.GROUP].children.link(c)
def mark(o,key):
 o['component_id']='R186/BEYOND/'+key;o['entity_id']='SYSU-SC-ENV-BACKGROUND';o['part_id']='R186/CONTEXT/'+key;o['role']='distant_context';o['geometry_revision']='ENV-R186-01';o['source_record_id']='OSM, FABDEM, WRI · review context';o['evidence']='inferred'
 c.objects.link(o)
def mesh(k,v,f,mi,mats):
 me=bpy.data.meshes.new(k);me.from_pydata(v,[],f);me.update()
 for mat in mats:me.materials.append(mat)
 me.polygons.foreach_set('material_index',np.array(mi,'i'))
 me.validate();ob=bpy.data.objects.new('校界 · '+k,me);mark(ob,k);return ob
data=np.load(WD24/'outskirts.npz');v=data['v'];f=data['f'];kind=data['kind'];v,refs=np.unique(v,return_inverse=True,axis=0);f=refs.reshape(-1)[f];t=v[f].astype('d');n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2];valid=abs(n)>1e-9;f=f[valid];kind=kind[valid];flip=n[valid]<0;f[flip]=f[flip,::-1]
pts=read(WD24/'scenery.json')
pal=[paint(s,'外围'+str(i),a,tuple(k*1.47 for k in a),.226)for i,a in enumerate([(.091,.143,.052),(.199,.185,.156),(.105,.119,.126),(.061,.117,.121),(.285,.247,.197),(.26,.191,.145),(.281,.295,.278),(.214,.204,.194),(.174,.183,.188)])]
g=mesh('地面与街巷',v.tolist(),f.tolist(),kind,pal[:4])
vs=[];fs=[];materials=[]
for j,b in enumerate(pts['builds']):
 q=np.array(b['xy']);n=len(q);m=len(vs)
 if (q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)).sum()<0:q=q[::-1]
 vs.extend([(x,y,z)for z in [b['lo'],b['top']]for x,y in q])
 fs.extend([list(range(m+n-1,m-1,-1)),list(range(m+n,m+2*n))]);materials.extend([4,3+(j%2)])
 for i in range(n):
    h=(i+1)%n;fs.append([m+i,m+h,m+n+h,m+n+i]);materials.append(j%4)
shell=mesh('外围建筑轮廓',vs,fs,materials,pal[4:])
rng=random.Random(132)
colors=[paint(s,'林带木质',(.033,.023,.02),(.1,.081,.047),1.7)]
for j,a in enumerate([(.032,.064,.018),(.038,.086,.024),(.063,.116,.023)]):
 colors.append(paint(s,'林带树冠'+str(j),a,tuple(v*1.6 for v in a),1.5))
lib=bpy.data.collections.new('校外 · 林带')
for i in range(10):lib.objects.link(bpy.data.objects.new('外围冠簇%02d'%i,cluster(i,colors)))
gen=group_tree('校界以外 · 仅作衬景',lib)
out=[((x,y,z),k,(r/3.6,r/3.6*rng.uniform(.79,1.23),h/10.),(0.,0.,rng.uniform(0,math.tau))) for x,y,z,h,r,k in pts['trees']]
plants=shoots_on_points('校界 · 树群轮廓',out,gen);mark(plants,'树群')
s.view_layers[0].update()
save24(p)
s=op(p);s.view_layers[0].update()
by={str(cid(o)):o for o in bpy.data.collections[G].objects}
tree=by['R186/BEYOND/地面与街巷']
idx=BVHTree.FromPolygons([v.co[:]for v in tree.data.vertices],[f.vertices[:]for f in tree.data.polygons])
d=[]
for a in pts['trees']:
 r=idx.ray_cast((a[0],a[1],50.),(0.,0.,-1.),60.)[0]
 d.append(abs(r.z-a[2])if r else 200)
print('contact',len(d),max(d),len(by),flush=True);assert max(d)<.01
write(CHECK24/'衬景回读.json',dict(trees=len(d),max_m=max(d),objects=len(by),relative=True))

import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector27 import *
import math,collections
from mathutils import Vector
clock='照明 · 00 时段'
toggle='照明 · 219 工作灯'
def drive(x,prop,day,evening,late):
 d=x.driver_add(prop).driver;d.type='SCRIPTED'
 for label,key,val in [('phase',clock,0.),('work',toggle,1.)]:
    v=d.variables.new();v.name=label;v.type='CONTEXT_PROP'
    t=v.targets[0];t.context_property='ACTIVE_SCENE';t.data_path='["'+key+'"]'
    t.use_fallback_value=True;t.fallback_value=val
 d.expression=f'work*({day:.4f} if phase<.5 else ({evening:.4f} if phase<1.5 else {late:.4f}))'
p=LIB/'新增入图库/SCX000103.blend'
s=op(p);s.view_layers[0].update()
s[clock]=0;s[toggle]=1
col=bpy.data.collections['R172_In_000103'];meshes=[o for o in s.objects if o.type=='MESH'and o.get('part_id','').endswith('000103') and any('lamp' in m.name for m in o.data.materials)]
print('holders',[(o.name,len(o.data.polygons))for o in meshes],flush=True)
assert len(meshes)==1
o=meshes[0];me=o.data
assert not any(a.get('r189_beam')for a in s.objects)
m=next(m for m in me.materials if 'lamp'in m.name)
ind=list(me.materials).index(m)
centers=collections.defaultdict(list);ids=collections.defaultdict(list)
for f in me.polygons:
 if f.material_index!=ind:continue
 pts=[o.matrix_world@me.vertices[i].co for i in f.vertices]
 x,y,z=o.matrix_world@f.center
 key=(round(x),round(y))
 centers[key].extend(pts);ids[key].append(f.index)
# Bin in long-axis coordinates to avoid splitting a lamp across a world metre line.
centers.clear();ids.clear();basis=next((SCHOOLS/'批次29').glob('000103*'));sys.path.insert(0,str(basis));import basis219 as b
for f in me.polygons:
 if f.material_index!=ind:continue
 pts=[o.matrix_world@me.vertices[i].co for i in f.vertices]
 x,y,z=o.matrix_world@f.center
 u,v=b.station(x,y)
 sign=1 if v>0 else -1
 key=next((p for p in centers if abs(u-p[0])<.71 and p[1]==sign),(u,sign))
 centers[key].extend(pts);ids[key].append(f.index)
ranked=[]
for key,pts in centers.items():
 q=np.array(pts);a,c=q.min(0),q.max(0)
 assert .26<c[0]-a[0]<.40,(key,a,c)
 x,y=(a+c)[:2]*.5;u,v=b.station(x,y)
 ranked.append((u,v,x,y,a[2],key))
ranked.sort(key=lambda x:(round(x[0],2),x[1]))
assert len(ranked)>20
groups={}
locations=[]
for i,(u,v,x,y,z,key) in enumerate(ranked):
 bank=((i//2)+(1 if v<0 else 0))%2
 guard=(i//2)%5==0 and bank==0
 pattern=(bank,guard)
 if pattern not in groups:
    t=m.copy();t.name='219 · 工作灯罩 '+str(len(groups));node=next(q for q in t.node_tree.nodes if q.type=='BSDF_PRINCIPLED')
    drive(node.inputs['Emission Strength'],'default_value',2.3 if bank==0 else 0,1.6 if bank==0 else 0,1. if guard else 0)
    groups[pattern]=len(me.materials);me.materials.append(t)
 for f in ids[key]:me.polygons[f].material_index=groups[pattern]
 if bank:continue
 name='219 · 吊灯 %03d'%i
 t=bpy.data.lights.new(name,'AREA');t.shape='DISK';t.size=.324;t.energy=170;t.color=(1.,.941,.829);t.cycles.max_bounces=3
 drive(t,'energy',205.,148.,72. if guard else 0.)
 ob=bpy.data.objects.new(name,t);col.objects.link(ob);ob.location=(x,y,z-.022)
 ob['r189_beam']=True;ob['component_id']='R189/219/area/%03d'%i;ob['evidence']='inferred'
 locations.append([float(x),float(y),float(z-.022)])
s.view_layers[0].update();print('bulbs',len(ranked),'emitters',len(locations),flush=True)
tmp=p.with_name('219lighting.blend');saved(tmp)
s=op(tmp);s.view_layers[0].update()
devices=[o for o in s.objects if o.get('r189_beam')]
tests=[]
for h,w in [(0,1),(1,1),(2,1),(0,0)]:
 s[clock]=h;s[toggle]=w;s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
 a=[o.data.energy for o in devices];tests.append([h,w,sum(t>0 for t in a),sum(a)])
print(tests,flush=True)
assert len(devices)==len(locations)and tests[0][-1]>tests[1][-1]>tests[2][-1]>tests[3][-1]==0
write(TRACE/'吊灯.json',dict(total=len(ranked),power=tests,points=locations,mode=toggle,clock=clock))
assert p.stat().st_nlink==1 and p.resolve().parent==tmp.resolve().parent
os.replace(tmp,p)

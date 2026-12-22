import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angles24 import *
from mathutils import Vector
from verify23 import bvh
import lookcam24 as cam
anchor=HOME.parent/'全校高精度白模/批次28'
def use(s):
 sites=[]
 for o in s.objects:
    if o.hide_render or o.type!='MESH':continue
    key=str(cid(o))
    if not key.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE/','CAMPUS/R05','R18/NETWORK/LINK/','R182/FLAGS/','R185/PAVE/')):continue
    bb=np.array([o.matrix_world@Vector(v)for v in o.bound_box])
    if not ((bb[:,:2].min(0)<[40.,85.]).all()and(bb[:,:2].max(0)>[-105.,20.]).all()):continue
    tree=bvh(o,bpy.context.evaluated_depsgraph_get())
    if tree:sites.append((key,tree))
 def sample(x,y):
    return max([(p.z,k)for k,t in sites if (p:=t.ray_cast((x,y,28.),(0,0,-1),21.)[0])],default=(-100,'none'))
 report=[]
 for k in ['000005','000014']:
    folder=next(anchor.glob(k+'_*'))
    first=[]
    for q in folder.glob('contacts_R172*.json'):
        a=read(q);pts=[v['bottom']for v in a['first_step']];r=[]
        for x,y,z in pts:
            h,v=sample(x,y);r.append([x,y,z,h,float(h-z),v])
        first.append(dict(entrance=a['entry'],samples=r,worst=max(abs(v[4])for v in r),road=a['road']))
    b1=read(folder/'model.json')['levels'][0]['floor_z_m']
    before=[o for o in s.objects if str(cid(o))=='SYSU/R172/'+k+'/body']
    for o in before:o.hide_render=True
    with bpy.data.libraries.load(str(folder/'scene.blend'),link=True)as (src,dst):
        names=[name for name in src.collections if name.endswith('_'+k)and ('_Out_'in name or '_In_'in name)]
        print('candidates',k,names,flush=True);assert len(names)==2
        dst.collections=names
    layers=[]
    for col in dst.collections:
        s.collection.children.link(col);layers.append([col.name,len(col.all_objects)])
    mid=read(folder/'contacts_R172.json')['center_xy']
    center=sample(*mid)
    report.append(dict(id=k,white=digest(folder/'model.blend'),pbr=digest(folder/'scene.blend'),public=first,layer=layers,center=mid,B1=b1,old_level=center,overB1=center[0]-b1,removed=len(before)))
 print('audit',[(z['id'],z['overB1'],[p['worst'] for p in z['public']]) for z in report],flush=True)
 write(CHECK24/'第28批现场预查.json',report)
 s.view_layers[0].update()
cam.e.EXTRA['P000014']=([-33.07,59.38,19.175],[-69.2,60.,22.5],27.,129.)
base=cam.e.limited
def mounted(s,c,r,k):
 audit=base(s,c,r,k);use(s);return audit
cam.e.limited=mounted
cam.shooting(sys.argv[-1],'试放',768,5)

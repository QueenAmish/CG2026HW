import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angles24 import *
from mathutils import Vector
def avoid(s,linked):
 ids=[]
 for obj in list(bpy.data.objects):
    if obj.library or obj.type!='MESH' or not str(cid(obj)).startswith(('R185/MASK/new/','R185/MASK/short/')):continue
    idx=int(cid(obj)[-1]);ids.append(str(cid(obj)));me=obj.data
    old=np.load(WORK/f'exclude{idx}.npz');m=np.load(WD24/f'mask{idx}.npz')
    v=np.concatenate([old['v'],m['v']]);f=np.concatenate([old['f'],m['f']+len(old['v'])])
    me.clear_geometry();me.from_pydata(v.tolist(),[],f.tolist());me.update()
    obj['r186_lawn']=len(m['f'])
 assert len(ids)==(2 if linked else 1),ids
def find(s):
 tri=np.load(WD24/'mask1.npz')
 from mathutils.bvhtree import BVHTree
 tree=BVHTree.FromPolygons(tri['v'].tolist(),tri['f'].tolist(),all_triangles=True)
 found=[]
 for o in s.objects:
    if o.type!='MESH' or o.hide_render or not len(o.data.vertices):continue
    me=o.data
    if not ('plant_scale'in me.attributes or o.get('r17_garden_role') or '根'in o.name or len(me.polygons)==0):continue
    if len(me.polygons)>0 and '根'not in o.name:continue
    p=xyz(o);u=(p[:,:2]-S)@R;v=(p[:,:2]-S)@N
    j=np.where((abs(u)<22.)&(v>-5)&(v<114)&(p[:,2]>13)&(p[:,2]<27))[0]
    k=[int(i) for i in j if tree.ray_cast(Vector(p[i]),Vector((0,0,-1)),100.)[0] is not None]
    if not k:continue
    row=dict(key=cid(o),name=o.name,lib=o.library.filepath if o.library else 'local',indices=k,verts=len(p),f=len(me.polygons),attrs=[a.name for a in me.attributes],pos=p[k[:4]],hold=o.get('r185_hold_count'))
    print('overlap',row['lib'],o.name,len(k),row['hold'],flush=True);found.append(row)
 write(WD24/'blockers.json',found)
def edit(i):
 p=active24(path23(i)) if i>=0 else active24(GROUNDCOVER)
 s=op(p);s.view_layers[0].update()
 if i==0 and not (WD24/'blockers.json').exists():find(s)
 if i>=0:
    from hold24 import hold
    write(CHECK24/('local%d.json'%i),hold(s,False))
 avoid(s,i<0)
 if i>=0 and not s.get('r186_edition'):
    from mathutils import Vector
    s['r186_edition']='R18.6'
    col=bpy.data.collections.new('R18.6 · 中轴现场机位');s.collection.children.link(col)
    for name,(a,b,lens,dist) in VIEWS.items():
        data=bpy.data.cameras.new('中轴 · '+name);data.lens=lens;data.clip_start=.045;data.clip_end=1950
        o=bpy.data.objects.new(data.name,data);col.objects.link(o);o.location=a;o.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler()
        o['component_id']='R186/CAMERA/'+name
 save24(p);print('saved',i,flush=True)
if __name__=='__main__':
 for i in sys.argv[sys.argv.index('--')+1:]:edit(int(i))

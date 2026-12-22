import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from live27 import materials,tags
import bmesh
db=read(SR/'surround.json.gz')
def find(j):
 k=db['entries'][j]['k']
 return next(o for o in bpy.context.scene.objects if str(cid(o))==k)
def reshape(j):
 o=find(j);z=np.load(SR/f'height{j}.npz');iv=z['iv'].astype(int)
 if o.get('r189_slope'):return len(iv)
 assert not o.library
 if o.data.library:o.data=o.data.copy()
 old=xyz(o).astype(float)
 assert np.max(abs(old[iv,:2]-z['xy']))<.00012 and np.max(abs(old[iv,2]-z['old']))<.0001
 m=np.asarray(o.matrix_world.inverted())
 if o.data.users>1:o.data=o.data.copy()
 new=np.c_[z['xy'],z['new']]@m[:3,:3].T+m[:3,3]
 for i,p in zip(iv,new):o.data.vertices[int(i)].co=p
 o.data.update();o['r189_slope']=len(iv)
 assert np.max(abs(xyz(o)[iv,2]-z['new']))<.00012
 return len(iv)
def repair(j,name):
 o=find(j);me=o.data
 assert not o.library and not me.library and not o.get('r189_trim')
 d=np.load(SR/(name+'.npz'))
 world=xyz(o);old_count=len(me.polygons)
 ids=d['polys']
 before={};tops=0
 for a,tri in zip(ids,d['drop']):
    face=me.polygons[int(a)]
    pts=world[list(face.vertices)]
    assert len(pts)==3 and np.max(abs(np.sort(pts,axis=0)-np.sort(tri,axis=0)))<.0001,(j,a)
    tops+=int(face.material_index!=8)
    before[int(a)]=face.material_index
 print('orig',j,me.users,old_count,o.get('top_count'),len(ids),tops,flush=True)
 if me.users!=1:
    me=o.data=o.data.copy()
 bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
 fs=[bm.faces[int(a)]for a in ids];keep=set();pool={tuple(x.co):x for t in fs for x in t.verts};inv=np.array(o.matrix_world.inverted())
 made=0;skip=0
 for tri,a in zip(d['v'],d['owners']):
    coords=[]
    for x in (tri@inv[:3,:3].T+inv[:3,3]).astype('f'):
        key=tuple(map(float,x))
        if key not in pool:pool[key]=bm.verts.new(key)
        coords.append(pool[key])
    if len(set(coords))!=3:
        skip+=1;continue
    old=bm.faces.get(coords)
    if old:
        assert old in fs;keep.add(old);continue
    f=bm.faces.new(coords,fs[a]);f.material_index=fs[a].material_index;f.smooth=False;made+=1
 removed=[f for f in fs if f not in keep]
 lost=sum(int(f.material_index!=8)for f in removed)
 bmesh.ops.delete(bm,geom=removed,context='FACES')
 bm.normal_update();bm.to_mesh(me);bm.free();me.update();o['r189_trim']=len(removed)
 out=dict(k=str(cid(o)),original=old_count,deleted=len(removed),added=made,small=skip,after=len(me.polygons))
 if j==12:
    out['prev_tops']=int(o['top_count'])
    o['top_count']=int(o['top_count'])-lost+made;out['top_count']=int(o['top_count'])
    out['walls']=len(me.polygons)-out['top_count']
    assert out['walls']==45584-(len(removed)-lost)
 assert len(me.polygons)==old_count-len(removed)+made
 print('done',out,flush=True);return out
def garden():
 by={str(cid(o)):o for o in bpy.context.scene.objects};shift=read(TALK/'松园地被跟坡.json')
 seen=set()
 for row in shift:
    k=row['key'];j=row['idx'];o=by[k];assert not o.library
    if k not in seen:
        assert not o.get('r189_adjusted')
        if o.data.users>1:o.data=o.data.copy()
        group=bpy.data.node_groups.new('松园路沿坡 · '+k,'GeometryNodeTree')
        for io in ('INPUT','OUTPUT'):group.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
        i=group.nodes.new('NodeGroupInput');t=group.nodes.new('NodeGroupOutput');p=group.nodes.new('GeometryNodeSetPosition')
        attr=group.nodes.new('GeometryNodeInputNamedAttribute');attr.data_type='FLOAT_VECTOR';attr.inputs['Name'].default_value='r189_snap'
        i.location=(-370,230);attr.location=(-350,-20);t.location=(260,230)
        group.links.new(i.outputs[0],p.inputs[0]);group.links.new(attr.outputs['Attribute'],p.inputs['Offset']);group.links.new(p.outputs[0],t.inputs[0])
        mod=o.modifiers.new('松园路随地形复位','NODES');mod.node_group=group
        o.modifiers.move(len(o.modifiers)-1,len(o.modifiers)-2)
        o.data.attributes.new('r189_snap','FLOAT_VECTOR','POINT');seen.add(k)
    assert np.linalg.norm(np.array(o.matrix_world@o.data.vertices[j].co)-row['pos'])<.00015
    o.data.attributes['r189_snap'].data[j].vector=(0.,0.,row['dz'])
    o['r189_adjusted']=o.get('r189_adjusted',0)+1
    o.data.update()
 return dict(rows=len(shift),group_count=len(seen))
def single(k):
 rel={'street':'道路收口.blend','hall':'实网格/000290.blend','turf':'校园地被生境R183.blend','garden':'岭南林下.blend'}[k]
 clean=PREV/'装配'/rel;dest=LIB/rel
 path=clean if k in ['street','hall']else dest
 s=op(path);s.view_layers[0].update()
 if k=='street':record=[repair(10,'trimLink'),repair(12,'trimFlags')]
 if k=='hall':record=repair(3,'trim353')
 if k=='turf':record=dict(points=reshape(13))
 if k=='garden':record=garden()
 tmp=dest.with_name('temp28-'+dest.name)
 saved(tmp)
 assert dest.stat().st_nlink==1 or dest.samefile(clean)
 os.replace(tmp,dest)
 hashes=read(TRACE/'只读库.json');hashes.pop('装配/'+rel,None);write(TRACE/'只读库.json',hashes)
 write(TALK/(k+'.json'),record)
def local(s):
 assert not s.get('r189_corner')
 n=reshape(7)
 if (TALK/'网球地形.json').exists():
    assert find(8).data.get('r189_grade')==174
    h=174
 else:h=reshape(8)
 col=bpy.data.collections.new('松园路 · 春晖园南步道');s.collection.children.link(col)
 mats=materials('353')
 for source,label in [('new28','春晖园 · 坡口实铺与缝底'),('under28','春晖园 · 入口踏步边墙')]:
    d=np.load(SR/(source+'.npz'));m=bpy.data.meshes.new(label);m.from_pydata(d['v'].tolist(),[],d['f'].tolist());m.update()
    for mat in mats:m.materials.append(mat)
    if source=='new28':m.polygons.foreach_set('material_index',d['mi'])
    assert not m.validate(verbose=True)
    o=bpy.data.objects.new(label,m);col.objects.link(o);tags(o,source,'CHUNHUI')
    o['source']='春晖园2019校方正面、2021同址航片及保存版梯脚，坡度、板宽推定'
    o['r189_upper']=int(d['tops'])if 'tops'in d else 0
 s['r189_corner']=n+h
 print('regraded',n,h,flush=True)
if __name__=='__main__':
 for k in sys.argv[sys.argv.index('--')+1:]:single(k)

from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collars192 import *
from hedge192 import setlanes
def isolate_wood(o):
 bm=bmesh.new();bm.from_mesh(o.data);st=set();fr=set()
 for f in bm.faces:
    if len(f.verts)>=8:fr.update(f.verts)
 while fr:
    v=fr.pop()
    if v in st:continue
    st.add(v)
    for e in v.link_edges:
        q=e.other_vert(v)
        if q not in st:fr.add(q)
 bmesh.ops.delete(bm,geom=list(st),context='VERTS')
 bm.to_mesh(o.data);bm.free();o.data.update()
def material(m):
 m=m.copy();m.name='连续树皮 · '+m.name
 g=m.node_tree
 origin=g.nodes.new('ShaderNodeNewGeometry');origin.location=(-1792,278)
 mul=g.nodes.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=(.76,.73,.47);mul.location=(-1520,274)
 g.links.new(origin.outputs['Position'],mul.inputs[0])
 for n in g.nodes:
    if n.type=='TEX_IMAGE':
        n.projection='BOX';n.projection_blend=.42;g.links.new(mul.outputs[0],n.inputs[0])
    if n.type=='NORMAL_MAP':n.inputs['Strength'].default_value=.48
 return m
def stamp(o,j,anchor,bank):
 m0=o.data.materials[0]
 if m0 not in bank:bank[m0]=material(m0)
 o.data.materials[0]=bank[m0]
 isolate_wood(o)
 thin=o.copy();o.users_collection[0].objects.link(thin);thin.name=o.name+' · 次级枝'
 thin['component_id']=key(o)+'/ramuli'
 thin['r192_role']='fine'
 if thin.get('r191_role'):thin['r191_role']='fine'
 a=np.load(buf/f'collar{j}.npz')
 v=a['v'];f=a['f']
 m=bpy.data.meshes.new(o.name+' · 根颈和大枝连通')
 m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel());m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel())
 m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'));m.polygons.foreach_set('use_smooth',np.ones(len(f),'?'))
 m.materials.append(bank[m0]);m.update(calc_edges=True)
 o.data=m
 q=v-np.asarray(anchor);x,y,z=q.T
 a=m.uv_layers.new(name='肌理沿干轴');i=f.ravel()
 uv0=np.c_[np.arctan2(y,x)*.52,.61*z][i].astype('f')
 a.data.foreach_set('uv',uv0.ravel())
 if j<9:
    boundary=.763+.049*np.sin(13*x+3*y)+.06*np.cos(y*11.4)-.03*np.sin(x*40+y*19)
    shade=np.clip((boundary-z)/.045+.35,0,1)*np.clip(.52+.082*np.cos(y*22-.2*x)+.1*np.sin(x*38+y*10+.7*z),.28,.72)
    if j not in [0,1,2,3]:shade*=.08
    m.attributes.new('r192_pale','FLOAT','POINT').data.foreach_set('value',shade.astype('f'))
 o['r192_connected']=True;m.update()
 return thin
def finish(s):
    banks={};rec={};main=read(proof/'东侧大树.json')['stems']
    idmap={r['site']:j for j,r in enumerate(main)};old=read(QA/'191实景树位.json')
    for o in list(s.objects):
        if o.get('r192_role')in ('wood','epiphytes','spray'):
            tagno=int(key(o).split('/')[2]);i=idmap[tagno];p=main[i]['anchor']
        elif o.get('r191_role')in ('wood','shoots'):
            i=int(o['r191_tree'])+100;p=old[i-100]['point']
        else:continue
        a=warp(xyz(o),p,i);o.data.vertices.foreach_set('co',a.astype('f').ravel());o.data.update()
        if 'wood'in (o.get('r192_role'),o.get('r191_role')):
            thin=stamp(o,i,p,banks)
            rec[str(i)]=dict(main=key(o),fine=key(thin),base=p,verts=len(o.data.vertices))
    assert len(rec)==37
    dump(proof/'树干与次枝对应.json',rec)
    note('replaced',len(rec))
def densify(s):
 rng=random.Random(192118);U0=rng.uniform;data=read(proof/'花坛与绿篱.json')
 leaves=collections.defaultdict(list)
 for role,x,y,z,*_ in data['root_records']:
    if role not in ['rect','ring']:continue
    width=.45 if role=='ring'else .485
    v=Vector((x,y,z));q=np.array([x,y])
    if role=='ring':a=math.atan2(y-P[1],x-P[0])
    else:
        t,u=uv([q])[0];a=-.16 if abs(u)>4.47 else 1.41
    for k in range(18):
        direction=a+(pi if k%2 else 0);rot=direction+U0(-.57,.57)
        sc=U0(.175,.255)
        p=v+flat(direction)*U0(.092,.167)+flat(direction+pi/2)*U0(-.09,.09)+UP*U0(.116,.702)
        leaves['fork'if role=='ring'else'dark'].append((p,rng.randrange(6),(sc,sc*1.22,sc),(.0,U0(-.56,.51),rot)))
    for k in range(6):
        a1=U0(0,tau);p=v+flat(a1)*U0(.03,.16)+UP*U0(.715,.767)
        leaves['lime'if role=='ring'else'fork'].append((p,rng.randrange(6),(.17,.22,.125),(.16,-.066,a1)))
 for key0,vals in leaves.items():
    ob=shoots_on_points('绿篱边角与新叶 · '+key0,vals,bankof(key0))
    col=next(c for c in s.collection.children if '北庭与花坛' in c.name)
    col.objects.link(ob);tag(ob,'trim/'+key0,'clipped','along192_3, pav192_11')
 # Remove orphaned collars at superseded roots. No trunk or facade positions are adjusted here.
 old=read(buf/'stems.json')
 pts=np.array([old[i][2]for i in [681,1608,1604,679]])
 removed=[]
 for o in s.objects:
    if o.type!='MESH'or not ('与地形相接的根'in o.name or '入庭 · 分叉根颈'in o.name):continue
    a=xyz(o);dist=np.min(np.linalg.norm(a[:,:2][:,None,:]-pts[None,:,:2],axis=2),axis=1);sel=np.flatnonzero(dist<.29)
    if not len(sel):continue
    bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table();q={bm.verts[i]for i in sel};take=set()
    while q:
        v=q.pop()
        if v in take:continue
        take.add(v)
        for e in v.link_edges:
            u=e.other_vert(v)
            if u not in take:q.add(u)
    if len(take)>12000:raise ValueError('unexpected root topology')
    removed.append([o.name,len(take)])
    bmesh.ops.delete(bm,geom=list(take),context='VERTS');bm.to_mesh(o.data);bm.free();o.data.update()
 # Taper the overgrown patches beside the photographed 536 walk, preserving the taller margin.
 cut=0
 for o in s.objects:
    if o.type!='MESH'or o.data.polygons or o.get('r192_role')or 'plant_scale'not in o.data.attributes:continue
    if not any(q in o.name for q in ['草叶和林下','蕨','矮生','芒草','疏沟','草簇','麦冬','混合草','碎草','沿阶草','长叶丛','中叶丛']):continue
    p=xyz(o);x=p[:,0]-.19*(p[:,1]-57.34)-6.93
    for i in np.flatnonzero((abs(x)<7.8)&(p[:,1]>60)&(p[:,1]<119)):
        gain=.23+.77*min(1.,abs(x[i])/8.)**2
        ref=o.data.attributes['plant_scale'].data[int(i)];vec=ref.vector.copy();vec.z*=gain;vec.x*=.7+.3*gain;vec.y*=.7+.3*gain;ref.vector=vec;cut+=1
    o.data.update()
 dump(proof/'绿篱与根脚清理.json',dict(leaf_instances={k:len(v)for k,v in leaves.items()},removed=removed,verge_taper=cut))
 note('removed',removed,'taper',cut)
if __name__=='__main__':
 s=openfile(target);assert not any(o.get('r192_connected')for o in s.objects)
 finish(s);densify(s)
 s.view_layers[0].update();save(target);note('finished',sha(target))

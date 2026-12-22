import bpy,sys,math,numpy as np,types,ast,base64,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context196 import *
from origin196 import camlog
from probe19 import *
from terrain194 import contains
from verify19 import clear
sys.path.insert(0,str(D.parent/'全校高精度白模/共享'))
import check_model
B=D.parent/'全校高精度白模/批次31'
model=target196
wr=journal
s=openfile(model);dg=bpy.context.evaluated_depsgraph_get()
stats=read(report/'接入过程.json')
installed={e['id']:e for e in readback('单栋集成')}
snapshot=camlog(s);snapshot['sha']=sha(model);wr('最终相机核验',snapshot)
for r in stats['assets']:
    if r['id'] in installed:r.update(hash=installed[r['id']]['sha'],meshes=installed[r['id']]['included'])
panel=bpy.data.texts['全区取景.py'].as_string();md=types.ModuleType('test194');sys.modules[md.__name__]=md
exec(compile(panel,'全区取景.py','exec'),md.__dict__)
md.register();original_cam=s.camera;control=bpy.context.window_manager.r193_view
rows=readback('全部相机')
for k,n,position,target,lens,mode in rows.values():
    control.index=k
    if k=='01a':assert 'FINISHED' in bpy.ops.view3d.r193_choose()
    assert s.camera.get('r193_shot')==k and (s.camera.location-Vector(position)).length<.001 and abs(s.camera.data.lens-lens)<1.e-6
assert 'FINISHED' in bpy.ops.view3d.r193_leave()and original_cam==s.camera
md.unregister();s.view_layers[0].update()
R=dict(sha=sha(model),packed=sum(bool(i.packed_file)for i in bpy.data.images),cameras=len(rows),library=[f.name for f in bpy.data.libraries],missing=[o.name for o in bpy.data.objects if o.is_missing],unpacked=[i.name for i in bpy.data.images if i.source=='FILE'and not i.packed_file],objects=len(s.objects),polygons=sum(len(o.data.polygons)for o in s.objects if o.type=='MESH'),bodies={},retained_old=[o.name for o in s.objects if o.name.startswith('体量 · ')],no_nodes=[o.name for o in s.objects for m in o.modifiers if m.type=='NODES'and not m.node_group])
note('file',R)
h=Surface(s)
shapes=read(job/'avoid.json')['blocks']
allpoints=[];track=[]
for row in stats['assets']:
    n=row['id'];folder=next((B if n==115 else B.parent/'批次32').glob(f'{n:06}*'));c=s.collection.children[row['collection']]
    assert row['hash']==sha(folder/'model.blend')
    assert read(folder/'主审回读.json')['passed']

    objs={key(o):o for o in c.all_objects if o.type=='MESH'}
    data=read(folder/'model.json')
    assert len(objs)==row['meshes']and all(pid(o)==n for o in objs.values())
    additions={key(o):o for o in s.objects if o.type=='MESH' and o.get('r195_unit')==n and key(o)not in objs}
    objs.update(additions)
    ctrl=[(o.matrix_world@o.data.vertices[pt['vertex_index']].co-Vector(pt['expected_xyz'])).length for pt in data['control_points'] for o in [objs[pt['component_id']]]]
    a=dict(new_components=len(additions),controls=len(ctrl),error_m=max(ctrl),missing_fixtures=[],missing_paths=[],terrain_through_walk=[],absent_feet=[],clearance_rays=0,blockers=[],mesh_count=len(objs),rooms=len(data['rooms']),fixtures=sum(len(r['fixture_ids'])for r in data['rooms']),layers=len(data['levels']),paths=len(data['paths']),samples=0)
    for rec0 in data['rooms']:
        for k in rec0['fixture_ids']:
            if k not in objs or objs[k].get('room_id')!=rec0['id']:a['missing_fixtures'].append(k)
    surface=check_model.make_tree([ob for ob in objs.values() if ob.get('walk_role') in ('support','both')],dg)
    solid=check_model.make_tree([ob for ob in objs.values()if ob.get('walk_role') in ('obstacle','both')],dg)
    for route in data['paths']:
        v=route['points'];a['samples']+=len(v)
        for j,pt in enumerate(v):
            x,y,z=pt;g=h.hits(x,y,28,10)
            diff=check_model.point_z_error(surface,Vector(pt))
            if (diff==None or diff>.03) and not any(abs(r[0]-z)<.03 for r in g):a['missing_paths'].append([route['id'],j,pt])
            if g and g[0][0]>z+.03 and g[0][0]<z+2.26:a['terrain_through_walk'].append([route['id'],j,pt,g[0][:3]])
            if not g or abs(z-g[0][0])<.32:track.append(pt)
        for p,q in zip(v,v[1:]):
            d=Vector(q)-Vector(p);norm=Vector([-d.y,d.x,0]).normalized();w=route.get('clearance_m',.2)
            if d.length<1.e-5:continue
            for side in [-w,0,w]:
                for alt in [.64,1.48]:
                    if solid.ray_cast(Vector(p)+norm*side+Vector((0,0,alt)),d.normalized(),d.length)[0]!=None:a['blockers'].append([route['id'],p,side,alt])
                    a['clearance_rays']+=1
    for r in data['site_contacts']:
        x,y,z=r['xyz'];error=check_model.point_z_error(surface,Vector((x,y,z)))
        if error==None or error>.03:
            g=h.hits(x,y,z+.16,z-.18)
            if not any(abs(pt[0]-z)<=.03 for pt in g):a['absent_feet'].append([r['id'],r['xyz'],g[:1]])
    poly=np.array(shapes[str(n)]);xy=np.mgrid[poly[:,0].min():poly[:,0].max():.26,poly[:,1].min():poly[:,1].max():.26].reshape(2,-1).T
    floor=max(q['floor_z_m']for q in data['levels']if q['id']in ['F1','L1'])
    exceptions=[];count=0
    for x,y in xy[contains(xy,[poly])]:
        p=h.hit(x,y,28.,10.)
        count+=1
        if p[0]>floor+.02:exceptions.append([x,y,p[0]-floor,p[2]])
    a['footprint_samples']=count;a['indoor_ground_high']=len(exceptions);a['high_examples']=exceptions[:4]
    R['bodies'][n]=a;note(n,{k:len(v)if type(v)==list else v for k,v in a.items()})
    wr('总图独立回读',R)
for n in [80,89,115]:
    d=read(next((B if n==115 else B.parent/'批次32').glob(f'{n:06d}*/model.json')))
    if n==89:
        m=np.array(ids[89]['shape']['coordinates'][0][:-1]);o=m.mean(0);e=m[1]-m[0];e/=np.linalg.norm(e)
        poly=o+np.array([[-6,-5.75],[6,-5.75],[6,5.75],[-6,5.75],[-6,-5.75]])@np.array([e,[-e[1],e[0]]])
    else:poly=np.asarray(d['terrain_void_world'])
    xy=np.mgrid[poly[:,0].min()+.061:poly[:,0].max():.187,poly[:,1].min()+.055:poly[:,1].max():.187].reshape(2,-1).T
    points=xy[contains(xy,[poly])];bad=[]
    for x,y in points:
        p=h.hit(x,y,23.,18.,only=['soil'])
        if p[0]>18:bad.append([x,y,p[0],p[2]])
    R['bodies'][n]['basement']=[len(points),len(bad),bad[:4]];note('cut',n,len(points),len(bad))
R['tree_contacts']=[]
for row in read(report/'重点树形.json')+[read(V/'门诊部斜干.json')]+readback('分枝与棕榈定位')['trees']:
    obj=next(o for o in s.objects if key(o)==row['key']);tree=BVHTree.FromObject(obj,dg)
    center=Vector(row['base']);rays=0
    for a in np.linspace(0,2*math.pi,24,endpoint=False):
        v=Vector((math.cos(a),math.sin(a),0))
        for dz in [-.024,.038]:
            if tree.ray_cast(center+v*2.4+Vector((0,0,dz)),-v,2.4)[0]is not None:rays+=1
    x,y,z=center;q=h.hit(x,y,z+.51,z-.5);R['tree_contacts'].append([row['key'],rays,q[1],float(q[0]-z)])
R['links']=[]
for link in stats['links']:
    pts=link['positions'];bad=[];gap=[]
    for x,y,z in pts:
        hits=h.hits(x,y,z+.128,z-.32)
        other=[r for r in hits if r[2]!=link['name']]
        vis=[r for r in hits if r[2]==link['name']]
        if not other or not vis:bad.append([x,y,z]);continue
        gap.append(vis[0][0]-other[0][0])
    R['links'].append([link['id'],len(pts),bad,max(gap,default=None)])
code=bpy.data.texts['中央草坪巡览.py'].as_string()
paths=json.loads(zlib.decompress(base64.b85decode(ast.literal_eval(next(l[5:]for l in code.splitlines()if l.startswith('PACK='))))))
R['walk']=[]
for j,road in enumerate(paths):
    v=np.array(road['pts']);t=np.gradient(v[:,:2],axis=0);t/=np.maximum(1.e-7,np.linalg.norm(t,axis=1)[:,None]);r=np.c_[t[:,1],-t[:,0]]
    w=[.47,.46,.44,.53,.4,.43,.39,.39,.35][j]
    lost=[]
    for off in (0,w,-w):
        for p,delta in zip(v,r*off):
            z,kind,*_=h.hit(*(p[:2]+delta),p[2]+1.,p[2]-.82)
            if kind in ('missing','soil'):lost.append(p.tolist())
    R['walk'].append([j,len(v)*3,len(lost),lost[:2]])
for col in s.collection.children:
    if col.get('r19_borrow'):col.hide_viewport=False;col.hide_render=False
s.view_layers[0].update()
clear(s,paths,R)
R['tree_routes']=[]
for o in s.objects:
 if o.get('r194_role')not in ('trunk','branch','lamp'):continue
 tree=BVHTree.FromObject(o,dg)
 for p in track+[pt for row in stats['links']for pt in row['positions']]:
    if tree.ray_cast(Vector(p)+Vector((0,0,.024)),Vector((0,0,1)),2.12)[0]is not None:R['tree_routes'].append([key(o),p])
note('contacts',R['links'],R['tree_contacts'],len(R['tree_routes']))
from tune194 import corridors
masks=corridors()+read(W/'plan.json')['hard']+read(temp196/'plantcuts.json')
R['legacy_footprints_in_access']=[]
for ob in s.objects:
    if ob.type!='MESH' or len(ob.data.polygons):continue
    if 'ground_kind'in ob.data.attributes or 'plant_scale'in ob.data.attributes:
        count=int(np.sum(contains(xyz(ob)[:,:2],masks)))
        if count:R['legacy_footprints_in_access'].append((ob.name,count))
R['lamps']=[]
byid={key(o):o for o in s.objects}
for r in read(report/'林径清障.json')['pole']:
    ob=byid[r['mesh']];co=xyz(ob);lo=co[co[:,2]<co[:,2].min()+.029]
    gap=[float(z-h.hit(x,y,z+.21,z-.22,only=['soil'])[0])for x,y,z in lo]
    R['lamps'].append([r['mesh'],len(gap),min(gap),max(gap),r['light']in s.objects])
for row in read(job/'field.json'):
    n=row['index'];o=s.objects[row['name']];m=o.data;m.calc_loop_triangles()
    f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
    np.savez(temp196/f'saved{n}.npz',v=xyz(o),f=f)
wr('总图独立回读',R)


R['window_80']=[]
d=read(next((B.parent/'批次32').glob('000080*/model.json')))
for v in d['west_daylight_openings']:
    x,y,z=v['sill_world'];x-=.187*frames[80].a[0];y-=.187*frames[80].a[1]
    p=h.hit(x,y,21.,16.,only=['soil'])
    R['window_80'].append(dict(sill=[x,y,z],grade=p[0],exposed=z-p[0]))
from fields195 import export
R['palm_checks']=[]
for _,pt,*other in readback('分枝与棕榈定位')['palms']:
    x,y,z=pt;hit=h.hit(x,y,z+.3,z-.4)
    R['palm_checks'].append([x,y,z,hit[1],abs(hit[0]-z)])
R['apron']=[]
for n,p0,p1,count in [(89,[-10.49,10.713],[.688,10.713],185),(91,[0,9.041],[0,11.93],65)]:
    group=s.collection.children[installed[n]['collection']]
    objects=[o for o in group.all_objects if o.type=='MESH'and o.get('walk_role')in ('support','both')]
    surf=check_model.make_tree(objects,dg)
    tr=[];fails=[]
    for i,v in enumerate(np.linspace(p0,p1,count)):
        x,y=frames[n].xy(*v);x0=h.hit(x,y,24.,16.)
        hit=surf.ray_cast(Vector((x,y,x0[0]+.19)),Vector((0,0,-1)),.48)[0]
        dz=None if hit is None else hit.z-x0[0]
        if dz is None or abs(dz)>.03:fails.append([i,x,y,dz])
        tr.append(dz)
    R['apron'].append(dict(n=n,stations=count,miss=len(fails),examples=fails[:4],peak=max(abs(a)for a in tr if a is not None)))
R['slope_sections']=[]
for y in [1.92,3.61,4.38,5.91,7.45]:
    tr=[]
    for x in np.arange(-12.24,.01,.051):
        xx,yy=frames[80].xy(x,y);height=h.hit(xx,yy,22.,14.,only=['soil'])[0];tr.append([x,y,height])
    R['slope_sections'].append(tr)
R['stairs_profiles']=readback('西墙与坡脚')
wr('总图独立回读',R);note('checked',R['window_80'],R['apron'])

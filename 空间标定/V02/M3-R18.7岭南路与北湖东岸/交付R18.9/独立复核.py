"""Blender 5.2: blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P 独立复核.py -- 0
0 is the campus, 1..8 its district editions. Read-only. Optional --out file is external."""
from pathlib import Path
import sys,bpy,hashlib,json,math,numpy as np
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent;QA=ROOT/'复核'
def rd(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def refs(s):
 b={};bad=[]
 for l in bpy.data.libraries:
    p=Path(bpy.path.abspath(l.filepath)).resolve()
    if not p.is_relative_to(ROOT)or not p.is_file() or l.is_missing or not l.filepath.startswith('//'):bad.append(l.filepath)
    else:b[p.relative_to(ROOT).as_posix()]=p.stat().st_size
 return b,bad
def surface(m):
 if not m or not m.node_tree:return False
 nodes=[n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL'and n.is_active_output];seen=set()
 while nodes:
    n=nodes.pop()
    if n in seen:continue
    seen.add(n)
    if n.type=='GROUP'and n.node_tree and n.node_tree.name.startswith('R181 · '):
        return len([u for u in n.node_tree.nodes if u.type=='TEX_IMAGE' and u.image and u.image.packed_file])==4
    nodes.extend(e.from_node for pin in n.inputs for e in pin.links)
 return False
def inspect_play(s,seen):
 from mathutils.bvhtree import BVHTree
 import numpy as np
 folder=QA/'运动与接坡'
 changes=rd(folder/'网球地形.json')
 for k in changes['holds']:assert seen[k].hide_render and seen[k].hide_viewport
 for row in changes['touched']:
    o=seen[row['key']]
    assert len(o.data.polygons)==row['after'] and o.hide_render==row['moved_out']
 assert len(changes['holds'])==5 and s.get('r189_tennis')
 def full(key):
    obj=seen[key];me=obj.data;me.calc_loop_triangles()
    v=np.empty((len(me.vertices),3),'f');f=np.empty((len(me.loop_triangles),3),'i')
    me.vertices.foreach_get('co',v.ravel());me.loop_triangles.foreach_get('vertices',f.ravel())
    A=np.array(obj.matrix_world);v=v@A[:3,:3].T+A[:3,3]
    return v,f
 def tree(k):return BVHTree.FromPolygons(*full(k),all_triangles=True)
 def cast(t,p,z=19.5):
    q=t.ray_cast((float(p[0]),float(p[1]),z),(0,0,-1),9.)[0]
    return q.z if q else -100.
 prefix='R189/TENNIS/'
 g=rd(folder/'球场器械.json');base=seen[prefix+'playing'];v,f=full(prefix+'playing')
 mesh=base.data
 mi=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',mi)
 idx=np.isin(mi,[1,2])
 coords=v[f];norm=np.cross(coords[:,1]-coords[:,0],coords[:,2]-coords[:,0])
 assert np.all(norm[:,2]>0)
 painted=norm[mi==2,2].sum()/2
 slope=(np.linalg.norm(norm[idx,:2],axis=1)/norm[idx,2]).max()
 assert abs(norm[idx,2].sum()/2-4*10.97*23.77)<.02 and abs(painted-rd(folder/'英东网球地表.json')['painted'])<.001 and slope<.009
 ground=BVHTree.FromPolygons(v,f,all_triangles=True)
 u=np.array(g['orientation']);c=np.array(g['origin']);pads=[];heights=[];feet=[]
 for part in g['parts']:
    key=prefix+part['name'];ob=seen[key]
    assert not ob.hide_render and len(ob.data.vertices)==part['verts'] and len(ob.data.polygons)==part['faces']
    if part['name']=='fore':continue
    vertices,faces=full(key)
    for anchor in part['anchors']:
        i0=anchor['iv'];fp=vertices[i0:i0+8];pos=anchor['local']@u+c
        check=[cast(ground,q)for q in fp[:4]]+[cast(ground,pos)]
        feet.append(max(abs(np.sort(check[:4])-np.sort(anchor['contact'][:4]))))
        assert abs(check[-1]-anchor['contact'][-1])<.001 and min(check)>max(fp[:4,2]) and max(check)<min(fp[4:,2]),anchor
        pads.append(anchor['kind'])
    if part['name']=='service':
        for q in part['meta']:
            x,y,z=q['loc'];a=np.array([x,y])@u+c
            center=vertices[np.linalg.norm(vertices[:,:2]-a,axis=1)<.045]
            h=center[:,2].max()-cast(ground,a)
            heights.append(float(h));assert abs(h-.914)<.007,h
    if part['name']=='fence':
        anchors=np.array([q['local']for q in part['anchors']])
        for a,b in g['gate']:
            assert b-a-.085>=2.1
            assert not ((anchors[:,0]>a+.0002)&(anchors[:,0]<b-.0002)&(anchors[:,1]<1)).any()
 assert len(heights)==4 and len(pads)==117 and max(feet)<.001
 exterior=tree(prefix+'fore')
 streets=[tree('CAMPUS/TERRAIN/'+k+'/-2/1')for k in ('1','2')]
 # Only the co-registered saved surfaces count toward the walk into the sports grounds.
 tie=[]
 for a,b in g['gate']:
    for x in np.linspace(a+.24,b-.24,6):
        reach=2.244+.08358*x
        points=np.c_[np.full(91,x),np.linspace(-reach-.35,.49,91)]
        z=[max(cast(exterior,p),cast(ground,p),*(cast(r,p)for r in streets))for p in points@u+c]
        assert min(z)>12.,(x,min(z))
        tie.append(float(max(abs(np.diff(z)))))
 assert max(tie)<.03
 hidden=rd(folder/'网球场替换.json')
 assert abs(sum(z['cut']for z in hidden)-norm[:,2].sum()/2)<.008
 assert len([o for o in s.objects if o.type=='LIGHT'and str(o.get('component_id','')).startswith(prefix)])==10
 # Inspect the three layers in and around the crossing independently.
 assert s['r189_corner']>=450
 local=seen['CAMPUS/TERRAIN/1/1/0'];assert local.get('r189_slope')==283
 assert seen['R171/TURF/DISPERSION'].data.get('r189_grade')==174
 assert seen['R183/TURF'].get('r189_slope')==28
 datum=tree('CAMPUS/TERRAIN/1/1/0')
 primary=tree('R189/CHUNHUI/new28');structure=tree('R189/CHUNHUI/under28')
 geom=rd(folder/'入口几何.json')
 assert len(seen['R189/CHUNHUI/new28'].data.polygons)==geom['bed']+geom['walls']+geom['slabs']
 walk=rd(folder/'沿途复位.json');dist=[];stack=[]
 for line in walk:
    p=[line['x'],line['y']];z=cast(primary,p)
    assert z>10
    dist.append(abs(z-line['z']));stack.append(z-cast(datum,p))
 assert len(walk)==44 and max(dist)<.008 and max(stack)<.01 and min(stack)>=0.
 lean=rd(folder/'松园路纵横断面.json')[1]
 S=np.array([.58264,-.81273]);S/=np.linalg.norm(S)
 V=np.array([-S[1],S[0]]);x=np.arange(-20.16,7.42,.19)
 profiles=np.array([[cast(datum,np.array([448.96,261.276])+t*S+d*V)for t in x]for d in [-1.5,-.91,0,.91,1.5]])
 diff=float(np.max(abs(profiles-np.array(lean['z']))))
 assert diff<.001,diff
 test=[]
 for start in range(4):
    a=np.array(geom['porch'][start]);t=np.array(geom['porch'][(start+1)%4])
    for z in np.linspace(0,1,39):
        p=a+(t-a)*z
        grip=cast(datum,p)
        test.append(grip-a[2])
 assert min(test)>.09,min(test)
 for row in rd(folder/'松园地被跟坡.json'):
    obj=seen[row['key']]
    assert abs(obj.data.attributes['r189_snap'].data[row['idx']].vector.z-row['dz'])<.000005
 assert {'000278','000290','000114'}<=set(col.name.split('R17_In_')[-1]for col in s.collection.children_recursive if col.name.startswith('R17_In_'))
 stock=rd(folder/'松涛园弧面支承.json')
 tree0=tree('R189/359/contact');tree1=tree('R17/DISPLAY/R17_Out_000278_000')
 toes=[]
 for kind,x,y,grade,target in stock['samples']:
    if grade>target-.008:continue
    hit=tree1.ray_cast((x,y,target-.043),(0,0,1.),.09)[0]
    head=tree0.ray_cast((x,y,target+.038),(0,0,-1.),.09)[0]
    foot=tree0.ray_cast((x,y,10.59),(0,0,1.),1.82)[0]
    level=cast(datum,(x,y),16.1)
    assert hit is not None and head is not None and foot is not None,(x,y,kind,hit,head,foot)
    assert abs(level-grade)<.0002 and foot.z<level and head.z>=hit.z-.00006,(x,y,kind,level,grade,hit.z,head.z,foot.z)
    toes.append([float(level-foot.z),float(head.z-hit.z)])
 assert len(toes)>370
 grow=rd(folder/'沿边定植.json')
 for r in grow['registry']:
    assert len(seen[r['key']].data.vertices)==r['n'] and not seen[r['key']].hide_render
 assert len([q for q in s.objects if q.get('r189_service_tree')])==3
 pots=seen['R189/CH359/pots']
 plate=tree('R17/DISPLAY/R17_Out_000278_000')
 planters=[]
 for obj in rd(folder/'松涛门前盆栽.json')['samples']:
    v0=pots.data.vertices[obj['start']];p=np.array(pots.matrix_world@v0.co)
    z=plate.ray_cast((float(p[0]),float(p[1]),13.55),(0,0,-1),.14)[0]
    assert z and .0<=z.z-p[2]<.01,(p,z)
    planters.append(z.z-p[2])
 assert len(planters)==4 and len(seen['R189/STONES/ARC359_tiles'].data.polygons)>17500
 print('toe checks',len(toes),np.min(toes,axis=0),flush=True)
 print('tennis and spring',painted,len(pads),min(test),max(dist),flush=True)
 return dict(foot359=len(toes),toe_anchor=min(q[0]for q in toes),toe_depth=min(q[1]for q in toes),court_m2=float(norm[:,2].sum()/2),painted_m2=float(painted),max_play_grade=float(slope),supports=len(pads),contact_checks=len(pads)*5,max_corner_error=float(max(feet)),centers=heights,step_to_gate=max(tie),crossing_height_error=float(max(dist)),contact_error_on_road=diff,light_count=10,walk_samples=len(tie)*91,grid=int(profiles.size),porch_burial=float(min(test)))

def inspect_neighborhood(s,seen,rooms):
 import numpy as np
 from mathutils.bvhtree import BVHTree
 audit={};cdir=QA/'园东与西片'
 def meshobj(obj):
    mesh=obj.data;mesh.calc_loop_triangles()
    v=np.empty((len(mesh.vertices),3),'f');f=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.vertices.foreach_get('co',v.ravel());mesh.loop_triangles.foreach_get('vertices',f.ravel())
    a=np.array(obj.matrix_world)
    v=v@a[:3,:3].T+a[:3,3]
    return BVHTree.FromPolygons(v,f,all_triangles=True)
 def verify_model(code,n):
    row=rd(cdir/code/'model.json')
    objects={str(o.get('component_id')):o for c in ('R172_Out_'+code,'R172_In_'+code)for o in bpy.data.collections[c].all_objects if o.type=='MESH'and not str(o.get('component_id')).startswith('R189/')}
    assert len(objects)==n and code in rooms,(code,len(objects))
    o=seen['SYSU/R172/'+code+'/body'];assert o.hide_render and o.hide_viewport
    for q in row['control_points']:
        p=objects[q['component_id']];v=p.matrix_world@p.data.vertices[q['vertex_index']].co
        assert np.linalg.norm(np.array(q['expected_xyz'])-v)<.01
    for q in row['rooms']:
        for k in q['fixture_ids']:
            assert k in objects and q['id']==objects[k].get('room_id'),(code,q['id'],k)
    return dict(parts=len(objects),controls=len(row['control_points']),rooms=len(row['rooms']))
 for code,num in [('000133',4168),('000275',427)]:audit[code]=verify_model(code,num)
 detail=rd(cdir/'生活区装配.json')
 assert len(detail)==16
 for obj in detail:
    a=seen[obj['mesh']];assert len(a.data.polygons)==obj['faces']and len(a.data.vertices)==obj['vertices']and not a.hide_render
    assert seen['R189/Deck/'+obj['code']]['r189_deck']>0
 audit['street_triangles']=sum(t['faces']for t in detail)
 cap=rd(cdir/'体量屋面内部缝.json');cut=[]
 for k,row in cap.items():
    x=seen.get('SYSU/R172/'+k+'/body')
    if x and not x.hide_render:
        assert len(x.data.polygons)==row['original']-row['deleted']
        cut.append(k)
 audit['internal_caps']=cut
 for tag in ['351','275']:
    for row in rd(cdir/(tag+'避让.json')):
        k=row['key'];o=seen.get(k)
        if o is None and row['lib']=='local':continue
        j=row['j']
        if row['lib']=='local' and (j>=len(o.data.vertices)or np.linalg.norm(np.array(o.matrix_world@o.data.vertices[j].co)-row['pos'])>.00016):
            pts=np.empty((len(o.data.vertices),3),'f');o.data.vertices.foreach_get('co',pts.ravel())
            A=np.array(o.matrix_world);err=np.linalg.norm(pts@A[:3,:3].T+A[:3,3]-row['pos'],axis=1)
            if err.min()>.00016:continue
            j=int(err.argmin())
        sc=o.data.attributes.get('plant_scale')or o.data.attributes['ground_scale']
        assert (sc.data[j].vector.length if sc.data_type=='FLOAT_VECTOR'else sc.data[j].value)==0,(k,j)
 for q in rd(cdir/'275地形改接.json')+rd(cdir/'351地形改接.json'):
    assert len(seen[q['key']].data.polygons)==q['final']
 registry=rd(cdir/'西片群落装配.json')
 ps=np.load(cdir/'西片锚点.npz');expect=ps['p'];verts=[];plantchecks=[]
 for row in registry['hosts']:
    o=seen[row['key']];n=row['n']
    assert not o.hide_render and len(o.data.vertices)==n and len(o.modifiers)>0
    loc=np.empty((n,3),'f');idx=np.empty(n,'i')
    o.data.vertices.foreach_get('co',loc.ravel());o.data.attributes['r189_anchor'].data.foreach_get('value',idx)
    A=np.array(o.matrix_world);v=loc@A[:3,:3].T+A[:3,3]
    assert np.max(abs(v-expect[idx,:3]))<.00011
    plantchecks.extend(idx.tolist())
 assert sorted(plantchecks)==list(range(len(expect)))
 audit['west_data']=len(plantchecks)
 lx=[q for q in s.objects if q.get('r189_watts')is not None]
 assert len(lx)==60 and len([o for o in s.objects if o.get('r189_beam')])==38,len(lx)
 assert s['照明 · 351 商服']==1 and s['照明 · 219 工作灯']==1
 def ray(b,x,y,z=18.5):return b.ray_cast((x,y,z),(0.,0.,-1.),10.)[0]
 tags=['CAMPUS/TERRAIN/1/0/0','CAMPUS/TERRAIN/2/0/0','CAMPUS/TERRAIN/1/0/1','CAMPUS/TERRAIN/2/0/1']
 base={k:meshobj(seen[k])for k in tags}
 extra={k:meshobj(seen[k])for k in ['351/site/'+i for i in ('rim','post_approach','shop','dorm')]+[v for v in seen if v.startswith('R189/STONES/')]}
 def highest(g,p):
    x,y=p[:2]
    return max([(v.z,k)for k,b in g.items() if (v:=ray(b,x,y))is not None],default=(-100,''))
 tests=rd(cdir/'公共面测试点.json')
 assert len(tests['edges'])>=3000
 intruders=[p for p in tests['floor']if highest(base,p)[0]>0]
 assert not intruders,('earth in 351',len(intruders),intruders[:2])
 surface={**base,**extra}
 errs=[]
 for z,x,y in tests['edges']:
    left=highest(surface,x);right=highest(surface,y)
    assert min(left[0],right[0])>0,(z,x,y,left,right)
    errs.append((abs(left[0]-right[0]),z,x,y,left,right))
 peak=max(errs)
 print('351 surface',peak,flush=True)
 assert peak[0]<.0301,peak
 obstructions=[(p,v)for p in tests['mail']if(v:=highest(surface,p))[0]>12.66]
 assert not obstructions,('mail obstruction',len(obstructions),obstructions[:3])
 audit['paired_edges']=len(errs);audit['peak']=peak;audit['interior']=len(tests['floor']);audit['post_clearance']=len(tests['mail'])
 off=[]
 for a in tests['centers']:
    v,k=highest(surface,a)
    if v<0 or 'STONE275'not in k:off.append((a,v,k))
 assert not off,('market surface',len(off),off[:3])
 crossings=[]
 for item in tests['crossings']:
    p=np.array(item['origin']);q=np.array(item['stop'])
    z=[highest(surface,a)[0]for a in np.linspace(p[:2],q,33)[1:]]
    assert min(z)>0,(item,min(z))
    crossings.append(max(abs(np.diff([p[2]]+z))))
 assert max(crossings)<.03,max(crossings)
 audit['shop_lines']=len(crossings);audit['max_step']=float(max(crossings))
 contact=[]
 for row in rd(cdir/'门外单车.json'):
    o=seen[row['key']]
    for q in row['points']:
        pt=o.matrix_world@o.data.vertices[q['j']].co
        delta=pt.z-highest(surface,pt)[0];contact.append(delta)
 assert len(contact)==12 and max(map(abs,contact))<.013,contact
 audit['bikes_delta']=contact
 wells=rd(cdir/'园东路三株.json')
 for t in wells:
    obj=seen['R189/AY/TREE%02d'%t['id']]
    assert obj.instance_collection and len(obj.instance_collection.objects)>=3
    v=np.array(obj.location);z0,k0=highest(surface,v)
    assert np.linalg.norm(v-t['p'])<.0001 and abs(v[2]-z0)<.009 and 'STONE275_base'in k0,(t['id'],k0,z0)
 audit['tree_wells']=len(wells)
 print('east/west passed',len(plantchecks),len(crossings),len(errs),flush=True)
 return audit

def run(i):
 p=next(ROOT.glob('*R18.9.blend')) if not i else next((ROOT/'连片分区').glob('%02d_*.blend'%i))
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
 s=bpy.context.scene;s.view_layers[0].update()
 dg=bpy.context.evaluated_depsgraph_get()
 src=rd(QA/'预审.json');codes=src['active_parts']
 links,bad=refs(s)
 missing=[o.name for o in s.objects if o.is_missing or (o.data and o.data.is_missing)]
 pics=[m.name for m in bpy.data.images if m.source=='FILE' and m.users and not m.packed_file]
 miss=[x.name for x in bpy.data.materials if x.is_missing]
 print('dependency',len(links),bad,missing[:4],pics[:4],miss[:4],flush=True)
 assert not bad and not missing and not pics and not miss and len(links)==136
 assert s['h0_display_m']==0 and s['r172_rod_pieces']==(rd(QA/'分区细杆基准.json')[p.name] if i else 916)
 mats={m:surface(m)for m in bpy.data.materials if m.get('r181_scan')}
 ids={str(o.get('component_id',o.name))for o in s.objects}
 seven=src['track_exclusive']
 assert not(ids&({x['id']for x in seven['sports']}|{'SYSU/R172/'+x['part_id'][-6:]+'/body'for x in seven['buildings']}))
 packs={c.name:len(c.all_objects)for c in s.collection.children if c.name in ('Field_Track','R18_Road','R18_Grove','R18_359')}
 assert packs=={'Field_Track':48,'R18_Road':348,'R18_Grove':116,'R18_359':19},packs
 rooms=set(c.name.split('_In_')[-1] for c in s.collection.children_recursive if '_In_' in c.name and c.name.startswith(('R17_In_', 'R172_In_')))
 expected=next((v for k,v in src['panels'].items()if Path(k).name==p.name),[])
 absent=set(expected)-rooms
 print('regional',len(rooms),len(expected),absent,flush=True)
 assert not absent
 count={k:0 for k in codes};scans={k:set()for k in codes}
 for o in s.objects:
    if o.type!='MESH' or o.hide_render:continue
    k=str(o.get('part_id',''))[-6:]
    if k not in count:continue
    count[k]+=len(o.data.polygons)
    for sl in o.material_slots:
        if mats.get(sl.material):scans[k].add(sl.material.name)
 no_display=[k for k in count if count[k]<1 or not scans[k]]
 assert all(mats.values()),[m.name for m,ok in mats.items()if not ok][:10]
 print('missing images by part',no_display,'mapped',sum(mats.values()),flush=True)
 assert not no_display,no_display
 # Restore supporting surfaces using final, fully evaluated geometry in the saved scene.
 tower=next(o for o in s.objects if o.name=='R17_Out_000278_000')
 assert tower['r18_retired_faces']==35027
 mesh=tower.evaluated_get(dg).data
 if (attr:=mesh.attributes.get('r18_superseded_359')):
    ar=np.empty(len(attr.data),'?');attr.data.foreach_get('value',ar);assert not ar.any()
 def tree(o):
    m=o.evaluated_get(dg).data
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],[p.vertices[:] for p in m.polygons])
 a,b=[tree(s.objects['R11.359.arcade.'+x])for x in ('spandrel','soffit')]
 bearings=[]
 for _,x,y,*_ in rd(QA/'拱肩与檐底.json')['checks']:
    up=a.ray_cast((x,y,18.18),(0,0,-1),2.3)[0];down=b.ray_cast((x,y,16.74),(0,0,1),2.4)[0]
    assert up and down and 0<up.z-down.z<.025
    bearings.append(round((up.z-down.z)*1000,5))
 pos=np.load(QA/'林地与九点复核.npz')['sites']
 controls=[];unique=set()
 for o in s.objects:
    if not str(o.get('component_id','')).startswith('R18/PLANTS/'):continue
    n=len(o.data.vertices)
    xyz=np.empty((n,3),'f');ind=np.empty(n,'i')
    o.data.attributes['r18_root_id'].data.foreach_get('value',ind);o.data.vertices.foreach_get('co',xyz.ravel())
    xyz=xyz@np.asarray(o.matrix_world)[:3,:3].T+np.asarray(o.matrix_world)[:3,3]
    controls.append(float(np.linalg.norm(xyz-pos[ind,:3],axis=1).max()))
    unique.update(map(int,ind))
 assert max(controls)<.00013 and len(unique)==len(pos)
 import gzip
 moves=json.loads(gzip.decompress((QA/'南区让行.json.gz').read_bytes()).decode('utf-8'))
 bases=[];tips=[]
 for o in s.objects:
    if not str(o.get('component_id','')).startswith('R172/PLANT/'):continue
    for j,k in enumerate(o.get('r17_tree_ids',[])):
        if k in moves:
            assert np.linalg.norm(np.array(o.matrix_world@o.data.vertices[j].co)-moves[k]['after'])<.00015
            bases.append(k)
    if 'r17_root_support_controls'in o:
        for item in json.loads(o['r17_root_support_controls']):
            if item['tree'] not in moves:continue
            start=item['tip_ring_start'];end=start+item['tip_ring_vertices']
            coords=np.array([v.co[:] for v in o.data.vertices[start:end]])
            assert np.linalg.norm(coords.mean(0)-item['centreline_end'])<.0002
            tips.append(item['tree'])
 assert len(bases)==7 and set(tips)=={k for k,v in moves.items() if v['apron']}
 stones=sum(int(o.get('stone_count',0)) for o in s.objects)
 assert stones==rd(QA/'路缘实装.json')['survived']
 west=next(o for o in s.objects if o.get('component_id')=='R18/NETWORK/WEST/1100873670')
 active_west=len(west.data.polygons)
 assert active_west>10000
 ec=QA/'环境'
 accepted=rd(ec/'场地库.json')
 soil=rd(ec/'地表响应.json')
 fby={str(x.get('component_id')or x.get('feature_id')or x.name):x for x in s.objects}
 retired=[fby[x]for x in soil['withdrawn']]
 assert len(retired)==3 and all(x.hide_render and x.hide_viewport for x in retired)
 ct={}
 for k,o in fby.items():
    if not k.startswith('R182/'):continue
    if k.startswith('R182/CAM/'):
        assert o.type=='CAMERA' and o.data.lens>0
        continue
    assert not o.hide_render and not o.hide_viewport and o.type=='MESH',k
    assert len(o.data.vertices)>0
    ct[k]=len(o.data.vertices)
 assert sum(k.startswith('R182/CAM/')for k in fby)==11
 assert sum(k.startswith('R182/STREET/')for k in ct)==158
 n=0
 for z in accepted['courses']:
    o=fby[z['key']]
    if z['key']=='R182/FLAGS/paths/0382':
        delta=rd(QA/'中轴步行/松园路交口.json')
        cut=rd(QA/'运动与接坡/street.json')[1]
        assert delta['tops']==cut['prev_tops'] and delta['tops']+delta['walls']==cut['original']
        assert o['top_count']==cut['top_count'] and len(o.data.polygons)==cut['after']
        assert cut['after']==cut['original']-cut['deleted']+cut['added']
    else:assert len(o.data.polygons)==z['tops']+z['returns']
    v=np.empty(len(o.data.polygons),'?');o.data.polygons.foreach_get('use_smooth',v)
    assert not v.any(),o.name
    n+=int(o['top_count'])
 assert n==909462+cut['top_count']-delta['original'],n
 panel_face_count=n
 ctrl=np.load(ec/'根脚定版.npz')['xyz']
 keep=[];error=0.
 for k,o in fby.items():
    if not k.startswith('R182/PLANT/'):continue
    ids0=np.empty(len(o.data.vertices),'i');o.data.attributes['r182_id'].data.foreach_get('value',ids0)
    points=np.empty((len(ids0),3),'f');o.data.vertices.foreach_get('co',points.ravel())
    keep.extend(ids0.tolist())
    error=max(error,float(np.max(np.linalg.norm(points-ctrl[ids0],axis=1))))
 assert sorted(keep)==list(range(len(ctrl)))and error<.0001
 emit=fby['R171/TURF/DISPERSION']
 control=next(m.node_group for m in emit.modifiers if m.type=='NODES' and m.node_group.get('r182_avoid'))
 guard=next(n.inputs['Object'].default_value for n in control.nodes if n.name=='R182 通行区域投影')
 assert not guard.is_missing and guard.hide_render and len(guard.data.polygons)==7841
 assert len([n for n in control.nodes if n.name.startswith('R182 通路退让')])==3
 assert len([x for x in ct if x.startswith('R182/CONTACT')])==2
 assert sum(k.startswith('R182/JOIN/')for k in ct)==5
 seats=[]
 for item in rd(ec/'石脚补接.json'):
    key='R182/JOIN/'+item['code']+'/'+str(item['index'])
    o=fby[key];ptr=0
    for part in item['components']:
        coords=np.array(part['pts']);n=len(coords)
        z=np.array(part['z'])
        lower=np.array([v.co[:] for v in o.data.vertices[ptr:ptr+n]])
        upper=np.array([v.co[:] for v in o.data.vertices[ptr+n:ptr+n*2]])
        if np.linalg.norm(lower[0,:2]-coords[0])>.00015:lower=lower[::-1]
        assert np.max(np.linalg.norm(lower[:,:2]-coords,axis=1))<.00015
        assert np.max(abs(upper[:,2]-part['top']))<.00015
        assert np.min(z-lower[:,2])>.001 and np.max(z-lower[:,2])<.025
        ptr+=2*n;seats.append(key)
 assert sum(c.name.startswith('R18.2 · 街道与树岛复核')for c in s.collection.children)==1
 terrain=rd(QA/'绿地/地表槽位原读.json')
 seen={str(o.get('component_id') or o.get('feature_id') or o.name):o for o in s.objects}
 matched=[]
 for item in terrain:
    key=item['tile'];ms=item['index']
    obj=seen[key]
    t=obj.material_slots[ms].material;raw=obj.evaluated_get(dg).data.materials[ms]
    assert t and t.get('r183_terrain') and raw and t.original==raw.original,(key,t,raw)
    matched.append(tuple(t.diffuse_color))
 assert len(matched)==72 and len(set(matched))==1
 h=seen['R183/TURF'];assert not h.hide_render and len(h.data.polygons)==rd(QA/'东区与怀士堂/追加生长面.json')['final']
 gn=h.modifiers[0].node_group
 families=[n.inputs['Collection'].default_value for n in gn.nodes if n.bl_idname=='GeometryNodeCollectionInfo']
 assert len(families)==7 and sum(len(c.objects)for c in families)==59
 assert all('r183_lamina' in o.data.attributes for c in families for o in c.objects)
 assert control.get('r183_habitat')and len([n for n in control.nodes if n.bl_idname=='GeometryNodeCollectionInfo'and n.inputs['Collection'].default_value.name.startswith('R183')])==2
 assert len([o for o in s.objects if o.type=='CAMERA'and o.name.startswith('草下 · ')])>=10
 for q in ('zone','aux'):
    im=bpy.data.images['R183 '+q];assert im.packed_file and im.colorspace_settings.name=='Non-Color'
 scene_file,herb_host=p,h
 # R18.4 compares the saved mesh at every base and both ends of every rail.
 cage=rd(QA/'近景/围网分段.json')
 hosts=[seen[k]for k in seen if k.startswith('R184/COURT/')]
 assert len(hosts)==len(cage['courts'])==7
 turf=next(g for g in bpy.data.node_groups if g.get('r184_surface'))
 assert sum(bool(n.type=='TEX_IMAGE'and n.image and n.image.packed_file)for n in turf.nodes)==20
 assert sum(1 for g in bpy.data.node_groups if g.get('r184_finish'))==7
 assert all(len(g.nodes)>0 for g in bpy.data.node_groups if g.get('r184_finish'))
 assert len([m for m in bpy.data.materials if m.get('r184_bark')])>=20
 assert len([o for o in bpy.data.objects if o.get('r184_split_north')==52])>=1
 slab=seen['R184/ROAD/284']
 assert len(slab.data.polygons)>5000 and not slab.hide_render
 checks=0;rails=0;footerr=[];insertion=[];gaps=[]
 def foot(o):
    x=o.evaluated_get(dg).data
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in x.vertices],[p.vertices[:]for p in x.polygons])
 pads=[(np.array([o.matrix_world@__import__('mathutils').Vector(c)for c in o.bound_box]),foot(o))for k,o in seen.items() if k.startswith('CAMPUS/TERRAIN/') and k.endswith('/3')and not o.hide_render]
 def z_at(p):
    hit=[]
    for box,bvh in pads:
        if (p[:2]<box[:,:2].min(0)-.001).any()or(p[:2]>box[:,:2].max(0)+.001).any():continue
        pos=bvh.ray_cast((*p[:2],80.),(0.,0.,-1.),140.)[0]
        if pos:hit.append(pos.z)
    assert hit,p
    return max(hit)
 for a in cage['courts']:
    ob=seen['R184/COURT/'+a['key']]
    assert not ob.hide_render and len(ob.data.polygons)==a['faces']
    v=np.empty((len(ob.data.vertices),3),'f');ob.data.vertices.foreach_get('co',v.ravel())
    for j,p,z in a['uprights']:
        mid=v[j:j+4].astype(float).mean(0)
        assert np.linalg.norm(mid[:2]-p[:2])<.00012
        floor=z_at(mid)
        footerr.append(abs(floor-p[2]))
        if i==0:
            edge=np.array([z_at(k) for k in v[j:j+4]])
            assert np.all(v[j:j+4,2]<edge)and np.all(v[j+4:j+8,2]>edge),a['key']
        assert v[j,2]<floor<v[j+4,2]
        assert v[j+8,2]<v[j+4,2] and v[j+16,2]<v[j+12,2] and v[j+24,2]<v[j+20,2]
        checks+=1
    for j,p,q,h0,h1 in a['spans']:
        p,q=np.asarray(p),np.asarray(q)
        d=q[:2]-p[:2];L=np.linalg.norm(d);d/=L
        for b,h in [(j,h0),(j+8,h1)]:
            ends=v[b:b+8].astype(float)
            reach=(ends[:,:2]-p[:2])@d
            insertion.extend([.0415-reach.min(),.0415-(L-reach.max())])
            assert abs(ends.mean(0)[2]-(p[2]+q[2])*.5-h)<.00012
            rails+=1
    gaps.extend(gate['width']for gate in a['gates'])
 assert s.get('r184_edition')=='R18.4'
 assert control.get('r184_hard_clear')==3 and gn.get('r184_hard_clear')==7
 assert sum(k.startswith('R184/EDGE/')for k in seen)==7
 assert sum(k.startswith('R184/CAM/')for k in seen)==8
 import gzip
 rootlines=json.loads(gzip.decompress((QA/'近景/实根.json.gz').read_bytes()).decode('utf8'))
 buried=[]
 for row in rootlines:
    x,y=row['bucket'];o=seen['R184/ROOT/%d/%d'%(x,y)];p=row['end']
    ring=np.array([v.co[:]for v in o.data.vertices[p:p+12]])
    assert len(ring)==12 and ring[3,2]>ring[9,2]
    buried.append(float(row['tip'][2]-ring[:,2].max()))
 assert min(buried)>.014 and len(buried)==1230
 assert min(insertion)>.008 and min(gaps)>1.7 and max(footerr)<.001
 p,h=scene_file,herb_host
 assert s['r185_edition']=='R18.5'
 assert control.get('r185_avoid')==3 and gn.get('r185_avoid')==7
 assert control.get('r185_athletic') and gn.get('r185_athletic')
 supplemental=QA/'东区与怀士堂'
 host=[o for o in s.objects if str(o.get('component_id','')).startswith('R185/129/')]
 assert len(host)==5 and sum(len(o.data.polygons)for o in host)>62000
 assert all(o.type=='MESH' and not o.hide_render and len(o.data.polygons)for o in host)
 assert len([o for o in s.objects if o.get('r185_site')])==7
 for rs in rd(supplemental/'场地分类.json'):
    ob=seen[rs['key']]
    assert ob['r185_site']==rs['id'] and abs(ob['r185_reassigned']-rs['area'])<.02
 for key in ('CAMPUS/R06/ENTRY/000129','CAMPUS/R06/HUAISHI/CURB'):
    assert seen[key].hide_render and seen[key].hide_viewport
 for item in rd(supplemental/'铺面装配.json')['cover']:
    ob=seen[item['key']]
    assert len(ob.data.polygons)==item['faces'] and not ob.hide_render
    top=np.empty(item['faces'],'?')
    ob.data.attributes['r185_top'].data.foreach_get('value',top)
    assert int(top.sum())==item['pieces']
 folders=[q for q in s.objects if q.get('r185_count')]
 assert len(folders)==17 and sum(len(o.data.vertices)for o in folders)==rd(supplemental/'群落装配.json')['total']
 assert all(not o.hide_render and len(o.modifiers)for o in folders)
 for k,(raw,status) in rd(supplemental/('看台分区%d.json'%i)).items():
    ob=seen[k]
    assert ob.get('r185_hold_count')==status and ob.modifiers[0].type=='NODES'
    assert 'r185_hold' in ob.data.attributes
 for k,(raw,status) in rd(supplemental/'看台共享层.json').items():
    assert seen[k].get('r185_hold_count')==status
 assert sum(int(q.get('r185_removed_axis',0))for q in s.objects if not q.library)==2
 for rise in range(1,13):
    bank=s.objects['YD.Arc.%02d'%rise]
    assert bank.get('r185_seat_sections')==1 and len(bank.data.polygons)==rd(supplemental/'分段看台重建.json')['segments'][rise-1]['n_faces']
 assert s['r186_edition']=='R18.6'
 q=QA/'中轴步行'
 bg=[t for t in s.objects if str(t.get("component_id","")).startswith("R186/BEYOND/")]
 assert len(bg)==3 and all(not t.hide_render for t in bg)
 assert len(seen["R186/BEYOND/树群"].data.vertices)==947
 axis=rd(q/'装配.json')['components']
 assert len(axis)==12
 for key,meta in axis.items():
    ob=seen[key]
    assert ob.type=='MESH' and len(ob.data.polygons)==meta['faces'] and not ob.hide_render and len(ob.data.vertices)==meta['verts']
    assert all(m and m.use_nodes and m.node_tree for m in ob.data.materials)
 assert len([t for t in s.objects if str(t.get('component_id','')).startswith('R186/CAMERA/')])==9
 for k in ('east','west'):assert abs(seen['R185/129/tower-'+k]['r186_inlay']-.012)<.00001
 assert len([o for o in bpy.data.objects if o.get('r186_lawn',0)>0])>=3
 for fil in ['local%d.json'%i,'shared.json']:
    for key,pair in rd(q/fil).items():
        obj=seen[key]
        assert obj['r186_hold_count']==pair[0]==pair[1]
        check=np.empty(len(obj.data.vertices),'?');obj.data.attributes['r186_hold'].data.foreach_get('value',check)
        assert int(check.sum())==pair[0]
 v=np.load(q/'种植核对.npz');positions=v['p'];z=v['test']
 assert np.max(abs(z[:,:9]-positions[:,2:3]))<.11 and min(z[:,9])>.55
 good=[];pe=[]
 for k,(num,mod) in rd(q/'群落落位.json')['counts'].items():
    obj=seen[k];me=obj.data
    assert len(me.vertices)==num and obj.modifiers and not obj.hide_render
    ix=np.empty(num,'i');me.attributes['r186_record'].data.foreach_get('value',ix)
    data=np.empty((num,3),'f');me.vertices.foreach_get('co',data.ravel())
    data=data@np.asarray(obj.matrix_world)[:3,:3].T+np.asarray(obj.matrix_world)[:3,3]
    pe.append(float(np.linalg.norm(data-positions[ix,:3],axis=1).max()))
    good.extend(ix.tolist())
 assert sorted(good)==list(range(len(positions))) and max(pe)<.00015
 can=json.loads(gzip.decompress((q/'既有树形.json.gz').read_bytes()).decode('utf8'))
 for row in can:
    sc=seen[row['k']].data.attributes['plant_scale'].data[row['vertex']].vector
    assert max(abs(np.asarray(sc)-row['new']))<.00001
 hits=rd(q/'装配接地.json')
 assert all(v['max']<=.0001 and v['min']>=-.0001 for v in hits['seats'].values())
 assert all(v['miss']==0 and v['jump']<.18 for v in hits['routes'].values())
 print('axis',len(axis),len(positions),len(can),max(pe),flush=True)
 assert s.get('r187_edition')=='R18.7'
 sub=QA/'岭南路与北湖东岸'
 for code,n in [('000005',1219),('000014',1572)]:
    old=seen['SYSU/R172/'+code+'/body']
    assert old.hide_render and old.hide_viewport and old.get('r187_replaced')
    assert code in rooms
    parts={o.get('component_id'):o for c in ['R172_Out_'+code,'R172_In_'+code]for o in bpy.data.collections[c].all_objects if o.type=='MESH'}
    assert len(parts)==n and all(q.get('part_id','').endswith(code) for q in parts.values())
    for ref in rd(sub/(code+'控制.json')):
        q=parts[ref['component_id']];pos=q.matrix_world@q.data.vertices[ref['vertex_index']].co
        assert np.linalg.norm(np.array(pos)-ref['expected_xyz'])<.01
 for row in rd(sub/'门前五路.json'):
    q=seen['R187/ENTRY/'+row['key']];assert not q.hide_render and q.data.polygons
 for row in rd(sub/'微地形.json'):
    q=seen[row['key']]
    assert q.get('r187_cut')==row['removal']
    assert len(q.data.polygons)==row['original']-row['removal']+row['added']+row['walls']
 for row in rd(sub/'门阶避让.json'):
    assert all(not seen[row['key']].data.attributes['plant_scale'].data[j].vector.length for j in row['ids'])
 assert sum(o.get('r187_guard',0)>0 for o in bpy.data.objects)>=3
 assert s['r188_edition']=='R18.8'
 sub=QA/'北湖东';b29=rd(sub/'model.json')
 obs={str(o.get('component_id')):o for c in ('R172_Out_000286','R172_In_000286')for o in bpy.data.collections[c].all_objects if o.type=='MESH'}
 assert len(obs)==rd(sub/'286独立复核.json')['components'] and '000286'in rooms
 assert seen['SYSU/R172/000286/body'].hide_render and seen['SYSU/R172/000286/body'].hide_viewport
 for row in b29['control_points']:
    obj=obs[row['component_id']];vert=obj.matrix_world@obj.data.vertices[row['vertex_index']].co
    assert np.linalg.norm(np.array(vert)-row['expected_xyz'])<.01
 for row in b29['rooms']:
    for key in row['fixture_ids']:assert obs[key]['room_id']==row['id']
 for k,num in rd(sub/'院落装配.json')['objects'].items():
    assert len(seen[k].data.polygons)==num and not seen[k].hide_render
 plants=np.load(sub/'树群.npz')['p'];total=[];err=[]
 for k,num in rd(sub/'树组装配.json')['counts'].items():
    ob=seen[k];me=ob.data;assert len(me.vertices)==num and ob.modifiers and not ob.hide_render
    ref=np.empty(num,'i');me.attributes['r188_index'].data.foreach_get('value',ref);total.extend(ref.tolist())
    pos=np.empty((num,3),'f');me.vertices.foreach_get('co',pos.ravel())
    err.append(float(np.max(np.abs(pos@np.asarray(ob.matrix_world)[:3,:3].T+np.asarray(ob.matrix_world)[:3,3]-plants[ref,:3]))))
 assert sorted(total)==list(range(len(plants))) and max(err)<.00018
 assert sum(o.get('r188_footprint',0)>0 for o in bpy.data.objects)>=3
 for row in rd(sub/'退植.json'):
    assert seen[row['key']].data.attributes['plant_scale'].data[row['index']].vector.length==0
 print('east',len(obs),len(plants),max(err),flush=True)
 assert s['r189_edition']=='R18.9'
 sub=QA/'英东南'
 b103=rd(sub/'model.json')
 tank={str(o.get('component_id')):o for c in ('R172_Out_000103','R172_In_000103')for o in bpy.data.collections[c].all_objects if o.type=='MESH'}
 assert len(tank)==87 and '000103' in rooms and len(tank['219/site.patch'].data.polygons)==tank['219/site.patch']['r189_patch']
 assert seen['SYSU/R172/000103/body'].hide_render and seen['SYSU/R172/000103/body'].hide_viewport
 lands={t['key']:t for t in rd(QA/'运动与接坡/网球地形.json')['touched']}
 for row in rd(sub/'219地形改接.json'):
    tile=lands[row['key']]
    assert tile['before']==row['final'] and len(seen[row['key']].data.polygons)==tile['after']
 for row in b103['control_points']:
    obj=tank[row['component_id']];vert=obj.matrix_world@obj.data.vertices[row['vertex_index']].co
    assert np.linalg.norm(np.array(vert)-row['expected_xyz'])<.01
 for row in b103['rooms']:
    for key in row['fixture_ids']:assert tank[key]['room_id']==row['id']
 hide=rd(sub/'219避让.json')
 for row in hide['drop']+hide['shift']:assert seen[row['key']].data.attributes['plant_scale'].data[row['j']].vector.length==0
 assert sum(o.get('r189_mask',0)>0 for o in bpy.data.objects)>=3
 neighborhood=inspect_neighborhood(s,seen,rooms)
 play=inspect_play(s,seen)
 result=dict(revision='R18.9',play=play,neighborhood=neighborhood,tank219=len(tank),components286=len(obs),plant188=len(plants),B28=2,entries187=5,axis186=len(axis),context186=len(bg),plants186=len(positions),profiles186=len(can),error186=max(pe),tiles185=7,plant185=sum(len(o.data.vertices)for o in folders),hall129detail=len(host),root_tips=len(buried),min_burial=min(buried),court_bases=checks,gate_count=len(gaps),min_opening_m=min(gaps),rails=rails,min_insertion_m=float(min(insertion)),support_delta_max_m=max(footerr),effective_slots=len(matched),green_diffuse_variants=len(set(matched)),r183_populations=len(families),r183_templates=sum(len(c.objects)for c in families),r183_eligible_faces=len(h.data.polygons),herb_exclusion=7841,step_treads=len(seats),new_plants=len(keep),new_placement_max_m=error,new_road_top_faces=panel_face_count,environment_objects=len(ct),file=p.relative_to(ROOT).as_posix(),sha256=sha(p),passed=True,relocated=len(bases),resampled_tips=len(tips),libraries=len(links),missing=missing,unpacked=pics,h0=s['h0_display_m'],objects=len(s.objects),sets=packs,material_count=sum(mats.values()),mapped_by_code={k:len(v)for k,v in scans.items()},interiors=sorted(rooms),regional=expected,root_count=len(unique),root_max_error_m=max(controls),soffit_checks_mm=bearings,stones=stones,west_triangles=active_west,track_objects_visible=sum(o.name.startswith('YD.')and not o.hide_render for o in s.objects),assembly_offset_check='original V01 / EGM2008 display only')
 print('passed',i,len(scans),len(unique),len(expected),active_west,flush=True)
 return result
if __name__=='__main__':
 a=sys.argv[sys.argv.index('--')+1:]if '--' in sys.argv else ['0']
 for v in a:
    if v=='--out':break
    r=run(int(v))
    if '--out' in a:
        d=Path(a[a.index('--out')+1]);d.mkdir(exist_ok=True,parents=True)
        (d/(v+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')

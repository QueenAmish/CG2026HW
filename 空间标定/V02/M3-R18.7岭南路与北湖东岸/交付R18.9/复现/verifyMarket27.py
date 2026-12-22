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

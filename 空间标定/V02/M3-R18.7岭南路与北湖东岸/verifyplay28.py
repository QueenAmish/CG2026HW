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

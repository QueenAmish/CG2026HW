from axis24 import *
def install():
 s=(DELIVERY/'独立复核.py').read_text('utf8').replace('*R18.5.blend','*R18.6.blend')
 target=OUT24/'复核/中轴步行'
 target.mkdir(exist_ok=True,parents=True)
 for p in CHECK24.iterdir():
    if p.suffix in ('.gz','.json'):shutil.copyfile(p,target/p.name)
 shutil.copyfile(WD24/'vegetation.npz',target/'种植核对.npz')
 s=s.replace("'R18_Road':336,'R18_Grove':51","'R18_Road':348,'R18_Grove':66")
 s=s.replace(" result=dict(revision='R18.5',",''' assert s['r186_edition']=='R18.6'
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
 result=dict(revision='R18.6',axis186=len(axis),context186=len(bg),plants186=len(positions),profiles186=len(can),error186=max(pe),''')
 s=s.replace("    o=fby[z['key']];assert len(o.data.polygons)==z['tops']+z['returns']", """    o=fby[z['key']]
    if z['key']=='R182/FLAGS/paths/0382':
        delta=rd(QA/'中轴步行/松园路交口.json')
        assert o['top_count']==delta['tops'] and len(o.data.polygons)==delta['tops']+delta['walls']
    else:assert len(o.data.polygons)==z['tops']+z['returns']""")
 s=s.replace('assert n==909462,n',"assert n==909462+delta['tops']-delta['original'],n")
 assert "revision='R18.6'"in s
 (OUT24/'独立复核.py').write_text(s,'utf8')
if __name__=='__main__':install()

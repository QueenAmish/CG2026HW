"""Audit the reopened mesh, grade references, navigable surfaces and film shot clearances separately."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect536 import *
def public(d,ref):
    ground=index([get_mesh(ref)])
    with gzip.open(PATH/'贴脚与阶底.json.gz','rt',encoding='utf8')as f:data=json.load(f)
    rim=index([d['site.nosing']])
    rows=[];gate={};safe=[]
    for j,side in enumerate(data['toes']):
        e=[];z1=[]
        for a,b in zip(side,side[1:]):
            x,y,z,u,v,w=np.mean([a,b],axis=0)
            if abs(x if j%2==0 else y)<(0.,1.21,3.13,1.125)[j]:continue
            pt=(.526*x+.474*u,.526*y+.474*v)
            earth=down(ground,*pt,20.,5.);z1.append(earth)
            e.append(down(rim,*pt,20.,5.)-earth)
        rows.append(dict(side='SENW'[j],paired=len(e),delta=interval(e),ground=interval(z1)))
    for key,steps in data['steps'].items():
        stair=index([d['steps.'+key]]);dz=[]
        for step in steps:
            values=np.asarray(step['bottom']);a=values.mean((0,1))
            for p in values.reshape(-1,3):
                x,y,z=p*.999+a*.001
                dz.append(up(stair,x,y,15.,5.)-down(ground,x,y,20.,6.))
        gate[key]=dict(stations=len(dz),base_minus_grade=interval(dz))
    for name in [contact]+contact['other_entrances']:
        pts=local([name['road'],*name['turns'],name['axis']])
        vector=pts[-1]-pts[0];side=np.array([-vector[1],vector[0],0.]);side/=np.linalg.norm(side)
        cross=[]
        for width in [-.5,0.,.5]:
            trace=[]
            for p,q in zip(pts,pts[1:]):
                for c in np.linspace(p,q,1+math.ceil(math.dist(p,q)/.093)):
                    x,y,z=c+width*name['stair_width_m']*side
                    trace.append(down(ground,x,y,z+.42,1.5))
            cross.append(dict(count=len(trace),max_dz=float(max(abs(np.diff(trace)))),range=interval(trace)))
        safe.append(dict(door=name['entry'],roadworld=name['road'],threshold=name['threshold'],cross=cross))
    # A local display clip must leave no original public surface in the basement.
    intrusions=0;in_count=0
    for x in np.linspace(-25.923,25.923,233):
        for y in np.linspace(-7.771,7.771,71):
            if ground.ray_cast((x,y,19),(0,0,-1),4.)[0]is not None:intrusions+=1
            in_count+=1
    return dict(wall=rows,entries=gate,approach=safe,basement_public_surface_hits=intrusions,interior_probes=in_count)
def paths(d,o,body):
    support=index([d[k]for k in d if o[k]['walk_role']in ('support','both')])
    results={};flags=[]
    for row in meta['paths']:
        pp=local(row['points']);w=row['clearance_m'];counts=0
        clear=[];rises=[];crit=None;lo=100.
        for a,b in zip(pp,pp[1:]):
            delta=b-a;sid=np.array([-delta[1],delta[0],0.]);length=np.linalg.norm(sid)
            if length<.001:continue
            sid*=w/length
            for sign in (-1,0,1):
                prev=None
                for pos in np.linspace(a,b,1+math.ceil(float(np.linalg.norm(delta))/.063)):
                    x,y,expected=pos+sid*sign
                    z=down(support,x,y,expected+.228,.506)
                    if prev is not None:rises.append(abs(z-prev))
                    prev=z
                    hit=body.ray_cast((x,y,z+.029),(0.,0.,1.),7.)
                    h=hit[0].z-z if hit[0] is not None else 7.029
                    if h<lo:lo=h;crit=[x,y,z]
                    clear.append(h);counts+=1
                    if h<1.935 or abs(z-expected)>.185:
                        if len(flags)<50:flags.append([row['id'],x,y,z,h,expected])
        results[row['id']]=dict(level=row['level'],count=counts,min_clear_m=min(clear),largest_riser_m=max(rises),
             critical_local=crit,max_station_delta_m=max(abs(down(support,x,y,z+.07,.23)-z) for x,y,z in pp))
    print('walk',sum(k['count']for k in results.values()),min(k['min_clear_m']for k in results.values()),'flags',flags[:5],flush=True)
    return results,flags
def roof_test(d):
    above=index([m for k,m in d.items()if k.startswith(('cover.','vent.','south.stair.gable','clerestory.','dormer.','joint.hips'))])
    missed=[];n=0
    for x in np.linspace(-26.331,26.331,497):
        for y in np.linspace(-8.174,8.174,157):
            if above.ray_cast((x,y,26.),(0.,0.,1.),13.)[0]is None:missed.append([x,y])
            n+=1
    print('roof probes',n,'misses',len(missed),missed[:3],flush=True)
    return dict(count=n,misses=missed)
def camera(d,body):
    rig=read('宣传片机位与对焦.json')
    traces={}
    for scene in rig['shots']:
        trace=[];prev=None;flags=[]
        for k in scene['frames']:
            eye=local(k['eye']);look=local(k['aim']);focus=local(k['focus'])
            delta=look-eye;delta/=np.linalg.norm(delta)
            clearance=body.find_nearest(eye)[3]
            hit=body.ray_cast(eye,delta,80.)
            if clearance<.035:flags.append([k['frame'],'eye proximity',float(clearance)])
            if prev is not None and body.ray_cast(prev,eye-prev,math.dist(prev,eye))[0]is not None:flags.append([k['frame'],'track intersects geometry'])
            prev=eye
            trace.append([k['frame'],clearance,None if hit[0]is None else hit[3],np.linalg.norm(focus-eye)])
        traces[scene['id']]=dict(min_clearance_m=min(p[1] for p in trace),samples=len(trace),track_flags=flags,first_central_hit_m=trace[0][2],frames=trace)
    print('shots',[(k,v['min_clearance_m'],v['first_central_hit_m'],len(v['track_flags']))for k,v in traces.items()],flush=True)
    return traces
def apertures(d):
    reg=meta['openings'];trees={};probes=[];errors=[]
    for opening in reg:
        key=opening['wall'];t=opening['thickness'];s=opening['face'];u=opening['plane'];x=opening['center']
        if key not in trees:trees[key]=index([d[key]])
        z=opening['sill']+.233 if opening['kind']=='door'else (opening['sill']+opening['top'])*.5
        a={'S':(0.,-1.,0.),'W':(-1.,0.,0.),'N':(0.,1.,0.),'E':(1.,0.,0.)}[s]
        origin=np.array([x,u,z]if s in ('N','S')else[u,x,z])
        ray=trees[key].ray_cast(origin-(t+.07)*np.array(a),a,t+.14)
        if ray[0]is not None:errors.append(opening['key'])
        if opening['kind']=='window':
            data=index([d['frame.'+opening['key']]])
            for dx in [-.181,0.,.181]:
                p=origin-np.array(a)*.211
                p[0 if s in ('N','S')else 1]+=dx
                px,py,_=p;h=opening['sill']
                top=down(trees[key],px,py,h+.044,.25)
                seat=up(data,px,py,h-.197,.28)
                probes.append(abs(top-seat))
    print('apertures',len(reg),errors,'stone bearing',max(probes),flush=True)
    return dict(registered=len(reg),blocked=errors,window_seat_count=len(probes),max_stone_bearing_error_m=max(probes))
def check():
    d,w=read_all('model.blend')
    objects={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
    adj=read('保存版构件接合.json');sit=read('细件落座检查.json');joints=read('细杆接头实测.json')
    assert adj['white_sha256']==sit['white_sha256']==joints['model_sha256']==w['sha256']
    near=read('西邻接边.json')
    ref=next(q for q in bpy.data.collections['536_public_reference'].all_objects if q.get('source_sha256'))
    ext=public(d,ref)
    shape=roof_test(d);windows=apertures(d)
    body=index([m for k,m in d.items()if objects[k]['role']not in ('masonry','roof_tile','site')])
    walk,flags=paths(d,objects,body)
    shots=camera(d,body)
    bounds=[min(float(m[0][:,i].min())for m in d.values())for i in range(3)]
    maximum=[max(float(m[0][:,i].max())for m in d.values())for i in range(3)]
    gates={k:v for k,v in adj['contacts'].items()if k.startswith('door.')}
    bad_doors={k:v for k,v in gates.items()if not v or any(not q.startswith('jamb.')for q in v)}
    fixtures={k:v for k,v in adj['contacts'].items()if objects[k].get('room_id') and any(a.startswith(('skin.','crosswall.','glass.','door.','vent.','loft.structure.'))for a in v)}
    counts={g:len(bpy.data.collections[g].all_objects)for g in meta['assembly']['groups']}
    tile_count=sum(o.get('runs',0)for o in objects.values())
    del d,objects,body,ref
    scene,library=read_all('scene.blend')
    assert library['mesh_digest']==w['mesh_digest']and not library['external_files']
    del scene
    parent=PATH.parents[2]if PATH.name=='檐口实修'else PATH.parent
    neighbour=parent/'000014_南校园建筑 014'/'scene.blend'
    if neighbour.is_file():
        bpy.ops.wm.open_mainfile(filepath=str(neighbour),load_ui=False);bpy.context.view_layer.update()
        xmax=-1.e3
        for o in bpy.data.collections['R172_Out_000014'].all_objects:
            if o.type=='MESH':xmax=max(xmax,float(get_mesh(o)[0][:,0].max()))
        near.update(reopened_sha256=digest(neighbour),eastmost_measured=xmax,min_projected_separation_m=bounds[0]-xmax)
        assert bounds[0]-xmax>1.
    passed=dict(walls=max(max(abs(k)for k in p['delta'])for p in ext['wall'])<.03,steps=max(max(abs(k)for k in p['base_minus_grade'])for p in ext['entries'].values())<.03,
        indoor_grade=not ext['basement_public_surface_hits'],pitch=not shape['misses'],walk=not flags,door_leaves=not bad_doors,openings=not windows['blocked'],
        sills=windows['max_stone_bearing_error_m']<.001,shots=all(not q['track_flags']for q in shots.values()),
        fixtures=not fixtures,body=not any(adj[k]for k in ('boundary_edge_alerts','inverted_volume_alerts','unconnected_to_structure')),
        small_members=not sit['detached'],joint_contacts=not joints['alerts'])
    out=dict(white=w,scene=library,world_local_origin=meta['origin'],groups=counts,first_last=[bounds,maximum],ground=ext,neighbour=near,cameras=shots,
        paths=walk,walk_flags=flags,roof=shape,individual_tile_runs=tile_count,door_leaves=len(gates),unexpected_contacts=bad_doors,
        fixtures_at_walls=fixtures,openings=windows,tests=passed,scope='禁脚本重开 R17.1 活动地表与同坐标模型。测得值均属工程显示，后续总装接合另核。')
    report('保存版独立自检.json',out)
    print('results',passed,fixtures,flush=True)
    assert all(passed.values())
if __name__=='__main__':check()

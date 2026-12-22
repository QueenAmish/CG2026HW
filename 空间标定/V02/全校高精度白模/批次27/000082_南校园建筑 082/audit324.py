"""Post-save verification. Uses only the identity/point register, contact files and actual saved meshes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from readback import *

def audit():
    assert digest('contacts_R172.json')=='d6e22a699c855d15f3285696af3c663141054cc91dcbcdce187ce446b313b6d6'
    assert digest('建筑台阶与檐线.geojson')=='6f3d1f557112b5df784f3e3b8e962eeee38e87edcfb67d19afa3e427914026ec'
    d,w=read_all('model.blend')
    from window324 import inspect as check_sills
    check_sills(d,w,'内窗台复查.json')
    seats=read('内窗台复查.json')
    assert seats['total_windows']==28 and not seats['visible_coincidence']and not seats['bearing_difference']
    o={q['component_id']:q for q in bpy.data.collections['Campus_Model'].all_objects}
    assert all(q['display_revision']==meta['display_revision'] for q in o.values())
    conn=read('保存版构件接合.json');dt=read('细件落座检查.json')
    assert conn['white_sha256']==dt['white_sha256']==w['sha256']
    assert not any([dt['detached'],conn['boundary_edge_alerts'],conn['inverted_volume_alerts'],conn['unconnected_to_structure']])
    adj=conn['contacts']
    refs=[q for q in bpy.data.collections['R171_original_context'].all_objects if q.type=='MESH']
    assert len(refs)==1 and refs[0]['source_sha256']==meta['ground_sha256']==contact['current_public_sha256']
    terrain=index([get_mesh(refs[0])])
    rim=index([d['bearing.toe']])
    supports=index([d[k]for k in d if o[k]['walk_role']in ('support','both')])
    body=index([d[k]for k in d if o[k]['role']not in ('masonry','roof_tile','site')])
    foot=index([d[k]for k in d if o[k]['role']=='floor' or o[k]['role']=='stair'])
    # Throughout the registered routes follow the actual elevations, including treads.
    routes={};issues=[]
    for row in meta['paths']:
        p=local(row['points']);w0=row['clearance_m']
        heights=[];rises=[];n=0;extrema=[];xy=[]
        for a,b in zip(p,p[1:]):
            direction=b-a;sw=np.array([-direction[1],direction[0],0.]);sw/=np.linalg.norm(sw)
            for strip in (-w0,0.,w0):
                previous=None
                for pt in np.linspace(a,b,1+math.ceil(float(np.linalg.norm(direction))/.047)):
                    x,y,z=pt+strip*sw
                    truez=down(supports,x,y,z+.238,.512)
                    if previous is not None:rises.append(abs(truez-previous))
                    previous=truez
                    xy.append([float(x),float(y),float(truez)])
                    if abs(truez-z)>.182:issues.append((row['id'],'support',xy[-1],float(z)))
                    hit=body.ray_cast((x,y,truez+.031),(0.,0.,1.),5.98)[0]
                    height=6.011 if hit is None else hit.z-truez
                    if height<1.961:issues.append((row['id'],'head',xy[-1],height))
                    heights.append(float(height));n+=1
        stations=[abs(down(supports,x,y,z+.08,.24)-z)for x,y,z in p]
        routes[row['id']]=dict(room=row['room_id'],stations=len(p),clearance_each_side_m=w0,
            foot_and_head_pairs=n,min_clear_height_m=round(min(heights),5),
            limiting_local=xy[int(np.argmin(heights))],maximum_step_m=round(max(rises),6),
            station_error_m=float(max(stations)))
    print('clearance flags',len(issues),issues[:5],flush=True)
    # Ground along each saved route, both sides of each entry and every edge of the twelve-sided plan.
    window=read('R17原位测录.json')
    assert digest(window['window_file'])==window['window_sha256']
    with gzip.open(PATH/window['window_file'],'rt',encoding='utf8')as src0:frame=json.load(src0)
    bases={};base=index([d[k]for k in ('main.plinth','west.plinth','link.plinth','service.plinth')])
    for i,edge in enumerate(frame['rim']):
        dz=[];depth=[];samples=[];reality=[]
        for j,(x,y,z,u,v,q) in enumerate(edge):
            a,bb=(x*.52+u*.48),(y*.52+v*.48)
            if j==0:a+=(edge[1][0]-x)*.028;bb+=(edge[1][1]-y)*.028
            if j==len(edge)-1:a+=(edge[-2][0]-x)*.028;bb+=(edge[-2][1]-y)*.028
            ground=down(terrain,a,bb,2.,4.)
            toe=down(rim,a,bb,1.,2.)
            dz.append(toe-ground)
            reality.append(down(terrain,x,y,2.,4.)-z)
            inward=np.array([x,y])-.17*np.array([u-x,v-y])
            if j==0:inward+=.024*(np.array(edge[1][:2])-[x,y])
            if j==len(edge)-1:inward+=.024*(np.array(edge[-2][:2])-[x,y])
            bottom=up(base,*inward,-1.,1.8)
            depth.append(ground-bottom)
            if j in (0,len(edge)//2,len(edge)-1):
                samples.append(dict(local_xy=[a,bb],ground_world_z=ground+orig[2],toe_world_z=toe+orig[2],foundation_base_z=bottom+orig[2]))
        bases[str(i)]=dict(samples=len(edge),terrain_reload_error_m=max(map(abs,reality)),toe_delta_m=interval(dz),min_embed_m=min(depth),sections=samples)
    print('ground',max(max(map(abs,t['toe_delta_m']))for t in bases.values()),min(t['min_embed_m']for t in bases.values()),flush=True)
    stairs={};public={}
    for name,grids in frame['step_grids'].items():
        tree=index([d[name]]);bear=[]
        for grid in grids:
            grid=np.array(grid)
            mid=(grid[0,0,:]+grid[-1,-1,:])/2
            for q in grid.reshape(-1,3):
                x,y,_=q*.9993+mid*.0007
                g=down(terrain,x,y,2.,4.)
                b=up(tree,x,y,-1.,2.)
                bear.append(b-g)
        stairs[name]=dict(samples=len(bear),bottom_minus_public_m=interval(bear))
    for page in contact['paths']:
        p=local(page['centreline_ground_xyz'])
        h=[down(terrain,x,y,2.,4.)for x,y,z in p]
        err=abs(p[:,2]-h)
        z0=local(page['outer_top_xyz']);x,y,z=z0
        side=1 if page['id']=='S'else -1
        diff=[];first=index([d[page['source_component']]])
        for offset in np.linspace(-page['end_width_m']*.5,page['end_width_m']*.5,13):
            diff.append(down(first,x+offset,y+.002*side,z+.1,.2)-down(terrain,x+offset,y-.002*side,1,2))
        public[page['id']]=dict(center_stations=len(p),xyz_start=page['start_xyz'],xyz_ground_at_foot=page['end_xyz'],
            xyz_threshold=page['threshold_xyz'],max_profile_error_m=float(max(err)),first_rise_across_width_m=interval(diff))
    # Interior and roof are considered separately. A ceiling must not hide a hole in the roof.
    footprint=read('建筑台阶与檐线.geojson')['features']
    roof=index([d[k]for k in d if o[k]['role']in ('roof','chimney','roof_ridge','flashing','eave','trim') or k.startswith('gable.')])
    sky=[];cover={};embed={}
    for shape in footprint:
        if shape['properties']['kind']!='main':continue
        pts=local([q+[0]for q in shape['geometry']['coordinates'][0]])[:,:2]
        x0,y0=pts.min(0);x1,y1=pts.max(0);sample=0;depth=[];label=shape['properties']['source_component']
        for x in np.linspace(x0+.018,x1-.018,1+math.ceil((x1-x0)/.068)):
            for y in np.linspace(y0+.018,y1-.018,1+math.ceil((y1-y0)/.068)):
                hit=roof.ray_cast((x,y,1.6),(0.,0.,1.),9.)
                if hit[0]is None:sky.append([label,float(x),float(y)])
                f=down(foot,x,y,.833,1.25);g=down(terrain,x,y,2.,4.)
                depth.append(f-g);sample+=1
        cover[label]=dict(stations=sample,clear_to_sky=sum(v[0]==label for v in sky),finish_above_grade_m=interval(depth))
    print('roof coverage',cover,'holes',sky[:5],flush=True)
    # Door aperture and pane checks, independent of the building generator.
    glass={};doors={};fixtures={}
    for key,(vv,ff) in d.items():
        if key.startswith('glass.'):
            a=key[6:];framekey='frame.'+a;wallkey='skin.'+a.rsplit('.',1)[0]
            mid=(vv.min(0)+vv.max(0))/2
            axis=int(np.argmin(vv.ptp(0) if hasattr(vv,'ptp') else np.ptp(vv,axis=0)))
            normal=np.eye(3)[axis]
            blocked=index([d[wallkey]]).ray_cast(mid-normal*.39,normal,.78)[0] is not None
            glass[a]=dict(wall=wallkey,clear_through_wall=not blocked,pane_touches_frame=framekey in adj[key])
        if key.startswith('leaf.'):
            jamb='jamb.'+key[5:].rsplit('.',1)[0]
            doors[key]=dict(jamb=jamb,attached=jamb in adj[key],unexpected_contacts=[k for k in adj[key]if k!=jamb])
        if o[key].get('room_id'):
            attach=adj[key]
            mount='ceiling'if key.endswith('pendant')else 'wall'if '.lamp.'in key or key.endswith('.clock')else 'floor'
            legs=[]
            if mount=='floor':
                legs=vv[vv[:,2]<vv[:,2].min()+.00018]
                dif=[abs(z-down(foot,x,y,z+.051,.12))for x,y,z in legs]
            fixtures[key]=dict(room_id=o[key]['room_id'],mount=mount,contacts=attach,foot_vertices=len(legs),
                max_foot_error_m=float(max(dif))if len(legs)else None)
    facts=dict(model=w,terrain_version_sha256=meta['ground_sha256'],placement_sha256=contact['placement_sha256'],
        source_key_files={k:digest(k)for k in ('model.json','evidence.json','contacts_R172.json','建筑台阶与檐线.geojson','保存版构件接合.json','细件落座检查.json')},
        routes=routes,route_flags=issues,perimeter=bases,stoops=stairs,approach=public,roof_cover=cover,sky_misses=sky,
        window_seats=dict(file='内窗台复查.json',probes=seats['probes'],visible_overlap=0,bearing_errors=0),
        fixtures=fixtures,doors=doors,windows=glass,tile_count=sum(q.get('tile_count',0)for q in o.values()),
        roles=dict(Counter(q['role']for q in o.values())),groups={n:len(bpy.data.collections[n].all_objects)for n in meta['assembly']['groups']},
        limit='仅对保存模型与 R17.1 原位公共三角面进行工程回读。接路在总装更新后还需主审核验。采样不能替代结构验算及现场测量。')
    del o,refs,d
    sd,ss=read_all('scene.blend')
    assert w['mesh_digest']==ss['mesh_digest'] and not ss['external_files']
    assert all(bpy.data.collections[n]['placement_sha256']==contact['placement_sha256']for n in meta['assembly']['groups'])
    facts['scene']=ss
    tests=dict(no_head_collisions=not issues,step_heights=max(t['maximum_step_m']for t in routes.values())<.19,
        routes_supported=max(t['station_error_m']for t in routes.values())<.03,
        all_base_toes=max(max(map(abs,t['toe_delta_m']))for t in bases.values())<.03,
        foundation=min(t['min_embed_m']for t in bases.values())>0,
        entry_contacts=max(max(map(abs,t['bottom_minus_public_m']))for t in stairs.values())<.03,
        approach_levels=max(t['max_profile_error_m']for t in public.values())<.03,
        solid_roofs=not sky,ground_below_all=min(t['finish_above_grade_m'][0] for t in cover.values())>0.,
        door_leaf_contacts=all(v['attached']and not v['unexpected_contacts']for v in doors.values()),
        glazing=all(v['clear_through_wall']and v['pane_touches_frame'] for v in glass.values()),
        furniture=max(t['max_foot_error_m']or 0. for t in fixtures.values())<.03)
    facts['tests']=tests
    print(tests,flush=True)
    report('保存版独立自检.json',facts)
    assert all(tests.values()),tests

if __name__=='__main__':audit()

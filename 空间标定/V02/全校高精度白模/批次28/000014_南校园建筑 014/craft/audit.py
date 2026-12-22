"""Standalone mesh, clearance, bearing and collection audit using only the saved files."""
import sys, math, json, hashlib, itertools
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from functools import lru_cache
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:]
root=next(here.parent.glob(f'{int(args[0]):06d}_*')) if here.name=='east-red' else here.parent
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def data(filename):
    return json.loads((root/filename).read_text(encoding='utf8'))
def vertices(o):
    pts=np.empty((len(o.data.vertices),3),dtype='f')
    o.data.vertices.foreach_get('co',pts.ravel())
    m=np.array(o.matrix_world,dtype='d')
    return pts@m[:3,:3].T+m[:3,3]
def fingerprint(objs):
    check={}
    for k,o in objs.items():
        if o.get('role')=='site':continue
        mesh=o.data;h=hashlib.sha256()
        h.update(np.round(vertices(o),5).tobytes())
        f=np.empty(len(mesh.loops),dtype='i');mesh.loops.foreach_get('vertex_index',f)
        h.update(f.tobytes())
        check[k]=h.hexdigest()
    return check
def bvh(names, owners=None):
    vs=[];fs=[]
    for key in names:
        obj=objects[key];i=len(vs)
        vs.extend(coords[key].tolist())
        mesh=obj.data
        tri=np.empty((len(mesh.loop_triangles),3),dtype='i')
        mesh.loop_triangles.foreach_get("vertices",tri.ravel())
        fs.extend((tri+i).tolist())
        if owners is not None:owners.extend([key]*len(tri))
    return BVHTree.FromPolygons(vs,fs,all_triangles=True)
@lru_cache(maxsize=None)
def specific(k):return bvh([k])
def touches(k,pts,tol=.002):
    lo,hi=bound[k];a,b=pts.min(0),pts.max(0)
    return np.all(np.minimum(hi,b)-np.maximum(lo,a)>tol)
def joints():
    tests=[]
    for k,o in objects.items():
        if 'joint_vertex_groups' not in o:continue
        p=coords[k];err=[];foot=[]
        for group in json.loads(o['joint_vertex_groups']):
            for i,n in group['bearings']:
                loc=p[i:i+n].mean(0)
                hit=support.ray_cast(loc+[0,0,.051],[0,0,-1],.185)[0]
                foot.append(abs(hit.z-loc[2]) if hit else 20.)
            for offset,j in group['stave_indices']:
                for r,tag in zip(group['lower_upper_rail_pairs'][j],(offset+8,offset)):
                    a=p[r:r+12].mean(0);b=p[r+12:r+24].mean(0)
                    u=p[tag:tag+8].mean(0);e=b-a
                    v=a+e*np.clip((u-a)@e/(e@e),0,1)
                    err.append(np.linalg.norm(v-u))
        tests.append(dict(component=k,post_count=len(foot),thin_ends=len(err),
                    max_axis_gap_m=max(err or [0]),max_post_to_step_m=max(foot or [0])))
    return tests

def inspect_routes():
    heights=[]
    for route in model['paths']:
        ah=[];err=[];bad=[];num=0;stations=route['points'];obstructions={}
        for ix,(p,q) in enumerate(zip(stations,stations[1:])):
            step=np.array(q)-p;span=np.linalg.norm(step[:2])
            if span<1.e-5:continue
            left=np.array([-step[1],step[0],0])/span
            for frac in np.linspace(0.,1.,int(math.ceil(span/.092))+1):
                for side in [0,.293,-.293]:
                    pos=p+step*frac+left*side;num+=1
                    hit=support.ray_cast(pos+[0,0,.148],[0,0,-1],.305)[0]
                    if hit is None:bad.append((ix,round(float(side),3)));continue
                    err.append(abs(hit[2]-pos[2]))
                    cap=alltree.ray_cast(hit+Vector((0,0,.12)),[0,0,1],4)
                    ah.append(float(cap[-1]+.12) if cap[0] else 4.12)
                    if cap[0] and ah[-1]<1.95:
                        k=owners[cap[2]]
                        loc=(np.array(cap[0][:2])-scope['center'])@np.array(scope['basis']).T
                        obstructions.setdefault(k, [ix,round(float(side),4),[*loc,cap[0].z]])
        if obstructions:print(route['id'],obstructions,flush=True)
        heights.append(dict(id=route['id'],vertical_tests=num,headroom_m=min(ah or [-1]),
            max_ramp_to_step_delta_m=max(err or [0.]),missing_support=bad[:8]))
    return heights
def site_bearings():
    edges=scope['world_walls']['coordinates'][0]
    zone=bvh([k for k,o in objects.items() if o['role']=='site'])
    walls=bvh([k for k,o in objects.items() if o['role']=='wall' or k in ('foot.special','sole.L1','sole.B1')])
    base=scope['edge_minmax_m'][1]+.6
    perimeter=[];samples=0
    for a,b in zip(edges,edges[1:]):
        u,v=np.array(a),np.array(b);e=v-u;length=np.linalg.norm(e)
        out=np.array([e[1],-e[0]])/length
        measures=[]
        for f in np.linspace(.002,.998,1+math.ceil(length/.116)):
            xy=u+e*f+out*.018
            surface=zone.ray_cast([*xy,base],[0,0,-1],10)[0];assert surface
            # The centerline of a solid foundation must intersect the wall within the first .15 m.
            ray=walls.ray_cast(surface+Vector((0,0,.011)),[*(-out),0],.15)
            measures.append(float(ray[3]) if ray[0] else 1.0)
            if not ray[0]:
                print('foot gap',len(perimeter),f,(*(np.array(surface[:2])-scope['center'])@np.array(scope['basis']).T,surface.z))
        samples+=len(measures)
        perimeter.append(dict(samples=len(measures),wall_surface_gap=max(measures)))
    low=[]
    for k,o in objects.items():
        if o['role']!='vent' and not (o['role']=='window' and k.startswith('basement.')):continue
        v=coords[k]
        result=[]
        for pt in v[v[:,2]<v[:,2].min()+.016]:
            h=zone.ray_cast([pt[0],pt[1],base],[0,0,-1],10)[0]
            if h:result.append(pt[2]-h[2])
        low.append((k,min(result or [-22.])))
    stair=[];contact=0
    for k,o in objects.items():
        if o['role']!='stair' or o.get('library_scope')!='out' or k=='entry.round_stones':continue
        pts=coords[k]
        unique={}
        for pt in pts:
            xy=tuple(np.round(pt[:2],5))
            if xy not in unique or unique[xy][2]>pt[2]:unique[xy]=pt
        values=[]
        for pt in unique.values():
            surface=zone.ray_cast([pt[0],pt[1],base],[0,0,-1],10)[0]
            if surface is None:continue
            # Exclude projecting tread noses using downward-facing solid feet.
            if pt[2]-surface.z<=.027:values.append(pt[2]-surface.z)
        stair.append(dict(component=k,contacts=len(values),embedment_bound_m=max(np.abs(values),default=30.)))
        contact+=len(values)
    return dict(perimeter=perimeter,vent_clearances=low,entry=stair,entry_foot_stations=contact)
def clash():
    ff=[k for k,o in objects.items() if o['role'] in ['furniture','equipment']]
    hard=[k for k,o in objects.items() if o['role'] in ['door_leaf','partition','wall','railing','casement','stair']]
    overlap=[];n=0;contacts=[]
    def offset_to_wall(k,t):
        # Compare also in the actual wall axes, retaining all polygons spanning the fixture height.
        # Skirtings beyond that height do not set the support plane of wall-mounted items.
        mesh=objects[t].data;mat=np.array(objects[t].matrix_world,dtype='d')
        a,b=bound[k]
        indices=[]
        for poly in mesh.polygons:
            pts=coords[t][list(poly.vertices)]
            if pts[:,2].max()>=a[2]-.0001 and pts[:,2].min()<=b[2]+.0001:
                indices.extend(poly.vertices)
        if not indices:return None
        full=coords[t][indices]@mat[:3,:3]
        other=coords[k]@mat[:3,:3]
        return float(np.min(np.minimum(other.max(0),full.max(0))-np.maximum(other.min(0),full.min(0))))
    for k,t in itertools.chain(itertools.combinations(ff,2),itertools.product(ff,hard)):
        if not touches(t,coords[k],tol=.0035):continue
        n+=1
        pairs=specific(k).overlap(specific(t))
        if pairs:
            # A wall-mounted rear bracket can touch the structural plane of either
            # the plaster divider or the masonry wall, to 40 micrometres in wall axes.
            depth=offset_to_wall(k,t) if objects[t]['role'] in {'partition','wall'} else None
            if depth is not None and abs(depth)<.00004:
                contacts.append([k,t,depth]);continue
            overlap.append([k,t,len(pairs),depth])
    # Sweep the real opened leaf, handles included. Hinges are at the recorded jamb axes.
    door=[];sweeps=0
    for k,obj in objects.items():
        if obj.get('role')!='door_leaf':continue
        pts=coords[k];pivot=np.array(obj['swivel_point_xyz'],dtype='d');faces=[list(p.vertices) for p in obj.data.polygons]
        for az in np.linspace(0.,obj['sweep_to_closed'],19):
            s,c=math.sin(az),math.cos(az);matrix=np.array([[c,s,0],[-s,c,0],[0,0,1]])
            shifted=(pts-pivot)@matrix+pivot
            swept=None;sweeps+=1
            for t in ff+[t0 for t0 in hard if t0!=k and objects[t0]['role']!='door_leaf']:
                if not touches(t,shifted):continue
                if not swept:swept=BVHTree.FromPolygons(shifted.tolist(),faces)
                if swept.overlap(specific(t)):
                    door.append([k,t,round(math.degrees(az),2)])
    return dict(fixture_pairs=n,actual_intersections=overlap,flush_mounted_contacts=contacts,door_sweep_stations=sweeps,swing_hits=door)
def through_walls():
    structure=bvh([k for k,o in objects.items() if o['role'] in ['wall','brick','plinth','partition','return','pier']])
    openings=0;hits=[]
    for item in model['openings']:
        alpha=item['axis_rad'];start=Vector(item['center'])
        u=Vector((math.cos(alpha),math.sin(alpha)));v=u@Vector((1.,0.))
        wall=math.atan2(*scope['basis'][0][::-1])+alpha
        normal=Vector((-math.sin(wall),math.cos(wall),0))
        axis=Vector((math.cos(wall),math.sin(wall),0))
        if item['kind']=='door':start.z+=1.25
        for dx in (-.28,0,.28):
            openings+=1
            origin=start+axis*(dx*item['width'])-normal*.53
            hit=structure.ray_cast(origin,normal,1.06)[0]
            if hit:hits.append([item['id'],dx])
    return dict(traces=openings,wall_hits=hits)
def measure():
    global objects,coords,bound,support,alltree,scope,model,owners
    scope=data('R17原位设计.json');model=data('model.json')
    bpy.ops.wm.open_mainfile(filepath=str(root/'model.blend'),load_ui=False)
    bpy.context.view_layer.update()
    objects={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
    coords={k:vertices(o) for k,o in objects.items()}
    bound={k:(p.min(0),p.max(0)) for k,p in coords.items()}
    support=bvh([k for k,o in objects.items() if o.get('walk_role') in {'support','both'}])
    owners=[]
    alltree=bvh(list(objects),owners)
    checks=fingerprint(objects)
    report=dict(sha256=digest(root/'model.blend'),scene_sha256=digest(root/'scene.blend'),
                geometry_sha256=hashlib.sha256(json.dumps(checks,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                geometry_method='Sorted (component_id, SHA256(world float64 xyz rounded to 5 places || polygon loop vertex indices int32)) JSON; excludes site. Equality also checked per object.',
                scope='Reopened mesh geometry in V01 metres. No scripts enabled. Headroom limit of probe 4.12 m. Wall opening probes ignore frames and hinged leaves.',
                joints=joints(),routes=inspect_routes(),connections=site_bearings(),clear=clash(),holes=through_walls())
    print('geometry',len(objects),'clearance',json.dumps(report['clear'])[:1300],
          'holes',report['holes'],'lowest stair support',max(q['max_post_to_step_m'] for q in report['joints']),
          'route failures',[(i['id'],i['headroom_m'],i['missing_support'][:2]) for i in report['routes'] if i['headroom_m']<1.95 or i['missing_support']],
          'walls',report['connections']['perimeter'],'low vent',min((q[1] for q in report['connections']['vent_clearances']),default=0),flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(root/'scene.blend'),load_ui=False);bpy.context.view_layer.update()
    groups=[bpy.data.collections[f'R172_{k}_'+scope['code']] for k in ('Out','In')]
    objs={o['component_id']:o for g in groups for o in g.all_objects}
    clean=not bpy.data.libraries and all(o.type=='MESH' and o['role']!='site' for o in bpy.context.scene.objects)
    mesh2=fingerprint(objs)
    report['import']=dict(counts={g.name:len(g.all_objects) for g in groups},clean=clean,
        local_pbr=all(m.use_nodes and m.library is None for o in objs.values() for m in o.data.materials),
        geometry_exact=checks==mesh2,meshes=len(objs),vertices=sum(len(o.data.vertices)for o in objs.values()))
    print('library',report['import'])
    report['passed']=bool(clean and report['import']['local_pbr'] and checks==mesh2 and not report['holes']['wall_hits']
          and not report['clear']['actual_intersections'] and not report['clear']['swing_hits']
          and all(q['headroom_m']>=1.95 and not q['missing_support'] for q in report['routes'])
          and all(q['max_post_to_step_m']<.004 and q['max_axis_gap_m']<.003 for q in report['joints'])
          and all(q['wall_surface_gap']<.027 for q in report['connections']['perimeter'])
          and all(q['contacts']>=4 and q['embedment_bound_m']<.026 for q in report['connections']['entry'])
          and all(t>0 for k,t in report['connections']['vent_clearances']))
    print('pass',report['passed'])
    if '--test' not in args:
        (root/'保存实网专项复核.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    if not report['passed']:raise ValueError('Unresolved mesh checks')
if __name__=='__main__':measure()

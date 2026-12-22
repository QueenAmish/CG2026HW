"""Independent saved mesh checks for 338. No generation code or analytic centreline imported."""
from pathlib import Path
import sys,json,math,hashlib,collections
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import audit as a
R=a.root
bpy.ops.wm.open_mainfile(filepath=str(R/'model.blend'),load_ui=False)
bpy.context.view_layer.update()
objects={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
def topology(o):
    """Extract disjoint solids solely from the actual shared mesh indices."""
    coords=a.vertices(o)
    comp=np.arange(len(coords))
    def leader(k):
        while comp[k]!=k:k=comp[k]
        return int(k)
    edges=np.empty((len(o.data.edges),2),dtype='i');o.data.edges.foreach_get('vertices',edges.ravel())
    for u,v in edges:
        i=leader(int(u));j=leader(int(v))
        comp[max(i,j)]=min(i,j)
    grouped=collections.defaultdict(list)
    for poly in o.data.polygons:
        vs=tuple(poly.vertices);grouped[leader(vs[0])].append(vs)
    solids={}
    for lo,faces in grouped.items():
        idx=sorted(set(k for face in faces for k in face));first=min(idx)
        assert first==lo and len(idx)==max(idx)-lo+1
        vv=coords[idx]
        ff=[tuple(t-lo for t in face) for face in faces]
        solids[lo]=(vv,ff)
    return coords,solids
def tree(vs,fs):return BVHTree.FromPolygons(vs.tolist(),fs)
def inside(t,p):
    q,n,_,dist=t.find_nearest(p)
    # Use an oblique ray rather than a plane-normal test on concave sweeps.
    hit,n2,*_=t.ray_cast(p,(.621,-.727,.298))
    if hit is None or n2.dot((.621,-.727,.298))<=0:return -dist
    return dist
def mid(v):return v.mean(0)
def contact(t,pts):
    return min(inside(t,q) for q in pts)
def tube_metrics(v,faces,rec):
    # Every edge has two oppositely directed incidences. Interior disks would add
    # incidences or split the mesh into multiple shells.
    n=rec['n'];count=rec['count']
    assert len(v)==count*n
    incident=collections.Counter((s,t) for f in faces for s,t in zip(f,f[1:]+f[:1]))
    closed=all(k==1 and incident[(t,s)]==1 for (s,t),k in incident.items())
    rings=v.reshape(count,n,3);centres=rings.mean(1);unit=rings-centres[:,None,:]
    area=np.cross(unit,np.roll(unit,-1,axis=1)).sum(1)*.5
    norms=np.linalg.norm(area,axis=1);normals=area/norms[:,None]
    dev=abs((unit*normals[:,None,:]).sum(2)).max()
    rad=np.linalg.norm(unit,axis=2)
    d=np.diff(centres,axis=0)
    advances=(d*normals[:-1]).sum(1)
    max_angle=np.degrees(np.arccos(np.clip((normals[:-1]*normals[1:]).sum(1),-1,1))).max()
    assert closed and advances.min()>.000003 and norms.min()>1.e-7 and max_angle<4.3,(rec,max_angle,advances.min())
    return dict(axis_step_min=advances.min(),max_angle_deg=max_angle,planarity=dev,min_radius=rad.min(),max_radius=rad.max(),
               rings=count,closed=closed,shell_count=1)
def check():
    results=dict(model_sha256=a.digest(R/'model.blend'),scene_sha256=a.digest(R/'scene.blend'))
    tests=[];micro=[];posts=[];staves=[];joins=[];endings=[];susp=[];truss=[]
    grips=[];tenon=[];platform_seats=[]
    rows={}
    for key,o in objects.items():
        if not ('sweep_indices_json' in o or 'joint_vertex_groups' in o or key.startswith('gallery.truss.')):continue
        coords,solids=topology(o)
        rows[key]=(coords,solids)
        for rec in json.loads(o.get('sweep_indices_json','[]')):
            name=rec['name'];idx=rec['first'];v,f=solids[idx]
            detail=tube_metrics(v,f,rec);tests.append(detail)
            if name.startswith('mic.'):
                stock=solids[rec['base']]
                insertion=contact(tree(*stock),v[:rec['n']])
                rings=v.reshape(rec['count'],rec['n'],3)
                c=rings.mean(1);sag=[]
                for i0,i1 in rec['arcs']:
                    # Distances from a circle least-squares fit in the actual bend plane.
                    xyz=c[i0:i1+1];origin=xyz.mean(0)
                    _,_,frame=np.linalg.svd(xyz-origin,full_matrices=False)
                    pts=(xyz-origin)@frame[:2].T
                    coeff=np.linalg.lstsq(np.c_[pts*2,np.ones(len(pts))],(pts**2).sum(1),rcond=None)[0]
                    rr=np.linalg.norm(pts-coeff[:2],axis=1)
                    sag.append([float(rr.mean()),float(np.ptp(rr))])
                assert len(sag)==2 and abs(sag[0][0]-.099)<.00015 and abs(sag[1][0]-.118)<.0002
                micro.append(dict(id=name,**detail,embedded_cap_m=insertion,arc_radii_and_spread_m=sag,
                       total_length_m=np.linalg.norm(np.diff(c,axis=0),axis=1).sum(),base_z=float(stock[0][:,2].min())))
            if name.startswith('grip.'):grips.append(tree(v,f))
            if name.startswith('landing_post.'):
                posts.append(v[16:32]);platform_seats.append(v[:16])
            if name=='suspension' or name=='pendant.stem' or name.startswith('lamp.branch.'):
                # Both ring ends must be fully inside other solids of the same equipment.
                for end in [v[:rec['n']],v[-rec['n']:]]:
                    q=mid(end);depths=[]
                    for j,(w,ff) in solids.items():
                        if j==idx or np.any(w.min(0)>q) or np.any(w.max(0)<q):continue
                        depths.append(contact(tree(w,ff),end))
                    susp.append(dict(key=key,name=name,engagement=max(depths or [-1.])))
        for g in json.loads(o.get('joint_vertex_groups','[]')):
            for off,n in g['bearings']:
                vv=solids[off+2*n][0]
                posts.append(vv[len(vv)//2:])
            for ptr,j in g['stave_indices']:
                for off,ix in zip([ptr+8,ptr],g['lower_upper_rail_pairs'][j]):
                    staves.append(contact(tree(*solids[ix]),coords[off:off+8]))
            for j,pair in enumerate(g['lower_upper_rail_pairs']):
                for k,ix in enumerate(pair):
                    for side in [0,1]:
                        socket=g['cross_sockets'][2*(j+side)+k]
                        joins.append(contact(tree(*solids[socket]),coords[ix+side*12:ix+(side+1)*12]))
        if key.startswith('gallery.truss.'):
            # Braces have two planar end sections perpendicular to the building height.
            frame=[(i,w,f) for i,(w,f) in solids.items() if len(w)==8]
            for i,v,ff in frame:
                if np.ptp(v[:,2])<.35 or np.ptp(v[:,2])>1.28:continue
                if abs(np.ptp(v[:,0]))<.125:continue
                if abs(v[:,2].min()-28.099)>.00004:continue
                for h0 in (v[:,2].min(),v[:,2].max()):
                    ring=v[abs(v[:,2]-h0)<.00002];point=ring.mean(0)
                    depths=[]
                    for k,w,faces in frame:
                        if i==k or np.any(point<w.min(0)) or np.any(point>w.max(0)):continue
                        depths.append(inside(tree(w,faces),point))
                    truss.append(max(depths or [-1]))
                    # Verify the four corners of every actual bearing tongue as well.
                    # A point has to lie inside the tie or chord material, not another brace.
                    assert len(ring)==4
                    for q in ring:
                        shell=[]
                        for k,w,faces in frame:
                            if i==k or np.any(q<w.min(0)) or np.any(q>w.max(0)):continue
                            if abs(w[:,2].min()-28.099)<.00004:continue
                            shell.append(inside(tree(w,faces),q))
                        tenon.append(max(shell or [-1.]))
    for end in posts:endings.append(max(contact(t,end) for t in grips))
    landing=objects['landing.B1']
    deck=tree(a.vertices(landing),[tuple(f.vertices) for f in landing.data.polygons])
    seat_errors=[]
    for ring in platform_seats:
        for q in ring:
            t=deck.ray_cast(q+[0,0,.027],(0,0,-1),.07)[0]
            seat_errors.append(abs(t.z-q[2]) if t else 1.)
    def stats(vals):
        return dict(n=len(vals),minimum=min(vals or [-1]),maximum=max(vals or [-1]),
                    bad=sum(v<=.00004 for v in vals))
    results.update(method='Real world face indices, two directed edge incidences, ring area, coplanarity, forward advance and actual end-ring containment margins in saved adjacent shells. Lengths in m.',
        closed_sweeps=len(tests),section_count=sum(t['rings'] for t in tests),worst_planarity=max(t['planarity'] for t in tests),
        microphones=micro,post_to_grip=stats(endings),stave_to_crossbar=stats(staves),crossbar_to_socket=stats(joins),
        lamp_and_projector=stats([t['engagement'] for t in susp]),suspension_details=susp,
        brace_end_centers=stats(truss),brace_corners=stats(tenon),grips=len(grips),
        landing_foot_rim=dict(samples=len(seat_errors),maximum_error_m=max(seat_errors)))
    keys=['post_to_grip','stave_to_crossbar','crossbar_to_socket','lamp_and_projector','brace_end_centers','brace_corners']
    print('Tubes',len(tests),len(micro),micro[:1],len(grips),{k:results[k] for k in keys})
    results['passed']=bool(len(micro)==12 and all(i['embedded_cap_m']>.0108 for i in micro)
        and all(not results[k]['bad'] and results[k]['n'] for k in keys)
        and len(truss)==24 and len(tenon)==96 and len(seat_errors)==96 and max(seat_errors)<.002
        and len(staves)==312 and len(endings)==74 and len(joins)==240)
    print('failed',[(j,v) for j,v in enumerate(endings) if v<.00004], [q for q in susp if q['engagement']<=.00004][:10])
    (R/'细杆接合验收.json').write_text(json.dumps(results,ensure_ascii=False,indent=2,default=lambda v:v.item())+'\n',encoding='utf8')
    assert results['passed']
check()

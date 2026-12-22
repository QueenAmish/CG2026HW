"""Independent read-only audit of the two saved files, with no import of the construction routines."""
from pathlib import Path
import sys,os,json,math,gzip,hashlib,struct
sys.dont_write_bytecode=True
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter,defaultdict
PATH=Path(__file__).resolve().parent
def read(name):return json.loads((PATH/name).read_text('utf8'))
def digest(name):
    with open(PATH/name,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def report(name,x):(PATH/name).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8')
meta=read('model.json');src=read('campus_input.json');contact=read('contacts_R172.json')
ring=np.array(src['frozen_plan']['coordinates'][0][:4])
orig=np.array(meta['local_origin_world_xyz'])
e=ring[1]-ring[0];e=e/np.linalg.norm(e)
M=np.array([[e[0],e[1],0],[-e[1],e[0],0],[0,0,1.]])
def world(pts):return np.asarray(pts)@M+orig
def local(pts):return (np.asarray(pts)-orig)@M.T
def get_mesh(o):
    m=o.data;px=np.empty(len(m.vertices)*3,dtype='f');m.vertices.foreach_get('co',px)
    tr=np.array(o.matrix_world)
    verts=local(px.reshape(-1,3)@tr[:3,:3].T+tr[:3,3])
    ids=np.empty(len(m.loop_triangles)*3,dtype='i')
    m.loop_triangles.foreach_get('vertices',ids)
    return verts,ids.reshape(-1,3)
def read_all(fname):
    bpy.ops.wm.open_mainfile(filepath=str(PATH/fname),load_ui=False)
    bpy.context.view_layer.update()
    assert len(bpy.data.libraries)==0
    if fname=='scene.blend':
        assert sorted(bpy.data.collections.keys())==['R172_In_000050','R172_Out_000050']
        objs=list(bpy.context.scene.objects);assert not any(o.type!='MESH'for o in objs)
        assert bpy.data.objects['050.entry.letters'].hide_render
        assert all(not o.hide_render for o in objs if o.name!='050.entry.letters')
    else:objs=list(bpy.data.collections['Campus_Model'].all_objects)
    assert all(o.get('part_id')==src['part_id'] and o.get('geometry_revision')==src['geometry_revision']and o.get('entity_id')==src['entity_id']for o in objs)
    check=hashlib.sha256()
    data={}
    for o in sorted(objs,key=lambda o:o['component_id']):
        key=o['component_id']
        assert key not in data
        vv,faces=get_mesh(o)
        assert len(vv)>0 and len(faces)>0 and np.isfinite(vv).all()
        check.update(key.encode('utf8'));check.update(vv.tobytes());check.update(faces.tobytes())
        check.update(o['role'].encode('utf8'));check.update(o.get('room_id','').encode('utf8'))
        data[key]=(vv,faces)
    used={m for ob in objs for m in ob.data.materials}
    assert all(m.node_tree is not None and not m.library and not any(n.type=='TEX_IMAGE'for n in m.node_tree.nodes)for m in used)
    assert not any(o.modifiers for o in objs)
    stamp=dict(sha256=digest(fname),mesh_digest=check.hexdigest(),instances=len(objs),materials=len(used),external_files=list(bpy.utils.blend_paths(absolute=True,packed=False,local=False)),
               names=sorted(bpy.data.collections.keys()),triangles=sum(len(a[1])for a in data.values()),vertices=sum(len(a[0])for a in data.values()))
    print(fname,stamp,flush=True)
    return data,stamp
def index(meshes,eps=0.):
    v=[];f=[];j=0
    for verts,faces in meshes:
        v.append(verts);f.append(faces+j);j+=len(verts)
    assert f
    return BVHTree.FromPolygons(np.vstack(v).tolist(),np.vstack(f).tolist(),all_triangles=True,epsilon=eps)
def down(tree,x,y,z=1.,limit=4.):
    t=tree.ray_cast((x,y,z),(0.,0.,-1.),limit)[0]
    if t is None:raise ValueError(('downward miss',x,y,z,limit))
    return float(t[2])
def up(tree,x,y,z=-1.,limit=4.):
    t=tree.ray_cast((x,y,z),(0.,0.,1.),limit)[0]
    if t is None:raise ValueError(('upward miss',x,y,z,limit))
    return float(t[2])
def interval(t):return [float(min(t)),float(max(t))]
def fans(D):
    bboxes={k:(v.min(0),v.max(0))for k,(v,f)in D.items()}
    result=[]
    for key,(v,f)in D.items():
        if not key.startswith('ceiling.fan.'):continue
        high=v[v[:,2]>4.30];c=(high.min(0)+high.max(0))[:2]/2
        blade=v[np.linalg.norm(v[:,:2]-c,axis=1)>.15]
        radius=float(np.max(np.linalg.norm(blade[:,:2]-c,axis=1)))
        bottom,top=interval(blade[:,2])
        # Conservative bound, using each entire neighbouring object's world-oriented local box.
        # The swept cylinder includes the complete blade span at every yaw.
        distances=[];under=[]
        for other,(a,b)in bboxes.items():
            if other==key:continue
            dx=np.maximum(0.,np.maximum(a[:2]-c,c-b[:2]))
            hgap=max(0.,np.linalg.norm(dx)-radius);vgap=max(0.,a[2]-top,bottom-b[2])
            distances.append((math.hypot(hgap,vgap),other))
            if hgap<=0 and b[2]<bottom:under.append((b[2],other))
        minimum,k0=min(distances)
        assert minimum>.25 and bottom>3.1,(key,minimum,k0)
        # Physical stem contact with the ceiling is not counted as blade interference.
        z=up(index([D['L1.suspended.grid']]),*c,4.19)
        result.append(dict(id=key,radius_m=radius,blade_low_m=bottom,blade_high_m=top,
            below_to_nearest_obstruction_m=float(bottom-max(under)[0]),minimum_clearance_lower_bound_m=minimum,nearest_other=k0,
            stem_to_slab_m=float(z-v[:,2].max()),centre_world=world([*c,bottom]).tolist()))
        assert abs(z-v[:,2].max())<.004
    assert len(result)==8
    return result
def furniture(D,slab):
    seats=[];rows=Counter();feet=[];high=[]
    for k,(v,f)in D.items():
        if not k.startswith('chair.'):continue
        rows[k.split('.')[1]]+=1
        low=v[v[:,2]<.002]
        assert len(low)==16,(k,len(low))
        # Read each of the four rectangular footpads. Include the physical 4 mm terrazzo joints in the support discrepancy.
        offsets=[]
        for q in low.reshape(4,4,3):
            a,b,z=q.mean(0)
            offsets.append(float(z-down(slab,a,b,.06)))
        feet.extend(offsets);seats.append(k);high.append(float(v[:,2].max()))
    assert len(seats)==240 and len(rows)==12 and rows['01']==16 and all(rows[f'{j:02d}']==20 for j in range(2,9)) and all(rows[f'{j:02d}']==21 for j in range(9,13))
    assert max(np.abs(feet))<.006
    stage=index([D['stage.deck']])
    lectern=D['teaching.console'][0]
    m=lectern[lectern[:,2]<.301]
    feet2=[]
    for p in m.reshape(-1,4,3):
        x,y,z=p.mean(0);feet2.append(float(z-down(stage,x,y,.37)))
    assert max(np.abs(feet2))<.005
    return dict(count=len(seats),rows=dict(rows),state='inferred',footpads=len(feet),sole_minus_floor_m=interval(feet),
                seatback_height_m=interval(high),dais_lectern_support_m=interval(feet2))
def roof(D):
    qs=[m for k,m in D.items() if k.startswith('roof.bed.')]
    roof_bvh=index(qs)
    ages=[]
    for x in np.arange(-9.942,9.945,.0931):
        for y in np.arange(-11.174,11.177,.0943):
            top=down(roof_bvh,x,y,9,5.);base=up(roof_bvh,x,y,4.,4.4)
            ages.append(top-base)
    assert min(ages)>.16 and max(ages)<.18,interval(ages)
    obj=[o for o in bpy.context.scene.objects if o.get('role')=='roof_tile']
    count=sum((o['course_end']-o['course_start']+1)*o['tiles_in_course']for o in obj)
    crest=D['ridge.long'][0]
    ridge_top=max(crest[:,2])+orig[2]
    nz=D['roof.purlins'][0]
    # Geometric seat at the purlin top and two chord supports of every truss.
    supports=[]
    wall=index([D['fabric.W'],D['fabric.E']])
    for k in ['truss.%02d'%j for j in range(1,9)]:
        v=D[k][0]
        low=v[v[:,2]<4.521]
        for s in (-1,1):
            pt=low[(s*low[:,0])>8.89].mean(0)
            supports.append(float(pt[2]-down(wall,*pt[:2],4.57,.21)))
    assert max(np.abs(supports))<.001
    return dict(surface_rays=len(ages),bed_thickness_m=interval(ages),slope_panels=len(qs),courses_and_pans=count,
        truss_supports=len(supports),truss_seat_clearance_m=interval(supports),ridge_z_m=float(ridge_top),ridge_delta_to_frozen_m=float(ridge_top-src['display_roof_z_m']))

def openings(D):
    # Use the structural mesh alone for proof of rough apertures. Check every quarter of each opening.
    out=[]
    for side in 'NEWS':
        wall=index([D['fabric.'+side]])
        n=np.array(((1,0,0)if side=='W'else(-1,0,0)if side=='E'else(0,1,0)if side=='S'else(0,-1,0)),dtype=float)
        def incoming(p):
            org=p-n*.55
            return wall.ray_cast(org,n,1.0)[0]
        for k,(v,t)in D.items():
            if not k.startswith('sash.'+side)or not k.endswith('.lights'):continue
            c=v.mean(0);valid=0
            for p in v:
                if incoming(p)is None:valid+=1
            assert valid==len(v),(k,valid,len(v))
            out.append(dict(id=k,n_clear=len(v),state='inferred'))
    assert len(out)==18
    return out
def eye_trace(D):
    """All measured coordinates below come back from mesh transforms. No use of the placement module."""
    chairs=[];runs=defaultdict(list);rdata={}
    for k,(v,t) in D.items():
        if not k.startswith('chair.'):continue
        a,b=v.min(0),v.max(0)
        # Plan centre from desk edges. Feet are symmetric about the seating centre in X.
        x=float((b[0]+a[0])*.5);y=float(b[1]-.456)
        r,block,num=[int(i)for i in k.split('.')[1:]]
        ob=bpy.data.objects.get('050.'+k);origin=local(np.array(ob.matrix_world.translation))
        assert math.dist([x,y],origin[:2])<.003,(k,x,y,origin)
        x,y=map(float,origin[:2]);chairs.append((r,block,num,k,x,y))
        runs[r].append((a,b,x,y,block))
    observed=[]
    # Exclude only the actual screen/target itself. Include lectern, monitors, wings, fan blades and all fixed seating.
    visible={k:m for k,m in D.items()if not k.startswith(('roof','tiles.','gutter','truss','bond.','gable','bearing.','ridge.')) and k!='stage.screen'}
    participants=[k for k in visible]
    count=np.cumsum([len(visible[k][1])for k in participants])
    bvh=index(list(visible.values()))
    def cast(eye,target,limit=.006):
        direction=np.array(target)-eye;distance=np.linalg.norm(direction)
        pt,_,face,d=bvh.ray_cast(eye,direction/distance,distance-limit)
        return None if pt is None else participants[int(np.searchsorted(count,face,side='right'))]
    screen=D['stage.screen'][0]
    # White projection area is the forward rectangle, 3.558 m across.
    pixel=screen[(abs(abs(screen[:,0])-1.779)<.005)]
    screen_y=float(min(pixel[:,1]));Z0,Z1=interval(pixel[:,2])
    assert len(pixel)>0 and Z1-Z0>1.85
    tests=[(x,screen_y,z)for x in [-1.762,-.884,0.,.884,1.762]for z in [Z0+.04,.5*(Z1+Z0),Z1-.04]]
    movie=Counter();rows_hit=Counter()
    lens=D['teaching.projector'][0]
    near=lens[lens[:,1]>lens[:,1].max()-.002].mean(0);near[1]+=.009
    occlusion=[cast(near,np.array(t))for t in tests];print('projection',Counter(occlusion))
    aisle_witness=[]
    for r in sorted(runs):
        row=runs[r];yy=row[0][3]
        first=max(v[1][1]for v in row)
        back=min(v[0][1]for v in row)
        if r==1:front=float(D['stage.halfstep.+1'][0][:,1].min())
        else:front=min(v[0][1]for v in runs[r-1])
        cross=float(front-first);gap_c=.5*(front+first)
        # Physical lateral distances are inferred via the four actual bank edges and longitudinal midpoint lines.
        edges=[]
        for block in [1,2,3]:
            group=[q for q in row if q[4]==block]
            edges.append([float(min(v[0][0]for v in group)),float(max(v[1][0]for v in group))])
        tracks=[(-8.88+edges[0][0])*.5,.5*(edges[0][1]+edges[1][0]),.5*(edges[1][1]+edges[2][0]),.5*(edges[2][1]+8.88)]
        no_entry=[]
        for _,bank,no,k,x,y in sorted(q for q in chairs if q[0]==r):
            left=x-edges[bank-1][0];right=edges[bank-1][1]-x
            edge=min(left,right);ix=bank-1 if left<=right else bank;track=tracks[ix]
            run=abs(x-track)
            zeye=1.174
            eye=np.array([x,y-.021,zeye])
            failures=[(j,cast(eye,t))for j,t in enumerate(tests)]
            hits=[(j,item)for j,item in failures if item]
            for _,obj in hits:movie[obj]+=1
            if hits:rows_hit[r]+=1
            for h in [.076,.391,.682,.761,.845,1.293,1.795]:
                blocked=cast(np.array([x,gap_c,h]),np.array([track,gap_c,h]))
                if blocked:no_entry.append([k,h,blocked])
            observed.append(dict(id=k,row=r,block=bank,number=no,xyz=world([x,y,0]).round(5).tolist(),distance_to_aisle_edge_m=round(edge,5),
                 distance_to_aisle_center_m=round(run,5),aisle_index_west_to_east=ix+1,empty_row_exit_strip_y_m=round(gap_c,5),screen_visible_samples=15-len(hits),blocked_samples=hits,offaxis_deg=round(math.degrees(math.atan2(abs(x),screen_y-eye[1])),3),screen_height_angle_deg=round(math.degrees(math.atan2(Z1-zeye,math.hypot(screen_y-eye[1],x))),3)))
        aisle_witness.append(dict(row=r,seat_centers_y_m=round(yy,5),front_free_m=round(cross,5),bank_extents=edges,
            longitudinal_aisle_clear_m=[round(float(edges[j+1][0]-edges[j][1]),6)for j in [0,1]],exit_intersections=no_entry))
    report('240席逐座量读.json',dict(model_sha256=digest('model.blend'),display_revision=meta['display_revision'],reading='按每排实体写字板前缘到前一排椅背的横向空带及邻近侧边、纵道中心实读距离。眼高1.174 m，空厅幕布5×3采样，不包含真人遮挡与座位使用权限。',seat_records=observed,rows=aisle_witness,
        stage=dict(eye_height_m=1.174,screen_y_m=screen_y,screen_vertical_m=[Z0,Z1],image_test_points=tests,projection_origin=near.tolist(),projected_hits=occlusion),obstruction_by_row=dict(rows_hit)))
    stats=dict(seats=len(observed),exit_road_failures=sum(len(t['exit_intersections'])for t in aisle_witness),
        clearance_strip_min_m=min(t['front_free_m']for t in aisle_witness),front_clear_m=aisle_witness[0]['front_free_m'],
        row_gap_m=aisle_witness[5]['front_free_m'],to_aisle_edge_max_m=max(e['distance_to_aisle_edge_m']for e in observed),
        to_aisle_center_max_m=max(e['distance_to_aisle_center_m']for e in observed),
        first_row_obstructed_seats=rows_hit[1],all_rows_seats_with_obstruction=sum(rows_hit.values()),screen_obstructions=dict(movie),
        front_row_vision_samples=len(runs[1])*len(tests),projector_blockage=sum(x is not None for x in occlusion),front_max_offaxis_deg=max(t['offaxis_deg']for t in observed if t['row']==1),front_max_vertical_deg=max(t['screen_height_angle_deg']for t in observed if t['row']==1))
    print('seating',stats,flush=True)
    return stats

def relation(D):
    near=PATH.parents[2]/'M3-R17全校白模区环境提升/实景精修/装配/实网格/000043.blend'
    ref=read('R171.336.north.json')
    if near.is_file():
        assert digest(near)==ref['source_sha256']
        with bpy.data.libraries.load(str(near),link=False)as(src,got):got.collections=['R17_Out_000043']
        c=got.collections[0];bpy.context.scene.collection.children.link(c);bpy.context.view_layer.update()
        short=[]
        for ob in c.all_objects:
            if ob.type!='MESH':continue
            v,f=get_mesh(ob)
            keep=(v[f,1].max(1)>-15.25)&(v[f,0].max(1)>-12.)&(v[f,0].min(1)<12.)
            if keep.any():short.append((v,f[keep]))
        assert short
        method='R17_Out_000043'
    else:
        assert digest('R171.336.north.json.gz')==ref['sha256']
        with gzip.open(PATH/'R171.336.north.json.gz','rt')as f:d=json.load(f)
        u=local(d['vertices']);faces=[]
        for p in d['polys']:
            for j in range(2,len(p)):faces.append([p[0],p[j-1],p[j]])
        short=[(u,np.array(faces,dtype=int))];method='inspection_strip'
    neighbor=index(short)
    own=index([v for k,v in D.items()if k.startswith(('gallery.','south_','grip.S','fabric.S','roof.bed.S','tiles.S','gutter.S','eave.soffit.S'))])
    overlaps=neighbor.overlap(own)
    # From a line inside the strip, measure the real first intersection rather than a declared wall offset.
    def face(x,z):
        hit=neighbor.ray_cast((x,-12.46,z),(0,-1,0),3.)[0]
        # Missing panes on the extracted exterior are classified as void, never as a wall hit.
        return float(hit[1]) if hit is not None else None
    samples=[]
    for x in np.arange(-3.96,4.,.025):
        samples.append([round(float(x),4)]+[(round(face(x,z),5) if face(x,z)!=None else None)for z in [1.1,1.75,2.311,2.869,3.37,3.72]])
    flat=[p for p in samples if abs(p[0])<.85]
    wall=float(np.mean([p[1]for p in flat]))
    center=D['gallery.cover'][0]
    nose=float(np.min(center[:,1]))
    clear=[float(nose-face(x,3.871))for x in np.linspace(-1.428,1.428,39)]
    aperture=[p[0]for p in samples if p[3]is None or p[3]<wall-.047]
    left=min(x for x in aperture if abs(x)<1.46);right=max(x for x in aperture if abs(x)<1.46)
    def boundary(sign):
        inside=.991
        outside=1.089
        for i in range(16):
            mid=.5*(inside+outside);z=face(sign*mid,2.311)
            if z is None or z<wall-.047:inside=mid
            else:outside=mid
        return .5*sign*(inside+outside)
    left,right=boundary(-1),boundary(1)
    # In the registered model an existing window sits precisely on the link axis.
    heights=np.arange(1.45,4.241,.004)
    panes=[float(z)for z in heights if face(.164,z)is None or face(.164,z)<wall-.037]
    projecting=[float(z)for z in heights if face(.164,z) is not None and face(.164,z)>wall+.015]
    head=max(projecting);sill=min(projecting)
    cover_low=float(center[:,2].min())
    window_lines=[]
    for a in np.arange(left+.021,right-.006,.046):
        for h in np.arange(min(panes)+.011,max(panes)-.011,.079):
            hit=own.ray_cast((a,-13.806,h),(0,1,0),3.14)[0]
            if hit is not None:window_lines.append([float(a),float(h),list(hit)])
    shaft=D['gallery.columns'][0]
    high=shaft[(shaft[:,1]<-12.87)&(shaft[:,2]>1.81)&(shaft[:,2]<3.72)]
    extent=[float(high[high[:,0]<0,0].max()),float(high[high[:,0]>0,0].min())]
    rear_stop=float(D['gallery.rear_joint'][0][:,2].max())
    stats=dict(check_method=method,mesh_sha256=ref['source_sha256'],triangle_overlaps=len(overlaps),northern_wall_y=wall,
        upper_joint_gap_m=interval(clear),nose_y_m=nose,window_edges_x_m=[left,right],rear_post_inner_x=extent,
        horizontal_margins_to_window_m=[left-extent[0],extent[1]-right],sill_head_trim_above_floor=[sill,head],window_clear_z_m=interval(panes),
        cover_underside_m=cover_low,clearance_above_head_m=cover_low-head,clearance_below_sill_m=sill-rear_stop,screened_window_rays=len(window_lines),
        note='真实336北墙中轴窗已确认，四柱外移，后缘高于窗头。无改动或贯穿邻栋。')
    if overlaps:
        offs=np.cumsum([len(x[1])for x in short]);uses=[(k,x)for k,x in D.items()if k.startswith(('gallery.','south_','grip.S','fabric.S','roof.bed.S','tiles.S','gutter.S','eave.soffit.S'))]
        ends=np.cumsum([len(x[1])for k,x in uses])
        for m0,n0 in overlaps[:9]:
            q=int(np.searchsorted(offs,m0,side='right'));r=int(np.searchsorted(ends,n0,side='right'));name,me=uses[r]
            print('OVER',name,np.round(short[q][0][short[q][1][m0-(offs[q-1]if q else 0)]],3).tolist(),np.round(me[0][me[1][n0-(ends[r-1]if r else 0)]],3).tolist())
    stats['window_test_rays']=len(np.arange(left+.021,right-.006,.046))*len(np.arange(min(panes)+.011,max(panes)-.011,.079))
    report('336窗间墙逐线复核.json',dict(**stats,profile_heights_m_above_hall_floor=[1.1,1.75,2.311,2.869,3.37,3.72],profile_rows=samples))
    print('neighbor',stats,flush=True)
    return stats
def floor_grade(D,ground,slab):
    # The east return now crosses an upslope that was outside the R1 room footprint.
    probes=[];rays=[];clear=[];foot=[]
    for x in np.arange(-8.858,8.861,.102):
        south=-10.194 if abs(x)<6.894 else -9.537
        for y in np.arange(south,9.54,.108):
            skin=down(ground,x,y,2.2,6.)
            floor=down(slab,x,y,.11,.25)
            clear.append(floor-skin)
    for tag,(v,faces)in D.items():
        if not tag.startswith('bearing.toe.'):continue
        for g in v.reshape(-1,8,3):
            center=np.mean(g[4:],axis=0)
            terrain=down(ground,*center[:2],1.,4.)
            foot.append(float(center[2]-terrain))
    print('floor coverage',len(clear),interval(clear),'toe',interval(foot),flush=True)
    for entry in contact['paths']:
        diffs=[];bedding=[];front=[]
        all_risers=[]
        pos=local(entry['centreline_ground_xyz'])
        readings=[]
        for i,(x,y,z)in enumerate(pos):
            hz=down(ground,x,y,2.5,6.)
            readings.append(abs(hz-z))
        assert max(readings)<.003,(entry['id'],max(readings))
        for step in entry['flight']:
            k=step['source_component'];vx,faces=D[k]
            ref=local(step['center_xyz'])
            edge=local(step['front_edge_xyz'])
            walk=index([D[k]])
            for t in np.linspace(.017,.983,11):
                xy=(edge[0]*(1-t)+edge[2]*t)[:2]+(ref-edge[1])[:2]*.632
                y0=down(ground,*xy,2.5,5.)
                y1=down(walk,*xy,1.,4.)
                y2=up(walk,*xy,y0-.23,.5)
                above=float(y1-y0)
                if k==entry['source_component']:front.append(above)
                diffs.append(abs(float(y1-ref[2])));bedding.append(float(y0-y2))
            all_risers.append(down(walk,ref[0],ref[1]))
        assert max(diffs)<.01 and .004<min(bedding)and max(bedding)<.027,(k,interval(diffs),interval(bedding))
        rays.append(dict(id=entry['id'],samples=len(diffs),first_cardinal_grade_rise_m=interval(front),bed_embed_m=interval(bedding),
            top_delta_m=max(diffs),actual_tread_top_m=all_risers,n_approach=len(pos),approach_delta=max(readings)))
    # Confirm the actual four column bases and capital touch points, not their nominal positions.
    pavement=index([D['gallery.pavement']]);col=index([D['gallery.columns']]);beam=index([D['gallery.beams']]);shade=index([D['gallery.cover']])
    contact_rows=[]
    for x in [-1.25,1.25]:
        for y in [-10.902,-13.112]:
            pad=down(pavement,x,y,.28);z=up(col,x,y,-.08,.12)
            capital=down(col,x,y,3.91,.74);soffit=up(beam,x,y,3.44,.41)
            beam_top=down(beam,x,y,4.0,.45);cover=up(shade,x,y,3.726,.3)
            contact_rows.append(dict(local_xy=[x,y],foot_gap_m=z-pad,cap_gap_m=soffit-capital,canopy_gap_m=cover-beam_top))
    for q in contact_rows:assert max(abs(q[k])for k in ['foot_gap_m','cap_gap_m','canopy_gap_m'])<.002,q
    assert max(abs(x)for x in foot)<.03 and min(clear)>.05
    return dict(slab_rays=len(clear),floor_to_surface_m=interval(clear),toe_samples=len(foot),upstand_m=interval(foot),steps=rays,column_contacts=contact_rows)
def circulation(body):
    allroutes=[];incidents=[]
    for path in meta['paths']:
        pts=local(path['points']);steps=[];heads=[];samples=0
        for i,(p,q)in enumerate(zip(pts,pts[1:])):
            vec=q-p;length=np.linalg.norm(vec[:2])
            if length<1.e-6:continue
            transverse=np.array((-vec[1],vec[0]))/length*path['clearance_m']
            for t in np.linspace(0.,1.,math.ceil(length/.052)+1):
                x,y,z=p+vec*t
                for u in [-1,0,1]:
                    a,b=np.array([x,y])+transverse*u
                    hit=down(body,a,b,z+.198,.418)
                    if not u:steps.append(hit)
                    if abs(z-hit)>.170:incidents.append([path['id'],i,'foot',float(hit-z)])
                    # Continuous track at ankle through head height. Do not allow the next riser as an obstruction.
                    pt=body.ray_cast((a,b,hit+.204),(0.,0.,1.),2.87)[0]
                    height=3.074 if pt is None else float(pt.z-hit)
                    if height<1.98:incidents.append([path['id'],i,'head',height])
                    heads.append(height);samples+=1
        allroutes.append(dict(id=path['id'],samples=samples,half_width_m=path['clearance_m'],
              max_rise_m=float(np.max(np.abs(np.diff(steps)))),min_headroom_lower_bound_m=min(heads)))
    print('route exceptions',len(incidents),incidents[:8],flush=True)
    report('动态校核转角.json',dict(state='blocked'if incidents else'pass',incidents=incidents,model_sha256=digest('model.blend')))
    profiles=[]
    for label,along,offset,a,b,z in [('central',0,.743,-8.32,8.32,0),('west.aisle',1,-3.626,-7.86,6.52,0),('east.aisle',1,3.626,-7.86,6.52,0),
          ('west.wall',1,-7.663,-7.6,6.414,0),('east.wall',1,7.663,-7.6,6.414,0),('front',0,6.61,-7.176,7.176,0),
          ('back',0,-8.235,-7.738,7.738,0),('lectern.service',0,8.634,-1.411,3.602,.30),
          ('threshold.W',0,.947,-10.23,-8.011,0),('threshold.E',0,.634,8.011,11.082,0),('threshold.S',1,0,-11.353,-9.073,0)]:
        widths=[]
        for v in np.arange(a,b,.067):
            p=(v,offset)if not along else(offset,v)
            distances=[]
            for s in [-1,1]:
                dir=(0,s,0)if not along else(s,0,0)
                hits=[]
                for hh in [.033,.076,.181,.389,.513,.726,.824,.946,1.123,1.437,1.66,1.932]:
                    dist=body.ray_cast((*p,z+hh),dir,3.2)[3]
                    hits.append(3.2 if dist is None else float(dist))
                distances.append(min(hits))
            widths.append(sum(distances))
        profiles.append(dict(zone=label,minimum_cross_clear_m=round(min(widths),6),samples=len(widths)))
    print('profile minima',{p['zone']:p['minimum_cross_clear_m']for p in profiles},flush=True)
    assert min(t['minimum_cross_clear_m']for t in profiles)>.668
    assert not incidents
    return dict(path_count=len(allroutes),routes=allroutes,transverses=profiles)
def selected_rays(D):
    # Forward sightlines from the first-row centre and extremities; measure door clearance against real frame sides.
    out=[]
    for pos,k in [('W',.947),('E',.634),('S',0.)]:
        wall=index([D['fabric.'+pos]])
        axis=0 if pos=='S'else 1;normal=(0,1,0) if pos=='S'else (1,0,0)
        v=D['threshold.'+pos][0];mn,mx=v.min(0),v.max(0)
        count=0
        for u in np.linspace(mn[axis]+.015,mx[axis]-.015,8):
            for z in [.02,.708,1.219,1.887,2.379,2.795,3.11]:
                base=[*np.mean(v[:,:2],axis=0),z];base[axis]=u
                if wall.ray_cast(Vector(base)-Vector(normal)*.389,normal,.8)[0]is not None:raise AssertionError((pos,base))
                count+=1
        out.append(dict(face=pos,sample_rays=count,rough_width_m=float(mx[axis]-mn[axis])))
    return out
def run():
    white,w=read_all('model.blend')
    outside=[get_mesh(o)for o in bpy.context.scene.objects if o.get('read_only')]
    assert outside
    base=index(outside);slab=index([white['L1.slab']])
    result=dict(source_sha256=contact['ground_sha256'],revision=meta['display_revision'],white=w)
    result['openings']=openings(white);result['doors']=selected_rays(white)
    result['seat_grid']=furniture(white,slab);result['visual_sweep']=eye_trace(white)
    result['surface']=floor_grade(white,base,slab);result['fans']=fans(white);result['roof']=roof(white)
    relevant=[q for k,q in white.items()if q[0][:,2].min()<4.44 and not k.startswith(('bond.','tiles.','roof.','truss.','ridge.','gable.'))]
    body=index(relevant)
    result['walk']=circulation(body);del body
    result['junction']=relation(white)
    j=result['junction']
    assert j['triangle_overlaps']==0 and j['screened_window_rays']==0
    assert min(j['horizontal_margins_to_window_m'])>.026 and min(j['upper_joint_gap_m'])>0
    assert j['clearance_above_head_m']>.034 and j['clearance_below_sill_m']>.48
    st=result['visual_sweep']
    assert not(st['exit_road_failures']or st['all_rows_seats_with_obstruction']or st['projector_blockage'])
    del white
    color,c=read_all('scene.blend');assert c['mesh_digest']==w['mesh_digest']
    result.update(appearance=c,same_geometry=True,passed=True)
    report('保存版原位专项回读.json',result)
    print('verified',result['seat_grid']['count'],len(result['openings']),result['junction']['window_test_rays'])
if __name__=='__main__':run()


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
sys.path.insert(0,str(PATH))
def read(name):return json.loads((PATH/name).read_text('utf8'))
def digest(name):
    with open(PATH/name,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def report(name,x):(PATH/name).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8')
meta=read('model.json');src=read('campus_input.json');contact=read('contacts_R172.json')
ring=np.array(src['frozen_plan']['coordinates'][0][:4])
orig=np.array(meta["origin"])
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
        assert sorted(bpy.data.collections.keys())==['R172_In_000045','R172_Out_000045']
        objs=list(bpy.context.scene.objects);assert not any(o.type!='MESH'for o in objs)
        assert all(not o.hide_render for o in objs)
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
def grades(D,land):
    ground=land
    footing=index([D['bearing.edge']])
    toe_segments=[]
    for i,v in enumerate(read('建筑与北阶外廓.geojson')['features'][:1]):
        path=local(np.column_stack([v['geometry']['coordinates'][0],np.zeros(11)]))[:,:2]
        for j,(a,b)in enumerate(zip(path,path[1:])):
            dist=np.linalg.norm(b-a);right=np.array([b[1]-a[1],a[0]-b[0]])/dist
            errors=[]
            for x,y in np.linspace(a,b,1+math.ceil(dist/.093))[1:-1]+right*.049:
                errors.append(down(footing,x,y)-down(ground,x,y))
            assert max(abs(v)for v in errors)<.03,(j,interval(errors))
            toe_segments.append(dict(id=j,samples=len(errors),edge_to_ground_m=interval(errors)))
    contact=[]
    for name in ['entry.riser.1','entry.riser.2','entry.platform']:
        a,b=D[name][0].min(0),D[name][0].max(0);t=index([D[name]]);embed=[];minrise=[]
        for x in np.arange(a[0]+.009,b[0]-.004,.092):
            for y in np.linspace(a[1]+.003,b[1]-.016,2+math.ceil((b[1]-a[1])/.077)):
                z=down(ground,x,y);embed.append(z-up(t,x,y,-1));minrise.append(down(t,x,y)-z)
        contact.append(dict(id=name,stations=len(embed),under_ground_m=interval(embed),rise_range_m=interval(minrise)))
        assert min(embed)>-.002 and max(embed)<.03
    errors=[]
    for p in local(contact_points['centreline_ground_xyz']):
        errors.append(abs(down(ground,*p[:2])-p[2]))
    assert max(errors)<.00025
    allfloor=index([D['L1.finish']])
    free=[]
    for x in np.arange(.007,30.75,.124):
        for y in np.arange(-3.15,13.7,.115):
            floor=allfloor.ray_cast((x,y,.10),(0,0,-1),.5)[0]
            if floor is None:continue
            free.append(float(floor[2]-down(ground,x,y)))
    assert min(free)>.30
    return dict(inside_samples=len(free),ground_below_walk_m=interval(free),intrusion_count=sum(d<=0 for d in free),perimeter=toe_segments,contact=contact,approach=len(errors),max_approach_diff_m=float(max(errors)))
def routes(D,body):
    records=[];visited=set()
    for row in meta['paths']:
        visited.add(row['room_id']);origins=local(row['points'])
        level=[];max_step=0.;max_offset=0.;head=[];samples=0
        for a,b in zip(origins,origins[1:]):
            diff=b-a
            r=np.linalg.norm(diff[:2]);s=np.array([-diff[1],diff[0]])*row['clearance_m']/r;prev=None
            for x,y,z in np.linspace(a,b,3+math.ceil(r/.057)):
                zs=[]
                for off in [s,-s,s*0]:
                    xy=np.array([x,y])+off
                    actual=down(body,*xy,max(a[2],b[2])+.089,.421)
                    assert abs(actual-z)<.19,(row['id'],x,y,z,actual)
                    zs.append(actual)
                    t=body.ray_cast((*xy,actual+.039),(0,0,1),4.)[3]
                    h=4.039 if t is None else float(t)+.039
                    head.append(h)
                    assert h>2.,(row['id'],x,y,z,h,off)
                    samples+=1
                if prev is not None:max_step=max(max_step,abs(prev-zs[-1]))
                prev=zs[-1];max_offset=max(max_offset,max(zs)-min(zs))
            for p in (a,b):level.append(down(body,*p[:2],p[2]+.027,.10))
        records.append(dict(path=row['id'],room=row['room_id'],level=row['level'],samples=samples,max_step_m=max_step,
            threshold_crossfall_m=max_offset,minimum_headroom_m=min(head),shoulder_m=row['clearance_m']))
        assert max_step<.19 and max_offset<.024,records[-1]
    assert visited==set(r['id']for r in meta['rooms'])
    widths=[]
    for key,start,stop in [
      ('porch',(13.12,8.032,0),(13.12,9.48,0)),('foyer',(8.144,5.261,0),(18.63,5.261,0)),
      ('hall',(21.518,10.099,0),(27.972,10.099,0)),('stair_left',(27.875,4.86,.181),(27.875,2.35,1.629)),
      ('upper_landing',(22.415,5.306,6.94),(29.32,5.306,6.94))]:
        d=np.subtract(stop,start);n=np.array([-d[1],d[0],0.]);n/=np.linalg.norm(n)
        widths_t=[];sides=[]
        for x,y,b in np.linspace(start,stop,3+math.ceil(np.linalg.norm(d)/.055)):
            z=down(body,x,y,b+.167,.334)
            nearest=[]
            for sign in (-1.,1.):
                lengths=[]
                for h in [.084,.133,.225,.344,.537,.677,.80,.935,1.04,1.33,1.51,1.656,1.829,1.93]:
                    dist=body.ray_cast((x,y,z+h),n*sign,4.)[3]
                    lengths.append(4. if dist is None else dist)
                nearest.append(min(lengths))
            widths_t.append(sum(nearest));sides.extend(nearest)
        widths.append(dict(zone=key,sections=len(widths_t),clear_width_lower_estimate_m=float(min(widths_t)),nearer_side_m=float(min(sides))))
        assert min(widths_t)>.82,(key,widths[-1])
    return dict(routes=records,rooms_reached=len(visited),clearance_slices=widths)
def level_support(D):
    records=[]
    index_by_room={q['id']:q['level']for q in meta['rooms']}
    floors={r['id']:r['floor_z_m']-orig[2]for r in meta['levels']}
    decks={l:index([D[l+'.finish']])for l in floors}
    for room in meta['rooms']:
        level=room['level'];z=floors[level]
        anchors=[]
        for key in room['fixture_ids']:
            v=D[key][0]
            low=float(min(v[:,2]));high=float(max(v[:,2]))
            assert low>=z-.02 and high<z+4.2,(room['id'],key,low,high,z)
            if abs(low-z)<.02:
                pts=v[v[:,2]<low+.006]
                for q in pts:
                    t=down(decks[level],*q[:2],z+.055,.15)
                    anchors.append(abs(q[2]-t))
        records.append(dict(room=room['id'],fixtures=len(room['fixture_ids']),bearing_vertices=len(anchors),
                max_bearing_error_m=float(max(anchors))if anchors else None))
        assert not anchors or max(anchors)<.004
    seats=[k for k in D if k.startswith('L1-H.aud.')]
    assert len(seats)==42
    footing=[]
    for key in seats:
        q=D[key][0];low=q[q[:,2]<.002]
        assert len(low)==8
        for p in low.reshape(2,4,3):
            x,y,z=p.mean(0);footing.append(float(abs(down(decks['L1'],x,y,.05,.15)-z)))
    assert max(footing)<.003
    return dict(rooms=records,auditorium_seats=len(seats),seat_count_state='inferred',feet=len(footing),max_foot_error_m=max(footing))
def check_fabric(D):
    counts=0;apertures=[]
    for key,(v,f)in D.items():
        if not key.startswith('windowglass.'):continue
        wall='body.'+key[12:].rsplit('.',1)[0]
        w=index([D[wall]]);dim=np.argmin(np.ptp(v,axis=0)[:2]);axis=np.zeros(3);axis[dim]=1
        for pt in v:
            assert w.ray_cast(pt-.425*axis,axis,.85)[0]is None,key
            counts+=1
        apertures.append(key)
    assert len(apertures)==52,len(apertures)
    skin=index([v for k,v in D.items()if k.startswith('roof.skin.')])
    thick=[];tops={}
    for group,a,b,u,v in [('west',-.54,18.832,-.59,7.29),('east',18.326,31.265,-.582,7.292),('counter',7.24,18.79,7.351,8.821)]:
        pts=[]
        skin=index([v for k,v in D.items() if k.startswith('roof.skin.'+group)])
        for x in np.arange(a,b,.0863):
            for y in np.arange(u,v,.0937):
                h=down(skin,x,y,12.82,7.)
                r=up(skin,x,y,9.984 if group=='east'else 6.723,5.7)
                # The east roof overlaps a narrow band of the lower zinc flashing at the abutment.
                thick.append(h-r)
                pts.append(h)
        tops[group]=dict(points=len(pts),range_m=interval(np.array(pts)+orig[2]))
    assert min(thick)>.117 and max(thick)<.131,interval(thick)
    loof=index([D['lid.hall'],D['lid.service']])
    side=[]
    for x in np.arange(18.906,30.73,.125):
        for y in list(np.arange(-3.146,-.016,.135))+list(np.arange(6.719,13.672,.135)):
            h=down(loof,x,y,4.259,1.17);side.append(h-up(loof,x,y,3.192,1.218))
    assert min(side)>.188 and max(side)<.193
    crest={k:float(max(v[:,2])+orig[2])for k,(v,f)in D.items()if k.endswith('main') and k.startswith('crest.')}
    ntile=sum(o.get('individual_tile_count',0)for o in bpy.context.scene.objects)
    # Distinguish the masonry extension from the sloping soffit. Compare their actual mesh faces across the full joint.
    v,f=D['eave.west.bear']
    groups={i:{i}for i in range(len(v))}
    for face in f:
        union=set().union(*(groups[j]for j in face))
        for j in union:groups[j]=union
    sub=[]
    for island in {tuple(sorted(g))for g in groups.values()}:
        pts=v[list(island)];a,b=pts.min(0),pts.max(0)
        mesh=index([(v,np.array([q for q in f if q[0]in island]))])
        if abs(a[0]-7.52)<.01 and abs(b[1]-8.25)<.01:bearing_wall=mesh
        if abs(a[0]-7.20)<.01 and abs(b[1]-8.84)<.01:soffit=mesh
    joint=[]
    for x in np.arange(7.55,18.82,.158):
        for y in np.arange(6.748,8.241,.067):
            top=down(bearing_wall,x,y,7.63,1.2);bottom=up(soffit,x,y,6.70,1.)
            joint.append(float(top-bottom))
    assert max(np.abs(joint))<.001,interval(joint)
    return dict(north_soffit_checks=len(joint),north_soffit_gap_m=interval(joint),rough_apertures=len(apertures),glazing_rays=counts,tile_count=ntile,upper_roofs=tops,main_ridge_top_m=crest,
                main_bed_thickness_m=interval(thick),low_roof_probes=len(side),low_slab_thickness_m=interval(side))
def profile(D,g):
    result={}
    flight=index([D[k]for k in ('entry.platform','entry.riser.1','entry.riser.2','L1.finish')])
    for key,u,v in [('west',27.875,4.90),('east',29.623,4.90)]:
        t=index([D['stair.return.1'],D['L2.finish']])
        result[key]=[[float(y),float(down(t,u,y,3.91,4.1))] for y in np.linspace(.337,5.26,264)]
    section=[]
    for y in np.linspace(7.775,13.614,314):
        x=13.12
        z=down(g,x,y)
        s=flight.ray_cast((x,y,.08),(0,0,-1),1.)[0]
        lo=flight.ray_cast((x,y,-1.),(0,0,1),1.20)[0]
        section.append([float(y),float(orig[2]+z),float(s[2]+orig[2]) if s else None,float(lo[2]+orig[2]) if lo else None])
    result['north_gate']=section
    result['outer_corners']=[]
    # Recover the non-rectangular plinth outline from the first ten vertices of the saved prism.
    for p in D['fabric.perimeter'][0][:10]:result['outer_corners'].append(world(p)[:2].tolist())
    report('实楼与入口测线.json',result)
def run():
    global contact_points
    contact_points=contact['paths'][0]
    col,st=read_all('scene.blend')
    del col
    d,wh=read_all('model.blend')
    assert st['mesh_digest']==wh['mesh_digest']
    tree=index(d.values())
    g=index([get_mesh(next(o for o in bpy.context.scene.objects if o.get('read_only')))])
    rec=dict(white=wh,color=st,source_ground_sha256=meta['source_public_sha256'],registration_sha256=digest('contacts_R172.json'),same_geometry=True)
    for key,func,args in [('ground',grades,(d,g)),('paths',routes,(d,tree)),('rooms',level_support,(d,)),('fabric',check_fabric,(d,))]:
        print('checking',key,flush=True)
        rec[key]=func(*args);print(str(rec[key])[:135])
    profile(d,g)
    from neighbour import attach
    rec['adjoining']=attach(bpy.context.scene.collection,whole=True)
    rec['passed']=True
    report('保存版原位专项回读.json',rec)
if __name__=='__main__':run()


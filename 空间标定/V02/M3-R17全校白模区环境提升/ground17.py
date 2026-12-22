"""Apply reversible R17 display-only repairs to a copy of the seven-piece road white model.
No original GIS, reference elevation, high definition source or site topology is edited.
"""
import sys,bpy,numpy as np,hashlib,time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
SOURCE=ROOT/'道路/R17道路片区白模复核.blend'
SIGN='9f0224a99faf976289ac8074090b7b73968890569bf49b10a77b9951038942b8'
PROJ=PRE/'接合地表白模.blend'
HOLD=PRE/'一教坡面与压边.json.gz'
BANK='CAMPUS/TERRAIN/0/1/0'
def pull(group,key,dtype,size=1):
    a=np.empty((len(group),size),dtype=dtype)
    group.foreach_get(key,a.ravel())
    return a.reshape(-1) if size==1 else a
def terrain(scene):
    return {cid(o):o for o in scene.objects if o.type=='MESH' and cid(o).startswith('CAMPUS/TERRAIN/')}
def slopes(o,change=False):
    # Newly formed thin slivers in constrained TIN cuts can have near-zero projected area;
    # their Blender vertex normals can reverse the apparent relief across a large neighbour.
    m=o.data;P=m.polygons
    if not len(P):return {}
    face=pull(P,'normal','f',3)
    idx=pull(P,'loop_start','i')
    corners=pull(m.corner_normals,'vector','f',3)
    vid=pull(m.loops,'vertex_index','i')
    fc=face[:,2]
    vertex=pull(m.vertices,'co','f',3)
    assert np.all(np.diff(np.r_[idx,len(vid)])==3)
    v=vertex[vid].reshape(-1,3,3).astype(float)
    cross=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    ar=abs(cross[:,2])*.5
    area_up=(ar>1.e-7)&(fc>.25)
    surface=pull(P,'use_smooth',bool)
    def flawed():
        d=np.einsum('ijk,ik->ij',corners.reshape(-1,3,3),face)
        down=(corners[:,2].reshape(-1,3).min(1)<-.005)
        return (area_up & (down | (d.min(1)<.12)))
    problem=flawed()
    rev=(fc<-.07)&(ar<.0006)
    n=len(P)
    out={'object':cid(o),'vertices':len(vertex),'faces':n,'projected_m2':float(ar.sum()),
        'irregular_smoothing':int(problem.sum()),'neighbour_area_m2':float(ar[problem].sum()),
        'projected_reversed':int(rev.sum()),'material_index_hash':hashlib.sha256(pull(P,'material_index','i').tobytes()).hexdigest(),
        'flat_flips':int(((fc<-.07)&(ar>=.0006)).sum()),'coordinate_hash':hashlib.sha256(vertex.tobytes()).hexdigest()}
    if change:
        # Retain face IDs and slots for the field survey. Do not touch measured/reference layers.
        if rev.any():
            out['fixed_winding_faces']=np.flatnonzero(rev)
            for i in np.flatnonzero(rev):P[int(i)].flip()
            m.update()
            face=pull(P,'normal','f',3);fc=face[:,2];area_up=(ar>1.e-7)&(fc>.25)
            corners=pull(m.corner_normals,'vector','f',3)
            problem=problem|flawed()
        if problem.any():
            # Break the smoothing fan only on the affected face. No new fake elevation detail.
            flipped=problem.copy()
            for _ in range(4):
                surface[flipped]=False
                P.foreach_set('use_smooth',surface);m.update()
                corners=pull(m.corner_normals,'vector','f',3)
                more=flawed()&surface
                if not more.any():break
                flipped|=more
            out['decontaminated_faces']=np.flatnonzero(flipped)
            # In near-zero-width cuts at large coordinates Blender can still calculate
            # a backward per-corner normal even on a flat-shaded triangle. Pin only such loops.
            residual=flawed()
            if residual.any():
                n=np.zeros_like(corners)
                n.reshape(-1,3,3)[residual]=face[residual,None,:]
                m.normals_split_custom_set(n.tolist())
                m.update()
                out['explicit_loop_normals']=np.flatnonzero(residual)
    return out
def quant(a):
    return tuple(int(x) for x in np.rint(a*20000.))
def local_origin(o,delta=(0.,128.,0.)):
    # Float32 cancellation left a zero corner normal on a 15 micron splinter near y=253.5.
    # An exact binary translation of the local basis preserves every world vertex bit for bit.
    assert np.array_equal(o.matrix_world,np.eye(4))
    before=pull(o.data.vertices,'co','f',3)
    shifted=(before.astype(float)-np.array(delta)).astype('f')
    assert np.array_equal(shifted.astype(float)+np.array(delta),before.astype(float))
    o.data.vertices.foreach_set('co',shifted.ravel());o.location=delta
    o.data.update()
    return dict(object=cid(o),delta=delta,world_sha=hashlib.sha256(before.tobytes()).hexdigest(),world_vertex_error_m=0.)
def adjust(o,spec):
    m=o.data
    xyz=pull(m.vertices,'co','f',3)
    assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<1.e-8
    expected={quant(np.array(rec[1:4],dtype='f').astype(float)):rec for rec in spec['edits']}
    match=np.flatnonzero((xyz[:,0]>125)&(xyz[:,0]<139)&(xyz[:,1]>258)&(xyz[:,1]<277))
    targets={}
    for i in match:
        rec=expected.get(quant(xyz[i].astype(float)))
        if rec is None:continue
        xyz[i,2]=rec[-1]
        targets[int(i)]=rec
    assert set(r[0] for r in targets.values())==set(r[0]for r in spec['edits']),(len(targets),len(expected))
    m.vertices.foreach_set('co',xyz.ravel());m.update()
    return {'count':len(targets),'object':cid(o),'vertex_to_control':{str(k):v[0] for k,v in targets.items()}}
def add_return(scene,spec):
    group=bpy.data.collections.new("R17 · 一教西阶与逸仙路侧坡")
    scene.collection.children.link(group)
    data=bpy.data.meshes.new('一教 · 与软坡嵌接的石压边')
    data.from_pydata(spec['vertices'],[],spec['faces'])
    assert not data.validate(verbose=False)
    data.update()
    for j,(r,g,b) in enumerate([(.257,.243,.211),(.48,.46,.418),(.445,.436,.405),(.455,.437,.40),(.356,.34,.306),(.383,.369,.338)]):
        mat=bpy.data.materials.new('R17 · 一教西阶 '+['灰缝','石压顶1','石压顶2','石压顶3','托面1','托面2'][j])
        mat.diffuse_color=(r,g,b,1.);mat['r17_bank_slot']=j
        data.materials.append(mat)
    data.polygons.foreach_set('material_index',np.array(spec['mats'],'i'))
    o=bpy.data.objects.new('一教西阶 · 北段落差收口（推定）',data);group.objects.link(o)
    o['component_id']=spec['key'];o['r17_contact_surface_kind']='hard';o['source']=digest(HOLD)
    o['source_status']='inferred';o['display_only']=True;o['adjacent_part_id']='SYSU-SC-DRAFT-PART-000291'
    o['note']='回读到的阶前标高和校道之间的推定收口，非实测挡墙。'
    return o
def bvh(o):
    me=o.data;v=pull(me.vertices,'co','f',3)
    me.calc_loop_triangles()
    f=pull(me.loop_triangles,'vertices','i',3)
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
def check(scene,stat,deep=True):
    scene.view_layers[0].update()
    t=terrain(scene)
    checks={}
    orig=stat['local_origin']
    offset=t[orig['object']]
    arr=pull(offset.data.vertices,'co','f',3).astype(float)+np.array(offset.matrix_world.translation)
    assert hashlib.sha256(arr.astype('f').tobytes()).hexdigest()==orig['world_sha']
    assert np.array_equal(np.array(offset.matrix_world.translation),np.array(orig['delta']))
    assert set(t)==set(stat['before'])
    for key,o in t.items():
        r=slopes(o)
        a=stat['before'][key]
        if not r:continue
        for item in ['vertices','faces','material_index_hash','coordinate_hash']:
            assert r[item]==a[item],(key,item)
        checks[key]=r
    spec=read(HOLD);base=bvh(t[BANK]);wall=next(o for o in scene.objects if cid(o)==spec['key'])
    wt=bvh(wall)
    heights=[];tops=[];foot=[]
    for v in spec['wall_supports']:
        x,y=v['xy']
        g=base.ray_cast((x,y,23.),(0.,0.,-1.),15.)[0]
        w=wt.ray_cast((x,y,23.),(0.,0.,-1.),15.)[0]
        b=wt.ray_cast((x,y,9.),(0.,0.,1.),14.)[0]
        assert g and w and b
        heights.append(abs(g.z-v['soil']));tops.append(abs(w.z-v['cap_at_xy']));foot.append([x,y,g.z-b.z,w.z-g.z])
    vert=pull(t[BANK].data.vertices,'co','f',3)
    id_z={int(rec[0]):rec for rec in spec['edits']}
    err=max(np.max(np.abs(vert[int(i)]-np.array([*id_z[idx][1:3],id_z[idx][-1]])))for i,idx in stat['bank']['vertex_to_control'].items())
    foot=np.array(foot);readings={'count':len(foot),'new_ground_max_error':float(max(heights)),'new_cap_max_error':float(max(tops)),
        'anchor_error':float(err),'min_bedding_m':float(foot[:,2].min()),'exposed_range_m':[float(foot[:,3].min()),float(foot[:,3].max())]}
    ok=err<.0001 and max(heights)<.002 and max(tops)<.009 and foot[:,2].min()>.02 and foot[:,3].min()>.005
    bad=sum(a['irregular_smoothing'] for a in checks.values())
    road={}
    if deep:
        import routes17,r17_extra
        for key,mod in [('routes',routes17),('special',r17_extra)]:
            row=mod.review_geometry(scene)
            road[key]=row['passed']
            write(PRE/('接合地表复验_'+key+'.json'),row)
    return dict(passed=bool(ok and bad==0 and all(road.values())),terrain=checks,irregular=bad,ground=readings,road=road,all_supports=foot)
def make():
    assert digest(SOURCE)==SIGN
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    spec=read(HOLD)
    assert digest(TIN)==spec['source_tin']
    t=terrain(scene)
    stat={'source':SIGN,'bank_recipe':digest(HOLD),'unchanged':spec['unchanged']}
    stat['bank']=adjust(t[BANK],spec)
    stat['local_origin']=local_origin(t['CAMPUS/TERRAIN/0/1/1'])
    add_return(scene,spec)
    stat['before']={k:slopes(o,True) for k,o in t.items()}
    stat['corrected_faces']=sum(len(a.get("decontaminated_faces",[]))for a in stat["before"].values())
    stat['flipped_sliver_faces']=sum(len(a.get('fixed_winding_faces',[])) for a in stat["before"].values())
    print('normals',stat['corrected_faces'],stat['flipped_sliver_faces'],flush=True)
    write(PRE/'接合地表修订记录.json',stat)
    scene['r17_ground_revision']=digest(PRE/'接合地表修订记录.json')
    scene['r17_stage']='R17 white geometry / display only'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(PROJ),compress=True)
def audit():
    bpy.ops.wm.open_mainfile(filepath=str(PROJ),load_ui=False,use_scripts=False)
    stat=read(PRE/'接合地表修订记录.json')
    check1=check(bpy.context.scene,stat)
    check1['ground_white_sha256']=digest(PROJ)
    write(PRE/'接合地表重开.json',check1)
    print('result',check1['passed'],check1['irregular'],check1['ground'],check1['road'],flush=True)
    assert check1['passed']
if __name__=='__main__':
    if 'audit' not in sys.argv:make()
    audit()

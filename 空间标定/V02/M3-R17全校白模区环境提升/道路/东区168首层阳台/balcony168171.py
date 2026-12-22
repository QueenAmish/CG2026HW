"""Apply the signed 216fc469… balcony land repair as a reversible native local display layer."""

from pathlib import Path
import hashlib
import json

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
DATA=HERE/'168首层阳台落地替换.npz'
SIGN=HERE/'168首层阳台原新三角指纹.json'
GROUP='R17.1 · 168 首层两外阳台落地'
MODIFIER='168 首层阳台 · 按签版原面退出'
ATTR='r171_168_point_of_grade_selected'
STAMP='r171_168_grade_stamp'
HOST='CAMPUS/TERRAIN/3/1/0'
COMPONENT='R171/168/SITE/BALCONY-GRADE'


def sha(filename):
    with filename.open('rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()


def get_source(scene):
    found=[o for o in scene.objects if o.type=='MESH' and
           (HOST in (o.get('component_id'),o.get('stable_id'),o.get('feature_id'))
            or o.name.startswith('E+03 N+01 · 接地与绿地'))]
    if len(found)!=1:
        raise ValueError(('expected one signed E+03 N+01 public soil host', [o.name for o in found]))
    return found[0]


def coordinates(obj):
    raw=np.empty((len(obj.data.vertices),3),np.float32)
    obj.data.vertices.foreach_get('co',raw.ravel())
    a=np.asarray(obj.matrix_world,dtype=float)
    return raw@a[:3,:3].T+a[:3,3]


def faces(mesh):
    mesh.calc_loop_triangles()
    f=len(mesh.loop_triangles)
    verts=np.empty((f,3),np.int32)
    ordinals=np.empty(f,np.int32)
    loops=np.empty_like(verts)
    mesh.loop_triangles.foreach_get('vertices',verts.ravel())
    mesh.loop_triangles.foreach_get('polygon_index',ordinals)
    mesh.loop_triangles.foreach_get('loops',loops.ravel())
    return verts,ordinals,loops


def canonical(row):
    points=np.rint(row*10000.).astype(np.int64)
    return tuple(sorted(map(tuple,points)))


def compare_geometry(obj,plan):
    xyz=coordinates(obj)
    tri,polys,loops=faces(obj.data)
    raw=plan['raw'].astype(float)
    world=xyz[tri]
    v0,v1=raw.min((0,1))-.005,raw.max((0,1))+.005
    pick=np.flatnonzero(((world.max(1)>=v0)&(world.min(1)<=v1)).all(1))
    index={}
    centers=world[pick].mean(1)
    for i in pick:
        index.setdefault(canonical(world[i]),[]).append(i)
    ids=[]
    per_corner=[]
    code=np.empty(len(obj.data.polygons),np.int32)
    obj.data.attributes['source_surface_code'].data.foreach_get('value',code)
    for saved,mat,classification in zip(raw,plan['source_material'],plan['source_code']):
        records=index.get(canonical(saved),[])
        if not records:
            nearby=pick[np.linalg.norm(centers-saved.mean(0),axis=1)<.00017]
            records=[i for i in nearby if np.linalg.norm(world[i][None,:,:]-saved[:,None,:],axis=2).min(1).max()<.00012]
        found=[i for i in records if code[polys[i]]==classification
               and obj.data.polygons[polys[i]].material_index==mat and len(obj.data.polygons[polys[i]].vertices)==3]
        if len(found)!=1:
            raise ValueError(('signed 168 source triangle has moved',saved.mean(0).tolist(),len(found)))
        i=found[0]
        ids.append(polys[i])
        actual=world[i]
        order=np.linalg.norm(actual[None,:,:]-saved[:,None,:],axis=2).argmin(1)
        per_corner.append(loops[i,order])
    if len(set(ids))!=len(raw):
        raise ValueError('A signed 168 source face was matched more than once')
    norms=np.empty((len(obj.data.corner_normals),3),np.float32)
    obj.data.corner_normals.foreach_get('vector',norms.ravel())
    return np.array(ids,dtype=np.int32),norms[np.asarray(per_corner)]


def graph():
    tree=bpy.data.node_groups.new(MODIFIER,'GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    source=tree.nodes.new('NodeGroupInput')
    named=tree.nodes.new('GeometryNodeInputNamedAttribute')
    named.data_type='BOOLEAN'
    named.inputs['Name'].default_value=ATTR
    delete=tree.nodes.new('GeometryNodeDeleteGeometry')
    delete.domain='FACE'
    out=tree.nodes.new('NodeGroupOutput')
    source.location=(-410.,110.);named.location=(-410.,-53.)
    delete.location=(-120.,110.);out.location=(110.,110.)
    tree.links.new(source.outputs['Geometry'],delete.inputs['Geometry'])
    tree.links.new(named.outputs['Attribute'],delete.inputs['Selection'])
    tree.links.new(delete.outputs['Geometry'],out.inputs['Geometry'])
    return tree


def build_mesh(owner,ground,packed,inherited):
    name='168 · EN2 与 ESH4 地表收坡'
    p=packed['new']
    inv=np.linalg.inv(np.asarray(ground.matrix_world,dtype=float))
    local=p.reshape(-1,3)@inv[:3,:3].T+inv[:3,3]
    order=packed['source_triangle']
    original=packed['raw'][order].astype(float)
    span=original[:,1:,:2]-original[:,0:1,:2]
    xy=p[:,:,:2]-original[:,0:1,:2]
    coeff=np.linalg.solve(span.transpose(0,2,1),xy.transpose(0,2,1)).transpose(0,2,1)
    coeff=np.concatenate((1.-coeff.sum(2,keepdims=True),coeff),axis=2)
    normals=np.einsum('fij,fjk->fik',coeff,inherited[order])
    old_z=np.einsum('fij,fj->fi',coeff,original[:,:,2])
    changed=np.max(abs(old_z-p[:,:,2]),axis=1)>.00001
    faces_local=local.reshape(-1,3,3)
    v=np.cross(faces_local[:,1]-faces_local[:,0],faces_local[:,2]-faces_local[:,0])
    normals[changed]=v[changed,None,:]
    normals/=np.maximum(np.linalg.norm(normals,axis=2,keepdims=True),1.e-12)
    mesh=bpy.data.meshes.new(name)
    points,invp=np.unique(local.round(7),axis=0,return_inverse=True)
    mesh.from_pydata(points.tolist(),[],invp.reshape(-1,3).tolist())
    mesh.update()
    for slot in ground.material_slots:
        mesh.materials.append(slot.material)
    mesh.polygons.foreach_set('material_index',packed['source_material'][order].astype(np.int32))
    smooth=np.ones(len(order),dtype=bool)
    mesh.polygons.foreach_set('use_smooth',smooth)
    mesh.normals_split_custom_set(normals.reshape(-1,3).tolist())
    code=mesh.attributes.new('source_surface_code','INT','FACE')
    code.data.foreach_set('value',packed['source_code'][order].astype(np.int32))
    obj=bpy.data.objects.new(name,mesh)
    obj.matrix_world=ground.matrix_world.copy()
    obj['component_id']=COMPONENT
    obj['environment_role']='balcony_ground_contact'
    obj['part_id']='SYSU-SC-DRAFT-PART-000130'
    obj['evidence_state']='inferred_local_grade_against_saved_balcony'
    owner.objects.link(obj)


def apply(scene):
    q=json.loads(SIGN.read_text(encoding='utf-8'))
    token=sha(DATA)
    if q['patch_sha256']!=token:
        return {'passed':False,'reason':'168 saved plan fingerprint changed'}
    source=get_source(scene)
    prior=scene.collection.children.get(GROUP)
    if prior is not None:
        return dict(review(scene),reused=True)
    if source.library or source.data.library:
        return {'passed':False,'reason':'168 balcony revision requires a writable public host'}
    plan=np.load(DATA)
    matches,normals=compare_geometry(source,plan)
    if source.modifiers.get(MODIFIER) or source.data.attributes.get(ATTR):
        return {'passed':False,'reason':'An incomplete 168 earlier attachment is still present'}
    branch=bpy.data.collections.get(GROUP)
    if branch is not None and (branch.library or branch.get(STAMP)!=token):
        return {'passed':False,'reason':'An incompatible detached 168 soil layer remains in this document'}
    fresh=branch is None
    if fresh:
        branch=bpy.data.collections.new(GROUP)
    try:
        if fresh:
            build_mesh(branch,source,plan,normals)
            branch[STAMP]=token
        mask=source.data.attributes.new(ATTR,'BOOLEAN','FACE')
        registered=np.zeros(len(source.data.polygons),dtype=bool)
        registered[matches]=True
        mask.data.foreach_set('value',registered)
        modifier=source.modifiers.new(MODIFIER,'NODES')
        modifier.node_group=graph()
        scene.collection.children.link(branch)
        source.data.update()
        scene.view_layers[0].update()
        check=review(scene)
        if not check['passed']:
            detach(scene,source,branch)
        return dict(check,reused=False,reattached_saved_layer=not fresh)
    except Exception:
        detach(scene,source,branch)
        raise


def native_bvh(obj):
    pts=coordinates(obj)
    tri,_,_=faces(obj.data)
    return BVHTree.FromPolygons(pts.tolist(),tri.tolist(),all_triangles=True)


def probe(x,y,meshes):
    z=[p.z for m in meshes if (p:=m.ray_cast((x,y,13.),(0.,0.,-1.),8.)[0]) is not None]
    return max(z,default=-np.inf)


def review(scene):
    branch=scene.collection.children.get(GROUP)
    if branch is None or branch.get(STAMP)!=sha(DATA):
        return {'passed':False,'reason':'168 native projecting-balcony soil layer absent'}
    src=get_source(scene)
    if src.modifiers.get(MODIFIER) is None:
        return {'passed':False,'reason':'168 native 42-land selection missing'}
    chosen=[o for o in branch.objects if o.get('component_id')==COMPONENT]
    if len(chosen)!=1:
        return {'passed':False,'reason':'168 native seam object missing'}
    scene.view_layers[0].update()
    original=native_bvh(src)
    post=(native_bvh(src.evaluated_get(scene.view_layers[0].depsgraph)),native_bvh(chosen[0]))
    plan=np.load(DATA)
    data=plan['reference_plate_rays']
    affected=data[:,3]>0.
    graded=np.array([probe(x,y,post) for x,y,_,_ in data])
    z_error=abs(graded[affected]-data[affected,2])
    exposed=int((graded>8.194).sum())
    plateau=float(np.max(z_error))
    expected0=np.asarray([probe(x,y,(original,)) for x,y,_,_ in data[~affected]])
    preserved=float(abs(graded[~affected]-expected0).max())
    guard=plan['guard_rays']
    observation=np.asarray([probe(x,y,(original,)) for x,y,z in guard])
    valid=np.isfinite(observation)
    fixed=np.asarray([probe(x,y,post) for x,y,z in guard[valid]])
    stable=float(np.max(abs(fixed-observation[valid])))
    roots=plan['flagged_endpoint_rays']
    old=np.asarray([probe(x,y,(original,)) for x,y,_,_ in roots])
    now=np.asarray([probe(x,y,post) for x,y,_,_ in roots])
    return {'passed':bool(plateau<.002 and exposed==0 and preserved<.001 and stable<.001 and np.max(abs(now-roots[:,3]))<.001),
            'patched_balcony_rays':int(np.sum(affected)),'unmodified_balcony_rays':int(np.sum(~affected)),
            'public_land_above_any_balcony_count':exposed,'changed_plateau_height_error_m':plateau,
            'other_8_balconies_max_height_change_m':preserved,
            'eligible_unchanged_public_host_rays':int(valid.sum()),'public_host_max_height_change_m':stable,
            'original_flags_old_m':old.tolist(),'original_flags_new_m':now.tolist()}


def detach(scene,obj,group):
    if (m:=obj.modifiers.get(MODIFIER)) is not None:
        obj.modifiers.remove(m)
    if (a:=obj.data.attributes.get(ATTR)) is not None:
        obj.data.attributes.remove(a)
    if group.name in scene.collection.children:
        scene.collection.children.unlink(group)
    obj.data.update()
    scene.view_layers[0].update()


def revert(scene):
    group=scene.collection.children.get(GROUP)
    if not group:
        return {'passed':True,'removed':False}
    detach(scene,get_source(scene),group)
    return {'passed':True,'removed':True}

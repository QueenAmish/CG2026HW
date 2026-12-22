"""Exact presentation libraries with object-to-face lookup.

The editable authored libraries remain canonical. This cache is an identity-preserving mesh
concatenation in V01 coordinates; no decimation, gap healing, proxy building or new approval.
"""
import bpy,sys,os,time,numpy as np,hashlib,gc,traceback
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from ground17 import pull
from metrics17 import mem
LIB=ROOT/'建筑/材质库'
CACHE=ROOT/'装配/实网格'
REPORT=QA/'实网格分库'
LOOKUP=ROOT/'装配/构件定位'
BASE=read(INDEX)
def part(b):return next(r for r in BASE['detailed'] if r['part_id'].endswith(b))
def label(b,inner=False):return ('R17_In_' if inner else 'R17_Out_')+b
def effective(o):return [slot.material for slot in o.material_slots]
def sign(z):
    h=hashlib.sha256()
    for q in z:
        if isinstance(q,np.ndarray):
            h.update(np.ascontiguousarray(q).tobytes())
        else:h.update(str(q).encode('utf8'))
    return h.hexdigest()
def objectsigs(o):
    m=o.data
    return sign([pull(m.vertices,'co','f',3),pull(m.loops,'vertex_index','i'),
        pull(m.polygons,'loop_start','i'),pull(m.polygons,'material_index','i'),pull(m.polygons,'use_smooth',bool),
        [v.name if v else '' for v in effective(o)],list(map(list,o.matrix_world))])
def new_group(s,b,inner):
    g=label(b,inner);root=bpy.data.collections.new(g);s.collection.children.link(root)
    for prop in ['name','part_id','geometry_revision','entity_id','state']:root[prop]=part(b)[prop]
    root['representation']='reindexed triangle/face sets · exact XYZ'
    root['source']='../../建筑/材质库/'+b+'.blend'
    return root
def prep(o):
    # Custom attributes, modifier stacks or curves are retained as independent objects.
    if o.type!='MESH':return False
    m=o.data
    if not len(m.polygons) or len(o.modifiers) or len(o.constraints) or m.has_custom_normals or m.shape_keys or o.parent:return False
    if any(a.name not in ('position','sharp_face','material_index','UVMap') and not a.name.startswith('.')for a in m.attributes):return False
    return o.matrix_world.to_3x3().determinant()>0 and not any(x is None for x in effective(o)) and len(o.material_slots)>0
def merge(scene,g,b,inner,obs,idx,entries):
    objname=label(b,inner)+'_%03d'%idx
    mi={};n0=n1=n2=0;has_uv=False
    for o in obs:
        m=o.data
        for mat in effective(o):
            if mat not in mi:mi[mat]=len(mi)
        n0+=len(m.vertices);n1+=len(m.loops);n2+=len(m.polygons)
        has_uv=has_uv or bool(m.uv_layers)
    xyz=np.empty((n0,3),dtype='f');vindex=np.empty(n1,dtype='i');start=np.empty(n2,dtype='i')
    mt=np.empty(n2,dtype='i');smooth=np.empty(n2,dtype=bool);uv=np.zeros((n1,2),'f') if has_uv else None
    a=b0=c=0;maxdev=0.;n_ctl=0
    for o in obs:
        m=o.data;n=len(m.vertices);l=len(m.loops);q=len(m.polygons)
        pos=pull(m.vertices,'co','f',3)
        mat=np.array(o.matrix_world,dtype='d')
        if np.array_equal(mat,np.eye(4)):xyz[a:a+n]=pos
        else:
            world=pos.astype(float)@mat[:3,:3].T+mat[:3,3]
            xyz[a:a+n]=world
            maxdev=max(maxdev,float(np.max(np.abs(xyz[a:a+n]-world))))
        vindex[b0:b0+l]=pull(m.loops,'vertex_index','i')+a
        start[c:c+q]=pull(m.polygons,'loop_start','i')+b0
        mats=effective(o)
        mapping=np.asarray([mi[t]for t in mats],dtype='i')
        il=pull(m.polygons,'material_index','i')
        assert len(il)==q and max(il,default=0)<len(mats)
        mt[c:c+q]=mapping[il]
        smooth[c:c+q]=pull(m.polygons,'use_smooth',bool)
        if m.uv_layers:
            assert len(m.uv_layers)==1 and uv is not None
            uv[b0:b0+l]=pull(m.uv_layers[0].uv,'vector','f',2)
        entries.append([cid(o),o.get('role',''),objname,a,n,c,q,o.get('room_id','')])
        for j in {0,n//2,n-1}:
            ref=o.matrix_world@m.vertices[j].co
            maxdev=max(maxdev,float((ref-Vector(xyz[a+j])).length));n_ctl+=1
        a+=n;b0+=l;c+=q
    assert maxdev<.0002 and n0==a and n1==b0 and n2==c
    data=bpy.data.meshes.new(objname)
    data.vertices.add(n0);data.vertices.foreach_set('co',xyz.ravel())
    data.loops.add(n1);data.loops.foreach_set('vertex_index',vindex)
    data.polygons.add(n2);data.polygons.foreach_set('loop_start',start)
    for mat in mi:data.materials.append(mat)
    data.polygons.foreach_set('material_index',mt);data.polygons.foreach_set('use_smooth',smooth)
    if uv is not None:
        layer=data.uv_layers.new(name="UVMap",do_init=False)
        layer.uv.foreach_set('vector',uv.ravel())
    data.update(calc_edges=True)
    obj=bpy.data.objects.new(objname,data);g.objects.link(obj)
    for prop in ['part_id','geometry_revision','entity_id']:obj[prop]=part(b)[prop]
    obj['r17_lookup']='../构件定位/'+b+'.json.gz';obj['component_id']='R17/DISPLAY/'+objname
    obj['preserves_faces']=True;obj['source_object_count']=len(obs)
    src=sign([xyz,vindex,start,mt,smooth,[v.name for v in mi],list(map(list,obj.matrix_world))])
    assert src==objectsigs(obj),(objname,'source mismatch')
    return dict(name=objname,sha=src,faces=n2,vertices=n0,loops=n1,objects=len(obs),control_points=n_ctl,worst_world_error_m=maxdev)
def consolidate(scene,b,inner,original,details):
    g=new_group(scene,b,inner)
    objs=list(original.all_objects)
    prior=[o for o in objs if not o.hide_render];obs=sorted(prior,key=lambda o:(str(o.get('role','')),str(cid(o)),o.name))
    pages=[];entries=[];retained=[];others=[];process=[];count=0
    for o in obs:
        if not prep(o):
            g.objects.link(o)
            if o.type!='MESH':others.append([o.name,o.type]);continue
            retained.append(dict(name=o.name,sha=objectsigs(o),faces=len(o.data.polygons),vertices=len(o.data.vertices)))
            entries.append([cid(o),o.get('role',''),o.name,0,len(o.data.vertices),0,len(o.data.polygons),o.get('room_id','')])
            continue
        process.append(o);count+=len(o.data.vertices)
        if count>=235000:
            pages.append(merge(scene,g,b,inner,process,len(pages),entries))
            process=[];count=0
    if process:pages.append(merge(scene,g,b,inner,process,len(pages),entries))
    name=g.name
    n=sum(o.type=='MESH'for o in obs)
    assert len(entries)==n
    for k,d in [('vertices',3),('faces',5)]:assert sum(r[k] for r in pages+retained)==sum(t[d+1]for t in entries)
    details[name]=entries
    return dict(name=name,meshes=n,hidden=[cid(o)for o in objs if o.hide_render],other=others,
        vertices=sum(t[4] for t in entries),faces=sum(t[6] for t in entries),
        merged=pages,retained=retained,control_points=sum(r['control_points']for r in pages),
        max_position_error=max([0]+[r['worst_world_error_m'] for r in pages]))
def one(b,forcer=False):
    begin=time.monotonic();src=LIB/(b+'.blend');path=CACHE/src.name;report=REPORT/(b+'.json')
    fcheck=read(LIB/'回读'/(b+'.json'));source=digest(src)
    assert fcheck['passed'] and fcheck['library_sha256']==source,b
    if not forcer and report.exists() and path.exists():
        old=read(report)
        if old['passed']and old['source']==source and old['sha256']==digest(path) and digest(LOOKUP/(b+'.json.gz'))==old['lookup_sha']:return
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    bpy.context.preferences.edit.use_global_undo=False
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    children=list(scene.collection.children)
    cols=[bpy.data.collections[p+b] for p in ('Exterior_','Interior_')]
    scene.view_layers[0].update()
    print('read',b,'elapsed',round(time.monotonic()-begin,2),mem(),flush=True)
    details={}
    report_data={'source':source,'part':b,'name':part(b)['name']}
    for idx,col in enumerate(cols):
        report_data['inside' if idx else 'outside']=consolidate(scene,b,idx,col,details)
        print('packed',b,idx,round(time.monotonic()-begin,2),mem(),flush=True)
    for child in children:scene.collection.children.unlink(child)
    scene.name='外观与室内 · '+b
    scene['source']=source
    scene['origin']='V01 / EGM2008 display'
    bpy.data.orphans_purge(do_recursive=True)
    scene.view_layers[0].update()
    lookup=LOOKUP/(b+'.json.gz')
    write(lookup,dict(part_id=part(b)['part_id'],source_sha=source,
        columns=['component_id','role','mesh','vertex_start','vertex_count','face_start','face_count','room_id'],parts=details))
    report_data['lookup_sha']=digest(lookup)
    # Blender can retain an unused library handle until the next save/load.
    for source_lib in list(bpy.data.libraries):
        users=[q for q in source_lib.users_id if q.users]
        assert not users,(source_lib.name,[x.name for x in users[:4]])
    dst=WORK/(b+'_display_candidate.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dst),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    assert not bpy.data.libraries and s['source']==source
    for block in (report_data['outside'],report_data['inside']):
        g=bpy.data.collections[block['name']]
        for r in block['merged']+block['retained']:
            ob=g.objects[r['name']]
            assert r['sha']==objectsigs(ob),(b,r['name'],'saved changes')
        assert sum(len(o.data.polygons)for o in g.objects if o.type=='MESH')==block['faces']
    assert digest(src)==source
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dst.replace(path)
    report_data.update(passed=True,sha256=digest(path),bytes=path.stat().st_size,elapsed_s=time.monotonic()-begin)
    write(report,report_data)
    print('REOPENED',b,report_data['outside']['faces'],report_data['inside']['faces'],round(report_data['elapsed_s'],2),mem(),flush=True)
    gc.collect()
def run(seq):
    for path in (CACHE,REPORT,LOOKUP):path.mkdir(exist_ok=True,parents=True)
    allc=sorted(r['part_id'][-6:]for r in BASE['detailed'])
    cases=allc if 'all' in seq else [b for b in seq if b in allc]
    if 'ready' in seq:cases=[b for b in allc if (LIB/(b+'.blend')).exists() and b!='000136']
    for b in cases:
        try:one(b,'force' in seq)
        except Exception:
            write(WORK/('pack_error_'+b+'.json'),{'part':b,'error':traceback.format_exc()})
            raise
if __name__=='__main__': run(sys.argv[sys.argv.index('--')+1:])

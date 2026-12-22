"""R17.2. Retain the signed input library, every vertex control and top-level ID.
Rebuild only entire islands. GN uses persistent vertex IDs on its unchanged input mesh.
A separate editable mesh carries the swept surfaces and their source-component mapping."""
import sys,os,bpy,numpy as np,hashlib,time
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
import link_land172 as land
PLAN_DIR=PLAN/'圆管实体与机械接口'
PROBE=VER/'细杆与接头'
STAMP=PROBE/'线形修订总表.json'
KEY='r172_tube_id'
SKIP='r172_rod_excluded'
FACE='r172_component_index'
MOD='R17.2 · 细杆与弯接'
TRIAL=EXPORT/'构件近景重开.blend'
TRIALLOG=TEMP/'接点试装.json'
def summary(chain):
    rows=Counter(e['case'] for e in chain)
    rows.update(dict(pieces=len(chain),original_segments=sum(len(e['original']) for e in chain),
                arcs=sum(a[0]=='arc' for e in chain for a in e['turns']),
                ellipses=sum(a[0]=='ellipse' for e in chain for a in e['turns']),
                angled=sum(a[0]=='bisector' for e in chain for a in e['turns']),
                coaxial=sum(a[0]=='straight' for e in chain for a in e['turns'])))
    return rows
def addgroup(asset,exclusion,ident):
    tree=bpy.data.node_groups.new(MOD+' · '+ident,'GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(t,name,x,y):
        n=tree.nodes.new(t);n.label=name;n.location=(x,y);return n
    wire=tree.links.new
    inp=node('NodeGroupInput','登记版顶点',-260,315)
    out=node('NodeGroupOutput','当前显示',585,265)
    ix=node('GeometryNodeInputIndex','原始顶点序号',-631,-343)
    ref=node('GeometryNodeObjectInfo','对应源部件的整岛选择',-681,89)
    repl=node('GeometryNodeObjectInfo','编辑弯管和接头',-24,-213)
    for n,o in ((ref,exclusion),(repl,asset)):
        n.transform_space='ORIGINAL';n.inputs['Object'].default_value=o;n.inputs['As Instance'].default_value=False
    flag=node('GeometryNodeInputNamedAttribute','完整旧管岛',-670,-189)
    flag.data_type='BOOLEAN';flag.inputs['Name'].default_value=SKIP
    sample=node('GeometryNodeSampleIndex','按点对齐',-368,-5)
    sample.domain='POINT';sample.data_type='BOOLEAN';sample.clamp=False
    wire(ref.outputs['Geometry'],sample.inputs['Geometry'])
    wire(flag.outputs['Attribute'],sample.inputs['Value'])
    wire(ix.outputs['Index'],sample.inputs['Index'])
    delete=node('GeometryNodeDeleteGeometry','原属性和其余实体不动',-16,266)
    delete.domain='POINT';delete.mode='ALL'
    wire(inp.outputs['Geometry'],delete.inputs['Geometry']);wire(sample.outputs['Value'],delete.inputs['Selection'])
    join=node('GeometryNodeJoinGeometry','同一坐标系',287,281)
    wire(delete.outputs['Geometry'],join.inputs['Geometry']);wire(repl.outputs['Geometry'],join.inputs['Geometry'])
    wire(join.outputs['Geometry'],out.inputs['Geometry'])
    tree['source_transform']='original_local';tree[KEY]=ident
    return tree
def mapped(surface,source,items):
    if not source.uv_layers:return
    # Non-overlapping seams along each tube, distance-scaled UVs for the existing trim slots.
    uv=np.zeros((len(surface.loops),2),'f')
    fi=pull(surface.polygons,'loop_start','i')
    for r in items:
        sides=r['sides'];n=r['frames']-(not r['loop']);s=int(fi[r['face']])
        i,j=np.indices((n,sides))
        uv[s:s+4*sides*n]=np.stack([np.stack([(j+u)/sides,(i+v)/n],axis=-1)for u,v in [(0,0),(1,0),(1,1),(0,1)]],axis=-2).reshape(-1,2)
        if not r['loop']:
            a=np.arange(sides)*np.pi*2/sides;v=.5+.5*np.stack([np.cos(a),np.sin(a)],-1)
            for j in (0,1):
                b=s+n*sides*4+3*sides*j
                aa,bb=(v,np.roll(v,-1,axis=0))if j else(np.roll(v,-1,axis=0),v)
                uv[b:b+3*sides]=np.stack([np.full_like(v,.5),aa,bb],1).reshape(-1,2)
    for src in source.uv_layers:
        surface.uv_layers.new(name=src.name,do_init=False).uv.foreach_set('vector',uv.ravel())
def carve(original,t,data,ident):
    q=t['spec'];m=original.data
    assert len(m.vertices)==q['q'] and len(m.polygons)==q['total'] and not original.modifiers
    assert np.max(abs(np.array(original.matrix_world)-q['matrix']))<.000002,(ident,original.name)
    assert [s.material.name for s in original.material_slots]==q['slots'],(ident,original.name)
    pre=t['range'];buf={a:data[pre+a]for a in ['cut','local','f','slot','sm','owners']}
    assert len(buf['cut'])==t['cut'] and len(buf['local'])==t['added']
    mask=np.zeros(q['q'],'?');mask[buf['cut']]=True
    ids=pull(m.loops,'vertex_index','i');base=pull(m.polygons,'loop_start','i')
    drop=mask[ids]
    lower=np.minimum.reduceat(drop,base);upper=np.maximum.reduceat(drop,base)
    assert np.array_equal(lower,upper)and mask.sum()==t['cut'],(ident,'partial polygon')
    del_n=int(lower.sum())
    e=bpy.data.meshes.new('替换索引 '+ident);e.vertices.add(len(mask))
    e.attributes.new(SKIP,'BOOLEAN','POINT').data.foreach_set('value',mask);e.update()
    aux=bpy.data.objects.new('索引 '+ident,e);aux['input_vertices']=len(mask);aux['selection_only']=True
    n=mesh('连续实体 '+ident,buf['local'],buf['f'],buf['slot'],[q.material for q in original.material_slots])
    n.polygons.foreach_set('use_smooth',np.ascontiguousarray(buf['sm'],'?'))
    n.attributes.new(FACE,'INT','FACE').data.foreach_set('value',np.ascontiguousarray(buf['owners']+1,'i'))
    mapped(n,m,t['items']);n.update()
    extra=bpy.data.objects.new('实体 '+ident,n)
    extra[KEY]=ident;extra['component_id']='tube/'+ident
    extra['original_object']=original.name;extra['source_part']=ident.split('_')[0]
    extra['assumption']='inferred';extra['role']='continuous_swept_tubes'
    ob=original.copy();ob.name=original.name;ob[KEY]=ident;ob['r172_rod_source']=original.name
    mod=ob.modifiers.new(name=MOD,type='NODES');mod.node_group=addgroup(extra,aux,ident)
    assert not ob.library and ob.data.library
    return ob,dict(id=ident,library_object=original.name,base_vertices=q['q'],base_faces=q['total'],new_vertices=t['added'],new_faces=t['faces'],
          cut_vertices=t['cut'],cut_faces=del_n,source_mesh=digest_m(m),insert_sha=digest_m(n),mask=hashlib.sha256(mask.tobytes()).hexdigest(),measure=summary(t['items']))
def index(s):
    keys=defaultdict(dict)
    for o in s.objects:
        if o.type!='MESH':continue
        lib=o.library or o.data.library
        if not lib:continue
        path=Path(bpy.path.abspath(lib.filepath)).resolve()
        if path.parent not in (LIBS.resolve(),PILOT.resolve()):continue
        name=o.get('r172_rod_source',o.name)
        assert name not in keys[path.stem],(name,path.stem)
        keys[path.stem][name]=o
    return keys
def install(s,keys=None):
    source=read(STAMP);by=index(s);sub={};ledger=[];detail={};totals=Counter();kset=set()
    for k,rec in source['per_object'].items():
        if keys and k not in keys:continue
        if k not in by or not rec.get('record'):continue
        f=PLAN_DIR/(k+'.json.gz')
        assert digest(f)==rec['record']
        job=read(f);path=PLAN_DIR/job['file'];assert digest(path)==rec['sha']
        with np.load(path)as data:
            for t in job['targets']:
                src=by[k].get(t['name'])
                if src is None:
                    assert t['name'].startswith('R17_In_'),(k,t['name'])
                    continue
                addr=k+'_'+t['range']
                lib=src.library or src.data.library
                if k not in kset:
                    assert digest(Path(bpy.path.abspath(lib.filepath)).resolve())==job['source'],k
                    kset.add(k)
                sub[src],pair=carve(src,t,data,addr);ledger.append(pair);totals.update(pair['measure'])
                detail[addr]=dict(name=t['name'],key=k,source=job['source'],piece_order=t['items'])
    land.swap(s,sub)
    print('rod objects',len(sub),'source files',len(kset),'effective',dict(totals),flush=True)
    s['r172_rod_task']='保留签收版数据，按原顶点序号整段替换。关闭同名节点修饰器可回看原造型。'
    s['r172_rod_pieces']=int(totals['pieces'])
    return dict(totals=totals,rows=ledger,source_libraries=sorted(kset),inputs=digest(STAMP)),detail
def active_helpers(o):
    mod=o.modifiers.get(MOD)
    assert mod and mod.show_render and mod.show_viewport and mod.node_group[KEY]==o[KEY]
    inputs=[n.inputs['Object'].default_value for n in mod.node_group.nodes if n.bl_idname=='GeometryNodeObjectInfo']
    assert len(inputs)==2 and not any(q.users_collection for q in inputs)
    return next(q for q in inputs if q.get(KEY)),next(q for q in inputs if q.get('selection_only'))
def verify(s,rec,detail):
    s.view_layers[0].update()
    dg=bpy.context.evaluated_depsgraph_get()
    targets={o[KEY]:o for o in s.objects if o.get(KEY)}
    assert len(rec['rows'])==len(targets)==len(detail)
    totals=Counter();err=0.;evidence=[]
    for r in rec['rows']:
        ident=r['id'];o=targets[ident]
        asset,index=active_helpers(o)
        m=asset.data;src=o.data
        assert digest_m(m)==r['insert_sha']and digest_m(src)==r['source_mesh']and o.data.library
        mask=pull(index.data.attributes[SKIP].data,'value','?')
        assert hashlib.sha256(mask.tobytes()).hexdigest()==r['mask']and mask.sum()==r['cut_vertices']
        res=o.evaluated_get(dg).data
        n=r['base_vertices']-r['cut_vertices'];f=r['base_faces']-r['cut_faces']
        assert len(res.vertices)==n+r['new_vertices']and len(res.polygons)==f+r['new_faces'],(ident,len(res.vertices),n+r['new_vertices'],len(res.polygons),f+r['new_faces'])
        act=pull(res.attributes[FACE].data,'value','i');real=act>0
        assert real.sum()==len(m.polygons)
        assert np.array_equal(act[real],pull(m.attributes[FACE].data,'value','i'))
        ix=pull(res.polygons,'loop_start','i')
        c=pull(res.loops,'vertex_index','i')
        chosen=np.repeat(real,np.diff(np.r_[ix,len(c)]))
        a=c[chosen];b=c[~chosen]
        uv=pull(res.vertices,'co','f',3);ref=pull(m.vertices,'co','f',3)
        start=int(a.min());finish=int(a.max())+1
        assert np.array_equal(a-start,pull(m.loops,'vertex_index','i'))
        xyzerr=float(np.max(abs(uv[start:finish]-ref)))
        assert xyzerr<.000002 and np.array_equal(np.concatenate((uv[:start],uv[finish:])),pull(src.vertices,'co','f',3)[~mask])
        assert np.all((b<start)|(b>=finish))
        sm=pull(res.polygons,'use_smooth','?')
        assert np.array_equal(sm[real],pull(m.polygons,'use_smooth','?')),ident
        assert len(detail[ident]['piece_order'])==int(act.max())
        slot=pull(res.polygons,'material_index','i')[real];ixsrc=pull(m.polygons,'material_index','i')
        for material in np.unique(ixsrc):
            dest=np.unique(slot[ixsrc==material]);assert len(dest)==1
            linked=res.materials[int(dest[0])];stored=m.materials[int(material)]
            assert linked.original==stored.original,(ident,material,dest,linked.name,stored.name)
        # Each swept edge occurs twice, once in each direction. No end cap can remain at an interior ring.
        loop=a-start;c0=pull(m.polygons,'loop_start','i')
        nex=np.roll(loop,-1);nex[np.r_[c0[1:],len(loop)]-1]=loop[c0]
        p=loop.astype(np.int64)*len(ref)+nex;q=nex.astype(np.int64)*len(ref)+loop
        assert np.array_equal(np.sort(p),np.sort(q))and len(np.unique(p))==len(p)
        totals.update(r['measure']);err=max(err,xyzerr)
        evidence.append(dict(id=ident,actual_vertices=len(uv),actual_faces=len(act),max_m=xyzerr,manifold=True,old_islands_removed=True))
    assert dict(totals)==rec['totals']
    return dict(verified=True,totals=totals,objects=len(evidence),files=len(rec['source_libraries']),report=evidence,vertex_max_m=err)
def trial(do):
    if do:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s=bpy.context.scene
        sel=sys.argv[sys.argv.index('--')+2:]
        keys=sel or list(read(STAMP)['per_object'])
        for k in keys:
            t=read(PLAN_DIR/(k+'.json.gz'))
            p=PILOT/(k+'.blend')
            if not p.is_file():p=LIBS/(k+'.blend')
            with bpy.data.libraries.load(str(p),link=True)as(a,d):
                d.objects=[r['name']for r in t['targets']]
            c=bpy.data.collections.new('Test_'+k);s.collection.children.link(c)
            for obj in d.objects:c.objects.link(obj)
        s.view_layers[0].update();base,detail=install(s,keys)
        save(s,TRIAL);write(TRIALLOG,dict(base=base,details=detail,sha=digest(TRIAL)))
    else:
        js=read(TRIALLOG);assert digest(TRIAL)==js['sha']
        bpy.ops.wm.open_mainfile(filepath=str(TRIAL),load_ui=False,use_scripts=False)
        v=verify(bpy.context.scene,js['base'],js['details'])
        print('passed',v['totals'],v['objects'],flush=True);write(PROBE/'全源独立导入复验.json',dict(v,digest=digest(TRIAL)))
if __name__=='__main__':trial('make'in sys.argv)

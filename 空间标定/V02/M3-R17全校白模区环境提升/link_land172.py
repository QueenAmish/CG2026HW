"""Exact registered node edits for approach, earth, roots and native soil masks."""
from pathlib import Path
import sys,bpy,math,numpy as np,json
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
import grade_bake171 as gb
import sward_edges171 as gate
import plant_guard172 as guard
from north_io17 import get_xyz
from collections import defaultdict
APP=PLAN/'入户全图接合172.json'
PACK=PLAN/'入户全图接合172.npz'
GATES=PLAN/'入户地被退出172.npz'
CAVITY=PLAN/'入户地下室让位172.json'
ROADS_G='R17.2 · 室外通行与墙芯收口'
HIDE='r172_setback_on_native_ground'
BACK='r172_original_ground'
IDENT='R172/'
def swap(scene,objects):
    patch={}
    def local(source):
        if source in patch:return patch[source]
        kids=[(c,local(c))for c in source.children]
        mods=[(a,objects[a])for a in source.objects if a in objects]
        if not mods and not any(c!=v for c,v in kids):patch[source]=source;return source
        dest=source.copy()if source.library else source
        for a,b in mods:dest.objects.unlink(a);dest.objects.link(b)
        for x,y in kids:
            if x!=y:dest.children.unlink(x);dest.children.link(y)
        if dest!=source:
            dest.name=source.name;dest['r172_native_collection']=source.name
        patch[source]=dest;return dest
    for a in list(scene.collection.children):
        b=local(a)
        if a!=b:scene.collection.children.unlink(a);scene.collection.children.link(b)
    scene.view_layers[0].update()
    assert all(o in scene.objects.values() for o in objects.values())
def display_mask(o,active,title):
    assert len(active)==len(o.data.vertices)
    o.data.attributes.new(HIDE,'BOOLEAN','POINT').data.foreach_set('value',np.ascontiguousarray(active,bool))
    g=bpy.data.node_groups.get('R17.2 · 入户退让')
    if not g:
        g=bpy.data.node_groups.new('R17.2 · 入户退让','GeometryNodeTree')
        for s in ['INPUT','OUTPUT']:g.interface.new_socket(name='Geometry',socket_type='NodeSocketGeometry',in_out=s)
        x=g.nodes.new('NodeGroupInput');x.location=(-446,155)
        y=g.nodes.new('NodeGroupOutput');y.location=(207,142)
        delta=g.nodes.new('GeometryNodeDeleteGeometry');delta.domain='POINT'
        keep=g.nodes.new('GeometryNodeInputNamedAttribute');keep.data_type='BOOLEAN';keep.location=(-463,-90)
        keep.inputs['Name'].default_value=HIDE
        g.links.new(x.outputs[0],delta.inputs[0]);g.links.new(keep.outputs['Attribute'],delta.inputs['Selection']);g.links.new(delta.outputs[0],y.inputs[0])
    m=o.modifiers.new(title,'NODES');m.node_group=g;o.modifiers.move(len(o.modifiers)-1,0)
    o[HIDE]=int(active.sum())
def connected(m,roots):
    edges=pull(m.edges,'vertices','i',2)
    parent=np.arange(len(m.vertices),dtype='i')
    for _ in range(90):
        prev=parent.copy()
        a,b=parent[edges].T
        np.minimum.at(parent,a,b);np.minimum.at(parent,b,a);parent=parent[parent]
        if np.array_equal(parent,prev):break
    assert np.all(parent[edges[:,0]]==parent[edges[:,1]])
    key=np.array(roots,'i');return np.isin(parent,parent[key])
def pave_slot(label,k):
    colors=['655f51','a69c89','c6bdad','bda995','b1a48e','aba79c','926955','875f50','ada195','aa9e8e','666660','818993']
    rough=[.91,.76,.80,.74,.81,.755,.86,.83,.87,.69,.92,.73]
    return shader('入户实铺 · '+label,colors[k],rough[k],.19 if k<6 else .28,.26,0.,.0018 if k==4 else .00082,75 if k>4 else 53)
def branches(s,C,act):
    info=read(APP);assert info['base']==BASE_SHA172 and digest(PACK)==info['panels']
    result={}
    with np.load(PACK)as bag:
        for k,d in info['paths'].items():
            codes=sorted(uid['part_id'][-6:]for uid in d['paths'])
            if not set(codes).issubset(set(act)):continue
            v=bag[k+'v'];f=bag[k+'f'];id=bag[k+'m'];pa=bag[k+'parents']
            m=mesh('原场地三角面上分缝 · '+k,v,f,id,[pave_slot(t,i)for i,t in enumerate(d['material'])])
            for i,t in enumerate(['surface_index','origin_face','paver_id']):
                m.attributes.new('r172_'+t,'INT','FACE').data.foreach_set('value',np.ascontiguousarray(pa[:,i],dtype='i'))
            obj=bpy.data.objects.new('入户步道 · '+'、'.join(i[-3:]for i in dict.fromkeys(codes)),m);C.objects.link(obj)
            ident=IDENT+'APPROACH/'+k
            fill_attributes(obj,dict(component_id=ident,role=d['role'],linked_parts=codes,origin_guard=BASE_SHA172,
                 hypothesis='inferred_display_only',width_or_surface_approved=False,contact_index=digest(APP),source='R17.1公共地表与第25批门阶',
                 status='preview',plates=d['metrics']['plates'],version='R17.2'))
            result[ident]=dict(sig=digest_m(m),codes=codes,verts=len(v),faces=len(f),plates=d['metrics']['plates'],curbs=d['metrics']['curb_segments'])
    return result
def excise(s,C,selected):
    data=read(CAVITY);assert data['base']==BASE_SHA172
    gb.SRC=PLAN;result={};swaplist={}
    wall=shader('接合内缘 · 原土层','715b45',.93,.21,.22,0.,.002)
    for key,spec in data['changes'].items():
        codes=set(spec['slab_codes'])
        if not codes.issubset(selected):continue
        root=next(x for x in s.objects if cid(x)==key and not x.hide_render)
        assert root.library and not root.modifiers
        o=root.copy();o.data=root.data.copy();o.name=root.name
        # Old stage attributes and the original corner domains are copied to descendants.
        # The exact split must fill the whole former XY triangle with zero added ground elsewhere.
        lookup,parents,refs,xyz,j,units,note=gb.qualified(o,spec)
        m=o.data;mt=np.asarray(o.matrix_world)
        starts=pull(m.polygons,'loop_start','i')
        keep=np.ones(len(m.polygons),bool);keep[lookup]=False
        counts=pull(m.polygons,'loop_total','i')
        original=np.flatnonzero(keep)
        loops=np.repeat(keep,counts)
        old=pull(m.loops,'vertex_index','i')[loops]
        loop=np.r_[old,j.ravel()].astype('i')
        st=np.r_[0,np.cumsum(np.r_[counts[keep],np.full(len(j),3,'i')][:-1])].astype('i')
        base=np.r_[original,parents].astype('i')
        new=bpy.data.meshes.new(m.name[:32]+' · 入户剪裁')
        new.vertices.add(len(xyz));new.vertices.foreach_set('co',xyz.ravel())
        new.loops.add(len(loop));new.loops.foreach_set('vertex_index',loop)
        new.polygons.add(len(base));new.polygons.foreach_set('loop_start',st)
        for mat in m.materials:new.materials.append(mat)
        new.update(calc_edges=True)
        for t in m.keys():new[t]=m[t]
        for a in m.attributes:
            if a.name.startswith('.')or a.domain!='FACE':continue
            typ={'INT':'i','BOOLEAN':'?','FLOAT':'f'}[a.data_type]
            attr=new.attributes.get(a.name)or new.attributes.new(a.name,a.data_type,a.domain)
            attr.data.foreach_set('value',np.ascontiguousarray(pull(a.data,'value',typ)[base],dtype=typ))
        for name,vals in [('r172_surface_parent',base),('r172_below_floor',np.r_[np.zeros(len(original),'i'),units].astype('i'))]:
            new.attributes.new(name,'INT','FACE').data.foreach_set('value',vals)
        gb.copyedges(m,new)
        new.update()
        if m.has_custom_normals:
            normals=pull(m.corner_normals,'vector','f',3)
            new.normals_split_custom_set(np.r_[normals[loops],np.zeros((len(j)*3,3),'f')])
        new.update()
        assert np.array_equal(pull(new.vertices,'co','f',3)[:len(m.vertices)],pull(m.vertices,'co','f',3))
        assert np.array_equal(pull(new.polygons,'material_index','i'),pull(m.polygons,'material_index','i')[base])
        assert not new.validate(clean_customdata=False)
        oldmat=gb.saved(o);o[BACK]=root.data;gb.retile(o,new,oldmat)
        o['r172_region_new']=spec['digest'];o['r172_active_subjects']=sorted(codes)
        swaplist[root]=o
        with np.load(PLAN/spec['file'])as a:
            vs=a['walls'].astype('f').reshape(-1,3);fs=np.arange(len(vs),dtype='i').reshape(-1,4)
            skin=mesh('土层垂直回口 · '+key.split('/')[-3],vs,fs,np.zeros(len(fs),'i'),[wall])
            c=bpy.data.objects.new('贴地下墙芯回口 · '+key,skin);C.objects.link(c)
            fill_attributes(c,dict(component_id=IDENT+'CUT/'+key,owner_codes=sorted(codes),role='basement_cut_return_preview',
                  origin_guard=BASE_SHA172,evidence='inferred',source=spec['digest'],version='R17.2'))
        result[key]=dict(base_id=root.name,base=gb.fingerprint(root.data),active=gb.fingerprint(new),return_id=cid(c),return_sha=digest_m(skin),source_unchanged_vertices=len(m.vertices),
              source_unchanged_faces=len(original),removed_area_m2=spec['area'],changed=spec['old'],subjects=sorted(codes),**note)
    swap(s,swaplist);return result
def mask_new(s,exclusions):
    # Add the new sites to the existing *off-scene* XY support mesh, before
    # the reach-dependent blade test. Original plant scale and source points stay put.
    old=gate.host(s)
    with np.load(GATES)as a:points=a['tri']
    prev=old.modifiers[0].node_group
    o=old.copy();o.name=old.name
    g=prev.copy();o.modifiers[0].node_group=g
    g.name='R17.2 · 道路与门阶统一停草'
    n=next(n for n in g.nodes if n.bl_idname=='GeometryNodeObjectInfo'and n.get(gate.TAG))
    ref=n.inputs['Object'].default_value
    assert not ref.users_collection
    v=points.reshape(-1,2);xyz=np.c_[v,np.zeros(len(v),'f')]
    fs=np.arange(len(v),dtype='i').reshape(-1,3)
    mr=bpy.data.meshes.new('门阶与支路 XY · 仅量距');mr.from_pydata(xyz.tolist(),[],fs.tolist());mr.update()
    seen=bpy.data.objects.new('原位入户停草边线 · 不作地面',mr)
    fill_attributes(seen,dict(component_id='R172/INTERFACE/DISABLED_TURF',source=digest(GATES),role='offscene_xy_only'))
    extra=g.nodes.new('GeometryNodeObjectInfo');extra.transform_space='ORIGINAL';extra.inputs['Object'].default_value=seen;extra.inputs['As Instance'].default_value=False
    extra.label='门阶、入户和组团支路';extra.location=(n.location.x-85,n.location.y+293)
    dest=[l.to_socket for l in n.outputs['Geometry'].links];assert dest
    join=g.nodes.new('GeometryNodeJoinGeometry');join.location=(n.location.x+245,n.location.y+165)
    for slot in dest:g.links.new(join.outputs[0],slot)
    g.links.new(n.outputs['Geometry'],join.inputs[0]);g.links.new(extra.outputs['Geometry'],join.inputs[0])
    import align172 as align
    tech,grade=align.corrected();align.wire(g,tech)
    exclusions=set(exclusions)|set(align.root_updates())
    o['r172_guard']=digest(GATES)
    bvh=BVHTree.FromPolygons(xyz,fs,all_triangles=True)
    swaps={old:o};counts=Counter()
    # Real point emitters and old root geometry must follow the new path exclusions too.
    for root in list(s.objects):
        if root.hide_render or root.type!='MESH' or root==old:continue
        blocked=None
        if root.get('r17_root_support_controls'):
            record=json.loads(root['r17_root_support_controls'])
            hits=[y['tip_ring_start'] for y in record if y.get('tree')in exclusions]
            if hits:
                blocked=connected(root.data,hits);counts['root_returns']+=len(hits)
        elif '草叶和林下地被' in root.name:
            xyz0=get_xyz(root);bx=(xyz0[:,0]>=97)&(xyz0[:,0]<452)&(xyz0[:,1]>125)&(xyz0[:,1]<305)
            blocked=np.zeros(len(xyz0),bool)
            for i in np.flatnonzero(bx):
                p=xyz0[i]
                q=bvh.find_nearest((p[0],p[1],0.),.51)
                if q[0]is not None:blocked[i]=True
            counts['understory']+=int(blocked.sum())
        if blocked is None or (not blocked.any() and '草叶和林下地被'not in root.name):continue
        patch=root.copy();patch.data=root.data.copy();patch.name=root.name
        if '草叶和林下地被'in root.name:counts['reseated_patch_plants']+=align.move_points(patch,grade)
        if blocked.any():display_mask(patch,blocked,'退让门阶和实楼')
        swaps[root]=patch
    swap(s,swaps);s['r172_mask_count']=sum(counts.values())
    return dict(source=digest(GATES),reaches=3,corrected=tech['source'],controlled=s['r172_mask_count'],previous_signature=ref.get(gate.TAG),**counts)
def tie(s,active):
    roads=bpy.data.collections.new(ROADS_G);s.collection.children.link(roads)
    enabled=set(900339 if k=='SCX339'else int(k)for k in active)
    gates=guard.apply(s);assert gates['passed']
    cuts=excise(s,roads,enabled)
    profiles=branches(s,roads,active)
    grass=mask_new(s,set(gates['features']))
    return dict(trees=gates,cuts=cuts,approaches=profiles,guard=grass)
def verify(s,receipt):
    report=guard.review(s);assert report['passed'] and report['features']==receipt['trees']['features']
    names={cid(q):q for q in s.objects if q.type=='MESH'and not q.hide_render}
    for label,record in receipt['approaches'].items():
        o=names[label];assert digest_m(o.data)==record['sig']
        assert all(key in o.data.attributes for key in ['r172_surface_index','r172_origin_face','r172_paver_id'])
    for k,row in receipt['cuts'].items():
        x=names[k];ref=x[BACK];count=row['source_unchanged_vertices']
        assert gb.fingerprint(x.data)==row['active'] and gb.fingerprint(ref)==row['base']
        assert np.array_equal(pull(x.data.vertices,'co','f',3)[:count],pull(ref.vertices,'co','f',3))
        assert digest_m(names[row['return_id']].data)==row['return_sha']
    g=gate.host(s);assert g.get('r172_guard')==digest(GATES)
    group=g.modifiers[0].node_group
    refs=[z.inputs['Object'].default_value for z in group.nodes if z.type=='OBJECT_INFO'and z.inputs.get('As Instance')]
    assert any(r and r.get('source')==digest(GATES)and not r.users_collection for r in refs)
    assert any(r and r.get('source')==receipt['guard']['corrected'] and not r.users_collection for r in refs)
    assert group.get('r172_placement_guard')==receipt['guard']['corrected']
    assert sum(o.get(HIDE,0)for o in s.objects)>=receipt['guard']['understory']
    return dict(passed=True,tree_clearance=report['individuals'],intact_grade_tiles=len(receipt['cuts']),
             groups=len(receipt['approaches']),plates=sum(r['plates']for r in receipt['approaches'].values()),
             curbs=sum(r['curbs']for r in receipt['approaches'].values()),grass=receipt['guard'])
if __name__=='__main__':
    from director17 import import_groups
    trial=TEMP/'学校接合172试验.blend'
    log=trial.with_suffix('.json')
    if 'make'in sys.argv:
        bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;properties(s)
        use=[n for n in read(VER/'连续环境重开.json')['site_collections']if n=='连续地表与道路水体'or '园林'in n or '林荫'in n or '矮'in n or '短草'in n]
        import_groups(s,SURF,use);s.view_layers[0].update()
        stat=tie(s,list(read(APP)['contact_sha']))
        print('verified',verify(s,stat));write(log,stat)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(trial),compress=True)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(trial),load_ui=False,use_scripts=False)
        r=verify(bpy.context.scene,read(log));print('verified',r,flush=True)

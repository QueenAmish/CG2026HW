"""Surface-sensitive litter and turf. The exact hard surfaces are referenced by the scatter graph only.
Keep the original 1,127,626 source faces and their stable IDs. A non-rendered stored mesh constrains reach.
"""
from pathlib import Path
import sys,bpy,numpy as np,math,hashlib,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
import sward171 as turf
DOMAIN=PLAN/'真实台阶停草域.npz'
META=VER/'实板与门阶停草复核.json'
LOG=VER/'矮草与步行面瞬态验证.json'
TAG='r171_exact_live_mesh'
ID='R171/CLEARANCE/PATHS'
TRIAL=TEMP/'矮茬实物避让节点.blend'
def host(scene):
    return next(x for x in scene.objects if cid(x)==turf.PREFIX+'DISPERSION')
def implant(scene):
    o=host(scene)
    active=o.modifiers[0].node_group
    if o.get(TAG):
        assert o[TAG]==digest(DOMAIN)
        return proof(scene)
    assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<.00005
    d=np.load(DOMAIN);vertices=d['xyz'];f=d['faces']
    key=digest(DOMAIN)
    assert read(META)['hash']==key
    m=bpy.data.meshes.new('硬地轮廓参照 · 仅用于最近距离')
    m.vertices.add(len(vertices));m.vertices.foreach_set('co',vertices.astype('f').ravel())
    m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.astype('i').ravel())
    m.polygons.add(len(f));m.polygons.foreach_set('loop_start',3*np.arange(len(f),dtype='i'))
    m.update(calc_edges=True)
    q=bpy.data.objects.new('98 栋 · 原实面净空边界 · 不可见量距参照',m)
    q['component_id']=ID;q['role']='diagnostic_footprint_not_site_surface';q[TAG]=key
    q['source']='实板与门阶停草复核.json'
    q['scope']='R17.1 · 面域只作 XY 退让约束，图面投影高度无现实语义。'
    # Use a bare unlinked datablock. Neither the ray scene nor an orbital view should show this mesh.
    methods=[]
    green=active.copy();green.name='R17.1 · 草土与首层实体步口'
    o['r171_sward_parent_graph']=active;o.modifiers[0].node_group=green
    g=green;nodes=g.nodes
    def node(kind,name,x,y):
        v=nodes.new(kind);v.name=v.label=name;v.location=(x,y);v.width=169;v[TAG]=1
        return v
    def link(a,b):
        if isinstance(a,bpy.types.NodeSocket):g.links.new(a,b)
        else:b.default_value=a
    def mathnode(mode,x,y,name,a,b):
        v=node('ShaderNodeMath',name,x,y);v.operation=mode;link(a,v.inputs[0]);link(b,v.inputs[1]);return v.outputs[0]
    for n_ in list(nodes):
        if n_.bl_idname!='GeometryNodeInstanceOnPoints':continue
        source=n_.inputs['Instance'].links[0].from_node
        library=source.inputs['Collection'].default_value
        # True furthest possible blade, including tip bends, pitched soil and random rotation.
        radius=max(np.linalg.norm(pull(p.data.vertices,'co','f',3),axis=1).max()for p in library.objects)
        methods.append((n_,radius,library.name))
    assert len(methods)==3,len(methods)
    X=min(n.location.x for n,r,_ in methods)-1395
    Y=min(n.location.y for n in nodes)-470
    base=node('GeometryNodeObjectInfo','边界参照 · 米制',X,Y)
    base.transform_space='ORIGINAL';base.inputs['Object'].default_value=q;base.inputs['As Instance'].default_value=False
    xy=node('ShaderNodeVectorMath','投影到东、北轴',X,Y-287);xy.operation='MULTIPLY'
    coord=node('GeometryNodeInputPosition','待生成的实物根点',X-207,Y-335);link(coord.outputs[0],xy.inputs[0])
    xy.inputs[1].default_value=(1.,1.,0.)
    dist=node('GeometryNodeProximity','单栋净面最近沿',X+221,Y);dist.target_element='FACES'
    link(base.outputs['Geometry'],dist.inputs[0])
    v=[u for u in dist.inputs if u.type=='VECTOR'and u.enabled]
    assert len(v)==1,[i.name for i in dist.inputs]
    link(xy.outputs[0],v[0]);dz=dist.outputs['Distance']
    safe=mathnode('SUBTRACT',X+444,Y,'留 4 毫米清扫带',dz,.004)
    log=[]
    for j,(n,r,name)in enumerate(methods):
        y=Y-518*j
        h=mathnode('GREATER_THAN',X+658,y,'完整叶片起点 '+str(j+1),safe,.011 if j!=2 else .022)
        gate=mathnode('MULTIPLY',X+859,y,'保留原有物候与视距 '+str(j+1),h,n.inputs['Selection'].links[0].from_socket)
        link(gate,n.inputs['Selection'])
        # Limit the largest transformed dimension, including the z component on sloping land.
        current=n.inputs['Scale'].links[0].from_socket
        scales=node('ShaderNodeSeparateXYZ','叶片定尺 '+str(j+1),X+462,y-172)
        link(current,scales.inputs[0])
        hi=mathnode('MAXIMUM',X+655,y-175,'横向极限',scales.outputs[0],scales.outputs[1])
        hi=mathnode('MAXIMUM',X+854,y-180,'最大比例',hi,scales.outputs[2])
        reach=mathnode('MULTIPLY',X+1060,y-167,'实际半径含叶尖',hi,float(r+.0014))
        gain=mathnode('DIVIDE',X+1272,y-171,'净空约束比例',safe,reach);gain.node.use_clamp=True
        cut=node('ShaderNodeVectorMath','贴边短茬 '+str(j+1),X+1492,y-74);cut.operation='SCALE'
        link(current,cut.inputs[0]);link(gain,cut.inputs['Scale'])
        link(cut.outputs[0],n.inputs['Scale'])
        log.append([name,r.item(),len(library.objects)])
    green['r171_control_radii']=json.dumps(log,ensure_ascii=False)
    o[TAG]=key
    scene.view_layers[0].update()
    return proof(scene)
def proof(s):
    o=host(s);ng=o.modifiers[0].node_group
    direct=next(v for v in ng.nodes if v.bl_idname=='GeometryNodeObjectInfo'and v.get(TAG))
    ob=direct.inputs['Object'].default_value
    info=np.load(DOMAIN)
    ok=cid(ob)==ID and digest(DOMAIN)==o.get(TAG)==ob.get(TAG)and not ob.users_collection
    ok=ok and np.array_equal(pull(ob.data.vertices,'co','f',3),info['xyz'])and np.array_equal(pull(ob.data.loops,'vertex_index','i').reshape(-1,3),info['faces'])
    instances=[v for v in ng.nodes if v.bl_idname=='GeometryNodeInstanceOnPoints']
    test=all(n.inputs[t].links[0].from_node.get(TAG,0)==1 for t in ['Selection','Scale']for n in instances)
    return dict(passed=bool(ok and len(instances)==3 and test),hash=o.get(TAG),rules=json.loads(ng['r171_control_radii']),controls=len(ob.data.polygons),
            separations=len(instances),actual_collection_count=len(ob.users_collection),emitter_source_faces=len(o.data.polygons))
def revert(s):
    h=host(s)
    if h.get(TAG):
        h.modifiers[0].node_group=h['r171_sward_parent_graph'];del h['r171_sward_parent_graph'];del h[TAG];s.view_layers[0].update()
def arrange():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    with bpy.data.libraries.load(str(SURF),link=False)as(av,to):
        to.collections=[turf.GROUP]
    s.collection.children.link(to.collections[0]);c=bpy.data.cameras.new('原景核查近地');cam=bpy.data.objects.new('核查',c);s.collection.objects.link(cam)
    cam.location=(137.32,-106.63,21.35);s.camera=cam;s.view_layers[0].update()
    return s
def at(s,eye,check=False):
    h=host(s);s.camera.location=eye;s.camera.update_tag();s.view_layers[0].update()
    dg=bpy.context.evaluated_depsgraph_get();p=Vector(eye)
    probes=[];case={}
    for inst in dg.object_instances:
        if not inst.is_instance or not inst.parent or inst.parent.original!=h:continue
        mat=inst.matrix_world;pos=mat.translation
        if (pos-p).length>15.15:continue
        asset=inst.object.original;k=asset.name
        if k not in case:case[k]=float(np.max(np.linalg.norm(pull(asset.data.vertices,'co','f',3),axis=1)))
        r=case[k]*max(mat.to_scale())
        probes.append([*pos,r,hash(k)%1000009])
    assert len(probes)>0,(len(probes),'lost all instances')
    return np.array(probes)
def test():
    s=arrange()
    eyes={'H10':[137.32,-106.63,21.35],'H12':[131.31,-102.43,21.53],'L25':[128.281,241.183,18.555],
        '139':[156.,-44.5,23.8],'129':[35.89,-149.95,18.9],'D06':[658.,308.,12.07],
        'E07':[575.,-115.,17.68],'012':[60.4,309.87,16.0],'000011':[108.,462.,8.9],'000130':[823.,366.,9.91]}
    eyes['W10']=[-480.,-338.,14.69]
    eyes['W10_path']=[-467.31,-357.76,14.87]
    d=np.load(DOMAIN)
    tree=BVHTree.FromPolygons(d['xyz'].tolist(),d['faces'].tolist(),all_triangles=True)
    def check(values):
        p=np.array([tree.find_nearest((x,y,0.))[3]for x,y in values[:,:2]])
        m=p-values[:,3]
        return dict(instances=len(p),hard_overlap=int((p<.0001).sum()),less_than_reach=int((m<-.0004).sum()),limit=float(min(m)),within_35_cm=int(sum(p<.35)))
    start={}
    for k,eye in eyes.items():
        start[k]=check(at(s,eye))
        print('before',k,start[k],flush=True)
    rewrite=implant(s)
    assert rewrite['passed']
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(TRIAL),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(TRIAL),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    live=proof(s);assert live['passed']
    results={}
    for k,eye in eyes.items():
        z=at(s,eye)
        result=check(z)
        results[k]=result
        print('reopen',k,result,flush=True)
        assert result['less_than_reach']==result['hard_overlap']==0
    move={}
    for key in ('H10','L25','E07','W10_path'):
        point=np.asarray(eyes[key])
        def view(dx):
            a=at(s,point+[dx,0,0])
            return set(tuple(np.round(row,4))for row in a[np.linalg.norm(a[:,:3]-point,axis=1)<5.4])
        p=view(0.);q=view(.12);r=view(1.1)
        move[key]=[len(p),len(p^q),len(p^r)]
        assert p and p==q==r,(key,move[key])
    out=dict(passed=True,input=digest(SURF),local_reopen=digest(TRIAL),before=start,current=results,translation=move,proof=live,
             method='保存控制网格中分别移动真实相机，15.15米范围逐簇读变换及原型最大半径，对投影净距验算。几何与植被层分立。')
    write(LOG,out);print('stable',move,flush=True)
if __name__=='__main__':test()

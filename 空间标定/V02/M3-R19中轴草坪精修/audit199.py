"""Geometric contact and shader routing queries on the reopened campus, in metres."""
from pathlib import Path
import sys,bpy,numpy as np,hashlib,types,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context199 import *
from inspect198 import geom
from origin196 import camlog
from probe19 import xyz,Surface,Vector,BVHTree
from herb199 import blockers,index,ground
from mathutils import Euler
from mathutils.kdtree import KDTree
def reachable(n):
    live=set();todo=[n]
    while todo:
        node=todo.pop()
        if node in live:continue
        live.add(node)
        todo.extend(link.from_node for pin in node.inputs for link in pin.links)
    return live
def checkgraphs(s):
    d=check9('表层生长与墙脚')
    img=bpy.data.images['R199 · 根际磨损、低草生境与枯叶'];assert img.packed_file
    assert tuple(img.size)==(4096,4096) and img.colorspace_settings.name=='Non-Color'
    sig=hashlib.sha256(img.packed_file.data).hexdigest()
    assert sig==d['grid'],(sig,d['grid'])
    g=bpy.data.node_groups[d['soil']['group']];a=next(t for t in g.nodes if t.type=='GROUP_OUTPUT')
    out=a.inputs[0].links[0].from_node
    layers={}
    for strand in ['Base Color','Roughness','Normal']:
        nodes=reachable(out.inputs[strand].links[0].from_node)
        assert any(getattr(q,'image',None)==img for q in nodes)
        layers[strand]=len(nodes)
    users=[]
    for name in d['soil']['active_materials']:
        m=bpy.data.materials[name];q=next(t for t in m.node_tree.nodes if t.type=='OUTPUT_MATERIAL'and t.is_active_output)
        if getattr(q.inputs['Surface'].links[0].from_node,'node_tree',None)==g:users.append(name)
    assert len(users)==len(d['soil']['active_materials'])
    blades=[]
    for item in d['gn']:
        ob=s.objects[item['mesh']];g=bpy.data.node_groups[item['group']]
        assert any(m.node_group==g for m in ob.modifiers if m.type=='NODES')
        for node in item['layers']:
            f=g.nodes[node]
            for name in ('Selection','Scale'):
                nodes=reachable(f.inputs[name].links[0].from_node)
                assert any(q.bl_idname=='GeometryNodeImageTexture'and q.inputs['Image'].default_value==img for q in nodes)
            blades.append([item['mesh'],node])
    assert len(blades)==10
    return dict(outputs=users,shading=layers,image_sha=sig,instances=blades,packed=sum(bool(i.packed_file)for i in bpy.data.images))
def route_tree():
    a=[]
    for j,r in enumerate(routes()):
        ps=np.array(r['pts'])
        for p,q in zip(ps,ps[1:]):
            ln=np.linalg.norm(p[:2]-q[:2]);count=max(1,math.ceil(ln/.053))
            for k in range(count):a.append([*(p[:2]+k*(q[:2]-p[:2])/count),0.])
        a.append([*ps[-1,:2],0.])
    t=KDTree(len(a))
    for j,x in enumerate(a):t.insert(x,j)
    t.balance();return t
def contacts(s,h,bank):
    col=next(n for n in bpy.data.node_groups['R199 · 林下草层实体实例'].nodes if n.bl_idname=='GeometryNodeCollectionInfo').inputs['Collection'].default_value
    prototypes=sorted(col.objects,key=lambda o:o.name);assert len(prototypes)==60
    low=[]
    for j,p in enumerate(prototypes):
        assert int(p.name[:2])==j
        m=p.data;v=xyz(p);low.append(Vector(v[v[:,2].argmin()]))
        assert len(m.polygons) and 'R199叶基与尖'in m.color_attributes
    stations=route_tree()
    check=[];samples=0
    for name,p in check9('林下落点')['sites'].items():
        ob=s.objects[p['name']];m=ob.data
        assert len(m.vertices)==p['count'] and len(ob.modifiers)==1
        v=xyz(ob);size=len(v);samples+=size
        def attr(k,d=1):
            q=np.empty((size,d),'f'if d==3 or k=='radius'else 'i')
            m.attributes['r199_'+k].data.foreach_get('vector'if d==3 else'value',q.ravel())
            return q if d==3 else q[:,0]
        a=attr('scale',3);r=attr('spin',3);ids=attr('form');rad=attr('radius')
        clear=1.e3;miss=[];perp=[];offsets=[];extra=[]
        for j,(x,y,z)in enumerate(v):
            contact=ground(h,(x,y),z)
            bad=blockers(bank,x,y,z)
            if bad or contact is None:miss.append([j,bad,x,y,z]);continue
            offsets.append(abs(z-contact))
            hit=stations.find((x,y,0))[2]-rad[j]
            clear=min(hit,clear)
            pt=Vector(v[j])+Euler(r[j]).to_matrix()@Vector(np.asarray(low[ids[j]])*a[j])
            b=h.hit(pt.x,pt.y,z+.15,z-.15,only=['soil'])
            if b[0]>0:perp.append((abs(pt.z-b[0]),j,pt.z-b[0]))
            else:extra.append([j,pt[:]])
        check.append(dict(site=name,vertices=size,miss=miss[:9],missing=len(miss),max_anchor=max(offsets,default=0.),max_foot=max(perp,default=[]),over=sum(x[0]>.03 for x in perp),clearance=float(clear),outside=extra[:5]))
    return dict(sites=check,tests=samples,failed=sum(q['missing']for q in check),outside=sum(len(q['outside'])for q in check),foot_over=sum(q['over']for q in check),min_clear=float(min(r['clearance']for r in check)),max_offset=max(q['max_anchor']for q in check),max_foot=max(q['max_foot'][0]for q in check if q['max_foot']))
def pavement(s,h):
    dg=bpy.context.evaluated_depsgraph_get()
    source=check9('散水板与脚线');tops=source['tops']
    obs=[o for o in s.objects if o.get('r199_drain')]
    assert len(obs)==2 and len(tops)==64
    banks=[BVHTree.FromObject(o,dg)for o in obs]
    failures=[];slopes=[];maxerr=0
    for i,(x,y,z,mt)in enumerate(tops):
        z0=h.hit(x,y,z+.2,z-.21,only=['soil'])[0]
        hits=[b.ray_cast(Vector((x,y,z+.22)),Vector((0,0,-1)),.3)[0]for b in banks]
        hits=[pt.z for pt in hits if pt is not None]
        if not hits or not .014<max(hits)-z0<.051:
            failures.append([i,z,z0,hits]);continue
        maxerr=max(maxerr,abs(max(hits)-z))
    for v in np.linspace(2.27,11.27,20):
        for e in (-1,1):
            levels=[]
            for y in (5.261,5.581):
                x0,y0=frames[91].xy(v*e,y)
                hits=[b.ray_cast(Vector((x0,y0,21)),Vector((0,0,-1)),.5)[0]for b in banks]
                if any(hits):levels.append(max(pt.z for pt in hits if pt is not None))
            if len(levels)==2:slopes.append((levels[0]-levels[1])/.32)
    moved=[]
    for q in check9('原草丛落位'):
        x,y,z=q['world'];hit=h.hit(x,y,z+.20,z-.20)
        moved.append([q['object'],q['anchor'],hit[1],abs(z-hit[0])])
    return dict(tiles=len(tops),bad=failures,peak=maxerr,moved=moved,sections=slopes)
def preserved(s):
    # The reference survey is R19.8 on disk. Reverse the previously accounted change set only in hash buffers.
    saved=np.load(T8/'deltas.npz');baseline={k:saved[k] for k in saved.files}
    old=check9('散水停草');base=np.load(T9/'oldpoints.npy')
    baseline[old['name']]=base
    pos=xyz(s.objects[old['name']]);left=np.delete(base,old['removed'],axis=0)
    assert len(left)==len(pos)
    def ordering(a):return a[np.lexsort((a[:,2],a[:,1],a[:,0]))]
    assert np.allclose(ordering(pos),ordering(left),atol=1.e-5)
    for i,k in enumerate(['斜坡与红楼边 · 带状细叶和阔叶','近檐带 · 501常绿木本和旧居叶层']):
        baseline[k]=v=np.load(T9/f'old{i}.npy')
        mask=np.zeros(len(v),bool);mask[np.load(T9/f'shift{i}.npz')['ix']]=True
        assert np.allclose(v[~mask],xyz(s.objects[k])[~mask],rtol=0.,atol=1.e-6)
    for k in saved.files:
        obj=s.objects[k];v=np.empty((len(obj.data.vertices),3),'f');obj.data.vertices.foreach_get('co',v.ravel())
        if k=='逸仙路 · 右岸横展 · 主干':
            from collar198 import adjust
            st=np.empty(len(obj.data.polygons),'i');obj.data.polygons.foreach_get('loop_start',st)
            f=np.empty(len(obj.data.loops),'i');obj.data.loops.foreach_get('vertex_index',f)
            assert np.max(np.abs(v-adjust(baseline[k],f,st)))<.0001
        else:
            dif=np.linalg.norm(v-baseline[k],axis=1)
            assert np.max(dif)<.0095 and np.all((dif==0)|(abs(dif-.00946)<.00001))
    actual=geom(types.SimpleNamespace(objects=[o for o in s.objects if not key(o).startswith('R199/')]),baseline)
    expected=read8('几何指纹回验')['expected'];assert actual==expected
    return actual
def verify(s):
    digest=sha(M9);assert s['source198']==sha(M8)==s198
    cams=camlog(s);assert cams['unique']==108
    assert not bpy.data.libraries and not any(i.source=='FILE'and not i.packed_file for i in bpy.data.images)
    r=dict(sha=digest,base=s198,cameras=cams['unique'],field=checkgraphs(s));note('masks OK')
    r['baseline']=preserved(s);note('structure OK')
    h,extra=index(s);r['plants']=contacts(s,h,extra)
    r['drain']=pavement(s,h)
    save9('林下独立复验',r);note('support',r['plants']['failed'],r['plants']['foot_over'],r['plants']['min_clear'],r['drain']['bad'])

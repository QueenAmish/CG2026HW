import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from collections import Counter
def isolate(ob,indices,connected):
    m=ob.data
    attr=m.attributes.get('r185_hold')
    if attr:return 0
    a=np.zeros(len(m.vertices),bool);a[np.asarray(indices,'i')]=True
    if connected:
        edges=np.empty((len(m.edges),2),'i');m.edges.foreach_get('vertices',edges.ravel())
        # Hold only whole root tubes; never amputate visible pieces.
        for _ in range(200):
            old=int(a.sum())
            ids=edges[np.any(a[edges],axis=1)]
            a[ids.reshape(-1)]=True
            if a.sum()==old:break
        assert np.all(a[edges[:,0]]==a[edges[:,1]])
    if m.users>1 or m.library:
        ob.data=m.copy();m=ob.data
    m.attributes.new('r185_hold','BOOLEAN','POINT').data.foreach_set('value',a);m.update()
    g=bpy.data.node_groups.new('R185 · 看台与跑道净空 / '+ob.name[:16],'GeometryNodeTree')
    for mode in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',in_out=mode,socket_type='NodeSocketGeometry')
    inp=g.nodes.new('NodeGroupInput');inp.location=(-490,144)
    out=g.nodes.new('NodeGroupOutput');out.location=(200,135)
    filt=g.nodes.new('GeometryNodeDeleteGeometry');filt.domain='POINT';filt.location=(-112,114)
    named=g.nodes.new('GeometryNodeInputNamedAttribute');named.data_type='BOOLEAN';named.inputs['Name'].default_value='r185_hold';named.location=(-490,-70)
    g.links.new(inp.outputs[0],filt.inputs[0]);g.links.new(named.outputs[0],filt.inputs['Selection']);g.links.new(filt.outputs[0],out.inputs[0])
    mod=ob.modifiers.new('看台净空 · 保留原始锚点','NODES');mod.node_group=g
    if len(ob.modifiers)>1:ob.modifiers.move(len(ob.modifiers)-1,0)
    ob['r185_hold_count']=int(a.sum());return int(a.sum())
def clear(s,linked):
    items=read(WORK/'retired.json.gz');by={str(cid(o)):o for o in s.objects};rec={}
    for k,t in items.items():
        if (t['lib']!='local')!=linked:continue
        o=by.get(k)
        if o is None:o=s.objects[t['name']]
        assert not o.library and o.type=='MESH',(k,o)
        v=xyz(o)
        if len(v)==t['n']and np.max(abs(v[t['idx']]-t['pos']))<.0001:hit=t['idx']
        else:
            look={tuple(np.round(p,3)):i for i,p in enumerate(v)}
            hit=[look[tuple(np.round(p,3))]for p in t['pos']if tuple(np.round(p,3))in look]
            assert len(hit)==len(t['idx']),(k,len(hit),len(t['idx']))
        n=isolate(o,hit,t['mesh'])
        rec[k]=[len(hit),n]
    print('filtered',len(rec),sum(x[1]for x in rec.values()),flush=True)
    return rec
def sportmask(g):
    if g.get('r185_athletic'):return
    d=np.load(WORK/'athletics.npz')
    me=bpy.data.meshes.new('英东场座席与运动面禁种');me.from_pydata(d['v'].tolist(),[],d['f'].tolist());me.update()
    ob=bpy.data.objects.new(me.name,me);ob.hide_render=True;ob.hide_select=True
    ob['component_id']='R185/MASK/SEAT'
    a=g.nodes.new('GeometryNodeObjectInfo');a.transform_space='RELATIVE';a.location=(-2880,-14780);a.inputs['Object'].default_value=ob
    ray=g.nodes.new('GeometryNodeRaycast');ray.location=(-2560,-14840)
    g.links.new(a.outputs['Geometry'],ray.inputs['Target Geometry'])
    p=g.nodes.new('GeometryNodeInputPosition');p.location=(-2795,-15260)
    g.links.new(p.outputs[0],ray.inputs['Source Position']);ray.inputs['Ray Direction'].default_value=(0,0,-1);ray.inputs['Ray Length'].default_value=200.
    inv=g.nodes.new('FunctionNodeBooleanMath');inv.location=(-2200,-14950);inv.operation='NOT';g.links.new(ray.outputs['Is Hit'],inv.inputs[0])
    for j,q in enumerate([n for n in g.nodes if n.bl_idname=='GeometryNodeInstanceOnPoints']):
        a=q.inputs['Selection'];link=a.links[0].from_socket;b=g.nodes.new('FunctionNodeBooleanMath');b.operation='AND';b.location=(-1930,-14800-210*j)
        g.links.new(link,b.inputs[0]);g.links.new(inv.outputs[0],b.inputs[1]);g.links.new(b.outputs[0],a)
    g['r185_athletic']=True
def update():
    s=op(GREEN);rec=clear(s,True);write(QA/'看台共享层.json',rec);save23(GREEN)
    s=op(GROUNDCOVER);o=next(o for o in s.objects if cid(o)=='R183/TURF');sportmask(o.modifiers[0].node_group);save23(GROUNDCOVER)
def master():
    s=op(MAIN);rec=clear(s,False)
    host=next(o for o in s.objects if cid(o)=='R171/TURF/DISPERSION')
    g=next(m.node_group for m in host.modifiers if m.type=='NODES'and m.node_group.get('r182_avoid'));sportmask(g)
    write(QA/'总图看台.json',rec);save23(MAIN)
if __name__=='__main__':
 for k in sys.argv[sys.argv.index('--')+1:]:{'lib':update,'master':master}[k]()

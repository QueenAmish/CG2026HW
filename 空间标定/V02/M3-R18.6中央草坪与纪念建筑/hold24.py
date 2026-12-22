import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
from collections import Counter
def isolate(ob,indices,connected):
    m=ob.data
    attr=m.attributes.get('r186_hold')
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
    m.attributes.new('r186_hold','BOOLEAN','POINT').data.foreach_set('value',a);m.update()
    g=bpy.data.node_groups.new('R186 · 中轴石面避让 / '+ob.name[:16],'GeometryNodeTree')
    for mode in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',in_out=mode,socket_type='NodeSocketGeometry')
    inp=g.nodes.new('NodeGroupInput');inp.location=(-490,144)
    out=g.nodes.new('NodeGroupOutput');out.location=(200,135)
    filt=g.nodes.new('GeometryNodeDeleteGeometry');filt.domain='POINT';filt.location=(-112,114)
    named=g.nodes.new('GeometryNodeInputNamedAttribute');named.data_type='BOOLEAN';named.inputs['Name'].default_value='r186_hold';named.location=(-490,-70)
    g.links.new(inp.outputs[0],filt.inputs[0]);g.links.new(named.outputs[0],filt.inputs['Selection']);g.links.new(filt.outputs[0],out.inputs[0])
    mod=ob.modifiers.new('中轴净空 · 保留原始锚点','NODES');mod.node_group=g
    if len(ob.modifiers)>1:ob.modifiers.move(len(ob.modifiers)-1,0)
    ob['r186_hold_count']=int(a.sum());return int(a.sum())

def hold(s,linked):
 from mathutils.bvhtree import BVHTree
 from mathutils import Vector
 m=np.load(WD24/'mask1.npz')
 tree=BVHTree.FromPolygons(m['v'].tolist(),m['f'].tolist(),all_triangles=True)
 done={}
 for r in read(WD24/'blockers.json'):
    if linked!=(r['lib']!='local'):continue
    o=s.objects.get(r['name'])
    if not o:o=next((ob for ob in s.objects if cid(ob)==r['key']),None)
    if not o:continue
    p=xyz(o);ind=r['indices']
    if len(p)!=r['verts'] or np.max(abs(p[ind[:4]]-r['pos']))>.001:
        ind=[j for j,a in enumerate(p)if 19<a[0]<90 and -9<a[1]<120 and tree.ray_cast(Vector(a),Vector((0,0,-1)),100.)[0] is not None]
    if not ind:continue
    isolate(o,ind,False);done[str(cid(o))]=[len(ind),int(o['r186_hold_count'])]
 print('held',len(done),flush=True)
 return done
if __name__=='__main__':
 p=active24(GREEN);s=op(p)
 write(CHECK24/'shared.json',hold(s,True));save24(p)

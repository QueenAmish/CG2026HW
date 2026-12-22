"""Match the early riprap and the marked concrete edge to the later on-site shore mesh.
No water moves. Preserve original pebble data and bind a face-level visibility modifier.
"""
from pathlib import Path
import sys,bpy,numpy as np,hashlib,json,math,gc
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import east_return171 as shoulder
import ground17
from north_io17 import get_xyz
from ground17 import pull
from mathutils.bvhtree import BVHTree
CROWN='CAMPUS/R17/EXTRA/E03/NORTH-EDGE'
SOFT='CAMPUS/R17/EXTRA/E03-E04/SOFT-BANK'
PROXY='R17/EAST-LAKE/NORTH/STONES'
SIDES=['R17/EAST-LAKE/WEST/BANK','R17/EAST-LAKE/NORTH/BANK']
STAMP='r171_concrete_edge_patch'
PREV='r171_former_material'
SKIP='r171_touching_earlier_quay'
MODNAME='贴水石缘 · 保留未压住的整块卵石'
def meshes(s):
    subset=[PROXY,CROWN,SOFT,*SIDES]
    r={cid(o):o for o in s.objects if not o.hide_render and cid(o)in subset}
    assert set(r)==set(subset),(set(r),set(subset))
    return r
def bvh(o):
    m=o.data;m.calc_loop_triangles()
    xyz=get_xyz(o);idx=pull(m.loop_triangles,'vertices','i',3)
    return BVHTree.FromPolygons(xyz,idx,all_triangles=True)
def material(name,kind,tone):
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.diffuse_color=(*tone,1.);m[STAMP]=kind
    m['evidence_state']='inferred';m['source_record_id']='园东湖西北岸 · 原岸线、校方 2026 石脚与林缘实景'
    t=m.node_tree;t.nodes.clear()
    def new(k,x,y,title):
        n=t.nodes.new(k);n.location=(x,y);n.label=title;return n
    def setv(tar,i,x):
        if isinstance(x,bpy.types.NodeSocket):t.links.new(x,tar.inputs[i])
        else:tar.inputs[i].default_value=x
    def scalar(op,a,b,x,y):
        l=new('ShaderNodeMath',x,y,op);l.operation=op;setv(l,0,a);setv(l,1,b);return l.outputs[0]
    def mix(q,c,d,x,y,tag):
        g=new('ShaderNodeMixRGB',x,y,tag);setv(g,0,q);setv(g,1,c);setv(g,2,d);return g.outputs[0]
    def ramp(v,lo,hi,c,d,x,y,label):
        n=new('ShaderNodeMapRange',x,y,label);n.clamp=True;n.interpolation_type='SMOOTHERSTEP'
        for i,b in enumerate([v,lo,hi,c,d]):setv(n,i,b)
        return n.outputs[0]
    def noise(k,rough,y):
        m=new('ShaderNodeTexNoise',-1210,y,'实物纹理 · '+str(k)+' / m');setv(m,'Vector',p)
        setv(m,'Scale',k);setv(m,'Roughness',rough);setv(m,'Detail',4.2)
        return m.outputs['Fac']
    p=new('ShaderNodeNewGeometry',-1430,226,'现场米制坐标').outputs['Position']
    outlet=new('ShaderNodeOutputMaterial',1190,157,'实表');bs=new('ShaderNodeBsdfPrincipled',896,160,'矿质底面 / 雨蚀层')
    setv(outlet,'Surface',bs.outputs[0])
    z=new('ShaderNodeSeparateXYZ',-1170,586,'高度');setv(z,0,p)
    wet=kind!='edge'
    field=noise(1.75,.67,306);fleck=noise(13.75,.66,-13);grit=noise(102.2,.72,-380);dust=noise(311.,.69,-702)
    step=scalar('SUBTRACT',field,.5,-954,157)
    side=scalar('ADD',z.outputs[2],scalar('MULTIPLY',step,.193,-741,252),-512,395)
    amount=ramp(side,16.025,16.175,.83,.085,-249,434,'真实水线显示值上下的湿度响应')
    band=ramp(scalar('ADD',field,scalar('MULTIPLY',fleck,.39,-794,68),-612,82),.587,.875,.0,.82,-406,132,'不连片的苔土')
    c=np.array(tone)
    rock=mix(fleck,(*c*.63,1.),(*c*1.54,1.),-488,-151,'矿质颗粒和冲刷裸露')
    dark=mix(scalar('MULTIPLY',amount,.7,-114,316),rock,(.061,.049,.03,1.),92,107,'积水湿色')
    stone=mix(scalar('MULTIPLY',band,.79 if wet else .22,-121,101),dark,(.081,.106,.037,1.),328,142,'薄苔和老石')
    bed=mix(ramp(grit,.59,.75,0.,.34,73,-116,'冲刷浅色颗粒'),stone,(.268,.241,.194,1.),563,131,'砂痕')
    setv(bs,0,bed);setv(bs,'Specular IOR Level',.22)
    setv(bs,'Roughness',scalar('SUBTRACT',.845,scalar('MULTIPLY',amount,.29,119,409),542,426))
    nn=None
    for i,(n,d,r) in enumerate([(dust,.0006,.21),(grit,.0031,.36),(fleck,.007 if wet else .003,.31)]):
        bump=new('ShaderNodeBump',40+i*240,-395,'从砂粒到旧蚀面');setv(bump,'Strength',r);setv(bump,'Distance',d)
        if nn:setv(bump,'Normal',nn)
        setv(bump,'Height',n);nn=bump.outputs[0]
    setv(bs,'Normal',nn)
    return m
def soft_detail(original):
    # The existing wet and dry branches use the same ground maps as the landward plants.
    # Keep both; extend the wet range gradually into the heel of the low northern curb.
    import surface171
    e=surface171.e
    out=original.copy();out.name='园东湖 · 根土与旧湿岸绵延'
    src=surface171.active(out);assert src.type=='GROUP'
    root=src.node_tree.copy();src.node_tree=root
    mix=next(n for n in root.nodes if n.type=='GROUP_OUTPUT').inputs[0].links[0].from_node
    assert mix.type=='MIX_SHADER'
    wet=mix.inputs[1].links[0].from_node
    dry=mix.inputs[2].links[0].from_node
    assert all(k.type=='GROUP'and '土、腐叶与草底'in k.node_tree.name for k in [wet,dry])
    # Both sockets retain the original shared scanned shader for normal, colour,
    # microrelief and roughness. Only the mixing distance is specific to this strand.
    assert wet.node_tree and dry.node_tree
    # Keep the original height-based response but temper the grassiest part with damp soil.
    pin=mix.inputs[0];old=pin.links[0].from_socket
    offset=e.noise(root,e.pos(root),2.,3.5)
    e.assign(root,pin,e.times(root,old,e.rv(root,offset,.32,.33)))
    e.tidy(root)
    out[STAMP]='wet_cut_bank'
    return out
def graph():
    g=bpy.data.node_groups.new(MODNAME,'GeometryNodeTree')
    for d in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',socket_type='NodeSocketGeometry',in_out=d)
    a=g.nodes.new('NodeGroupInput');b=g.nodes.new('NodeGroupOutput');a.location=(-521,145);b.location=(245,147)
    select=g.nodes.new('GeometryNodeInputNamedAttribute');select.data_type='BOOLEAN';select.inputs['Name'].default_value=SKIP;select.location=(-540,-106)
    delete=g.nodes.new('GeometryNodeDeleteGeometry');delete.domain='FACE';delete.location=(-173,68)
    g.links.new(a.outputs['Geometry'],delete.inputs['Geometry']);g.links.new(select.outputs['Attribute'],delete.inputs['Selection']);g.links.new(delete.outputs[0],b.inputs['Geometry'])
    g[STAMP]='inferred rim priority';return g
def selection(obj,crown):
    v=get_xyz(obj);m=obj.data;m.calc_loop_triangles()
    tri=pull(m.loop_triangles,'vertices','i',3)
    f=pull(m.loop_triangles,'polygon_index','i')
    # Entire connected stone only. The original cap and its shadow remain untouched.
    contact=bvh(obj).overlap(bvh(crown));touch=np.asarray(sorted({a for a,b in contact}),dtype='i')
    e=pull(m.edges,'vertices','i',2)
    groups=np.arange(len(v),dtype='i')
    for _ in range(128):
        original=groups.copy()
        np.minimum.at(groups,e[:,0],groups[e[:,1]])
        np.minimum.at(groups,e[:,1],groups[e[:,0]])
        groups=groups[groups]
        if np.array_equal(groups,original):break
    assert np.array_equal(groups[e[:,0]],groups[e[:,1]])
    blocked=set(groups[tri[touch,0]].tolist())
    rock=groups[tri[:,0]]
    remove=np.isin(rock,list(blocked))
    profile=np.zeros(len(m.polygons),bool)
    profile[f[remove]]=True
    return profile,dict(original_stones=len(np.unique(rock)),stone_bodies_in_coping=len(blocked),contact_pairs=len(contact),suppressed_faces=int(profile.sum()))
def put(s):
    existing=meshes(s);o=existing[PROXY]
    if o.get(STAMP):return review(s)
    chosen,note=selection(o,existing[CROWN])
    assert note['stone_bodies_in_coping']>0 and not chosen.all()
    layer=o.data.attributes.new(SKIP,'BOOLEAN','FACE');layer.data.foreach_set('value',chosen)
    o.modifiers.new(MODNAME,'NODES').node_group=graph();o[STAMP]=json.dumps(note)
    for k in [CROWN,SOFT,*SIDES]:
        ob=existing[k];use='edge'if k==CROWN else 'silt'
        for j,slot in enumerate(ob.material_slots):
            old=slot.material
            if not old:continue
            ob[PREV+str(j)]=old
            paint=material('园东湖 · '+('低水口压石'if use=='edge'else '旧岸洇水与沉沙'),use,(.226,.206,.183)if use=='edge'else(.154,.136,.083))
            if k==SOFT:paint=soft_detail(old)
            slot.link='OBJECT';slot.material=paint
    s.view_layers[0].update()
    return review(s)
def review(s):
    items=meshes(s);a=items[PROXY]
    dg=bpy.context.evaluated_depsgraph_get()
    evaluated=a.evaluated_get(dg)
    remaining=bvh(evaluated).overlap(bvh(items[CROWN]))
    expected=json.loads(a[STAMP]);before=expected['suppressed_faces']
    saved=int(sum(pull(a.data.attributes[SKIP].data,'value','?')))
    valid=all(x.material and x.material.get(STAMP) for k in [CROWN,SOFT,*SIDES]for x in items[k].material_slots)
    return dict(passed=bool(len(remaining)==0 and saved==before and valid and len(evaluated.data.polygons)==len(a.data.polygons)-before),
        retained_visible_faces=len(evaluated.data.polygons),material_assignment=bool(valid),solid_crown_after=len(remaining),**expected)
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    wanted=read(shoulder.INPUT)['sources']
    names=sorted({e['object']for e in wanted.values()if e['identity']in [PROXY,CROWN,SOFT,*SIDES]})
    with bpy.data.libraries.load(str(SURF),link=False)as(a,data):data.objects=names
    for x in data.objects:s.collection.objects.link(x)
    s.view_layers[0].update();print('piece test',put(s))

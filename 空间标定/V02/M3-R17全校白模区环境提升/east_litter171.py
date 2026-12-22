"""Natual mineral and creeping leaf details on existing wet East Lake soil, with independent ground witness."""
from pathlib import Path
import sys,json,numpy as np,math
import bpy
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from tissue171 import Organic
from ground17 import pull
from north_io17 import get_xyz
STAR='R171/YD/UPPER/LITTER'
ZONE=ROOT/'道路/园东湖西北岸承托'
LOC=ZONE/'原岸碎砾和根部接点.npz'
RECORD=ZONE/'原岸微地被落点.json'
def build(group):
    d=np.load(LOC)
    row=read(RECORD)
    assert row['anchors']==digest(LOC)
    items=Organic(17109529)
    seed=items.rng
    marks=[]
    for j,((x,y,z),kind,size,bearing)in enumerate(zip(d['x'],d['kind'],d['s'],d['norm'])):
        marks.append(len(items.pts))
        if kind==0:
            k='岸石碎屑' if j%4 else '褐灰砂土'
            items.chip(x,y,z-.00043,size,seed.uniform(.29,.77),k,.31,n=seed.randint(6,10))
        elif kind==1:
            theta=seed.uniform(0,math.tau)
            for i in range(seed.randint(6,12)):
                a=theta+i*2.399+seed.uniform(-.26,.25)
                length=seed.uniform(.045,.187)
                k='老叶梢'if seed.random()<.114 else '近水细叶'if i%3 else '沿岸新梢'
                items.lamina(x,y,z-.0062,a,length,seed.uniform(.005,.012),seed.uniform(.032,.165),
                    k,droop=seed.uniform(.46,1.23),twist=seed.uniform(-.63,.92),n=6)
        else:items.lowherb(x,y,z-.0045,seed.uniform(.47,.98))
    obj=items.object('园东湖 · 沉沙、碎砾和洼地叶',STAR)
    obj['r171_mark_indices']=marks
    obj['geometry_revision']='R171-YD-03';obj['role']='organic_bank_vegetation'
    obj['source_record_id']='按影像推定微生境 · '+row['source']
    obj['r171_contact_digest']=row['anchors']
    group.objects.link(obj)
    return obj
def graph(obj,cover,xy):
    # Source imagery has no lawn under the old retaining strip. The new dry bank
    # is now an actual surface. Use its true position relative to the design crest.
    host=obj.modifiers[0];g=host.node_group.copy()
    g.name='R17.1 · 后坡草茬与腐殖层 · 岸肩横向退开';host.node_group=g
    width=cover.attributes.new('r171_shore_clearance','FLOAT','POINT')
    width.data.foreach_set('value',np.ascontiguousarray(xy,dtype='f'))
    img=next(t for t in g.nodes if t.bl_idname=='GeometryNodeImageTexture')
    sep=next(t.to_node for t in img.outputs[0].links if t.to_node.bl_idname=='ShaderNodeSeparateXYZ')
    f=next(q.to_node for q in sep.outputs[0].links if q.to_node.bl_idname=='ShaderNodeMath'and q.to_node.operation=='MULTIPLY' and abs(q.to_node.inputs[1].default_value-1.6)<.001)
    attr=g.nodes.new('GeometryNodeInputNamedAttribute')
    attr.data_type='FLOAT';attr.inputs['Name'].default_value='r171_shore_clearance';attr.label='实际坡肩到石帽的净距'
    attr.location=(f.location.x-230,f.location.y-330);f.inputs[1].default_value=1.
    g.links.new(attr.outputs['Attribute'],f.inputs[0]);f.label='以新接地的净距控制可见叶尖'
    return g
def checks(s,group):
    data=np.load(LOC);points=data['x']
    ob=next(o for o in group.objects if cid(o)==STAR)
    pts=get_xyz(ob)[list(ob['r171_mark_indices'])]
    assert len(pts)==len(points)and ob['r171_contact_digest']==digest(LOC)
    # Limit the ground extraction to the same cells used by the control vertices.
    trs=[]
    ids={'CAMPUS/TERRAIN/1/-1/0','CAMPUS/TERRAIN/2/-1/0','R17/EAST-LAKE/NORTH/BANK','R17/EAST-LAKE/WEST/BANK','CAMPUS/R17/EXTRA/E03-E04/SOFT-BANK'}
    for o in s.objects:
        if cid(o)not in ids or o.type!='MESH':continue
        m=o.data;m.calc_loop_triangles();p=get_xyz(o)[pull(m.loop_triangles,'vertices','i',3)]
        scope=(p[:,:,0].max(1)>480)&(p[:,:,0].min(1)<550)&(p[:,:,1].min(1)<-59)&(p[:,:,1].max(1)>-108)
        trs.append(p[scope])
    p=np.vstack(trs);n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])[:,2];p=p[n>1.e-6]
    bvh=BVHTree.FromPolygons(p.reshape(-1,3),np.arange(p.size//3).reshape(-1,3),all_triangles=True)
    sampled=[]
    for x,y,z in points:
        hit=bvh.ray_cast((x,y,18.),(0.,0.,-1.),5.)[0]
        assert hit is not None,(x,y)
        sampled.append(abs(hit.z-z))
    gap=pts[:,2]-points[:,2]
    return dict(passed=bool(max(sampled)<.00018 and np.max(gap)<.0002 and np.min(gap)>-.032),
         soil_contacts=len(points),mesh_faces=len(ob.data.polygons),support_difference_m=max(sampled),
         root_range_m=[min(gap),max(gap)],registry=read(RECORD))

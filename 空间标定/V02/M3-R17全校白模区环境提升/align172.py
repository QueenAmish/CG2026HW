"""Maintain the same roof and soil coordinate reference at every new junction.
Only the corrected triangle patch feeds the height re-sampler; no extra visible surface."""
from pathlib import Path
import bpy,sys,numpy as np,math
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from north_io17 import get_xyz
FILE=PLAN/'340前庭连续过渡.npz'
stamp=VER/'340前庭整坡与接合.json'
def root_updates():
    changes=read(stamp)['changes']+read(VER/'338庭院与329转角复验.json')['changes']
    return {r['id']:r for r in changes}
def corrected():
    a=read(stamp);assert digest(FILE)==a['plan_sha']
    with np.load(FILE)as q,np.load(PLAN/'329坡脚连续过渡.npz')as extra:
        xyz=np.vstack([q['new'].reshape(-1,3),extra['new'].reshape(-1,3)])
        faces=np.arange(len(xyz),dtype='i').reshape(-1,3)
    ob=bpy.data.meshes.new('340 · 现行公共面局部采样')
    ob.vertices.add(len(xyz));ob.vertices.foreach_set('co',np.ascontiguousarray(xyz,'f').ravel())
    ob.loops.add(len(xyz));ob.loops.foreach_set('vertex_index',faces.ravel())
    ob.polygons.add(len(faces));ob.polygons.foreach_set('loop_start',faces[:,0].copy());ob.update(calc_edges=True)
    o=bpy.data.objects.new('340 · 改坡高度参照 · 不作场景几何',ob)
    o['component_id']='R172/MEASURE/COURT340';o['source']=a['plan_sha'];o['role']='measure_only_no_scene'
    return o,BVHTree.FromPolygons(xyz,faces,all_triangles=True)
def wire(g,obj):
    nodes=g.nodes;put=g.links.new
    x=-3600;y=min(t.location.y for t in nodes)-380
    def node(t,label,dx=0.,dy=0.):
        n=nodes.new(t);n.label=label;n.location=(x+dx,y+dy);return n
    objinfo=node('GeometryNodeObjectInfo','340 整坡与侧口',-650)
    objinfo.transform_space='ORIGINAL';objinfo.inputs['Object'].default_value=obj;objinfo.inputs['As Instance'].default_value=False
    ps=node('GeometryNodeInputPosition','原散布根脚',-810,-355)
    pick=node('ShaderNodeVectorMath','自上读取',-590,-355);pick.operation='ADD'
    put(ps.outputs[0],pick.inputs[0]);pick.inputs[1].default_value=(0,0,6.)
    trace=node('GeometryNodeRaycast','定向贴回实际接合面',-238,100);trace.data_type='FLOAT'
    put(objinfo.outputs['Geometry'],trace.inputs['Target Geometry'])
    put(pick.outputs[0],trace.inputs['Source Position'])
    trace.inputs['Ray Direction'].default_value=(0.,0.,-1.);trace.inputs['Ray Length'].default_value=12.
    ops=[]
    for j,inst in enumerate([n for n in nodes if n.bl_idname=='GeometryNodeInstanceOnPoints']):
        slot=inst.inputs['Points'];original=slot.links[0].from_socket
        target=node('GeometryNodeSetPosition','矮茬、腐叶随接合面 '+str(j+1),100,-200*j)
        put(original,target.inputs['Geometry'])
        put(trace.outputs['Is Hit'],target.inputs['Selection']);put(trace.outputs['Hit Position'],target.inputs['Position'])
        put(target.outputs[0],slot);ops.append(target.name)
    assert len(ops)==3
    g['r172_placement_guard']=obj['source']
def move_points(o,bvh):
    xyz=get_xyz(o)
    mask=(xyz[:,0]>162.)&(xyz[:,0]<422.)&(xyz[:,1]>146.)&(xyz[:,1]<275.)
    if not np.any(mask):return 0
    assert np.max(abs(np.asarray(o.matrix_world)-np.eye(4)))<.00006
    count=0
    for i in np.flatnonzero(mask):
        q=bvh.ray_cast((float(xyz[i,0]),float(xyz[i,1]),42.),(0.,0.,-1.),54.)
        if q[0]is None:continue
        new_z=float(q[0].z);d=abs(new_z-xyz[i,2])
        if d<.0015 or d>4.15:continue
        xyz[i,2]=new_z;count+=1
    if count:o.data.vertices.foreach_set('co',np.ascontiguousarray(xyz,'f').ravel());o.data.update()
    return count

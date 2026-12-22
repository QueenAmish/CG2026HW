"""Verify trunk, branch and root clearance against the actual physical gate."""
from pathlib import Path
import sys,bpy,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from north_io17 import get_xyz
from ground17 import pull
import continuous171
from collections import defaultdict
from hard_shoulder171 import preexisting
from white_views17 import cam
SIG=VER/'北门石柱与树冠初复核.json'
def bvh(o,tm=None):
    if tm is None:tm=o.matrix_world
    w=np.asarray(tm,dtype=float)
    co=pull(o.data.vertices,'co','f',3).astype(float)@w[:3,:3].T+w[:3,3]
    o.data.calc_loop_triangles();tri=pull(o.data.loop_triangles,'vertices','i',3)
    return BVHTree.FromPolygons(co,tri,all_triangles=True)
def scan(s,head=False):
    # Force near LOD around the actual gate. Store no diagnostic camera in the deliverable.
    old=s.camera
    c=cam(s,'P-arch',dict(name='牌坊交接检查',eye=[181.,692.,5.1],aim=[191.,710.,5.1],lens=28))
    targets={}
    live=[o for o in s.objects if o.type=='MESH' and cid(o).startswith('CAMPUS/R07/NORTH/PAIFANG/')and not o.hide_render and o.data.polygons]
    gate=[];positions=[];near={}
    for o in live:
        v=get_xyz(o);n=v.min(0);h=v.max(0)
        gate.append((o,n,h,bvh(o)))
        if '/shaft' in cid(o):positions.append([cid(o),n,h])
    hit=[]
    for ob in s.objects:
        if ob.type!='MESH' or ob.hide_render or not ob.get('r17_tree_ids') or 'point' not in str(ob.get('r17_garden_role','')):continue
        xyz=get_xyz(ob)
        indices=np.where((xyz[:,0]>151)&(xyz[:,0]<220)&(xyz[:,1]>682)&(xyz[:,1]<736))[0]
        if not len(indices):continue
        labels=list(ob['r17_tree_ids'])
        active=preexisting(ob)
        for j in indices:
            if not active[j]:
                hit.append([ob.name,int(j),labels[j],xyz[j]])
                near[ob.name]=ob
    dg=bpy.context.evaluated_depsgraph_get()
    overlaps=[];source=defaultdict(list);instances=0
    for ob in dg.object_instances:
        if not (ob.is_instance and ob.parent and ob.parent.original.name in near)or ob.object.type!='MESH':continue
        m=ob.matrix_world.copy();pt=m.translation
        if not(148<pt.x<220 and 678<pt.y<744):continue
        obj=ob.object
        kind=obj.name
        if not len(obj.data.polygons):continue
        bb=np.array([m@Vector(h)for h in obj.bound_box]);l=bb.min(0);r=bb.max(0)
        if r[2]<3. or l[2]>14.:continue
        matches=[(q,acc)for q,a,b,acc in gate if np.all(a<=r) and np.all(b>=l)]
        if not matches:continue
        if len(obj.data.vertices)<185 and not head:continue
        instances+=1
        if len(obj.data.vertices)>200:
            source[ob.parent.original.name].append([kind,list(pt),l,r])
        obvh=bvh(obj,m)
        for q,acc in matches:
            z=obvh.overlap(acc)
            if z:overlaps.append([ob.parent.original.name,kind,list(pt),cid(q),len(z)])
    s.camera=old;s.collection.objects.unlink(c);bpy.data.objects.remove(c,do_unlink=True);s.view_layers[0].update()
    return dict(near_vegetation=hit,footprints=positions,gate_items=len(gate),crossing_bounds=instances,clashes=overlaps,details=source)
if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath=str(continuous171.BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    result=scan(s);write(SIG,result)
    print('gate',len(result['near_vegetation']),len(result['footprints']),result['gate_items'],result['crossing_bounds'],len(result['clashes']),flush=True)

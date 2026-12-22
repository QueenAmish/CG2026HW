"""Close the exposed edge below the approved display deck without altering a floor level."""
import numpy as np,math,bpy,bmesh
from phase171 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from north_io17 import get_xyz
from ground17 import pull
CASE='000283'
SRC=PLAN/'161南廊复核.npz'
REPORT=VER/'161门廊承托预审.json'
STONE='R171/161/SOUTH/FLUSH-STONE'
KNEE='R171/161/SOUTH/TERRACE-RETURN'
DECK='L1-S-PORCH-DECK'
WALL='161-SITE-STRUCTURAL-PLINTH'
def setup():
    r=read(REPORT);a=np.array(r['origin']);v=np.array(r['axes']);e=r['entry']
    assert digest(SRC)==r['terrain_cache']
    f=np.load(SRC);xyz=f['xyz'];G=BVHTree.FromPolygons(xyz.reshape(-1,3),np.arange(xyz.size//3).reshape(-1,3),all_triangles=True)
    p=xyz[f['mat']==6].reshape(-1,3)
    pick=np.unique(p[p[:,1]>-4.04],axis=0)
    xc=e['glazed_door_center_x'];half=3.55
    span=pick[abs(pick[:,0]-xc)<half+.001]
    assert abs(np.ptp(span[:,0])-7.1)<.001 and np.ptp(span[:,1])<.0002
    return a,v,G,span,xc
def surface(tree,x,y):
    h=tree.ray_cast((x,y,14.8),(0,0,-1),16.)[0]
    assert h is not None,(x,y)
    return float(h.z)
def editables(s):return {cid(o):o for o in bpy.data.collections['Exterior_'+CASE].all_objects if o.type=='MESH'}
def mesh_object(k,label,ref,basis,origin,V,F,base,role,slot=None):
    st=np.array(V,dtype=float)@basis+origin
    center=np.round(st.mean(0))
    m=bpy.data.meshes.new(label);m.from_pydata((st-center).tolist(),[],F);m.update()
    m.materials.append(base)
    if slot:m.materials.append(slot[0]);m.polygons.foreach_set('material_index',np.array(slot[1],dtype='i'))
    bm=bmesh.new();bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    # Only a tangible stone arris. No movement of the outer reference and contact planes.
    if k==STONE:
        selected=[ed for ed in bm.edges if ed.calc_face_angle(0)>.36 and min(v.co.z+center[2] for v in ed.verts)>10.59]
        bmesh.ops.bevel(bm,geom=selected,segments=2,profile=.54,offset=.00084,affect='EDGES',clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges);bm.to_mesh(m);bm.free();m.update()
    ob=bpy.data.objects.new(label,m);bpy.data.collections['Exterior_'+CASE].objects.link(ob);ob.location=center
    for attr in ['part_id','entity_id','geometry_revision','level_id','floor','source_record_ids','height_evidence_ids']:
        if attr in ref:ob[attr]=ref[attr]
    ob['component_id']=k;ob['display_revision']='R17.1-D06-01';ob['role']=role
    ob['evidence_state']='inferred';ob['evidence_ids']='S161-plan S161-fit / R17.1 actual deck and public TIN'
    ob['scope']='原构件与台阶面保留。下挂收口及压条只表达显示接地，位置、材料和构造待核。'
    return ob
def rib(V,F,x,y,u,v,bottom,top):
    k=len(V)
    for h in [bottom,top]:
        V.extend((a,b,h(a,b))for a,b in [(x,y),(u,y),(u,v),(x,v)])
    F.extend([tuple(k+i for i in z) for z in [(0,3,2,1),(4,5,6),(4,6,7),(0,1,5,4),(2,3,7,6),(0,4,7,3),(1,2,6,5)]])
def ledge(V,F,xx,y0,y1,feet,heads):
    i0=len(V)
    for x,z in zip(xx,feet):
        V.extend([(x,y0,z),(x,y1,z),(x,y1,heads(x,y1)),(x,y0,heads(x,y0))])
    F.extend([(i0,i0+1,i0+2,i0+3),(len(V)-1,len(V)-2,len(V)-3,len(V)-4)])
    for i in range(len(xx)-1):
        p=i0+i*4
        for j in range(4):
            q=(j+1)%4
            F.extend([(p+j,p+q,p+4+q),(p+j,p+4+q,p+4+j)])
def apply(s,b=CASE):
    if b!=CASE:return dict(passed=True)
    ob=editables(s)
    if KNEE in ob:return review(s)
    a,v,g,row,xc=setup()
    left,right=xc-4.8,xc+4.8;deck=ob[DECK];wall=ob[WALL]
    # End gap is bounded by two existing transverse walls. Keep the original pier faces behind it.
    z=(get_xyz(deck)-a)@v.T
    assert abs(z[:,2].min()-10.385)<.00015 and abs(z[:,1].min()+3.9)<.00015
    V=[];F=[];stations=np.linspace(left,right,87)
    feet=[min(10.282,min(surface(g,x,y)for y in [-3.891,-3.84,-3.792])-.055)for x in stations]
    ledge(V,F,stations,-3.891,-3.792,feet,lambda x,y:10.385)
    base=wall.material_slots[0].material
    mesh_object(KNEE,'161 · 南廊板下随坡收边',wall,v,a,V,F,base,'plinth_finish')
    V=[];F=[];slot=[]
    mx=row[:,0];mz=row[:,2]
    def surf(x,y):
        t=np.clip((y+4.025)/.125,0.,1.)
        return float((1-t)*(np.interp(x,mx,mz)+.00165)+t*10.6196)
    # Keep the original paving return slots. The strip is laid on its own narrow mortar bed.
    xx=np.unique(np.r_[mx,np.linspace(mx[0],mx[-1],13)])
    ledge(V,F,xx,-4.025,-3.9,[min(surface(g,x,-3.90)-.027,10.468) for x in xx],lambda x,y:surf(x,y)-.0041)
    slot.extend([1]*len(F))
    for x,u in zip(mx[:-1],mx[1:]):
        rib(V,F,x+.001,-4.025,u-.001,-3.9,lambda r,t:surf(r,t)-.059,surf)
        slot.extend([0]*(len(F)-len(slot)))
    mesh_object(STONE,'161 · 南门槛细石收条和灰缝',deck,v,a,V,F,deck.material_slots[0].material,'threshold',slot=(base,slot))
    s.view_layers[0].update()
    return review(s)
def review(s,b=CASE):
    o=editables(s);a,basis,ground,row,xc=setup()
    def local(k):
        obj=o[k];co=(get_xyz(obj)-a)@basis.T
        me=obj.data;me.calc_loop_triangles()
        tri=pull(me.loop_triangles,'vertices','i',3)
        b=bmesh.new();b.from_mesh(me);assert all(e.is_manifold for e in b.edges);b.free()
        return BVHTree.FromPolygons(co,tri,all_triangles=True),co
    wall,verts=local(KNEE);sill,pave=local(STONE)
    rays=[];dip=[];direct=[]
    for x in np.linspace(xc-4.794,xc+4.794,161):
        footing=surface(ground,x,-3.891)
        if footing<10.381:
            test=wall.ray_cast((x,-4.06,(10.385+footing)*.5),(0,1,0),.23)[0]
            assert test is not None
            rays.append((x,footing,float(test.y),10.385-footing))
    for x in np.linspace(xc-3.544,xc+3.544,109):
        raw=[surface(ground,x,y) for y in np.linspace(-4.025,-3.9,31)]
        readout=[max(surface(ground,x,y),surface(sill,x,y))for y in np.linspace(-4.0246,-3.9005,31)]
        dip.append(max(0.,10.62-min(raw)))
        direct.append([x,max(abs(np.diff([surface(ground,x,-4.026)]+readout+[10.62]))),min(readout),max(readout)])
    assert len(rays)>0 and max(z[1]for z in direct)<.01
    soil=[z-surface(ground,x,y)for x,y,z in verts if z<10.34]
    assert max(soil)<-.025
    return dict(passed=True,components=[KNEE,STONE],evidence_state='inferred',wall_return_length_m=9.60,margin_m=.125,span_m=7.1,actual_closed_rays=len(rays),
        visible_max_gap_m=max(v[-1]for v in rays),wall_top_m=float(verts[:,2].max()),wall_lowest_bed_embed_m=-float(max(soil)),
        worst_old_sill_depression_m=float(max(dip)),worst_new_traverse_increment_m=float(max(z[1]for z in direct)),critical_controls=len(direct)*31,
        sections=direct[::9],before_hash=digest(SRC),top_m=10.62)

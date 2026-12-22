import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
import runpy, gzip
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def bvh(ob,dg,face_filter=None):
 ev=ob.evaluated_get(dg);me=ev.data
 if not me or not len(me.polygons):return None
 me.calc_loop_triangles();v=xyz(ev)
 f=np.empty((len(me.loop_triangles),3),'i');me.loop_triangles.foreach_get('vertices',f.ravel())
 if face_filter is not None:
    ix=np.empty(len(f),'i');me.loop_triangles.foreach_get('material_index',ix);f=f[face_filter(ix)]
 if len(f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
def readback(s):
 dg=bpy.context.evaluated_depsgraph_get()
 candidates=[]
 for o in s.objects:
    if o.type!='MESH' or o.hide_render:continue
    k=str(cid(o))
    if not k.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE/','R18/NETWORK/LINK/','R18/NETWORK/KERB/','R182/FLAGS/','R185/PAVE/')):continue
    bb=np.array([o.matrix_world@Vector(v)for v in o.bound_box]);lo=bb.min(0);hi=bb.max(0)
    if not any((lo[:2]<e).all()and(hi[:2]>b).all()for b,e in [([0,-145],[70,-85]),([550,77],[602,288])]):continue
    u=bvh(o,dg)
    if u:candidates.append((lo[:2],hi[:2],k,u))
 rows=[]
 for q in read(QA/'断面点位.json.gz'):
    a=np.array(q['xy']);lo=a.min(0)-.1;hi=a.max(0)+.1
    subset=[(k,u)for l,h,k,u in candidates if np.all(lo<h)and np.all(hi>l)]
    data=[]
    for pt in a:
        hits=[]
        for key,ge in subset:
            loc=ge.ray_cast((*pt,69.),(0,0,-1.),80.)[0]
            if loc:hits.append((float(loc.z),key))
        data.append(max(hits)if hits else (-20,'missing'))
    h=np.array([t[0]for t in data]);dz=abs(np.diff(h));p=int(dz.argmax())
    surf=[t[1]for t in data];count=sum(k.startswith('CAMPUS/TERRAIN')and k.endswith('/0') for k in surf)
    rows.append(dict(line=q['tag'],offset=q['offset'],max_delta=float(dz[p]),at=a[p],crossing=[surf[p],surf[p+1]],first=surf[0],last=surf[-1],count=len(data),uncovered=count,none=surf.count('missing'),cover=sum(k.startswith('R185')for k in surf)))
    print(q['tag'],q['offset'],round(dz[p],5),count,'at',a[p].round(2),surf[p],surf[p+1],flush=True)
 write(QA/'实铺断面.json',rows)
 by={str(cid(o)):o for o in s.objects}
 source=read(QA/'场地分类.json')
 control=np.load(WORK/'finalplants.npz')['spawn']
 zones={};beds=[]
 for rec in source:
    ob=by[rec['key']];assert ob.get('r185_site')==rec['id']
    bb=np.array([ob.matrix_world@Vector(v)for v in ob.bound_box]);a,b=bb.min(0),bb.max(0)
    tree=bvh(ob,dg);beds.append((a[:2]-.0004,b[:2]+.0004,tree))
    zones[rec['id']]=[len(ob.data.polygons),len(ob.evaluated_get(dg).data.polygons)]
 for tile in ('CAMPUS/TERRAIN/-1/1/0','CAMPUS/TERRAIN/1/1/0','CAMPUS/TERRAIN/-1/0/0','CAMPUS/TERRAIN/0/1/0','CAMPUS/TERRAIN/0/1/0/R17-LAKE','CAMPUS/TERRAIN/0/2/0/R17-LAKE'):
    ob=by.get(tile)
    if ob and not ob.hide_render:
        tree=bvh(ob,dg)
        if tree:
            bb=np.array([ob.matrix_world@Vector(v)for v in ob.bound_box])
            beds.append((bb.min(0)[:2]-.0005,bb.max(0)[:2]+.0005,tree))
 delta=[]
 for p in control[:,:3]:
    hits=[]
    for a,b,tree in beds:
        if any(p[:2]<a)or any(p[:2]>b):continue
        pt=tree.ray_cast((*p[:2],50.),(0.,0.,-1.),70.)[0]
        if pt:hits.append(abs(pt.z-p[2]))
    delta.append(min(hits)if hits else 100.)
 d=np.array(delta);i=int(d.argmax())
 print('plant_z',len(d),float(d.max()),sum(d>.003),control[i,:3])
 write(QA/'地被复验.json',dict(candidates=len(d),not_over_surface=int(sum(d>90)),over3mm=int(sum(d>.003)),over3cm=int(sum(d>.03)),peak=float(d.max()),where=control[i,:3],by_tile=zones,failed=np.where(d>.003)[0].tolist()[:600]))
 # The most important foreground green strips must actually face the camera.
 hq=[o for o in s.objects if str(cid(o)).startswith('R185/129/')]
 print('facade',len(hq),flush=True)
 assert len(hq)==5
 b=read(HALL/'model.json')['design_representation']['campus_basis_transform'];O=np.array(b['origin']);x,y=np.array(b['x_hat']),np.array(b['y_hat'])
 sources=[(o,bvh(o,dg)) for o in s.objects if o.type=='MESH'and not o.hide_render and (str(cid(o)).startswith('R185/129/')or o.name.startswith('R17_Out_000129_'))]
 chk=[]
 for u in [-9.37,-4.93,4.93,9.37]:
    for z in [20.2,23.8,28.12,30.02]:
        hits=0
        for du in np.linspace(-.244,.244,13):
            pos=O+x*(u+du)+y*1.5
            q=[]
            for ob,m in sources:
                if not m:continue
                hit=m.ray_cast((*pos,z),(-y[0],-y[1],0),2.05)
                if hit[0]:q.append((float(hit[3]),ob.name))
            if len(q)>0 and '山花'in min(q)[1]:hits+=1
        chk.append([u,z,hits])
 write(QA/'花格正投射线.json',chk);print('fret',min(t[-1]for t in chk),flush=True)
if __name__=='__main__':
 ns=runpy.run_path(str(DELIVERY/'独立复核.py'))
 for arg in sys.argv[sys.argv.index('--')+1:]:
    n=int(arg)
    if n==-1:readback(op(MAIN));continue
    result=ns['run'](n)
    if n==0:readback(bpy.context.scene)
    write(QA/('场景%d.json'%n),result)

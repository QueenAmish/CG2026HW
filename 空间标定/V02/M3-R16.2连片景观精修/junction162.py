"""Recess around the clipped tree pit, Songyuan P01. Small real stone returns on the existing bedding."""
from project162 import *
import gzip,math,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from site_support import world_vertices,triangles
import landing162
ID='R162/SONGYUAN/P01/COLLAR'
def axes():
    raw=V02/'M3-松园湖白模复核R11/铺石/铺排几何.json.gz'
    rid=DATA/"东岸园路退让线.json"
    if rid.exists():data=read(rid)
    else:
        r=next(t for t in json.loads(gzip.decompress(raw.read_bytes()))['areas'] if t['id']=='P01')
        data=dict(id='R11/PAVING/P01',prior=digest(raw),nodes=r['domain']['coordinates'][0][11:27],centre=[314.5,356.8])
        write(rid,data)
    pts=np.asarray(data['nodes'])
    along=pts[-1]-pts[0];L=float(np.linalg.norm(along));along/=L
    left=np.array([along[1],-along[0]])
    sta=(pts-pts[0])@along;inward=(pts-pts[0])@left
    assert np.all(np.diff(sta)>.0001)
    def xy(d,t):
        cut=np.interp(d,sta,inward)
        off=.0021+(1.-t)*cut+t*.121
        return pts[0]+along*d+left*off
    return xy,L,sta
def readheight(tr,p):
    a=tr.ray_cast((float(p[0]),float(p[1]),9.42),(0.,0.,-1.),.86)[0]
    return None if a is None else a.z
def apply(s):
    by={key(o):o for o in s.objects if o.type=='MESH' and not o.hide_render}
    ground=landing162.tree(by[landing162.PAD]);base=by['R11/PAVING/P01'];pave=landing162.tree(base)
    xy,L,sta=axes()
    controls=[]
    for d in np.linspace(0,L,244):
        for t in np.linspace(0.,1.,8):
            p=xy(d,t);a=readheight(pave,p);b=readheight(ground,p)
            assert b is not None
            controls.append([d,t,b,a or b])
    C=np.array(controls)
    A=np.array([[*xy(d,t),1.] for d,t in C[:,:2]]);A[:,:2]-=A[:1,:2].copy()
    z=np.maximum(C[:,2],C[:,3]);beta=np.linalg.lstsq(A,z,rcond=None)[0];beta[2]+=max(z-A@beta)+.0021
    origin=xy(0.,0.)
    def height(p):return float((p-origin)@beta[:2]+beta[2])
    extra=A@beta-z
    print("Tree pit",L,float(min(extra)),float(max(extra)),np.round(beta,4),flush=True)
    assert np.min(extra)>.0015 and np.max(extra)<.039
    v=[];faces=[]
    def ring(d):
        i=len(v)
        for t,delta in [(.0,-.049),(.0,-.003),(.017,0.),(.983,0.),(1.,-.003),(1.,-.049)]:
            p=xy(d,t);z=height(p)+delta
            v.append([*p,z])
        return [i+j for j in range(6)]
    separate=[.0,.338,.621,.917,1.285,L]
    for a,b in zip(separate,separate[1:]):
        start=a+.0012;end=b-.0012
        ends=[ring(start)]
        for d in sta[(sta>start+.001)&(sta<end-.001)]:ends.append(ring(d))
        ends.append(ring(end))
        faces.append(ends[0][::-1]);faces.append(ends[-1])
        for z0,z1 in zip(ends,ends[1:]):
            for j in range(6):faces.append((z0[j-1],z1[j-1],z1[j],z0[j]))
    m=bpy.data.meshes.new("R162 · 实际树穴圆弧上的细分压边");m.from_pydata(v,[],faces);m.update()
    import bmesh
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free();m.update()
    m.materials.append(base.material_slots[1].material)
    o=bpy.data.objects.new("P01 · 树穴贴边石",m);s.collection.objects.link(o)
    o['component_id']=ID;o['entity_id']='SYSU-SC-ENV-SURFACE';o["geometry_revision"]="R162-CURB-P01"
    o['role']='curb_insert';o['evidence_state']="inferred";o['source_record_id']='R11/PAVING/P01 + R10-T-EB-09'
    o['comment']='独立显示补件。按已封存树穴的实际边界逐点转弯。'
    s.view_layers[0].update()
    return dict(length=L,stones=len(separate)-1,offset_m=[extra.min(),extra.max()],control_count=len(extra),breaks=separate,fit=beta)
def review(s):
    q={key(o):o for o in s.objects if o.type=='MESH'}
    cap=landing162.tree(q[ID]);toe=landing162.tree(q[landing162.PAD]);old=landing162.tree(q['R11/PAVING/P01'])
    xy,L,sta=axes();pts=[]
    for d in np.linspace(.002,L-.002,152):
        for t in [.12,.35,.63,.84]:
            p=xy(d,t);z=readheight(cap,p)
            if z is None:continue
            base=readheight(toe,p);carrier=readheight(old,p) or base
            bottom=cap.ray_cast((*p,8.61),(0,0,1),1.)[0]
            pts.append([d,t,base,carrier,z,z-max(base,carrier),bottom.z-base])
    values=np.array(pts)
    assert len(pts)>550 and values[:,5].max()<.04 and values[:,5].min()>0. and values[:,6].max()<0.
    return {'samples':len(pts),'rise_range_m':[values[:,5].min(),values[:,5].max()],'seat_range_m':[values[:,6].min(),values[:,6].max()]}

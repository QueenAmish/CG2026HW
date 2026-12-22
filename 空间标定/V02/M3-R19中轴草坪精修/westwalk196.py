from pathlib import Path
import sys,bpy,math,bmesh,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context196 import *
from module195 import columns
def split(q,j,sgn,level):
    keep=[];other=[]
    if len(q)<3:return keep,other
    for a,b in zip(q,q[1:]+q[:1]):
        va=(a[j]-level)*sgn;vb=(b[j]-level)*sgn
        if va>=0:keep.append(a)
        else:other.append(a)
        if (va<0)!=(vb<0):
            p=a+(b-a)*(va/(va-vb));keep.append(p);other.append(p)
    return keep,other
def crop(s,fr):
    changes=[]
    for item in read(job/'field.json'):
        j=item['index'];m=s.objects[item['name']].data
        m.calc_loop_triangles();v=np.array([tuple(p.co)for p in m.vertices])
        f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel());p=np.empty(len(f),'i');m.loop_triangles.foreach_get('polygon_index',p)
        orig=np.load(temp196/f'saved{j}.npz');assert np.allclose(v,orig['v'])
        tri0=fr.inv(v[f]);ix=np.flatnonzero((tri0[:,:,0].max(1)>-18.29)&(tri0[:,:,0].min(1)<-10.82)&(tri0[:,:,1].max(1)>3.41)&(tri0[:,:,1].min(1)<5.72))
        kill=np.unique(p[ix])
        bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
        layers=list(bm.faces.layers.float.values())
        delete=[bm.faces[jj]for jj in kill]
        source_faces=dict(zip(kill,delete))
        for idx in np.flatnonzero(np.isin(p,kill)):
            remain=list(tri0[idx]);out=[]
            for axis,sgn,z in ((0,1,-18.29),(0,-1,-10.82),(1,1,3.41),(1,-1,5.72)):
                remain,other=split(remain,axis,sgn,z)
                if len(other)>=3:out.append(other)
            source=source_faces[p[idx]]
            for q in out:
                verts=[]
                for pt in q:
                    w=fr.pos(*pt)
                    if not any((v.co-Vector(w)).length<.00001 for v in verts):verts.append(bm.verts.new(w))
                if len(verts)<3:continue
                face=bm.faces.new(verts);face.material_index=source.material_index
                for layer in layers:face[layer]=source[layer]
        bmesh.ops.delete(bm,geom=delete,context='FACES');bm.normal_update();bm.to_mesh(m);bm.free();m.update()
        changes.append([j,len(delete)])
    for ob in s.objects:
        if ob.type!='MESH' or ob.data.polygons or not len(ob.data.vertices):continue
        if not any(k in ob.data.attributes for k in ['plant_scale','ground_kind']):continue
        v=fr.inv(xyz(ob));kill=np.flatnonzero((v[:,0]>-18.29)&(v[:,0]<-10.82)&(v[:,1]>3.41)&(v[:,1]<5.72))
        if not len(kill):continue
        if ob.data.users>1:ob.data=ob.data.copy()
        m=ob.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i]for i in kill],context='VERTS')
        bm.to_mesh(m);bm.free();m.update()
        changes.append([ob.name,len(kill)])
    return changes
def build(s):
 fr=frames[80];P=columns(s,80,'279-W-2026');changes=crop(s,fr)
 h=Surface(s);ends=readback('西径边线')['edges']
 P.start('西径接校道石铺','paving',walk='support')
 records=[]
 def at(i,j):
    y=3.544+(5.571-3.544)*j/18;x0=ends[j]-.071
    x=x0+(-10.988-x0)*i/21
    a,b=fr.xy(x,y);z,kind,*_=h.hit(a,b,24.,17.)
    assert kind in ['soil','road']
    return (x,y,z+.012)
 for i in range(21):
    for j in range(18):
        p=[at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)]
        P.panel(p,.115,'edge_stone'if j in [0,17]else 'concrete'if i%5 else 'weather')
        if j==9:records.append(P.pos(*p[0]))
 from module195 import SPEC
 SPEC['weather']=((.324,.328,.30),.789,0)
 P.end(.001)
 journal('西径接路',dict(changes=changes,stations=records,mode='沿 R19.5 路缘至 279，院路走向推定'))
 s.view_layers[0].update()
if __name__=='__main__':
 s=openfile(temp196/'final196.blend');build(s)
 save(temp196/'joined196.blend');note('updated',sha(temp196/'joined196.blend'))

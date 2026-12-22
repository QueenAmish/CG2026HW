from pathlib import Path
import sys,bmesh,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
def cap(o):
 m=o.data;L=np.load(TMP/'platform-islands.npy')
 bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table();bm.verts.index_update()
 inv=o.matrix_world.inverted_safe()
 rec=[]
 for group,slot in [(0,8),(829,2)]:
    bm.verts.ensure_lookup_table()
    which=np.flatnonzero(L==group)
    vv=[bm.verts[i]for i in which]
    alt=[float((o.matrix_world@v.co).z)for v in vv]
    for sign,z in [(-1,min(alt)),(1,max(alt))]:
        ring=[v for v,h in zip(vv,alt)if abs(h-z)<.00001]
        ring=sorted(ring,key=lambda v:math.atan2((o.matrix_world@v.co).y-P[1],(o.matrix_world@v.co).x-P[0]))
        if sign<0:ring.reverse()
        vs=set(ring);old={f for v in ring for f in v.link_faces if all(t in vs for t in f.verts)}
        edges={e for f in old for e in f.edges}
        assert len(ring)==176
        bmesh.ops.delete(bm,geom=list(old),context='FACES_ONLY')
        for e in edges:
            if e.is_valid and not e.link_faces:bm.edges.remove(e)
        c=bm.verts.new(inv@Vector((P[0],P[1],z)))
        for u,v in zip(ring,ring[1:]+ring[:1]):
            face=bm.faces.new([c,u,v]);face.material_index=slot
            face.normal_update()
            assert face.normal.z*sign>0 and face.calc_area()>1e-8
        assert all(e.is_manifold for v in ring for e in v.link_edges)
        rec.append([group,z,len(old),len(ring)])
 bm.normal_update();bm.to_mesh(m);bm.free();m.update()
 return rec
def update(s):
 objs={key(o):o for o in s.objects}
 log={}
 for n in ['platform','paving']:
    o=objs['R186/AXIS/'+n];v=xyz(o);m=o.data
    data=np.load(TMP/(n+'-fix.npz'));ix=data['index']
    assert np.max(abs(v[ix]-data['old']))<.00003
    inv=o.matrix_world.inverted_safe()
    for i,q in zip(ix,data['new']):m.vertices[int(i)].co=inv@Vector(q)
    m.update()
    if n=='platform':log['caps']=cap(o)
    log[n]=dict(count=len(ix),error=float(abs(xyz(o)[ix]-data['new']).max()))
    o['r19_revision']='2026-12-22-local-seating';o['r19_fit']='inferred / surveyed saved mesh, not field dimensions'
    assert log[n]['error']<.00005
 dump(QA/'现场调整.json',log);note('repaired',log)
if __name__=='__main__':
 s=openfile(local);update(s);save(TMP/'白模修正.blend')
 run(TMP/'白模修正.blend','repair')

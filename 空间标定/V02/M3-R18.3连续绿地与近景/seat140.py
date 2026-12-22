import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
import bmesh
from mathutils import Vector
from look140 import life
def run():
 p=DIST/'装配/实网格/000140.blend'
 s=op(p)
 ob=s.objects['R17_Out_000140_000'];me=ob.data
 props=read(NOTES/'415柱脚位置.json')
 bm=bmesh.new();bm.from_mesh(me);coords=np.array(ob.matrix_world)
 assert max(abs(coords-np.eye(4)).flatten())<1e-5
 layer=bm.faces.layers.int.new('r184_pier_ground')
 idx=me.materials.find('Plinth');assert idx>=0
 register={}
 for n,row in enumerate(props):
    A,B,C,D=np.array(row['frame'])[:,:2]
    # One watertight stone shoe, from the actual profile to a sampled bottom edge.
    t=np.array(row['stations'])[:,None];back=A+(B-A)*t;front=D+(C-D)*t
    axis=B-A;axis/=np.linalg.norm(axis);normal=C-B;normal/=np.linalg.norm(normal)
    bank=[];order=[*range(13),*reversed(range(13))]
    for h in range(3):
        ring=[]
        for l,j in enumerate(order):
            edge=(front if l>=13 else back)[j].copy()
            z=row['grade'][j] if h==0 else 15.813 if h==1 else 15.824
            if h==1:
                edge+=normal*.004 if l>=13 else normal*.0002
                edge+=axis*.003*(2*t[j,0]-1.)
            elif h==2:
                edge-=normal*.0015 if l>=13 else -normal*.0015
                edge-=axis*.0015*(2*t[j,0]-1.)
            ring.append(bm.verts.new((*edge,z)))
        bank.append(ring)
    def face(v):
        f=bm.faces.new(v);f.material_index=idx;f[layer]=n+1;return f
    current=[]
    for a,b in zip(bank[:-1],bank[1:]):
        for j in range(26):
            k=(j+1)%26;current.append(face([a[j],a[k],b[k],b[j]]))
    for h in (0,2):
        for j in range(12):
            seq=[bank[h][j],bank[h][j+1],bank[h][24-j],bank[h][25-j]]
            current.append(face(seq if h else seq[::-1]))
    bmesh.ops.recalc_face_normals(bm,faces=current)
    register[str(n+1)]=row['id']
 before=len(me.polygons)
 bm.to_mesh(me);me.update();bm.free()
 ob['r184_pier_ground']=json.dumps(register)
 ob['r184_pier_evidence']='inferred; 415 HZ_01_0068, southern apron and saved terrain'
 assert len(me.polygons)==before+len(props)*76
 print('plinth',idx,len(props),before,len(me.polygons),flush=True)
 save(target(p))
 s=op(target(p));m=s.objects[obname].data;mi=m.attributes['r184_pier_ground']
 fg=np.empty(len(m.polygons),'i');mi.data.foreach_get('value',fg)
 assert np.all(np.bincount(fg)[1:]==76)
 for n,row in enumerate(props):
    vid=sorted({i for j in np.flatnonzero(fg==n+1)for i in m.polygons[int(j)].vertices})
    a=np.array([m.vertices[j].co[:]for j in vid])
    assert len(vid)==78 and abs(a[:,2].max()-15.824)<.00001
    bottom=np.array(row['grade'])[::-1];assert np.max(abs(a[13:26,2]-bottom))<.00002
    row['min_inset']=float(min(np.array(row['floor'])-a[13:26,2][::-1]))
    row['join_mm']=round(1000*(a[:,2].max()-row['top']),3)
    assert row['min_inset']>.014 and row['join_mm']>=3.98
 write(NOTES/'415柱脚回读.json',dict(n=len(props),faces=len(props)*76,measured_bases=sum(q['platform']==0 for q in props),seats=props,library_sha=digest(target(p)),prior_sha=digest(p),source=digest(life/'model.blend')))
 print('pass',len(props),flush=True)
obname='R17_Out_000140_000'
if __name__=='__main__':run()

from pathlib import Path
import sys,bpy,numpy as np,bmesh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from probe19 import *
s=openfile(job/'tune.blend')
results=[]
for row in read(job/'field.json'):
    n=row['index'];f=np.load(job/f'grass{n}.npz')
    obj=s.objects[row['name']];m=obj.data
    assert len(m.polygons)==row['faces']
    assert np.max(abs(np.array(obj.matrix_world)-np.eye(4)))<.0001
    bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
    remove=[bm.faces[i]for i in f['remove']]
    old={j:{a[0]:bm.faces[j][bm.faces.layers.float[a[0]]]for a in row['attrs']if a[1:] == ['FACE','FLOAT']}for j in set(f['source'])}
    lookup={}
    for face in remove:
        for v in face.verts:lookup[tuple(v.co)]=v
    for r,j in zip(f['add'],f['source']):
        vs=[]
        for p in r:
            u=tuple(p.astype('f'))
            if u not in lookup:lookup[u]=bm.verts.new(u)
            vs.append(lookup[u])
        if len(set(vs))<3:continue
        if bm.faces.get(vs):vs=[bm.verts.new(v.co)for v in vs]
        a=bm.faces.new(vs)
        for k,x in old[j].items():a[bm.faces.layers.float[k]]=x
    bmesh.ops.delete(bm,geom=remove,context='FACES')
    bm.normal_update();bm.to_mesh(m);bm.free();m.update()
    results.append(dict(name=obj.name,original=row['faces'],cut=len(remove),saved=len(m.polygons)))
    note('adjust',results[-1])
s.view_layers[0].update()
auditlog('补裁两层草地',results)
save(job/'grounded.blend')
note('closed',sha(job/'grounded.blend'))

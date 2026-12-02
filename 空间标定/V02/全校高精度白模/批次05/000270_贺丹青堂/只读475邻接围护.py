"""Read the frozen adjoining building's mesh within the interface inspection volume."""
from hashlib import file_digest
from pathlib import Path
import gzip,json
import bpy

DIR=Path(__file__).resolve().parent
model=DIR.parents[1]/'批次03雕塑修订'/'000271_马文辉堂（生物博物馆）'/'model.blend'
with model.open('rb') as f: fingerprint=file_digest(f,'sha256').hexdigest()
expected='9516ac827ed11db2db95a77acfe82bb1ba950a59dbbe866db07bbf61a36fb83d'
if fingerprint!=expected: raise ValueError('Sibling reference revision does not match the reviewed 475 scene')
bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False)
geo={}
for obj in bpy.data.collections['Campus_Model'].all_objects:
    if obj is None or obj.type!='MESH' or obj.get('room_id') or obj.get('role') in ('site','site_detail'):
        continue
    mesh=obj.data
    v=[tuple(obj.matrix_world@pair.co) for pair in mesh.vertices]
    if max(p[1] for p in v)<-370. or min(p[0] for p in v)>-129.:
        continue
    mesh.calc_loop_triangles()
    result=[]
    vox=[]
    ids={}
    for tri in mesh.loop_triangles:
        indices=tuple(tri.vertices)
        pts=[v[i] for i in indices]
        if max(p[1] for p in pts)<-370 or min(p[0] for p in pts)>-129. or max(p[0] for p in pts)<-191.:
            continue
        for k in indices:
            if k not in ids:
                ids[k]=len(vox)
                vox.append(v[k])
        result.append([ids[k] for k in indices])
    if result:
        geo[obj['component_id']]={'role':obj['role'],'world_xyz':vox,'faces':result}
out={'relative_reference_path':model.relative_to(DIR.parents[1]).as_posix(),'source_scene_sha256':fingerprint,
     'scope':'Only saved adjacent exterior planes and roof geometry within V01 y >= -370, x from -191 to -129 m.', 'components':geo}
(DIR/'475邻界三维碰撞参考.json.gz').write_bytes(gzip.compress(json.dumps(out,separators=(',',':'),ensure_ascii=False).encode(),compresslevel=6,mtime=0))
print('reference meshes',len(geo),'triangles',sum(len(r['faces']) for r in geo.values()),flush=True)

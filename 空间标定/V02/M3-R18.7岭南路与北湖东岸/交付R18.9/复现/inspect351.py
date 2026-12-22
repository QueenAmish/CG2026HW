import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sector27 import *
sys.path.insert(0,str(SCHOOLS/'共享'))
import check_model,check_link
d=next((SCHOOLS/'批次30').glob('000133*'))
assert digest(d/'scene.blend')=='8cbfb4162f8e57acf42550bff13ea2f1a5d97c3304c642f72b98bc98ed4dc1c9'
report=check_model.validate(d,False)
report['sha']=digest(d/'model.blend');report['scene_hash']=digest(d/'scene.blend')
write(d/'主审指纹.json',{x:report.pop(x)for x in ('sha','scene_hash','regional') if x in report})
write(d/'主审回读.json',report)
write(d/'主审联查.json',check_link.test([d,next((SCHOOLS/'批次19').glob('000290*'))]))
s=op(d/'scene.blend');s.view_layers[0].update()
db={str(cid(o)):o for c in ['R172_Out_000133','R172_In_000133'] for o in bpy.data.collections[c].all_objects}
print('actual',len(db),'ref','351/reference/terrain'in db,flush=True)
result={}
for key,o in db.items():
 if not key.startswith('351/site/'):continue
 m=o.data;v=xyz(o);m.calc_loop_triangles()
 f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
 mi=np.empty(len(f),'i');m.loop_triangles.foreach_get('material_index',mi)
 result[key]=dict(lo=v.min(0),hi=v.max(0),n=len(f),slots=[u.name for u in m.materials])
 np.savez_compressed(TEMP/('s351_'+key[9:]+'.npz'),v=v,f=f,mi=mi,matrix=np.array(o.matrix_world))
 print(key,len(f),np.round(v.min(0),2),np.round(v.max(0),2),flush=True)
write(TRACE/'351场地原件.json',result)
print('351 pass',report['components'],report['required_views_verified'],flush=True)

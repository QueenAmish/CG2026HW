import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sector27 import *
from mathutils import Vector
s=op(MASTER);s.view_layers[0].update()
res=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render: continue
 key=str(cid(o));bound=np.array([o.matrix_world@Vector(p)for p in o.bound_box]);lo=bound.min(0);hi=bound.max(0)
 if hi[0]<480 or hi[1]<153 or lo[0]>585 or lo[1]>244:continue
 if lo[2]>21 or hi[2]<9:continue
 if len(o.data.vertices)>1900000:continue
 target=key.startswith(('R172/ROOT','R172/PLANT','R184/ROOT','R18/MAR','R18/NETWORK','CAMPUS/TERRAIN','R18/EXTRA','R17/AMENITY','R17/LIGHT','R18/LIGHT','R17/ROAD','CAMPUS/R06/')) or any(k in key.lower()for k in ['lamp','root','light','road','mark','curb','kerb','storm']) or len(o.data.vertices)<15000
 if not target:continue
 v=xyz(o);roi=(v[:,0]>484)&(v[:,0]<581)&(v[:,1]>159)&(v[:,1]<240)
 if not roi.any():continue
 subsets=[(v[:,0]>549)&(v[:,0]<578)&(v[:,1]>164)&(v[:,1]<185),(v[:,0]>484)&(v[:,0]<499)&(v[:,1]>202)&(v[:,1]<218),(v[:,0]>516)&(v[:,0]<530)&(v[:,1]>159)&(v[:,1]<170)]
 hit=[int(ds.sum())for ds in subsets]
 if not sum(hit) and not 'ROOT'in key:continue
 rec=dict(key=key,role=o.get('r17_garden_role'),counts=hit,lo=v[roi].min(0),hi=v[roi].max(0),lib=o.library.name if o.library else 'local',n=len(v),users=o.data.users,attrs=[a.name for a in o.data.attributes][:15],mods=[m.name for m in o.modifiers])
 if 'ROOT' in key or (not rec['role'] and not key.startswith(('R17_Out_','R17_In_','SYSU/R172/'))):print(key[:55],hit,o.data.users,rec['lib'],flush=True)
 if rec['role']=='tree_point_instances' or 'ROOT'in key or 'root'in key:
    z=np.flatnonzero(roi);rec['pts']=v[z];rec['idx']=z
    if 'plant_scale'in o.data.attributes:rec['size']=[o.data.attributes['plant_scale'].data[j].vector[:]for j in z]
 res.append(rec)
write(TEMP/'front-check.json.gz',res);print('done',len(res),flush=True)

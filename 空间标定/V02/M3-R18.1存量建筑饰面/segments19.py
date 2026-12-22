import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope19 import *
def parts(k,s):
 rows=read(SHAPES/(k+'.json.gz'))['parts']['R17_Out_'+k]
 objs={};ret=[]
 for label,role,ob,st,n,first,num,rm in rows:
    if ob not in s.objects:continue
    if ob not in objs:
        m=s.objects[ob].data
        idx=np.empty(len(m.polygons),'i');a=np.empty(len(m.polygons),'f')
        m.polygons.foreach_get('material_index',idx);m.polygons.foreach_get('area',a)
        objs[ob]=(idx,a,[t.material.name if t.material else 'MISSING' for t in s.objects[ob].material_slots],xyz(s.objects[ob]))
    idx,a,names,v=objs[ob]
    if num==0 or first+num>len(idx):continue
    z=slice(first,first+num);by={(names[q] if q<len(names)else 'MISSING'):round(float(b),1)for q,b in enumerate(np.bincount(idx[z],weights=a[z]))if b>.04}
    ret.append([label,role,ob,first,num,by,v[st:st+n].mean(0).round(2)])
 return ret
if __name__=='__main__':
 for k in '296 065 015 220 135 284 102 113 273 295 282 283 291 294 289 140 019 059 076 072 067 138 137 127 043 271 278 268 139 066 063'.split():
    k=comp(k);s=op(OLD/file_for(k));write(DATA/'segments'/(k+'.json.gz'),parts(k,s))

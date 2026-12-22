from pathlib import Path
import sys,bpy,numpy as np,re
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context196 import *
def camlog(s):
    cams=sorted([(o['r193_shot'],o.name,tuple(o.location),tuple(tuple(t)for t in o.matrix_world),o.data.lens)for o in s.objects if o.type=='CAMERA'and o.get('r193_shot')])
    cs={c.name:len([o for o in c.objects if o.get('r193_shot')])for c in bpy.data.collections if '机位' in c.name or any(o.get('r193_shot') for o in c.objects)}
    old=[q for q in [c.name for c in bpy.data.collections]+[o.name for o in bpy.data.objects]+[s.name]+[str(s[k])for k in s.keys()if isinstance(s[k],str)]if re.search('44 *机位|44 fixed',q)]
    return dict(catalog=cams,collections=cs,total=sum(o.type=='CAMERA' for o in s.objects),station_count=len(cams),unique=len(set(z[0]for z in cams)),old_labels=old,scene=s.name,review=s.get('r193_review'),texts=[t.name for t in bpy.data.texts])
if __name__=='__main__':
    assert sha(prior195)==parentSig
    s=openfile(prior195);out=camlog(s);out['sha']=parentSig
    journal('原版相机核验',out)
    note('labels',out['collections'],out['total'],out['unique'],out['old_labels'])
    bounds0={};g=groups(s);plates=[]
    for o in s.objects:
        n=pid(o)
        if n not in units+[288] or o.type!='MESH':continue
        v=xyz(o)
        if not len(v):continue
        f=frames[n]if n in units else None
        p=f.inv(v)if f else v
        bounds0.setdefault(n,{})[key(o)]=[o.name,o.get('role'),p.min(0),p.max(0),len(o.data.polygons),[m.name if m else ''for m in o.data.materials]]
        if o.get('role')in ['window','wall','door','trim','porch','roof','roof_tiles','stairs','railing','column'] and n in [80,81,91,89,115,124]:
            m=o.data;vs=np.empty(len(m.loops),'i');st=np.empty(len(m.polygons),'i');mt=st.copy()
            m.loops.foreach_get('vertex_index',vs);m.polygons.foreach_get('loop_start',st);m.polygons.foreach_get('material_index',mt)
            name=str(n)+'__'+str(len(plates))+'.npz';np.savez(temp196/name,v=p,indices=vs,start=st,mat=mt)
            plates.append([n,key(o),name])
    dump(temp196/'parts.json',bounds0);dump(temp196/'panels.json',plates)
    note('export',len(plates))

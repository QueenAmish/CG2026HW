import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context1910 import *
import hashlib,collections,json
def scan(s):
 out={};mats={}
 for o in s.objects:
    if o.type!='MESH':continue
    m=o.data
    if m not in mats:
        hashes=[]
        h=hashlib.sha256()
        for a,p,t,n in [(m.vertices,'co','f',3),(m.loops,'vertex_index','i',1),(m.polygons,'loop_start','i',1),(m.polygons,'material_index','i',1)]:
            buf=np.empty(len(a)*n,t);a.foreach_get(p,buf);h.update(buf);hashes.append(hashlib.sha256(buf).hexdigest())
        mats[m]=[h.hexdigest(),hashes]
    out[o.name]=[key(o),*mats[m],np.array(o.matrix_world).tolist()]
 return out
if __name__=='__main__':
 for path,tag in [(M10,'after'),(M9,'before')]:
    data=scan(openfile(path));dump(T10/('geometry-'+tag+'.json'),data)
    note(tag,len(data))
    if tag=='after':note('added',[(k,v[0])for k,v in data.items()if v[0].startswith('R1910/')][:24])
 a=read(T10/'geometry-before.json');b=read(T10/'geometry-after.json')
 print('added',set(b)-set(a),'dropped',set(a)-set(b),'changed',[(k,[i for i in range(4)if a[k][i]!=b[k][i]])for k in a if k in b and a[k]!=b[k]],flush=True)

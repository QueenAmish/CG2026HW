import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
import math
s=op(target(ROADS21))
roots=read(NOTES/'实根.json.gz')
index={str(cid(q)):q for q in s.objects}
data={tuple(r['base']):r for r in read(WD/'newroot.json.gz')}
prev={};count=0
for row in roots:
 x,y=row['bucket'];name='R184/ROOT/%d/%d'%(x,y)
 root=index[name];base=tuple(row['base']);k=prev.get(base,0);prev[base]=k+1
 branch=data[base]['branches'][k]
 for j,(_,_,z,r,h) in enumerate(branch):
    hc=min(-.016,h-r*.56)
    if hc==-.016:continue
    for l in range(12):
        top=math.sin(l*math.tau/12.)
        v=root.data.vertices[row['start']+j*12+l]
        assert v.co.z<z
        v.co.z=z+hc+top*(h-hc if top>=0 else r*.69)
    count+=1
 assert root.data.vertices[row['end']+3].co.z>root.data.vertices[row['end']+9].co.z
for name,o in index.items():
 if name.startswith('R184/ROOT/'):o.data.update()
print('underground taper',count,flush=True)
save(target(ROADS21))

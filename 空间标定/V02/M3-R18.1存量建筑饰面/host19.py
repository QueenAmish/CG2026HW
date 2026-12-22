import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope19 import *
from assets18 import active
import bpy
def host(mast,out):
 s=op(mast)
 v={}
 for o in s.objects:
    if o.type!='MESH':continue
    k=code(o)
    if k not in CODES:continue
    get=lambda z:(z.library.filepath if z.library else 'LOCAL')if z else None
    v[o.name]=[k,get(o),get(o.data),len(o.data.polygons),[[i.material.name,get(i.material),i.link] if i.material else None for i in o.material_slots]]
 print('meshes',len(v),'local data',sum(1 for i in v.values()if i[2]=='LOCAL'), flush=True)
 write(DATA/out,v)
if __name__=='__main__':host(TARGET,'master.json.gz')

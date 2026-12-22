import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sector27 import *
from mathutils import Vector
s=op(LIB/'岭南林下.blend');s.view_layers[0].update()
for o in s.objects:
 key=str(cid(o))
 if not key.startswith('R182/PLANT/'):continue
 print('host',key,[(m.name,m.node_group.name if m.type=='NODES' else m.type)for m in o.modifiers])
for c in bpy.data.collections:
 if c.library or len(c.objects)<7or not c.objects:continue
 if any(o.type!='MESH'for o in c.objects):continue
 objs=[]
 for o in c.objects:
    v=xyz(o)
    if not len(v):continue
    objs.append([*np.ptp(v,axis=0),float(v[:,2].min())])
 if objs:print('set',c.name,len(objs),np.round(np.max(objs,0),2))

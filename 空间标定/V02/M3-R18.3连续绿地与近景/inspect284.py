import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
p=DIST/'装配/实网格/000284.blend'
s=op(p)
for ob in bpy.data.objects:
 if ob.type!='MESH':continue
 if len(ob.data.polygons)>300 or 'approach'in str(cid(ob)).lower()or 'approach'in ob.name.lower():
    m=ob.data
    print(ob.name,str(cid(ob))[:48],len(m.polygons),[at.name for at in m.attributes][:16],[mod.name for mod in ob.modifiers],flush=True)
for mat in bpy.data.materials:
 if 'approach'in mat.name.lower():print('mat',mat.name)
print('ob',len(bpy.data.objects),len(bpy.data.collections))

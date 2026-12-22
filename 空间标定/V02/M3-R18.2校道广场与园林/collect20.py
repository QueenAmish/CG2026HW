import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
from shader_walk171 import colors
s=op(OUT19/'装配/南校园地表与景观.blend')
recs={};ms={};matkeys={}
for o in s.objects:
 if o.type!='MESH':continue
 m=o.data
 v=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',v);n=np.bincount(v)
 lit=[]
 for j,sl in enumerate(o.material_slots):
    a=sl.material
    if not a or j>=len(n)or n[j]==0:continue
    lit.append([j,a.name,int(n[j])])
    if a.name not in ms:
        tree=a.node_tree
        groups=[b.node_tree.name for b in tree.nodes if b.type=='GROUP'and b.node_tree]if tree else []
        ms[a.name]=dict(rgb=colorstr(a.diffuse_color),surface=colors(a),graphs=groups,keys=list(a.keys()),face_total=0)
    ms[a.name]['face_total']+=int(n[j])
 recs[str(cid(o))]=[o.name,lit,len(m.polygons),o.hide_render,o.get('r17_garden_role','')]
write(TMP/'original.json.gz',dict(objects=recs,materials=ms))
print(len(recs),len(ms),flush=True)

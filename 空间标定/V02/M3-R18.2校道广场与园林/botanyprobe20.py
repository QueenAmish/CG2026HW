import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
s=op(OUT19/'装配/南校园地表与景观.blend')
g=collections.Counter()
for o in bpy.data.objects:
 if o.type!='MESH':continue
 if '叶枝' in o.name or '叠枝' in o.name or '密冠' in o.name or '叶簇'in o.name or '末端实'in o.name:
    key='·'.join(o.name.split('·')[-3:])[:13];g[key]+=1
for i in ['context','middle','near']:
 print(i,[(m.name,len(m.vertices),len(m.polygons),[(x.name,x.domain) for x in m.attributes if not x.name.startswith('.')][:6])for m in bpy.data.meshes if i in m.name and ('叶枝'in m.name or '叠枝'in m.name or '末端实' in m.name)][:2])
print('types',g.most_common(8))
print('groups',[(n.name,n.library is None)for n in bpy.data.node_groups if '视点树木' in n.name][:12])
print('plants',[(o.name, o.type,len(o.data.vertices),list(o.get('r17_tree_ids',[]))[:1])for o in s.objects if o.get('r17_tree_ids')][:2])
print('materials',[(m.name,m.users)for m in bpy.data.materials if '叶面' in m.name or '门广场'in m.name or 'plaza_'in m.name][:9])
print('view',[(c.name,len(c.objects))for c in bpy.data.collections if 'palm_'in c.name][:6])

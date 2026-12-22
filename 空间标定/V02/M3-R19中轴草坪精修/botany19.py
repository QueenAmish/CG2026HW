import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
s=openfile(TMP/'白模修正.blend')
field=read(TMP/'field.json')
d={}
for j in [1,2,3,4,5,7,8,9,10,11,17,31,32,33,35,36,37,41,42,44,45,46,47,48,49,50,51,52,54,55]:
 q=field[j];o=s.objects[q['name']]
 group=o.modifiers[-1].node_group;src=[]
 for n in group.nodes:
    if n.type in ['OBJECT_INFO','COLLECTION_INFO']:
        a=n.inputs[0].default_value
        if a and hasattr(a,'all_objects'):
            src.append([a.name,[[u.name,bounds(u),len(u.data.polygons)]for u in a.all_objects if u.type=='MESH']])
        elif a and hasattr(a,'matrix_world'):src.append(['single',[[a.name,bounds(a),len(a.data.polygons)]if a.type=='MESH'else a.name]])
 d[j]=dict(name=o.name,prototypes=src,nodes=group.name,matrix=np.array(o.matrix_world))
dump(TMP/'trees.json',d)
for n in [2,7,9,42,45,52,54]:note(n,str(d[n]['prototypes'])[:141])
for k in ('R186/AXIS/paving','R186/AXIS/leaf','R186/AXIS/terrace','R186/AXIS/platform','R186/AXIS/roof','R186/AXIS/columns'):
 o=next(o for o in s.objects if key(o)==k)
 note(k,[m.name for m in o.data.materials])
for m in bpy.data.materials:
 if m.name in ['R186 · path1','R186 · leaf','R186 · stone','R186 · edge','R186 · soil','R186 · pearl','R186 · path3']:
    note(m.name,m.users,[(n.type,n.name)for n in m.node_tree.nodes if n.type in ['GROUP','TEX_IMAGE','BSDF_PRINCIPLED','BUMP']][:6])
    for bs in [n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']:
        note('in',[(n,bs.inputs[n].is_linked,tuple(bs.inputs[n].default_value)if n=='Base Color'else bs.inputs[n].default_value)for n in ['Base Color','Roughness','Metallic']])

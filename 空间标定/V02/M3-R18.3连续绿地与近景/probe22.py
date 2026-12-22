import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
from collections import Counter,defaultdict
def scan(path,tag):
 s=op(path);s.view_layers[0].update()
 data=[];objects=[];uses=defaultdict(list)
 for o in bpy.data.objects:
    if o.type!='MESH' or not o.data:continue
    m=o.data
    for sl in o.material_slots:
        if sl.material and len(uses[sl.material])<3:uses[sl.material].append((o.name,len(m.uv_layers),len(m.vertices)))
    objects.append((cid(o),o.name,[c.name for c in o.users_collection],len(m.vertices),[sl.material.name if sl.material else '' for sl in o.material_slots],list(o.keys())[:12]))
 for m in bpy.data.materials:
    if not m.node_tree or m.library:continue
    nodes=[];seen=set()
    def trace(n):
        if n in seen:return
        seen.add(n);nodes.append(n)
        if n.type=='GROUP'and n.node_tree:
            for u in n.node_tree.nodes:
                if u.type=='GROUP_OUTPUT':trace(u)
        for s in n.inputs:
            for t in s.links:trace(t.from_node)
    for n in m.node_tree.nodes:
        if n.type=='OUTPUT_MATERIAL'and n.is_active_output:trace(n)
    data.append(dict(name=m.name,users=m.users,props=list(m.keys()),used=uses[m],groups=[n.node_tree.name for n in nodes if n.type=='GROUP'],tex=[n.image.name for n in nodes if n.type=='TEX_IMAGE'and n.image],active=Counter(n.type for n in nodes),normal=[(n.space,n.inputs[0].default_value)for n in nodes if n.type=='NORMAL_MAP'],rough=[(n.inputs['Roughness'].is_linked,n.inputs['Roughness'].default_value)for n in nodes if n.type=='BSDF_PRINCIPLED']))
 write(WD/(tag+'.json.gz'),dict(mats=data,meshes=objects,collection=[c.name for c in s.collection.children]))
 print(tag,len(objects),len(data),flush=True)
if __name__=='__main__':
 for name in sys.argv[sys.argv.index('--')+1:]:
    scan({'road':ROADS21,'forest':FOREST21,'env':ENV21,'building':DIST/'装配/建筑饰面R181.blend','mass':DIST/'装配/原位体量与屋面.blend','main':SCENE}[name],name)

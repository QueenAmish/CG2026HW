import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
from shader_walk171 import colors
for p in (DST/'装配/实网格/000001.blend',SURF):
 s=op(p)
 print('libs',[(q.filepath,q.is_missing)for q in bpy.data.libraries],len(bpy.data.images),len(bpy.data.materials),len(s.objects),flush=True)
 G=[]
 for a in bpy.data.node_groups:
    if a.bl_idname!='ShaderNodeTree':continue
    images=[(n.name,n.image.name,n.image.colorspace_settings.name)for n in a.nodes if n.type=='TEX_IMAGE' and n.image]
    if images:G.append([a.name,images])
 print('images',[(n,len(i))for n,i in G][:14],flush=True)
 write(D/('ground_'+p.stem+'.json'),G)
 if p==SURF:
    for m in bpy.data.materials:
        if m.name.startswith('R17 · 校园土草')or '335 Grade' in m.name:
            print('mat',m.name,[(n.type,n.node_tree.name)for n in m.node_tree.nodes if n.type=='GROUP'and n.node_tree][:7],flush=True)
            break
 else:
    print([i.name for i in bpy.data.images if not i.packed_file][:4],[(m.name,m.get('r18_image_response'))for m in bpy.data.materials if m.get('r18_image_response')][:4],flush=True)

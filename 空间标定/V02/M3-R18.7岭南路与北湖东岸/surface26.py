import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edition26base import *
for k in CODES:
 s=op(EXTG/'新增入图库'/('SCX'+k+'.blend'));s.view_layers[0].update()
 need=set()
 for o in s.objects:
    if o.get('role')in ['wall','masonry','door','plinth','roof','roof_tile','trim'] and o.get('library_scope')=='out':
        for mat in o.data.materials:
            if mat:need.add(mat)
 rows=[]
 for m in sorted(need,key=lambda a:a.name):
    rows.append(dict(title=m.name,props=list(m.keys()),rgb=m.diffuse_color[:],nodes=[(n.type,n.label)for n in m.node_tree.nodes if n.type in ['TEX_IMAGE','BSDF_PRINCIPLED','GROUP']][:7]))
 write(CHECK/('palette'+k+'.json'),rows)
 print(k,len(rows),[x['title']for x in rows][:26])

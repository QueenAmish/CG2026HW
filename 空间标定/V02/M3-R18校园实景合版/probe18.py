import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from base18 import *
for p in (LIBS/'000001.blend',PILOT/'000053.blend',LIBS/'000288.blend',LIBS/'000278.blend',TRACK):
 s=op(p)
 bt=bpy.data
 print(p.stem,len(s.objects),len(bt.materials),len(bt.collections),[c.name for c in bt.collections][:4],len(bt.images),len(bt.libraries))
 print('colors',[(m.name[:27],str(m.get('r17_source_surface',''))[:30])for m in bt.materials if (' brick ' in m.name or ' roof 'in m.name or ' paint 'in m.name)][:8])
 m=next(m for m in bt.materials if m.node_tree and any(n.type=='BSDF_PRINCIPLED'for n in m.node_tree.nodes))
 print(m.name,[(n.name,n.type) for n in m.node_tree.nodes][:6],len(bt.objects),len(bt.scenes),len(bt.node_groups))

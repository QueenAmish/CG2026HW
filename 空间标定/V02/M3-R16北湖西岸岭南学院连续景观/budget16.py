"""Count source mesh storage per group on a freshly opened saved scene."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,ctypes
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import *
def memory():
    s=(ctypes.c_uint64*8)();s[0]=64
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    print('free RAM/commit',round(s[2]/2**30,2),round(s[4]/2**30,2),flush=True)
def profile(scene):
    stats=defaultdict(Counter)
    seen=set()
    roles=Counter()
    membership={o.name:col.name for col in bpy.data.collections for o in col.objects}
    for o in scene.objects:
        if o.type!="MESH":continue
        k=membership.get(o.name,"other")
        m=o.data
        d=stats[k]
        d['objects']+=1
        d['hidden']+=int(o.hide_render)
        d['points']+=len(m.vertices) if len(m.polygons)==0 else 0
        d['polys']+=len(m.polygons)
        if m not in seen:
            d['source']+=len(m.polygons);seen.add(m)
        d['gn']+=int(any(mm.type=="NODES" for mm in o.modifiers))
        roles[o.get("role","-")]+=len(m.polygons)
    print("visible mesh source count",sum(len(m.polygons) for m in seen),"other mesh source",sum(len(m.polygons) for m in bpy.data.meshes if m not in seen))
    print("packed",sum(len(i.packed_file.data) for i in bpy.data.images if i.packed_file))
    print(roles.most_common(18))
    print("groups")
    for k,d in sorted(stats.items(),key=lambda item:-(item[1]['source']+item[1]['points']))[:20]:print(k,*[d[x] for x in ('objects','hidden','points','polys','source','gn')])
    memory()
if __name__=="__main__":
    memory()
    bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    memory()
    profile(bpy.context.scene)

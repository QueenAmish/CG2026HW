import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import compose162
from mathutils import Vector
from collections import Counter
from site_support import world_vertices
def inspect():
    s=compose162.reload(WORK/'压边修订.blend','压边修订')
    report={}
    # Limit the evaluated graph to real source instancers under test. Preserve the unlinked libraries.
    focus={'R162/MICRO/SLOPE','R13/TURF/l0','R13/TURF/l1','R13/TURF/l2','R162/MICRO/BIOTA','R162/MICRO/ROOT-HUMUS','R162/SOIL/3'}
    for o in list(s.objects):
        if o.type=='MESH' and key(o) not in focus:o.hide_viewport=True
    for cam,pts in [('Q01',[(266.91,317.29),(265.64,316.25),(260.58,312.41),(258.46,313.5)]),('J03',[(314.5,356.8),(314.94,356.40)])]:
        s.camera=next(o for o in s.objects if o.name.startswith(cam+'_'))
        s.frame_set(1);s.view_layers[0].update()
        deps=bpy.context.evaluated_depsgraph_get()
        row={k:{"n":0,'active':[],'sources':[],'accepted':0} for k in focus}
        for o in s.objects:
            if key(o) not in focus:continue
            xy=world_vertices(o)[:,:2];r=row[key(o)]
            for p in pts:
                dist=np.linalg.norm(xy-p,axis=1)
                r['sources'].append([int(sum(dist<.345)),float(dist.min())])
        rnews={k:[] for k in focus}
        for inst in deps.object_instances:
            if not inst.is_instance or not inst.parent:continue
            k=key(inst.parent)
            if k not in focus:continue
            r=row[k];r['n']+=1
            m=inst.matrix_world;p=m.translation
            rnews[k].append([*p,m.to_scale().z,len(inst.object.data.polygons)])
        for k,w in rnews.items():
            if not w:continue
            xy=np.array(w);r=row[k]
            for p in pts:
                ds=np.linalg.norm(xy[:,:2]-p,axis=1);i=np.argmin(ds)
                r['active'].append([int(sum(ds<.345)),float(ds[i]),xy[i].tolist()])
        report[cam]=row
        print(cam,[(k,v['n']) for k,v in row.items()],flush=True)
    write(CHECK/'实例求值统计.json',report)
if __name__=='__main__':inspect()

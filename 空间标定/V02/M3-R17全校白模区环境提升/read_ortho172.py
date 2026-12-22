"""Inspect the full native dependency graph. Never realise the repeated foliage."""
import sys,bpy,time,numpy as np
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
def graph(s):
    s.view_layers[0].update()
    return bpy.context.evaluated_depsgraph_get()
if __name__=='__main__':
    t=time.time()
    bpy.ops.wm.open_mainfile(filepath=str(OVERVIEW),load_ui=False,use_scripts=False)
    s=bpy.context.scene;dg=graph(s)
    rows={};totals=Counter()
    for oi in dg.object_instances:
        if not oi.is_instance:continue
        o=oi.object
        if o.type!='MESH':continue
        pa=oi.parent.name if oi.parent else '?'
        item=o.data.name
        key=pa+' / '+item
        if key not in rows:rows[key]=dict(verts=len(o.data.vertices),faces=len(o.data.polygons),count=0,mats=[m.name for m in o.data.materials if m],frame=[list(r)for r in oi.matrix_world])
        rows[key]['count']+=1;totals[pa]+=1
    print('instances',len(rows),sum(totals.values()),'faces',sum(row['count']*row['faces']for row in rows.values()),round(time.time()-t,2),flush=True)
    write(TEMP/'实例抽取权重.json',dict(groups=totals,rows=rows))

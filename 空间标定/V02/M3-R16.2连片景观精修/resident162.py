"""Identify per-layer visibility and raster mesh costs in a disposable copy."""
import bpy,sys,math,numpy as np
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from movie162 import *
from site_support import world_vertices
def profile(s):
    stats=[]
    for o in s.objects:
        if o.type!='MESH' or o.hide_render:continue
        bounds=np.array([o.matrix_world@Vector(c) for c in o.bound_box])
        v0=v1=0
        if len(o.data.vertices)>30000:
            v=world_vertices(o);v0=int(sum(v[:,1]<425));v1=int(sum((v[:,0]>215.)&(v[:,1]<532.)))
        stats.append(dict(k=key(o),pid=str(o.get('part_id',''))[-6:],role=o.get('role',''),vertices=len(o.data.vertices),
            polygons=len(o.data.polygons),lo=bounds.min(0),hi=bounds.max(0),cut=v0,other=v1,
            mats=[m.material.name for m in o.material_slots if m.material],
            modifiers=[m.node_group.name for m in o.modifiers if m.type=='NODES']))
    return stats
bpy.ops.wm.open_mainfile(filepath=str(OUT),load_ui=False,use_scripts=False)
s=bpy.context.scene;cam=s.camera;s.frame_set(600);s.view_layers[0].update()
path=read(track.TRACK)['points'];release(s,cam,path[504:1062:14]+[path[1061]])
v=profile(s)
write(WORK/"中段内存构成.json",v)
print("raster",sum(x['vertices'] for x in v),sum(x['polygons'] for x in v),flush=True)

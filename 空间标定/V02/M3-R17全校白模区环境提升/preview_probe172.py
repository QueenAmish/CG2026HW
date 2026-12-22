from pathlib import Path
import bpy,sys,os,time,collections
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
def main():
    bpy.ops.wm.open_mainfile(filepath=str(OVERVIEW),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    groups={};lookup={};meshes={}
    for col in s.collection.children:
        ob=[o for o in col.all_objects if o.type=='MESH'and not o.hide_render]
        size=len(ob),sum(len(o.data.vertices)for o in ob),sum(len(o.data.polygons)for o in ob)
        groups[col.name]=dict(size=size,library=col.library and col.library.name,others=[t.name for t in col.children][:7])
        for o in ob:
            if any(x.type=='NODES'for x in o.modifiers):
                lookup[o.name]=dict(n=len(o.data.vertices),collection=col.name,roles=list(o.keys())[:20],
                    hosts=[(m.node_group.name,m.show_render,m.show_viewport)for m in o.modifiers if m.type=='NODES'],
                    attr=[(a.name,a.data_type)for a in o.data.attributes if a.domain=='POINT'][:25],matrix=[list(x)for x in o.matrix_world])
            for m in o.data.materials:
                if m and m.name not in meshes:
                    meshes[m.name]=[list(m.diffuse_color),m.users]
    trees={c.name:[(o.name,len(o.data.polygons))for o in c.objects if o.type=='MESH']for c in bpy.data.collections if ('树组'in c.name or '乔木'in c.name)}
    write(TEMP/'全图读回清点.json',dict(groups=groups,gn=lookup,material=meshes,trees=trees,camera=s.camera.name,world=s.world.name))
    print('active',len(groups),len(lookup),len(meshes),len(trees),s.camera.name,flush=True)
    print('mesh',np.sum([x['size']for x in groups.values()],axis=0),flush=True)
if __name__=='__main__':main()

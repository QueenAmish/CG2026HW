"""Size the exterior-only presentation cache from actual building meshes. No source is saved."""
import bpy,sys,numpy as np,collections,time,os,ctypes
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from white_views17 import lib
def mem():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_uint64)for k in 'phys avail page afree virtual vfree extra'.split()]
    a=MEMORYSTATUSEX();a.length=ctypes.sizeof(a)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(a))
    return [round(getattr(a,k)/2**30,3)for k in ['avail','afree']]
def probe(codes):
    dirs=ROOT/'建筑/材质库'
    details={}
    for b in codes:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s=bpy.context.scene
        home=dirs if (dirs/(b+'.blend')).exists() else ROOT/'预审白模库'
        ext=lib(s,b,home)[0]
        s.view_layers[0].update()
        objects=[o for o in ext.all_objects if not o.hide_render]
        meshes=[o for o in objects if o.type=='MESH']
        attr=collections.Counter(a.name for o in meshes for a in o.data.attributes if not a.name.startswith('.'))
        orphans=collections.Counter(o.type for o in objects if o.type!='MESH')
        mod=collections.Counter(m.type for o in objects for m in o.modifiers if m.show_render)
        mats=[m for m in bpy.data.materials if m.users]
        nodes=collections.Counter(n.type for m in mats if m.node_tree for n in m.node_tree.nodes)
        ratio=len(set(o.data for o in meshes))/len(meshes)
        other=[(n.type,n.name)for m in mats if m.node_tree for n in m.node_tree.nodes if n.type in ['TEX_COORD','ATTRIBUTE','OBJECT_INFO','TEX_IMAGE']]
        total=sum(len(o.data.vertices)for o in meshes)
        info=dict(meshes=len(meshes),others=dict(orphans),mods=dict(mod),attr=dict(attr),users=len(mats),examples=other[:4],
                 ratio=round(ratio,2),obj_txt=len(other),custom=sum(o.data.has_custom_normals for o in meshes),verts=total,
                 reversed=sum(o.matrix_world.to_3x3().determinant()<0 for o in meshes),links=len(bpy.data.libraries),
                 mem=mem())
        details[b]=info
        print(b,info,flush=True)
    write(WORK/'外观缓存特征.json',details)
if __name__=='__main__':probe(sys.argv[sys.argv.index('--')+1:])

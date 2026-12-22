"""Synchronize two UI labels in the local R19.3 build, verifying the saved mesh before replacing it."""
from pathlib import Path
import sys,bpy,hashlib,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base193 import *
def fingerprint(s):
 h=hashlib.sha256()
 for m in sorted(bpy.data.meshes,key=lambda o:o.name):
    h.update(m.name.encode())
    for col,att,dt,n in [(m.vertices,'co','f',3),(m.loops,'vertex_index','i',1),(m.polygons,'loop_start','i',1),(m.polygons,'material_index','i',1)]:
        a=np.empty(len(col)*n,dt)
        if len(a):col.foreach_get(att,a);h.update(a)
    h.update(repr([x.name if x else None for x in m.materials]).encode())
    for uv in m.uv_layers:
        a=np.empty(2*len(uv.uv),'f')
        if len(a):uv.uv.foreach_get('vector',a);h.update(a)
 k=hashlib.sha256()
 for o in sorted(s.objects,key=lambda o:o.name):
    k.update(repr((o.name,o.type, o.data.name if o.data else None,tuple(o.location),tuple(o.scale),tuple(o.rotation_euler),o.hide_render,o.hide_viewport)).encode())
    if o.type=='CAMERA':k.update(repr((o.data.lens,o.data.clip_start,o.data.clip_end)).encode())
 return dict(mesh_uv_materials=h.hexdigest(),transforms_and_cameras=k.hexdigest(),packed=sum(bool(i.packed_file) for i in bpy.data.images),objects=len(s.objects))
start=sha(dest)
assert start=='a0022c62566ed3f0f3a1c3199f6e5734e01f6dca66a867247c839e4a8b6bd632'
s=openfile(dest);orig=fingerprint(s);print(orig,flush=True)
count=len([o for o in s.objects if o.get('r193_shot')]);assert count==50
col=bpy.data.collections.get('核对 · 14区 44机位')
if not col:col=next(c for c in bpy.data.collections if '44机位'in c.name)
col.name=col.name.replace('44机位',f'{count}机位')
s['r193_review']=f'{len(zones)} areas, {count} fixed views. Estimates and station logs in 核对'
tmp=NEW/'r193label.blend'
assert not tmp.exists()
save(tmp)
s=openfile(tmp);final=fingerprint(s);print(final,flush=True)
assert final==orig and '50 fixed' in s['r193_review'] and any('50机位' in c.name for c in bpy.data.collections)
assert sha(dest)==start and dest.stat().st_nlink==1
tmp.replace(dest)
log('相机标签校正.json',dict(image_source=start,final_file=sha(dest),before=orig,after=final,change='仅同步取景集合名与场景说明文字。相机、变换、基础网格、UV 和材质分配复读一致。'))

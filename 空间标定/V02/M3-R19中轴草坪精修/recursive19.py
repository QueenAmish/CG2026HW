import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base19 import *
bpy.ops.wm.read_factory_settings(use_empty=True)
before=bpy.context.scene
with bpy.data.libraries.load(str(cut),link=False,recursive=True)as(a,b):
    b.scenes=[n for n in a.scenes if '中轴草坪' in n]
s=b.scenes[0]
note('appended',len(bpy.data.libraries),len(s.objects))
bpy.context.window.scene=s
bpy.data.scenes.remove(before)
for sc in bpy.data.screens:
 for area in sc.areas:
    if area.type=='VIEW_3D':area.spaces.active.camera=s.camera
gc()
note('localize',len(bpy.data.libraries),len(bpy.data.objects),len(bpy.data.meshes),len(bpy.data.images))
def linked():
 return [[str(b),b.users,b.library.filepath]for b in bpy.data.user_map()if b.library]
left=linked()
note('linked',len(left),left[:2])
if left:dump(TMP/'deps.json',left)
bad=[(q.name,str(q.filepath))for q in bpy.data.images if q.source=='FILE' and not q.packed_file]
note('images',len(bad),bad[:2])
if bad:bpy.ops.file.pack_all()
for k in list(s.keys()):
 if k.startswith('r19'):continue
 if k in ['origin_east_m','origin_north_m','h0_display_m']:note(k,s[k])
if len(s.objects)>5000:raise Exception('unexpected count')
s.render.engine='CYCLES';s.render.use_persistent_data=False;s.cycles.samples=24;s.cycles.use_denoising=True
for screen in bpy.data.screens:
 for a in screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.clip_start=.06;sp.clip_end=3000;sp.overlay.show_overlays=False
        sp.region_3d.view_location=(54,-29,16);sp.region_3d.view_distance=368;sp.region_3d.view_perspective='ORTHO'
        sp.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion()
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
save(TMP/'递归内置.blend')
note('saved')

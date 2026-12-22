"""Reopen the actual saved 335 Blender scene. Camera hiding is confined to cut levels and separate views."""
import bpy,json,sys,os,time,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
P=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
preview='--preview' in args; out=P/('preview' if preview else 'visual');out.mkdir(exist_ok=True)
names=[a for a in args if not a.startswith('--')];v=json.loads((P/'views.json').read_text('utf8'))
bpy.ops.wm.open_mainfile(filepath=str(P/'model.blend'),load_ui=False)
sc=bpy.context.scene;objs=list(bpy.data.collections['Campus_Model'].all_objects)
neutral=bpy.context.preferences.studio_lights.load(str(P/'验收中性灯.sl'),'STUDIO').name
sc.render.engine='BLENDER_WORKBENCH';sc.display.render_aa='5' if preview else '8'
sc.display.shading.light='STUDIO';sc.display.shading.studio_light='paint.sl'
sc.display.shading.show_object_outline=False
sc.display.shading.show_cavity=True;sc.display.shading.cavity_type='BOTH'
sc.display.shading.curvature_valley_factor=1.15;sc.display.shading.curvature_ridge_factor=.9
sc.display.shading.cavity_valley_factor=1.26;sc.display.shading.cavity_ridge_factor=.88
sc.display.matcap_ssao_distance=.85
sc.display.shading.show_shadows=True
sc.display.shading.shadow_intensity=.29
sc.display.light_direction=Vector((.44,.53,-.73))
bounds={}
for o in objs:
    z=[p[2] for p in o.bound_box];bounds[o.name]=(min(z),max(z))
# Normal single-sided clip: vertices and faces are cut destructively in memory only.
def clip(plane,normal):
    import bmesh
    for o in objs:
        vs=[Vector(pt) for pt in o.bound_box]
        ds=[(p-Vector(plane)).dot(Vector(normal)) for p in vs]
        if max(ds)<=0:continue
        if min(ds)>=0:o.hide_render=True;continue
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=.0001,plane_co=plane,plane_no=normal,clear_outer=True,clear_inner=False)
        bm.to_mesh(o.data);bm.free()
clipcache={}
def rebind():
    global objs,sc
    bpy.ops.wm.open_mainfile(filepath=str(P/'model.blend'),load_ui=False)
    sc=bpy.context.scene;objs=list(bpy.data.collections['Campus_Model'].all_objects)
    sc.display.render_aa='5' if preview else '8'
selected=[key for key in v if not names or key in names]
selected.sort(key=lambda nm:bool(v[nm].get('cut_plane')))
was_cut=False
sha=hashlib.sha256((P/'model.blend').read_bytes()).hexdigest()
index_file=out/'renders_interior.json'
previous=json.loads(index_file.read_text('utf8')) if index_file.is_file() else {}
index={key:value for key,value in previous.items() if value['saved_blend_sha256']==sha}
for key in selected:
    if was_cut:rebind();was_cut=False
    info=v[key];cam=bpy.data.objects['335-'+key];sc.camera=cam
    res=info.get('size',[1680,1152]);sc.render.resolution_x=res[0];sc.render.resolution_y=res[1]
    sc.render.resolution_percentage=76 if preview else 100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=20
    sc.display.shading.show_shadows=not info.get('inside',False)
    sc.display.shading.shadow_intensity=.275
    sc.display.shading.studio_light=neutral if info.get('inside') else 'paint.sl'
    sc.display.light_direction=Vector(info.get('light',[.45,.53,-.75]))
    sc.display.shading.cavity_valley_factor=1.22;sc.display.shading.cavity_ridge_factor=.9
    sc.display.shading.curvature_valley_factor=1.1;sc.display.shading.curvature_ridge_factor=.9
    sc.display.matcap_ssao_distance=.85 if not info.get('inside') else .42
    for obj in objs:
        code=obj['component_id'];grp=obj['group']
        hide=(grp in info.get('hide_groups',[]) or any(code.startswith(s) for s in info.get('hide_prefix',[])) or (info.get('hide_glass') and code in info['hide_glass']))
        if info.get('top') is not None:
            zlo,zhi=bounds[obj.name];z=info['top']
            hide=hide or zlo>=z-.005 or grp in ['ROOF','TREES','LANDSCAPE']
            if info.get('bottom') is not None:hide=hide or zhi < info['bottom']-.025
            if code in ('W-PORTICO-BEAM','W-COFFERED-SOFFIT','W-RECESS-SOFFIT') and z<29:hide=True
        obj.hide_render=bool(hide)
    if info.get('cut_plane'):
        for plane,normal in info['cut_plane']:clip(plane,normal)
        was_cut=True
    output=out/(key+'.png');sc.render.filepath=str(output)
    print('RENDER',key,flush=True)
    bpy.ops.render.render(write_still=True)
    index[key]={'saved_blend_sha256':sha,'image_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'camera':cam.name,'view':info}
    index_file.write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n','utf8')
print('RENDERED',len(index),flush=True)


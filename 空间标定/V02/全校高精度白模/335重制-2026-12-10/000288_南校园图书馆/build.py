"""Blender 5.2 background entry. Execute prepare.py with external Python first."""
from pathlib import Path
import bpy, json, gzip, sys, time, numpy as np, math
from mathutils import Vector
P=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
model=json.loads((P/'model.json').read_text('utf8'))
sc=bpy.context.scene;sc.name=model['scene']
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
sc.unit_settings.length_unit='METERS'
root=bpy.data.collections.new('Campus_Model');sc.collection.children.link(root)
cols={};mats=[]
for name,r,g,b in json.loads((P/'palette.json').read_text('utf8')):
    m=bpy.data.materials.new('335 · '+name)
    m.diffuse_color=(r**2.2,g**2.2,b**2.2,1.)
    if name in {'Glass','GlassBlock'}:
        m.diffuse_color=(.39,.445,.47,.235 if name=="Glass" else .59)
        m.use_nodes=True
        nd=m.node_tree.nodes.get('Principled BSDF')
        nd.inputs['Base Color'].default_value=m.diffuse_color;nd.inputs['Roughness'].default_value=.175
        nd.inputs['Transmission Weight'].default_value=.86;nd.inputs['IOR'].default_value=1.47
    mats.append(m)
for k in ['part_id','entity_id','geometry_revision','design_revision']:
    root[k]=model[k]; sc[k]=model[k]
with gzip.open(P/'fabric.ndjson.gz','rb') as f:
    for j,raw in enumerate(f):
        data,v,fs,mi=json.loads(raw)
        name=data['component_id'];part=data['group']
        if part not in cols:
            col=bpy.data.collections.new('335 | '+part);root.children.link(col);cols[part]=col
        me=bpy.data.meshes.new(name)
        me.from_pydata(v,[],fs);me.update()
        ob=bpy.data.objects.new(name,me);cols[part].objects.link(ob)
        for k,x in data.items():ob[k]=x
        for k in ('part_id','entity_id','geometry_revision'):ob[k]=model[k]
        indices=sorted(set(mi))
        for i in indices:me.materials.append(mats[i])
        if len(indices)>1:
            a=np.zeros(len(mats),np.int32)
            for i,k in enumerate(indices):a[k]=i
            me.polygons.foreach_set('material_index',a[np.asarray(mi,np.int32)])
        if j%400==0: print('Mesh',j,name,flush=True)
sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading;sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='MATERIAL'
sh.show_cavity=True;sh.cavity_type='BOTH';sh.curvature_ridge_factor=1.1;sh.curvature_valley_factor=1.15;sh.cavity_ridge_factor=1.1;sh.cavity_valley_factor=1.5
sh.show_shadows=True;sh.shadow_intensity=.35;sh.show_specular_highlight=False
sh.background_type='WORLD';sc.world=bpy.data.worlds.new('335 | Neutral sky');sc.world.color=(.79,.82,.84)
sc.display.light_direction=Vector((.40,.44,-.79));sc.display.matcap_ssao_distance=1.5
sc.display.render_aa='8';sc.render.film_transparent=False
sc.render.resolution_x=1600;sc.render.resolution_y=1100;sc.render.resolution_percentage=100
sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
camcoll=bpy.data.collections.new('335 | Survey cameras');sc.collection.children.link(camcoll)
for name,info in json.loads((P/'views.json').read_text('utf8')).items():
    co=bpy.data.cameras.new('335-'+name);co.lens=info['lens'];co.clip_start=.035;co.clip_end=600
    if 'ortho' in info:co.type='ORTHO';co.ortho_scale=info['ortho']
    ca=bpy.data.objects.new('335-'+name,co);camcoll.objects.link(ca)
    ca.location=Vector(info['eye']);look=Vector(info['look']);ca.rotation_mode='QUATERNION'
    if 'up' in info:
        from mathutils import Matrix
        view=(look-ca.location).normalized();up=Vector(info['up']);right=view.cross(up).normalized()
        ca.rotation_quaternion=Matrix((right,right.cross(view),-view)).transposed().to_quaternion()
    else:ca.rotation_quaternion=(look-ca.location).to_track_quat('-Z','Y')
    ca['view_id']=name;ca.hide_set(True)
    if name=='exterior':sc.camera=ca
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
            sp.shading.type='SOLID';sp.shading.light='STUDIO';sp.shading.show_cavity=True;sp.shading.cavity_type='BOTH'
            sp.clip_end=1200;sp.clip_start=.035;rv=sp.region_3d
            rv.view_location=(211,104,33);rv.view_distance=164;rv.view_rotation=(Vector((211,104,33))-Vector((54,23,106))).to_track_quat('-Z','Y')
bpy.context.preferences.filepaths.save_version=0
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(P/'model.blend'),compress=True,check_existing=False)
print('SAVED',len(root.all_objects),str(P/'model.blend'),flush=True)


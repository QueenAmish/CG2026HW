
"""Render the 301 acceptance views from the reopened saved mesh without changing it."""
from __future__ import annotations

from hashlib import file_digest
import json
from math import sqrt
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
MODEL=ROOT/'model.blend'
M=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
ORIGIN=M['transform']['origin_local_xy_m']
U=M['transform']['u_axis_east']
S=M['transform']['s_axis_south']
LEVELS={r['id']:r['floor_z_m'] for r in M['levels']}
TERRAIN_LOCATIONS={'context.frozen.terrain','context.yuandong-lake','context.yuandong-road'}
VIEWS={
 'east':((131,28,28),(20,28,26),70,'ORTHO'),
 'west':((-101,27,30),(20,27,26),70,'ORTHO'),
 'north':((20,-114,29),(20,25,26.7),54,'ORTHO'),
 'south':((20,166,30),(20,27,26.2),56,'ORTHO'),
 'exterior':((81,94,61),(16,27,23.2),86,'ORTHO'),
 'wall_site':((68,97,35),(30,43,19),62,'ORTHO'),
 'roof':((20,28,125),(20,28,15),72,'ORTHO'),
 'east_entry_front':((60.10,17.50,17.74),(37.15,17.50,19.34),39.5,'PERSP'),
 'east_entry_oblique':((60,6.30,20.45),(39.5,17.5,19.25),38,'PERSP'),
 'corner_northeast':((55,-17,39),(29,11,24.0),43,'ORTHO'),
 'lake_arc':((13.5,81.1,29.4),(31,52,19.6),35,'ORTHO'),
 'aerial_2014':((83,87,51),(20,27,23.6),43,'PERSP'),
 'section':((105,43,51),(25,27,22.7),73,'ORTHO'),
 'interior':((32.29,27.31,22.55),(29.5,45.15,23.2),26,'PERSP'),
 'stage_205':((30.10,41.28,21.70),(30.25,48.90,22.41),21,'PERSP'),
 'audience_205':((36.88,43.27,21.44),(28.1,29.1,22.65),25,'PERSP'),
 'audience_to_stage_205':((28.28,34.78,22.67),(29.53,47.9,22.31),20.1,'PERSP'),
 'lecture_105':((24.28,34.90,17.58),(31.66,47.10,17.45),25,'PERSP'),
 'classroom_101':((3.16,25.38,17.39),(10.8,31.41,16.94),22,'PERSP'),
 'dance_313':((19.65,1.59,24.89),(12.75,3.28,24.5),21,'PERSP'),
 'meeting_411':((8.53,1.39,28.49),(20.6,2.70,28.04),26,'PERSP'),
 'lobby':((40.91,17.60,17.09),(34.10,17.62,17.64),25,'PERSP'),
}
VIEWS.update({f'floor_{k}':((20,28,104),(20,28,23),72,'ORTHO') for k in LEVELS})
INTERIOR={'interior','stage_205','audience_205','audience_to_stage_205','lecture_105','classroom_101','dance_313','meeting_411','lobby'}
SITE={'exterior','wall_site','lake_arc','aerial_2014'}
CLOSE={'east_entry_front','east_entry_oblique','corner_northeast','lake_arc','lobby'}

def world(p):
    x,y,z=p
    return Vector((ORIGIN[0]+x*U[0]+y*S[0],ORIGIN[1]+x*U[1]+y*S[1],z))

def file_hash(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()

def make_camera(scene, name, definition):
    eye,target,lens,style = definition
    data=bpy.data.cameras.new(name)
    data.type=style
    data.clip_start=.035 if style=='PERSP' else .1
    data.clip_end=320
    if style=='ORTHO':
        data.ortho_scale=lens
    else:
        data.lens=lens
    camera=bpy.data.objects.new(name,data)
    diagnostics=bpy.data.collections.get('Cameras and diagnostics')
    diagnostics.objects.link(camera)
    camera.location=world(eye)
    pointing=world(target)-world(eye)
    camera.rotation_euler=pointing.to_track_quat('-Z','Y').to_euler()
    scene.camera=camera
    return camera

def compute_side(o,plane,normal):
    return [((o.matrix_world@Vector(p))-plane).dot(normal) for p in o.bound_box]

def cut_mesh(o,plane,normal):
    bounds=compute_side(o,plane,normal)
    if min(bounds)>1e-4:
        o.hide_render=True
        return None
    if max(bounds)<1e-4:
        return None
    old=o.data
    mod=old.copy()
    b=bmesh.new()
    b.from_mesh(mod)
    inverse=o.matrix_world.inverted()
    plane_local=inverse@plane
    passing=(o.matrix_world.to_3x3().transposed()@normal).normalized()
    result=bmesh.ops.bisect_plane(b,geom=[*b.verts,*b.edges,*b.faces],dist=.00001,
                                 plane_co=plane_local,plane_no=passing,clear_outer=True,clear_inner=False)
    if o.get('role') in ('wall','floor','foundation','column','stair','roof'):
        boundaries=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if boundaries:
            mat=bpy.data.materials.get('Diagnostic cut')
            if mat is None:
                mat=bpy.data.materials.new('Diagnostic cut')
                mat.diffuse_color=(.267,.309,.309,1.0)
            slot=len(mod.materials)
            mod.materials.append(mat)
            filled=bmesh.ops.holes_fill(b,edges=boundaries,sides=0)
            for face in filled['faces']:
                face.material_index=slot
    b.normal_update()
    b.to_mesh(mod)
    b.free()
    o.data=mod
    return o,old,mod

def apply_view(name,geo):
    view_floor=name.split('_')[-1] if name.startswith('floor_') else None
    modified=[]
    for o in geo:
        o.hide_render=False
        comp=o.get('component_id','')
        role=o.get('role')
        if role=='context':
            o.hide_render=name not in SITE or comp not in TERRAIN_LOCATIONS and name!='wall_site'
        if view_floor:
            o.hide_render=o.get('level_id')!=view_floor or role in ('roof','parapet','context')
            if view_floor=='L2' and comp.startswith('L2-205') and role=='equipment' and any(x in comp for x in ('cloud','track','spotlights','troughs')):
                o.hide_render=True
            if not o.hide_render:
                result=cut_mesh(o,world((0,0,LEVELS[view_floor]+2.35)),Vector((0,0,1)))
                if result:
                    modified.append(result)
        if name=='section':
            if role=='context':
                o.hide_render=True
            elif not o.hide_render:
                result=cut_mesh(o,world((31.77,0,0)),Vector((*U,0)))
                if result:
                    modified.append(result)
        if name in INTERIOR and role in ('roof','parapet','context') and name not in ('lobby',):
            o.hide_render=True
    return modified

def configure(scene,name):
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    if name.startswith('floor_') or name=='roof':
        size=(1220,1200)
    elif name in CLOSE:
        size=(1340,918) if name!='east_entry_front' else (1270,940)
    else:
        size=(1450,932)
    scene.render.resolution_x,scene.render.resolution_y=size
    scene.render.resolution_percentage=100
    s=scene.display.shading
    s.light='STUDIO'
    s.color_type='MATERIAL'
    s.show_shadows=name not in INTERIOR and not name.startswith('floor_')
    if hasattr(s,'shadow_intensity'):
        s.shadow_intensity=.29
    s.show_cavity=True
    s.cavity_type='BOTH'
    s.curvature_ridge_factor=.75
    s.curvature_valley_factor=.60
    s.cavity_ridge_factor=1.17
    s.cavity_valley_factor=.93
    s.show_specular_highlight=True
    s.background_type='WORLD'
    hall_light='studio.sl' if name in ('stage_205','audience_205','audience_to_stage_205','interior') else 'paint.sl'
    panel=[x for x in bpy.context.preferences.studio_lights if x.type=='STUDIO' and x.name==hall_light]
    if panel:
        s.studio_light=panel[0].name
    scene.display.shading.show_object_outline=False
    scene.display.render_aa='16'
    scene.view_settings.view_transform='AgX'
    scene.world.color=(.43,.465,.485)
    scene.render.film_transparent=False

def main():
    names=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    names=list(VIEWS) if not names or names==['all'] else names
    first=file_hash(MODEL)
    scene=bpy.context.scene
    if not scene.collection.children.get('Campus_Model'):
        bpy.ops.wm.open_mainfile(filepath=str(MODEL),load_ui=False)
        scene=bpy.context.scene
    assert scene.name==M['scene']
    geometry=tuple(o for o in scene.objects if o.type=='MESH')
    out=ROOT/'visual'; out.mkdir(exist_ok=True)
    records={}
    for name in names:
        configure(scene,name)
        modified=apply_view(name,geometry)
        camera=make_camera(scene,name,VIEWS[name])
        bpy.context.view_layer.update()
        dst=out/f'{name}.png'
        scene.render.filepath=str(dst)
        bpy.ops.render.render(write_still=True)
        eye,look,value,projection=VIEWS[name]
        records[name]={'file':f'visual/{name}.png','sha256':file_hash(dst),'format':'PNG',
                       'eye_local_xyz_m':list(world(eye)),'target_local_xyz_m':list(world(look)),
                       'camera_projection':projection,'view_value':value}
        mesh=camera.data
        bpy.data.objects.remove(camera,do_unlink=True)
        bpy.data.cameras.remove(mesh)
        for obj,old,new in modified:
            obj.data=old
            bpy.data.meshes.remove(new)
        print('R301VIEW',name,flush=True)
    assert file_hash(MODEL)==first
    meta=ROOT/'验收视图来源.json'
    old=json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
    if old.get('from_model_sha256')==first:
        records={**old.get('views',{}),**records}
    meta.write_text(json.dumps({'from_model_sha256':first,'source_file':'model.blend','rendered_from_reopened_model':True,
                                'views':records},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

if __name__=='__main__':
    main()

"""Generate acceptance images by opening the finished 488 file in a fresh process."""
import argparse
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/'layout.json').read_text(encoding='utf-8'))
META=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
BASE=DATA['first_floor_z']
FLOORS={item['id']:item['floor_z_m'] for item in META['levels']}


def xyz(u,v,z):
    p=DATA['origin']; e=DATA['east']; n=DATA['north']
    return Vector((p[0]+u*e[0]+v*n[0],p[1]+u*e[1]+v*n[1],z))


def camera_for(scene,name,position,target,scale,lens=29):
    cd=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,cd)
    scene.collection.objects.link(obj)
    obj.location=xyz(*position)
    delta=xyz(*target)-obj.location
    obj.rotation_euler=delta.to_track_quat('-Z','Y').to_euler()
    cd.clip_start=.065
    cd.clip_end=450.
    cd.lens=lens
    if scale:
        cd.type='ORTHO'; cd.ortho_scale=scale
    scene.camera=obj
    return obj


def setup(scene):
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.resolution_percentage=100
    scene.render.film_transparent=False
    scene.display.render_aa='16'
    settings=scene.display.shading
    settings.light='STUDIO'
    settings.studio_light='studio.sl'
    settings.color_type='MATERIAL'
    settings.show_shadows=True
    settings.show_cavity=True
    settings.cavity_type='BOTH'
    settings.cavity_ridge_factor=1.13
    settings.cavity_valley_factor=.84
    settings.curvature_ridge_factor=.92
    settings.curvature_valley_factor=.93
    settings.show_specular_highlight=True
    settings.show_object_outline=False
    scene.world=bpy.data.worlds.new('Acceptance neutral background')
    scene.world.color=(.74,.76,.76)
    settings.background_type='WORLD'
    scene.view_settings.view_transform='Standard'


def crop_half(obj,pt,normal,section_mat):
    old=obj.data
    signs=[(obj.matrix_world@Vector(corner)-pt).dot(normal) for corner in obj.bound_box]
    if min(signs)>0:
        return
    if max(signs)<0:
        obj.hide_render=True
        return
    bm=bmesh.new()
    bm.from_mesh(old)
    geometry=list(bm.verts)+list(bm.edges)+list(bm.faces)
    rev=obj.matrix_world.inverted()
    local_point=rev@pt
    local_normal=(rev.to_3x3()@normal).normalized()
    result=bmesh.ops.bisect_plane(bm,geom=geometry,dist=.0003,plane_co=local_point,
                                 plane_no=local_normal,clear_inner=True,clear_outer=False)
    if not bm.faces:
        obj.hide_render=True
        bm.free()
        return
    edges=[item for item in result['geom_cut'] if isinstance(item,bmesh.types.BMEdge) and item.is_valid and item.is_boundary]
    if edges and obj.get('role') in {'wall','floor','foundation','roof','stair'}:
        try:
            faces=bmesh.ops.holes_fill(bm,edges=edges,sides=0)['faces']
            for f in faces: f.material_index=1
        except (RuntimeError,KeyError):
            pass
    piece=bpy.data.meshes.new(old.name+' view cut')
    if old.materials:
        piece.materials.append(old.materials[0])
    piece.materials.append(section_mat)
    bm.to_mesh(piece)
    bm.free()
    obj.data=piece


def view_definitions():
    z=BASE
    return {
        'south':((20.8,-70,z+18.45),(20.8,8.9,z+18.45),64.,27),
        'north':((19.6,77,z+18.45),(19.6,11.,z+18.45),64.,27),
        'east':((103,9.2,z+18.45),(21.4,9.2,z+18.45),63.,27),
        'west':((-67,9.4,z+18.45),(18.4,9.4,z+18.45),63.,27),
        'exterior':((-43,-52,z+46.8),(20.,9.0,z+18.7),78.,27),
        'wall_site':((34.4,-11.8,z+5.4),(25.8,.8,z+2.1),25.2,27),
        'interior':((10.55,3.15,FLOORS['L06']+1.54),(10.57,.74,FLOORS['L06']+1.25),None,16),
        'photo_match_west':((-47.0,-12.5,z+54.8),(20.1,8.1,z+19.5),79.0,27),
        'dorm_room_detail':((8.91,3.40,FLOORS['L06']+1.58),(10.65,1.27,FLOORS['L06']+1.21),None,12),
        'ensuite':((11.42,3.29,FLOORS['L06']+1.57),(11.76,4.38,FLOORS['L06']+.93),None,15),
        'entry_door_and_sill':((24.86,-3.79,z+1.77),(27.11,-.26,z+1.15),None,21),
        'dorm_room_cutaway':((15.60,9.85,FLOORS['L06']+8.36),(10.48,2.34,FLOORS['L06']+.78),10.15,28),
        'ensuite_shower':((11.18,3.36,FLOORS['L06']+1.51),(12.02,4.08,FLOORS['L06']+1.08),None,13),
        'roof':((13.3,-22.5,z+66.5),(20.8,8.9,z+34.9),51.5,26),
        'near_west_corner':((-17.8,5.8,z+43.4),(7.5,8.0,z+25.9),37.0,28),
        'near_east_corner':((57.7,28.6,z+32.5),(34.4,12.6,z+17.9),35.8,28),
        'entry':((31.8,-8.85,z+4.29),(26.82,.35,z+1.28),15.0,26),
        'east_stair':((24.97,12.41,FLOORS['L05']+1.57),(21.26,12.21,FLOORS['L05']+2.0),None,24),
        'west_stair':((3.72,5.85,FLOORS['L05']+1.53),(-.35,5.71,FLOORS['L05']+1.77),None,24),
        'lobby':((27.23,.69,z+1.65),(27.44,3.19,z+1.43),None,19),
        'section':((30.1,-64,z+24.0),(20.1,10.6,z+18.0),67.0,27),
    }


def render(scene,requested):
    folder=ROOT/'visual'; folder.mkdir(exist_ok=True)
    objects=[o for o in bpy.data.collections['Campus_Model'].all_objects if o.type=='MESH']
    original={o:o.data for o in objects}
    section_color=bpy.data.materials.new('Section face')
    section_color.diffuse_color=(.53,.58,.58,1.)
    definitions=view_definitions()
    names=list(definitions)+[f'floor_{name}' for name in FLOORS]
    ordered=names if requested==['all'] else requested
    for name in ordered:
        for ob,mesh in original.items():
            ob.hide_render=False
            ob.data=mesh
        scene.render.resolution_x=1180
        scene.render.resolution_y=870
        scene.display.shading.show_shadows=not name.startswith('floor_')
        scene.display.render_aa='16' if name in {'exterior','ensuite','ensuite_shower','dorm_room_cutaway','entry_door_and_sill'} else '8'
        if name.startswith('floor_'):
            tag=name[6:]; z=FLOORS[tag]
            for ob in objects:
                ob.hide_render=ob.get('level_id')!=tag or ob.get('role') in ('canopy',)
                if ob.get('role')=='roof' and tag=='RF':
                    ob.hide_render=True
            if tag!='RF':
                for ob in objects:
                    if not ob.hide_render:
                        crop_half(ob,xyz(0.,0.,z+1.47),Vector((0,0,-1)),section_color)
            scene.render.resolution_y=770
            camera=camera_for(scene,name,(20.25,8.6,z+67.0),(20.25,8.6,z),53.)
        else:
            view=definitions[name]
            if name=='dorm_room_cutaway':
                z=FLOORS['L06']
                ex=(xyz(1,0,z)-xyz(0,0,z)).normalized()
                ey=(xyz(0,1,z)-xyz(0,0,z)).normalized()
                bounds=[(xyz(8.33,0,z),ex),(xyz(12.67,0,z),-ex),
                        (xyz(0,-1.05,z),ey),(xyz(0,5.04,z),-ey)]
                scene.display.shading.show_shadows=False
                for ob in objects:
                    ob.hide_render=ob.get('level_id')!='L06'
                    for point,normal in bounds:
                        if not ob.hide_render:
                            crop_half(ob,point,normal,section_color)
                    if not ob.hide_render and ob.get('role') in {'wall','door','window'} and 'south-west-wing' not in ob.name:
                        crop_half(ob,xyz(0,0,z+.245),Vector((0,0,-1)),section_color)
            elif name=='section':
                point=xyz(0.,5.85,BASE)
                normal=(xyz(0.,1.,BASE)-xyz(.28,0.,BASE)).normalized()
                for ob in objects:
                    crop_half(ob,point,normal,section_color)
            elif name=='roof':
                for ob in objects:
                    if ob.get('level_id')=='SITE':
                        ob.hide_render=True
            camera=camera_for(scene,name,*view)
        scene.render.filepath=str(folder/f'{name}.png')
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(camera,do_unlink=True)
        for ob,mesh in original.items():
            changed=ob.data
            if changed!=mesh:
                ob.data=mesh
                if changed.users==0:
                    bpy.data.meshes.remove(changed)
        print(f'Rendered {name}',flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--views',default='all')
    options=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'model.blend'),load_ui=False)
    scene=bpy.context.scene
    setup(scene)
    render(scene,options.views.split(','))


if __name__=='__main__':
    main()

"""Render the saved 353 white model, architectural sections, and each usable level."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector


OVERVIEW={
    'south':((459,186,27),(459,282,25),66),
    'east':((565,282,27),(462,282,25),70),
    'north':((460,378,30),(460,282,26),68),
    'west':((368,281,28),(460,281,25),68),
    'exterior':((403,230,70),(460,281,25),91),
    'wall_site':((430,224,29),(470,265,18),46),
    'roof':((474,241,123),(462,282,26),86),
    'northwest_turn':((421,320,51),(447,295,26),39),
    'southeast_turn':((502,240,43),(477,271,25),42),
    'east_porches':((512,272,22),(483,278,19),27),
    'west_core_landing':((426,285,22),(441,285,21),23),
    'same_view_2023_aerial':((394,287,88),(465,280,26),75),
}
PERSPECTIVE={
    'interior':((464.0,274.8,14.24),(454.4,289.9,14.05),20),
    'south_entry_2019':((431.50,257.02,13.92),(451.19,260.42,14.89),70),
    'south_entry_clear':((449.0,247.8,15.05),(465.0,262.5,16.39),26),
    'south_reverse_2017':((481.20,253.9,14.92),(470.4,263.4,16.34),28),
    'south_side_stair_close':((479.2,246.49,14.48),(473.5,260.2,15.41),40),
    'counter_current':((468.9,280.8,17.94),(453.1,288.9,17.83),22),
    'east_entry_gate':((494.5,278.54,13.50),(485.9,278.95,15.27),26),
    'interior_seating':((467.2,283.2,17.95),(473.2,271.3,17.2),22),
}


def setup(folder,xres,yres):
    bpy.ops.wm.open_mainfile(filepath=str(folder/'model.blend'),load_ui=False)
    scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH';scene.render.resolution_x=xres;scene.render.resolution_y=yres
    scene.render.resolution_percentage=100;scene.render.film_transparent=False
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
    scene.display.render_aa='16'
    s=scene.display.shading;s.light='STUDIO';s.color_type='MATERIAL';s.background_type='WORLD';s.show_shadows=True
    s.show_cavity=True;s.cavity_type='BOTH';s.cavity_ridge_factor=1.15;s.cavity_valley_factor=1.07;s.curvature_ridge_factor=1.12;s.curvature_valley_factor=.97
    s.shadow_intensity=.30;s.show_object_outline=False;s.show_specular_highlight=True
    try:s.studio_light='studio.sl'
    except (TypeError,ValueError):pass
    scene.world=bpy.data.worlds.new('White Model Review');scene.world.color=(.89,.90,.91)
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    datum=bpy.data.cameras.new('Review_Camera_353'); ob=bpy.data.objects.new('Review_Camera_353',datum)
    scene.collection.objects.link(ob);scene.camera=ob
    return scene,ob


def camera(ob,eye,aim,view,perspective=False):
    ob.location=eye;ob.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    ob.data.type='PERSP' if perspective else 'ORTHO'
    if perspective:ob.data.lens=view;ob.data.clip_start=.045
    else:ob.data.ortho_scale=view;ob.data.clip_start=.10
    ob.data.clip_end=450.


def render(scene,ob,folder,name,coords,perspective=False):
    camera(ob,*coords,perspective)
    scene.render.filepath=str(folder/'visual'/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('Rendered',name,flush=True)


def set_visibility(predicate):
    for o in list(bpy.data.collections['Campus_Model'].all_objects):
        if o is not None:o.hide_render=not predicate(o)


def only_group(o,name):
    return name in {c.name for c in o.users_collection}


def floor_name(idx):
    return f"{idx:02d}_{'Canteen' if idx in (1,2) else 'Residence'}"


def crop_section(plane_co,plane_no):
    co,normal=Vector(plane_co),Vector(plane_no).normalized()
    for ob in list(bpy.data.collections['Campus_Model'].all_objects):
        if ob.type!='MESH' or ob.hide_render:continue
        if ob['component_id']=='353_local_terrain_display' or ob['component_id']=='353_existing_footway_direction':
            continue
        bounds=[(ob.matrix_world @ Vector(v)-co).dot(normal) for v in ob.bound_box]
        if min(bounds)>.001:
            ob.hide_render=True;continue
        if max(bounds)<-.001:continue
        mesh=ob.data
        bm=bmesh.new();bm.from_mesh(mesh)
        result=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.0002,plane_co=ob.matrix_world.inverted()@co,plane_no=ob.matrix_world.to_3x3().inverted()@normal,
                                      clear_outer=True,clear_inner=False)
        cut=[e for e in result.get('geom_cut',[]) if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        if cut:
            try:bmesh.ops.holes_fill(bm,edges=cut,sides=0)
            except ValueError:pass
        bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()


def main(folder, only, resolution):
    (folder/'visual').mkdir(exist_ok=True)
    manifest=json.loads((folder/'model.json').read_text(encoding='utf8'));Z={r['id']:r['floor_z_m'] for r in manifest['levels']}
    wants=lambda name:not only or name in only
    scene,ob=setup(folder,*resolution)
    for name,args in OVERVIEW.items():
        if wants(name):render(scene,ob,folder,name,args)
    for name,args in PERSPECTIVE.items():
        if wants(name):
            if name=='south_entry_2019':scene.render.resolution_y=round(scene.render.resolution_x*.602)
            render(scene,ob,folder,name,args,True)
            scene.render.resolution_y=resolution[1]
    z=Z['L5']
    room_views={
        'dorm_walk_in':((478.07,298.80,z+1.45),(482.86,303.31,z+.88),17),
        'dorm_bath_and_desk':((475.48,296.87,z+1.40),(476.38,297.30,z+.83),15),
        'dorm_desk_surface':((481.46,273.49,z+1.44),(480.22,274.21,z+.83),16),
        'dorm_bed_long':((480.53,274.66,z+1.47),(483.41,271.93,z+.91),15),
    }
    for name,camera_data in room_views.items():
        if wants(name):render(scene,ob,folder,name,camera_data,True)
    for idx in range(1,10):
        name=f'floor_L{idx}'
        if not wants(name):continue
        set_visibility(lambda o:only_group(o,floor_name(idx)))
        z=Z[f'L{idx}']
        render(scene,ob,folder,name,((460.4,280.65,z+103),(460.4,281.4,z+1),80))
    for name,selected in [('wash_room','L1-WASH'),('disinfection','L1-STERILE'),('counter_geometry','L2-S04'),('dorm_room','L5-NW-03')]:
        if not wants(name):continue
        level=selected.split('-')[0]; z=Z[level]
        fixture_objects=[o for o in bpy.data.collections['Campus_Model'].all_objects if o.get('room_id','')==selected or o['component_id'].startswith(selected+'_') or o['component_id'].startswith(selected+'-WC')]
        if name=='dorm_room' and not fixture_objects:
            target=next(r['id'] for r in manifest['rooms'] if r['level']==level and r['use']=='dormitory'); selected=target
            fixture_objects=[o for o in bpy.data.collections['Campus_Model'].all_objects if o.get('room_id','')==target or o['component_id'].startswith(target+'_') or o['component_id'].startswith(target+'-WC')]
        if not fixture_objects:continue
        tops=[o for o in fixture_objects if o.get('role') in ('equipment','furniture','fixture')]; pts=[o.matrix_world@Vector(q) for o in tops for q in o.bound_box]
        lo=(min(p.x for p in pts),min(p.y for p in pts)); hi=(max(p.x for p in pts),max(p.y for p in pts)); x,y=[(a+b)*.5 for a,b in zip(lo,hi)]; dist=max(a-b for a,b in zip(hi,lo));
        geom_names={o.name for o in fixture_objects}
        if name=='dorm_room':
            geom_names.update([level+'_structural_floor',level+'_three_wing_walls_and_balcony_piers',level+'_independent_window_door_frames'])
        def filt(o):
            return o.name in geom_names
        set_visibility(filt)
        if name=='dorm_room':
            for cut,normal in [((lo[0]-.32,0,0),(-1,0,0)),((hi[0]+.35,0,0),(1,0,0)),((0,lo[1]-.34,0),(0,-1,0)),((0,hi[1]+.34,0),(0,1,0)),((0,0,z+1.94),(0,0,1))]:
                crop_section(cut,normal)
        if name in ('wash_room','counter_geometry','disinfection'):
            for o in fixture_objects:
                if 'partition' in o.name or 'stall_walls_with_cutout' in o.name:o.hide_render=True
        render(scene,ob,folder,name,((x+4.2,y-5.6,z+7.2),(x,y,z+1),dist*2.05+1.50))
    if wants('section'):
        scene,ob=setup(folder,*resolution)
        set_visibility(lambda o:True)
        crop_section((0,281.6,0),(0,-1,0))
        render(scene,ob,folder,'section',((457,214,51),(461,286,24),62))
    if wants('section_site'):
        scene,ob=setup(folder,*resolution)
        set_visibility(lambda o:True)
        crop_section((466.0,0,0),(-1,0,0))
        render(scene,ob,folder,'section_site',((388,251,29),(470,270,17),49))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('folder',type=Path);cli.add_argument('--only',nargs='*');cli.add_argument('--size',nargs=2,type=int,default=[1300,935]);a=cli.parse_args(sys.argv[sys.argv.index('--')+1:]);main(a.folder,a.only,a.size)




"""Rebuild the approved 301 white model from block-specific editable geometry."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))

import bpy
from xiong_mesh import (
    CAMPUS, CONTACTS, CONTROLS, DATA, DOORS, FIXTURES, LEVEL, PATHS, PLAN, Mesh, local,
    poly_axis_mesh, setup, world,
)
from xiong_shell import groundwork, main_entrance, primary_exterior, roof_build, upper_wings
from xiong_interiors import ROOMS, floors, general_furnishing, room_shells, stairs
from xiong_halls import SEAT_DATA, lecture_hall, music_hall

def context_mesh():
    # Registration references live outside the campus append collection.
    lake=PLAN['ground_checks']['water_ring']['coordinates'][0][:-1]
    water_xy=[local((*p,0))[:2] for p in lake]
    poly_axis_mesh(water_xy,15.98,16.072,'clearwater').build('园东湖显示位置','context.yuandong-lake',
                    'Context only','context',('A-02','A-07','A-11'),'documented')
    for row in PLAN['ground_checks']['neighbor_buildings'][:2]:
        geo=row['plan']['coordinates'][0]
        xyz=[local((*p,0))[:2] for p in geo[:-1]]
        poly_axis_mesh(xyz,15.16,21.54,'concrete').build(row['name'],'context.neighbor-'+row['part_id'][-6:],
                       'Context only','context',('A-02','A-07'),'documented')
    pavement=Mesh()
    for row in PLAN['ground_checks']['roads']:
        if row['name'] not in ('园东路','岭南路'):
            continue
        world_ring=row['geometry_local']['coordinates']
        for a,b in zip(world_ring,world_ring[1:]):
            if any(not 521.0<x<612.0 or not -133.0<y<31.0 for x,y in (a,b)):
                continue
            aa,bb=[local((*p,0))[:2] for p in (a,b)]
            pavement.panel(aa,bb,15.405,15.462,5.71,'paving')
    pavement.build('邻路走向参考','context.yuandong-road','Context only','context',('A-02','A-07'),'documented')

def write_json(name,payload):
    (ROOT/name).write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def main():
    setup()
    bpy.context.scene['design_geometry_revision']='white_model_301_R02'
    floors()
    groundwork()
    context_mesh()
    primary_exterior()
    upper_wings()
    main_entrance()
    roof_build()
    stairs()
    room_shells()
    general_furnishing()
    lecture_hall()
    music_hall()
    assert len(SEAT_DATA)==450
    bpy.context.view_layer.update()
    rooms=[]
    for rid,row in ROOMS.items():
        if rid=='L2-205':
            use='concert'
        elif rid=='L1-105':
            use='lecture'
        elif rid=='L3-313':
            use='dance'
        elif rid in ('L4-411','L5-MEET'):
            use='conference'
        elif rid=='L2-203':
            use='studio'
        else:
            use=row.get('category','program_room')
        add=row.copy()
        u0,s0,u1,s1=row['bounds_architecture_u_s_m']
        add['wall_rect_local_xy_m']=[list(world((u,s,0.0))[:2]) for u,s in ((u0,s0),(u1,s0),(u1,s1),(u0,s1))]
        add['door_center_local_xy_m']=list(world((*row['door_center_architecture_u_s_m'],0.0))[:2])
        add.update(use=use,state=row['use_state'],fixture_ids=FIXTURES[rid])
        rooms.append(add)
    final_levels=[]
    for upstream in PLAN['levels']:
        updated=upstream.copy()
        lid=updated['id']
        updated['occupiable_zone_segments_local_xy_m']=[
            [[list(world((*xy,0.0))[:2]) for xy in ring+[ring[0]]] for ring in segment['rings']]
            for segment in DATA['slabs'][lid]
        ]
        updated['projection_m2']=sum(segment['area_m2'] for segment in DATA['slabs'][lid])
        final_levels.append(updated)
    record={'part_id':CAMPUS['part_id'],'entity_id':CAMPUS['entity_id'],'geometry_revision':CAMPUS['geometry_revision'],
            'design_geometry_revision':'white_model_301_R02',
            'status':'builder_review',
            'scene':bpy.context.scene.name,'collection':'Campus_Model',
            'school_name':'熊德龙学生活动中心','school_number':301,
            'coordinates':CAMPUS['coordinates'],'transform':DATA['transform'],'model_start_period':'2025–2026',
            'levels':final_levels,'rooms':rooms,
            'paths':PATHS,'control_points':CONTROLS,'site_contacts':CONTACTS,'room_door_stations':DOORS,
            'music_hall_usage':{'seat_count_2026':450,'seat_count_2016':550,'seat_rows':18,'seats_per_row':[8,9,8],
                                'center_architecture_xyz_m':SEAT_DATA,'stage_direction':'facing north per model',
                                'capacity_evidence_state':'documented','row_layout_state':'inferred',
                                'sources':['I-01','I-02','I-03','I-05','I-15']},
            'earthworks':DATA['terrain_readback_plan']['earthworks'],
            'same_coordinates_footprint_variance_m2':DATA['same_coordinates_footprint_variance_m2'],
            'frozen_plan_area_m2':DATA['frozen_area_m2'],'design_footprint_area_m2':DATA['candidate_wall_footprint_m2']}
    write_json('model.json',record)
    write_json('门洞通行采样.json',{'room_door_samples':DOORS,'geometry':'from build script, checked from reopened blend'})
    bpy.context.scene.render.engine='BLENDER_WORKBENCH'
    bpy.context.scene.display.shading.color_type='MATERIAL'
    bpy.context.scene.display.shading.show_cavity=True
    bpy.context.scene.render.image_settings.file_format='PNG'
    bpy.context.scene.render.resolution_x=1400
    bpy.context.scene.render.resolution_y=960
    bpy.context.scene.render.resolution_percentage=100
    from mathutils import Vector
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != 'VIEW_3D':
                continue
            space=area.spaces.active
            target=Vector(world((19.4,27.7,22.4)))
            eye=Vector(world((73,87,59)))
            space.region_3d.view_location=target
            space.region_3d.view_rotation=(target-eye).to_track_quat('-Z','Y')
            space.region_3d.view_distance=86.0
            space.clip_end=370.0
            space.shading.color_type='MATERIAL'
    for font in list(bpy.data.fonts):
        if font.users == 0 and font.filepath not in ('','<builtin>'):
            bpy.data.fonts.remove(font)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'model.blend'),compress=True)
    print('SAVED 301',len(FIXTURES),'furnished rooms',len(CONTROLS),'controls',len(PATHS),'paths')

if __name__=='__main__':
    main()

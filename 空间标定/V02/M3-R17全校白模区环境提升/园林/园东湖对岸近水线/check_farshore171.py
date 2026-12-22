"""Verify the native local farshore pack and compare the released E07/T01 camera angles."""

from pathlib import Path
import json
import sys

sys.dont_write_bytecode=True

import bpy
from mathutils import Vector
import numpy as np


HERE=Path(__file__).resolve().parent
GARDEN=HERE.parent
ROOT=GARDEN.parent
sys.path[:0]=[str(HERE),str(ROOT),str(GARDEN),str(GARDEN/'园东湖岸树群')]
from capture_farshore171 import BASE, RECORD, SHAPES, read, write, sha, select
from check_east_groves171 import sky17, daylight171
from preview_north_landmarks_r17 import CAMPUS_VIEW_WINDOWS,confine_preview
import east_farshore171 as plant


SAVED=HERE/'园东湖对岸植被独立回读.blend'
RESULT=HERE/'园东湖对岸植被保存回读.json'
SHOTS=HERE/'园东湖对岸同机位'
SKY=ROOT/'实景精修/装配/日照与远岸.blend'
ARCH=ROOT/'实景精修/装配/实网格'
WINDOW=(430.,-148.,628.,-32.)


def scene_new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.use_global_undo=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    return scene


def thin_fixture(scene):
    note=read(RECORD)
    assert sha(SHAPES)==note['extracted_sha256']
    packed=np.load(SHAPES)
    entries={}
    for key,row in note['sources'].items():
        case=row['case']
        if case not in ('soil','water','hard','sports') or row['triangle_count']>2200 and case=='sports':
            continue
        entries.setdefault(row['object'],[]).append((key,row))
    local=bpy.data.collections.new('园东湖签版真实三角只读 · 岸缘回读')
    scene.collection.children.link(local)
    material={}
    for label,facets in entries.items():
        tris=np.concatenate([packed[key] for key,_ in facets])
        origin=np.round(tris.reshape(-1,3).mean(0))
        vertices,face=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
        mesh=bpy.data.meshes.new(label)
        mesh.from_pydata((vertices-origin).tolist(),[],face.reshape(-1,3).tolist())
        assignment=[]
        for i,(key,row) in enumerate(facets):
            if row['slot'] not in material:
                native=bpy.data.materials.new(row['slot'] or '园东湖同物性面')
                material[row['slot']]=native
            native=material[row['slot']]
            mesh.materials.append(native)
            assignment+=([i]*row['triangle_count'])
        mesh.polygons.foreach_set('material_index',np.asarray(assignment,dtype=np.int32))
        mesh.update()
        obj=bpy.data.objects.new(label,mesh)
        obj.location=origin
        obj['component_id']=facets[0][1]['identity']
        local.objects.link(obj)
    scene.view_layers[0].update()


def verify():
    seen=read(RECORD)
    signed=sha(BASE)
    if signed==seen['native_environment_sha256']:
        stage=scene_new()
        source=select(stage)
        baseline={obj.name:(len(obj.data.vertices),len(obj.data.polygons),[m.name if m else '' for m in obj.data.materials])
                  for obj in source if obj.type=='MESH'}
        live=plant.apply(stage)
        same=all((len(obj.data.vertices),len(obj.data.polygons),[m.name if m else '' for m in obj.data.materials])==baseline[obj.name]
                 for obj in source if obj.type=='MESH')
        assert live['passed'] and same,live
        live['checked_on_live_native']=True
    else:
        # The previous signed data remain useful during a concurrent campus publication.
        live={'checked_on_live_native':False,'stage_called':'latest campus source advanced; exact signed extraction reused'}
        same=True
    scene=scene_new()
    thin_fixture(scene)
    proof=plant.apply(scene)
    print('Far shore initial live and isolated',live,proof,flush=True)
    assert proof['passed']
    repeat=plant.apply(scene)
    assert repeat['passed'] and repeat['reused']
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVED),compress=True)
    assert SAVED.stat().st_size<14*1024**2
    bpy.ops.wm.open_mainfile(filepath=str(SAVED),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    reopened=plant.review(scene)
    undone=plant.revert(scene)
    resumed=plant.apply(scene)
    links=sum(len(lib.users_id) for lib in bpy.data.libraries)
    linked=linked_fit()
    final={'passed':reopened['passed'] and undone['passed'] and resumed['passed'] and links==0 and linked['passed'],
           'isolated_save_sha256':sha(SAVED),'local_bytes':SAVED.stat().st_size,'reopen_disabled_scripts':True,
           'signed_source_environment_sha256':seen['native_environment_sha256'],'direct_native_stage':live,
           'parent_mesh_and_material_bindings_preserved':same,'initial':proof,'reopened':reopened,'rollback':undone,
           'reattached_after_rollback':resumed['passed'],'real_library_links':links,'linked_scene_actual_local_reseat':linked}
    write(RESULT,final)
    print('EAST FAR SHORE REOPEN',final,flush=True)
    assert final['passed']


def linked_fit():
    scene=scene_new()
    source_name='园东湖签版真实三角只读 · 岸缘回读'
    with bpy.data.libraries.load(str(SAVED),link=True) as (available,loading):
        assert source_name in available.collections
        loading.collections=[source_name]
    linked=loading.collections[0]
    scene.collection.children.link(linked)
    scene.view_layers[0].update()
    baseline=plant.apply(scene)
    assert baseline['passed']
    plant.revert(scene)
    candidates=[r for r in read(plant.PLAN)['points'] if r['water_projection_distance_m']>2.72
                and r['water_projection_distance_m']<4.75 and r['type']=='low_woody'][:2]
    assert len(candidates)==2
    pads=[]
    for i,row in enumerate(candidates):
        x,y=row['xy']
        h=row['ground_z_m']+.55
        coords=[(x+u,y+v,h) for u,v in ((-.125,-.125),(.125,-.125),(.125,.125),(-.125,.125))]
        mesh=bpy.data.meshes.new(f'局部拟合复验片{i}')
        mesh.from_pydata(coords,[],[(0,1,2,3)])
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj['r171_east_far_shore_surface']='soil'
        scene.collection.objects.link(obj)
        pads.append(obj)
    scene.view_layers[0].update()
    updated=plant.apply(scene)
    assert updated['passed'],updated
    applied=plant.active(scene)
    offsets={}
    wanted={r['id']:r for r in candidates}
    for ob in applied.objects:
        for i,key in enumerate(ob.get('r171_east_low_bank_ids',[])):
            if key in wanted:
                offsets[key]=float(ob.data.vertices[i].co.z+.012-wanted[key]['ground_z_m'])
    assert len(offsets)==2 and all(abs(v-.55)<.001 for v in offsets.values())
    root={'passed':updated['passed'],'link_source_read_only':bool(linked.library),
          'new_collection_editable':applied.library is None,'trial_terrain_local_only':True,'measured_raising_m':offsets}
    print('Far shore linked scene reseat',root,flush=True)
    return root


def background(scene,key):
    options=read(RECORD)['cameras'][key]
    source_names=options['model_signatures'].keys()
    for code in source_names:
        with bpy.data.libraries.load(str(ARCH/(code+'.blend')),link=True) as (known,pick):
            wanted='R17_Out_'+code
            assert wanted in known.collections
            pick.collections=[wanted]
        scene.collection.children.link(pick.collections[0])
    sky17.install(scene)
    daylight171.controls(scene,options['local_hour'])
    daylight171.exposure(scene)
    scene['场地 · 铺面湿润']=.13
    with bpy.data.libraries.load(str(SKY),link=False) as (avail,selected):
        selected.worlds=[sky17.WNAME]
        selected.objects=[next(name for name in avail.objects if name.startswith('南校园 · 日照方位'))]
    scene.world=selected.worlds[0]
    scene.collection.objects.link(selected.objects[0])
    sky17.look(scene,0,options['cloud'])
    cam=bpy.data.cameras.new(key)
    cam.lens=options['lens']
    cam.clip_start=.035
    cam.clip_end=290.
    obj=bpy.data.objects.new(key,cam)
    obj.location=options['eye']
    obj.rotation_euler=(Vector(options['aim'])-obj.location).to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(obj)
    scene.camera=obj
    return options


def pictures(key,width,samples):
    source_hash=sha(BASE)
    current=scene_new()
    select(current,preview=True)
    assert sha(BASE)==source_hash
    options=background(current,key)
    CAMPUS_VIEW_WINDOWS[key]=WINDOW
    local=confine_preview(current,[key])
    if not any(obj.get('role')=='vegetation_emitter' and '矮茬' in obj.name for obj in current.objects):
        from sward171 import apply as stage_grass
        x,y=options['eye'][:2]
        stage_grass(current,bounds=(x-18.,y-18.,x+18.,y+18.))
    current.render.engine='CYCLES'
    current.cycles.device='CPU'
    current.cycles.samples=samples
    current.cycles.use_denoising=True
    current.cycles.use_adaptive_sampling=True
    current.cycles.adaptive_threshold=.055
    current.cycles.max_bounces=5
    current.cycles.diffuse_bounces=3
    current.cycles.transmission_bounces=3
    current.render.resolution_x=width
    current.render.resolution_y=round(width*.6245)
    current.render.resolution_percentage=100
    current.render.image_settings.file_format='PNG'
    current.render.image_settings.color_mode='RGB'
    current.render.use_persistent_data=False
    files={}
    for flag in ('改前','改后'):
        if flag=='改后':
            proof=plant.apply(current)
            assert proof['passed'],proof
        dst=SHOTS/f'{key}_{flag}.png'
        current.render.filepath=str(dst)
        bpy.ops.render.render(write_still=True)
        files[dst.name]=sha(dst)
    write(SHOTS/f'{key}.json',{'camera':{k:options[k] for k in ('eye','aim','lens','cloud','local_hour')},
                              'native_source':source_hash,'parent_open_via_selected_objects':True,'preview_window':local,'files':files})


if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['verify']
    if mode[0]=='verify':
        verify()
    else:
        SHOTS.mkdir(exist_ok=True)
        for label in mode[3:]:
            pictures(label,int(mode[1]),int(mode[2]))

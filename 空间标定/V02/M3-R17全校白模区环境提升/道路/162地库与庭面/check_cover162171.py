"""Check the 162 soffit package on a selective append of the actual integrated candidate."""

import sys
from pathlib import Path
import json

sys.dont_write_bytecode=True

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from capture162_ground171 import append
from check_ground162171 import new, mesh_digest, simple, construction
from visual_ground162171 import xyz
import ground162171 as public
import cover162171 as cover


ROOT=HERE.parents[1]
SOURCE=ROOT/'工作/精修/公共面退出室内候选.blend'
FIELD=ROOT/'工作/精修/分栋查地/合并后回读/场地索引.json'
SAVE=HERE/'162双槽覆土独立回读.blend'
PROOF=HERE/'162双槽覆土独立回读.json'
SHOTS=HERE/'162庭下盖板同机位'


def actual_subset(scene):
    checked=cover.read(FIELD)
    assert cover.sha(SOURCE)==checked['parent']
    names=[row['name'] for row in checked['objects'] if row['key'] in (
        public.SOIL,public.PREFIX+'SOIL-REJOIN','CAMPUS/TERRAIN/2/1/1')]
    assert len(names)==3
    local=bpy.data.collections.new('162 · 发布候选真实土及硬路选读')
    scene.collection.children.link(local)
    loaded=append(SOURCE,names,local)
    # Compact white-model fixture uses local neutral colors. The true native meshes remain unchanged.
    for obj in loaded.values():
        for i,slot in enumerate(obj.material_slots):
            col=(.41,.422,.361,1.) if i not in (3,6,9) else (.46,.455,.441,1.)
            if slot.material:
                diffuse=tuple(slot.material.diffuse_color)
                col=diffuse
            slot.material=simple('162保留表面·'+str(i)+'·'+obj.name,col)
    scene.view_layers[0].update()
    return loaded


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def verification():
    scene=new()
    scene.render.threads=2
    actual=actual_subset(scene)
    original=construction(scene)
    static={obj.name:mesh_digest(obj) for obj in [*actual.values(),*original.objects]}
    initial=cover.apply(scene)
    print('162 cover application',initial,flush=True)
    if not initial['passed']:
        raise ValueError(initial)
    repeat=cover.apply(scene)
    assert repeat['passed'] and repeat['reused']
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVE),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(SAVE),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    readback=cover.review(scene)
    proof_archive=cover.sha(SAVE)
    native_static={k:mesh_digest(scene.objects[k]) for k in static}
    withdrawn=cover.revert(scene)
    external=sum(len(lib.users_id) for lib in bpy.data.libraries)
    result={'passed':all((initial['passed'],readback['passed'],static==native_static,withdrawn['passed'],external==0)),
            'subset_reopen_no_scripts':True,'independent_saved_sha256':proof_archive,
            'source_environment_sha256':cover.sha(SOURCE),'retained_native_public_meshes_and_building_sha_unchanged':static==native_static,
            'no_actual_external_library_links':external==0,'initial':initial,'repeat_reused':repeat['reused'],
            'reopen':readback,'rollback':withdrawn}
    write(PROOF,result)
    print('162 newly enclosed courtyard save proof',result,flush=True)
    if not result['passed']:
        raise ValueError('Independent reopened validation failed')


VIEWS={
    'east':((49.85,-17.95,6.12),(49.72,-13.01,7.58),27.),
    'west':((-50.43,-17.35,6.32),(-50.70,-12.75,7.94),27.),
    'court':((49.2,-22.7,10.95),(49.8,-13.25,8.4),40.)
}


def preview():
    SHOTS.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SAVE),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    assert cover.review(scene)['passed']
    assert cover.revert(scene)['passed']
    sky=bpy.data.worlds.new('162 neutral verification')
    sky.use_nodes=True
    sky.node_tree.nodes.get('Background').inputs['Color'].default_value=(.47,.50,.56,1.)
    sky.node_tree.nodes.get('Background').inputs['Strength'].default_value=.58
    scene.world=sky
    lights=[((-50.35,-15.73,6.43),(-50.5,-12.3,7.56),113.),
            ((49.6,-15.65,6.13),(49.9,-12.3,7.32),111.)]
    for idx,(eye,aim,watt) in enumerate(lights):
        data=bpy.data.lights.new('白模置光 '+str(idx),'AREA')
        data.energy=watt;data.shape='DISK';data.size=2.4
        light=bpy.data.objects.new(data.name,data);light.location=xyz(eye)
        light.rotation_euler=(Vector(xyz(aim))-light.location).to_track_quat('-Z','Y').to_euler()
        scene.collection.objects.link(light)
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=7
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.render.resolution_x=608
    scene.render.resolution_y=380
    scene.render.resolution_percentage=100
    scene.render.threads=2
    scene.render.threads_mode='FIXED'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    output={}
    cams={}
    for key,(eye,aim,lens) in VIEWS.items():
        cam=bpy.data.cameras.new(key)
        cam.lens=lens;cam.clip_start=.028;cam.clip_end=130.
        node=bpy.data.objects.new(key,cam);node.location=xyz(eye)
        node.rotation_euler=(Vector(xyz(aim))-node.location).to_track_quat('-Z','Y').to_euler()
        scene.collection.objects.link(node)
        cams[key]=node
    for label in ('改前','改后'):
        if label=='改后':
            applied=cover.apply(scene)
            assert applied['passed'],applied
        for key,cam in cams.items():
            scene.camera=cam
            png=SHOTS/f'{key}_{label}.png'
            scene.render.filepath=str(png)
            bpy.ops.render.render(write_still=True)
            output[png.name]=cover.sha(png)
    write(HERE/'162庭下三站位记录.json',{'cameras':VIEWS,'frame_hashes':output,'parent_sha256':cover.sha(SAVE)})


if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'verify'
    if mode=='shot':
        preview()
    else:
        verification()

"""Reopen the confined native root instance edit and render the two original eye positions."""

from pathlib import Path
import hashlib
import shutil
import sys

sys.dont_write_bytecode=True

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
GARDEN=HERE.parent
ROOT=GARDEN.parent
OLD=GARDEN/'黑石屋西林'
sys.path[:0]=[str(HERE),str(OLD),str(GARDEN),str(ROOT)]

import blackstone_collar171 as revision
import blackstone_west171 as earlier
from survey_blackstone171 import is_ground,is_planted
from preview_north_landmarks_r17 import CAMPUS_VIEW_WINDOWS,confine_preview
from check_blackstone_west171 import light


BASE=ROOT/'实景精修/装配/南校园地表与景观.blend'
ARCH=ROOT/'实景精修/装配/实网格'
REF=ROOT/'实景精修/检查图/场景实景复核'
OUT=HERE/'原机位根颈复核V2'
PREVIOUS=HERE/'原机位根颈复核'
SAVED=HERE/'黑石屋两株根颈独立回读V2.blend'
PROOF=HERE/'黑石屋两株根颈复验V2.json'
WINDOW=(118.,-119.,164.,-79.)


def write(path, record):
    import json
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def isolate(full):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.use_global_undo=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    note=revision.read(revision.CONTROL)
    need={v['emitter'] for v in note['trees'].values()}
    catalog=bpy.data.libraries.load(str(BASE),link=False)
    with catalog as (original, target):
        names=[name for name in original.objects if name in need or is_ground(name) or (full and is_planted(name))]
        assert need<=set(names)
        variants=[name for name in original.collections if name==earlier.GROUP]
        assert len(variants)==1
        target.collections=variants
        target.objects=names
    body=bpy.data.collections.new('黑石屋当地只读地表与乔木抽取')
    scene.collection.children.link(body)
    for item in target.objects:
        body.objects.link(item)
    scene.collection.children.link(target.collections[0])
    sky_names=('000091','000003','000001') if full else ()
    for part in sky_names:
        with bpy.data.libraries.load(str(ARCH/(part+'.blend')),link=True) as (known,pick):
            label='R17_Out_'+part
            assert label in known.collections
            pick.collections=[label]
        scene.collection.children.link(pick.collections[0])
    scene.view_layers[0].update()
    return scene


def old_poses(scene):
    h=hashlib.sha256()
    for code,spec in sorted(revision.read(revision.CONTROL)['trees'].items()):
        emitter,graph,node,proto,wood=revision.find(scene,spec)
        for element in (emitter,wood):
            h.update(revision.digest_vertices(element).encode('ascii'))
        for obj in sorted(proto.objects,key=lambda o:o.name):
            h.update(obj.name.encode('utf-8'))
        v=np.asarray(emitter.matrix_world,dtype='<f8')
        h.update(v.tobytes())
    return h.hexdigest()


def view(scene,label,width,samples):
    z=revision.read(REF/(label+'_日间复核.json'))
    cam=bpy.data.cameras.new(label)
    cam.lens=z['lens'];cam.clip_start=.025;cam.clip_end=110.
    eye=bpy.data.objects.new(label,cam)
    eye.location=z['eye']
    eye.rotation_euler=(Vector(z['aim'])-eye.location).to_track_quat('-Z','Y').to_euler()
    scene.camera=eye
    scene.collection.objects.link(eye)
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.045
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=3
    scene.cycles.transmission_bounces=3
    scene.cycles.glossy_bounces=3
    scene.render.resolution_x=width
    scene.render.resolution_y=round(width*.625)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.use_persistent_data=False
    scene.view_layers[0].update()
    return z


def inspected_instances(scene,case,expected):
    spec=revision.read(revision.CONTROL)['trees'][case]
    centre=np.array(spec['root_world_position'])
    result=[]
    deps=bpy.context.evaluated_depsgraph_get()
    for inst in deps.object_instances:
        if not inst.is_instance or inst.object is None:continue
        if np.linalg.norm(np.asarray(inst.matrix_world.translation)-centre)>.005:continue
        ob=inst.object.original
        if ob.get(revision.TAG)=='integrated_wood_local':
            result.append('new wood')
        elif ob.name.rstrip('0123456789.').endswith('木质'):
            result.append('original wood')
        elif '枝端实体叶' in ob.name:
            result.append('original leaves')
    assert result.count(expected)==1 and result.count('original leaves')==1 and len(result)==2,(case,result)
    return result


def verify():
    scene=isolate(False)
    z=view(scene,'H10',576,7)
    base=revision.sha(BASE)
    original=old_poses(scene)
    start={case:inspected_instances(scene,case,'original wood') for case in ('H10','H12')}
    step=revision.apply(scene)
    print('BLACKSTONE attach',step,flush=True)
    assert step['passed']
    after={case:inspected_instances(scene,case,'new wood') for case in ('H10','H12')}
    assert revision.apply(scene)['reused']
    # White-model proof retains the actual tree meshes, node graphs and instance bindings.
    # A separate image pass uses the full packed local bark and original calibrated daylight.
    for img in list(bpy.data.images):
        if img.packed_file:
            bpy.data.images.remove(img,do_unlink=True)
    for values in (bpy.data.materials,bpy.data.node_groups,bpy.data.collections):
        for datablock in values:
            if datablock.use_fake_user:
                datablock.use_fake_user=False
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVED),compress=True)
    assert SAVED.stat().st_size<41*1024**2, SAVED.stat().st_size
    bpy.ops.wm.open_mainfile(filepath=str(SAVED),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    same=old_poses(scene)==original
    recalled=revision.review(scene)
    restored=revision.revert(scene)
    backed={case:inspected_instances(scene,case,'original wood') for case in ('H10','H12')}
    reused=revision.apply(scene)
    assert reused['passed']
    links=sum(len(l.users_id) for l in bpy.data.libraries)
    item={'passed':same and recalled['passed'] and restored['passed'] and links==0,
          'native_mesh_and_emitter_poses_preserved':same,'parent_environment_sha256':base,'blackstone_R2_sha256':revision.sha(earlier.LICENSED_LIBRARY),
          'new_native_package_sha256':revision.sha(revision.LIBRARY),'isolated_reopen_sha256':revision.sha(SAVED),
          'isolated_fixture_bytes':SAVED.stat().st_size,'external_links':links,'start_visible':start,'after_visible':after,
          'withdrawal_visible':backed,'reopened_no_scripts':True,'review':recalled,'reattach_after_withdrawal':reused['passed']}
    write(PROOF,item)
    print('BLACKSTONE COLLAR PROOF',item,flush=True)
    assert item['passed']


def photos(width,samples,labels):
    OUT.mkdir(exist_ok=True)
    for case in labels:
        scene=isolate(True)
        opts=view(scene,case,width,samples)
        light(scene,opts)
        CAMPUS_VIEW_WINDOWS[case]=WINDOW
        confine_preview(scene,[case])
        from sward171 import apply as add_short_grass
        x,y,_=opts['eye']
        sward=add_short_grass(scene,bounds=(x-16.,y-16.,x+16.,y+16.))
        shots={}
        for label in ('改前','改后'):
            png=OUT/f'{case}_{label}.png'
            old=PREVIOUS/f'{case}.json'
            if label=='改前' and old.exists():
                record=revision.read(old)
                old_png=PREVIOUS/png.name
                current={key:opts[key] for key in ('eye','aim','lens','cloud','local_hour')}
                if (record['view']==current and record['samples']==samples and record['source_scene_sha256']==revision.sha(BASE)
                    and record['files'][png.name]==revision.sha(old_png)):
                    shutil.copyfile(old_png,png)
                    shots[png.name]=revision.sha(png)
                    continue
            if label=='改后':
                result=revision.apply(scene)
                assert result['passed'],result
            result_mesh=inspected_instances(scene,case,'new wood' if label=='改后' else 'original wood')
            scene.render.filepath=str(png)
            bpy.ops.render.render(write_still=True)
            shots[png.name]=revision.sha(png)
        write(OUT/f'{case}.json',{'view':{key:opts[key] for key in ('eye','aim','lens','cloud','local_hour')},
                                  'source_scene_sha256':revision.sha(BASE),'samples':samples,'files':shots,
                                  'latest_display_mesh':result_mesh,'close_sward':sward})


if __name__=='__main__':
    arguments=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['verify']
    if arguments[0]=='verify':
        verify()
    else:
        photos(int(arguments[1]),int(arguments[2]),arguments[3:])

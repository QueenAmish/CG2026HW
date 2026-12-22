"""Verify the four interior slot returns and compare the identical ramp viewpoints."""

from pathlib import Path
import sys

sys.dont_write_bytecode=True

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_cover162171 import SAVE, VIEWS, write, mesh_digest, xyz
import cover162171 as cover
import return162171 as seats


PROOF=HERE/'162车槽侧缘保存复验.json'
SMALL=HERE/'162车槽侧缘独立回读.blend'
OUT=HERE/'162车槽侧缘同机位'


def existing_scene():
    bpy.ops.wm.open_mainfile(filepath=str(SAVE),use_scripts=False,load_ui=False)
    data=bpy.context.scene
    data.render.threads_mode='FIXED'
    data.render.threads=2
    assert cover.review(data)['passed']
    return data


def verify():
    scene=existing_scene()
    archive={o.name:mesh_digest(o) for o in scene.objects if o.type=='MESH'}
    initial=seats.apply(scene)
    print('162 interior side return',initial,flush=True)
    assert initial['passed']
    repeat=seats.apply(scene)
    assert repeat['passed'] and repeat['reused']
    full_existing=all(mesh_digest(scene.objects[n])==h for n,h in archive.items())
    native_soffit=cover.review(scene)['passed']
    keep={scene.collection.children[name] for name in (seats.LAYER,cover.LAYER)}
    for group in list(scene.collection.children):
        if group not in keep:
            scene.collection.children.unlink(group)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(SMALL),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(SMALL), use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    repeat=seats.review(scene)
    reversible=seats.revert(scene)
    lib_count=sum(len(lib.users_id) for lib in bpy.data.libraries)
    proof={'passed':all((full_existing,native_soffit,initial['passed'],repeat['passed'],reversible['passed'],lib_count==0)),
           'interior_relocalized_triangle_input_sha256':cover.sha(SAVE),'local_standalone_reopen_file_sha256':cover.sha(SMALL),
           'outside_soffits_and_writable_terrain_meshes_unchanged':full_existing,'prior_soffit_review_repeated':native_soffit,
           'initial':initial,'saved_no_scripts':True,'independent_reopen':repeat,'withdrawal':reversible,'real_links':lib_count}
    write(PROOF,proof)
    print('162 SIDE RETURN REOPEN',proof,flush=True)
    assert proof['passed']


def shots():
    OUT.mkdir(exist_ok=True)
    scene=existing_scene()
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=7
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.render.resolution_x=608
    scene.render.resolution_y=380
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    sky=bpy.data.worlds.new('162 inside look')
    sky.use_nodes=True
    sky.node_tree.nodes.get('Background').inputs['Strength'].default_value=.58
    scene.world=sky
    cameras={}
    for key,(eye,target,lens) in VIEWS.items():
        if key=='court':
            continue
        c=bpy.data.cameras.new(key);c.lens=lens
        c.clip_start=.038;c.clip_end=100.
        obj=bpy.data.objects.new(key,c);obj.location=xyz(eye)
        obj.rotation_euler=(Vector(xyz(target))-obj.location).to_track_quat('-Z','Y').to_euler()
        scene.collection.objects.link(obj)
        cameras[key]=obj
        center=49.9 if key=='east' else -50.6
        for j,(lv,z,energy) in enumerate(((-15.8,6.10,108.),(-5.0,8.5,88.))):
            light=bpy.data.lights.new(key+'内槽核光'+str(j),'AREA')
            light.energy=energy;light.size=2.16
            o=bpy.data.objects.new(light.name,light);o.location=xyz((center,lv,z))
            o.rotation_euler=(Vector(xyz((center,lv+5.6,z+.55)))-o.location).to_track_quat('-Z','Y').to_euler()
            scene.collection.objects.link(o)
    marks={}
    for phase in ('改前','改后'):
        if phase=='改后':
            active=seats.apply(scene)
            assert active['passed']
        for key,cam in cameras.items():
            scene.camera=cam
            p=OUT/f'{key}_{phase}.png'
            scene.render.filepath=str(p)
            bpy.ops.render.render(write_still=True)
            marks[p.name]=cover.sha(p)
    write(HERE/'162车槽侧缘同机位留档.json',{'protected_source':cover.sha(SAVE),'frames':marks})


if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'verify'
    (shots if mode=='shot' else verify)()

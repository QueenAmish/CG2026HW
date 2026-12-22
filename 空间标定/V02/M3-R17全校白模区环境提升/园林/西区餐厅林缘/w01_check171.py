"""Reopen the 609 package and render matched views from selected local meshes only."""

import ctypes
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
ROOT = GARDEN.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(ROOT)]

from w01_source171 import BASE, foliage_name, ground_name, load_objects, read, sha, write
from preview_north_landmarks_r17 import CAMPUS_VIEW_WINDOWS, confine_preview
import daylight171
from metrics17 import mem
import sky17
import west_dining_site171 as layer


OUT = HERE / '同向前后复验'
SIGNED_POSES = HERE / 'W01机位与屋面米制核对.json'
FIXTURE = HERE / '609林缘与临湖两树追加回读.blend'
SKY = ROOT / '实景精修/装配/日照与远岸.blend'
EXTERIORS = ROOT / '实景精修/装配/实网格'
POSE_WINDOWS = {'W01路侧': (-467., -445., -377., -380.), 'W07侧口': (-467., -444., -373., -380.),
                '临湖同向': (-485., -423., -383., -351.), '根际近景': (-438., -445., -377., -395.)}
ROOT_CLOSE = {'eye': [-395., -418., 15.1025], 'aim': [-392.24, -414.85, 13.92], 'lens': 48.,
              'surface': {'component': 'CAMPUS/TERRAIN/-2/-2/1', 'z': 13.4925}}


def peak():
    class Usage(ctypes.Structure):
        _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
            (key, ctypes.c_size_t) for key in ('peak_work', 'work', 'a', 'b', 'c', 'd', 'commit', 'peak_commit')]
    info = Usage(); info.size = ctypes.sizeof(info)
    proc = ctypes.windll.kernel32.GetCurrentProcess
    proc.restype = ctypes.c_void_p
    process_info = ctypes.windll.psapi.GetProcessMemoryInfo
    process_info.argtypes = (ctypes.c_void_p, ctypes.POINTER(Usage), ctypes.c_ulong)
    process_info(proc(), ctypes.byref(info), info.size)
    return {key + '_mib': round(getattr(info, key) / 2**20, 2) for key in ('peak_work', 'peak_commit')}


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    prefs = bpy.context.preferences
    prefs.edit.use_global_undo = False
    prefs.filepaths.save_version = 0
    prefs.filepaths.file_preview_type = 'NONE'
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    return scene


def settings(scene, pose, name, width, samples):
    data = bpy.data.cameras.new(name)
    data.lens = pose['lens']
    data.clip_start = .04
    data.clip_end = 280.
    camera = bpy.data.objects.new(name, data)
    scene.collection.objects.link(camera)
    camera.location = pose['eye']
    camera.rotation_euler = (Vector(pose['aim']) - Vector(pose['eye'])).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = camera
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .052
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.transmission_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.sample_clamp_indirect = 7.
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .625)
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = False


def sky(scene):
    sky17.install(scene)
    daylight171.controls(scene, daylight171.HOUR)
    daylight171.exposure(scene)
    scene['场地 · 铺面湿润'] = .13
    with bpy.data.libraries.load(str(SKY), link=False) as (catalog, chosen):
        chosen.worlds = [sky17.WNAME]
        chosen.objects = [next(item for item in catalog.objects if item.startswith('南校园 · 日照方位'))]
    scene.world = chosen.worlds[0]
    scene.collection.objects.link(chosen.objects[0])
    daylight = sky17.look(scene, 0, .20)
    return {'sun': daylight, 'hour': daylight171.HOUR, 'exposure': scene.view_settings.exposure, 'cloud': .20}


def buildings(scene, name):
    codes = ('000218', '000267') if name == '临湖同向' else ('000218',)
    receipt = {}
    for code in codes:
        name = 'R17_Out_' + code
        path = EXTERIORS / (code + '.blend')
        with bpy.data.libraries.load(str(path), link=True) as (catalog, chosen):
            if name not in catalog.collections:
                raise ValueError((path, name))
            chosen.collections = [name]
        scene.collection.children.link(chosen.collections[0])
        receipt[code] = sha(path)
    return receipt


def visible_surface(scene):
    needed = load_objects(scene, BASE, ground_name, '609已签道路、岸石和实土')
    other = load_objects(scene, BASE, foliage_name, '609原有树群与高低地被')
    grass = load_objects(scene, BASE, lambda name: name.startswith('R17.1 · 矮茬实际承托'), '609既有R17.1草皮')
    return {'land': len(needed), 'earlier_plants': len(other), 'sward': len(grass)}


def vertex_signature(scene):
    from w01_source171 import matrix_vertices

    mark = hashlib.sha256()
    for obj in sorted(scene.objects, key=lambda thing: thing.name):
        if not obj.get('r17_garden_role') or obj.type != 'MESH':
            continue
        mark.update(obj.name.encode('utf-8'));mark.update(matrix_vertices(obj).tobytes())
    return mark.hexdigest()


def verify():
    scene = new_scene()
    load_objects(scene, BASE, ground_name, '609已签道路、岸石和实土')
    parent_layers = load_objects(scene, BASE, lambda name: 'R17 · west_lake_gate ·' in name, '609原始植物定位')
    scene.view_layers[0].update()
    before = vertex_signature(scene)
    first = layer.apply(scene)
    assert first['passed'], first
    repeated = layer.apply(scene)
    assert repeated['passed'] and repeated['reused'], repeated
    saved = layer.review(scene)
    if not saved['passed']:
        write(HERE / '609林缘联合装配复验.json', {'passed': False, 'before': saved})
        raise ValueError(str(saved)[:3000])
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(FIXTURE), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(FIXTURE), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    reopened = layer.review(scene)
    still = before == vertex_signature(scene)
    external = sum(len(lib.users_id) for lib in bpy.data.libraries)
    pose_valid = reopened['passed'] and still and external == 0
    reverted = layer.revert(scene)
    assert reverted['passed'] and reverted['removed'] and vertex_signature(scene) == before
    status = {'passed': pose_valid, 'source': layer.floor.read_plan()['source'], 'source_sha256': sha(BASE),
              'expanded_vegetation_to_check_rest_stable': len(parent_layers), 'previous_world_anchors_match': still,
              'reopen': reopened, 'reverted': reverted, 'repeated_apply': repeated, 'linked_external_ids': external,
              'blender_disabled_scripts': True, 'fixture': FIXTURE.name, 'fixture_sha256': sha(FIXTURE), 'memory': peak()}
    write(HERE / '609林缘联合装配复验.json', status)
    print('609 independent reopen', pose_valid, reopened, status['memory'], flush=True)
    assert pose_valid, status


def render(name, width, samples):
    start_at = time.monotonic()
    scene = new_scene()
    details = visible_surface(scene)
    exterior_sources = buildings(scene, name)
    pose = ROOT_CLOSE if name == '根际近景' else read(SIGNED_POSES)['photo_orientation_checks'][name]
    settings(scene, pose, name, width, samples)
    atmosphere = sky(scene)
    CAMPUS_VIEW_WINDOWS[name] = POSE_WINDOWS[name]
    chosen = confine_preview(scene, [name])
    if not details['sward']:
        import sward171

        x, y = pose['eye'][:2]
        existing_grass = sward171.apply(scene, bounds=(x - 26., y - 26., x + 26., y + 26.))
        assert existing_grass['passed'], existing_grass
        details['sward'] = existing_grass['host_faces']
        details['sward_display'] = 'latest signed shared short grass, constrained to the reach of its native LOD'
    assert min(mem()) > 2.5, mem()
    print('609 local', name, details, chosen, peak(), mem(), flush=True)
    frames = {}
    for phase in ('改前', '改后'):
        if phase == '改后':
            assert layer.apply(scene)['passed']
            tested = layer.review(scene)
            assert tested['passed'], tested
        fname = OUT / f'{name}_{phase}.png'
        scene.render.filepath = str(fname)
        bpy.ops.render.render(write_still=True)
        frames[phase] = {'file': fname.name, 'sha256': sha(fname)}
    record = {'pose': {k: pose[k] for k in ('eye', 'aim', 'lens', 'surface')}, 'paired_frames': frames,
              'light': atmosphere, 'source_buildings': exterior_sources, 'source_terrain_sha256': sha(BASE),
              'hard_soft_still': details, 'working_window': POSE_WINDOWS[name], 'crop': chosen, 'review': tested,
              'memory': peak(), 'duration_s': round(time.monotonic() - start_at, 2), 'width': width, 'samples': samples}
    write(OUT / (name + '.json'), record)
    print('609 local done', name, record['duration_s'], record['memory'], flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ('verify',)
    if args[0] == 'verify':
        verify()
    else:
        OUT.mkdir(exist_ok=True)
        for name in args[3:]:
            render(name, int(args[1]), int(args[2]))


if __name__ == '__main__':
    main()

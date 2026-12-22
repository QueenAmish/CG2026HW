"""Reopen the signed East Lake addition and compare the same two south-east cameras."""

import ctypes
import json
import math
from pathlib import Path
import shutil
import sys
import time

sys.dont_write_bytecode = True

import bpy
from mathutils import Quaternion, Vector


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
ROOT = GARDEN.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(ROOT), str(GARDEN / '西区餐厅林缘')]

import daylight171
import east_lake_groves171 as trees
import sky17
from metrics17 import mem
from preview_north_landmarks_r17 import CAMPUS_VIEW_WINDOWS, confine_preview
from w01_source171 import load_objects


LAND = ROOT / '工作/精修/两湖与校道.blend'
SKY = ROOT / '实景精修/装配/日照与远岸.blend'
EXTERIORS = ROOT / '实景精修/装配/实网格'
PLAN = ROOT / '工作/精修/显示计算/东湖园林周边地表.json'
ROOT_SNAP = ROOT / '工作/精修/站位初样/T01_林下和湿岸.json'
OUT = HERE / '岸线同机位R3'
PREVIOUS_SHOTS = HERE / '岸线同机位R2'
SAVED = HERE / '园东湖上木独立回读R3.blend'
REVIEW = HERE / '园东湖独立追加复验R3.json'
VIEWS = {'T01': {'eye': (574.8, -115.8, 17.4), 'aim': (572.6, -110.85, 16.24), 'lens': 36.},
         'E07': {'eye': (579.74, -116.68, 18.31), 'aim': (552., -93., 15.78), 'lens': 29.}}
VIEWS['R03'] = trees.read(HERE / '园东湖石栏取景推定.json')['recommended']
WINDOW = (421., -165., 643., 32.)


def memory():
    class Usage(ctypes.Structure):
        _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
            (key, ctypes.c_size_t) for key in ('peak_rss', 'rss', 'a', 'b', 'c', 'd', 'commit', 'peak_commit')]
    item = Usage(); item.size = ctypes.sizeof(item)
    proc = ctypes.windll.kernel32.GetCurrentProcess; proc.restype = ctypes.c_void_p
    usage = ctypes.windll.psapi.GetProcessMemoryInfo
    usage.argtypes = (ctypes.c_void_p, ctypes.POINTER(Usage), ctypes.c_ulong)
    usage(proc(), ctypes.byref(item), item.size)
    return {name + '_mib': round(getattr(item, name) / 2**20, 2) for name in ('peak_rss', 'peak_commit')}


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    config = bpy.context.preferences
    config.edit.use_global_undo = False
    config.filepaths.save_version = 0
    config.filepaths.file_preview_type = 'NONE'
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    return scene


def signed_surface(scene, preview=False):
    measured = trees.read(PLAN)
    assert measured['source'] == trees.sha(LAND)
    picks = {row[1] for row in measured['objects'] if row[0] in trees.SOIL_OBJECTS}
    if preview:
        picks.update(row[1] for row in measured['objects'] if row[0].startswith(('CAMPUS/TERRAIN/1/-1/', 'CAMPUS/TERRAIN/2/-1/',
                               'R17/SPORT/way-262345163', 'R03-CAMPUS/', 'CAMPUS/R17/', 'SYSU-SC/B3A-01/',
                               'R17/EAST-LAKE/', 'R171/WET-EAST/', 'R171/ROAD/YD-L/'))
                     or (('园东湖' in row[1] or row[1].startswith('R17 E03') or row[1].startswith('R17 E04'))
                         and not row[2].startswith('Building')))
    northern = ('E+01 N+00 · ', 'E+02 N+00 · ', 'E+00 N-01 · ')
    context = ('接地与绿地', '地面道路与广场', '运动场')
    loaded = load_objects(scene, LAND, lambda name: name in picks or (preview and name.startswith(northern)
                                                                       and any(k in name for k in context)),
                          '东湖签版公共地表选读')
    return len(loaded)


def steady_sources(scene):
    earlier = load_objects(scene, LAND, lambda name: ((name.startswith('R17 · east_lake_hill ·') and
                                                       (name.endswith('株') or '地被' in name)) or '与地形相接的根' in name),
                           '原园东湖树冠和地被')
    for part in ('000295', '000030'):
        with bpy.data.libraries.load(str(EXTERIORS / (part + '.blend')), link=True) as (catalog, chosen):
            layer = 'R17_Out_' + part
            if layer not in catalog.collections:
                raise ValueError(f'Missing exact external context {part}')
            chosen.collections = [layer]
        scene.collection.children.link(chosen.collections[0])
    return len(earlier)


def sky(scene):
    info = trees.read(ROOT_SNAP)
    cloud = info['cloud']
    hour = info['local_hour']
    sky17.install(scene)
    daylight171.controls(scene, hour)
    daylight171.exposure(scene)
    scene['场地 · 铺面湿润'] = .13
    with bpy.data.libraries.load(str(SKY), link=False) as (available, chosen):
        chosen.worlds = [sky17.WNAME]
        chosen.objects = [next(name for name in available.objects if name.startswith('南校园 · 日照方位'))]
    scene.world = chosen.worlds[0]
    scene.collection.objects.link(chosen.objects[0])
    sun = sky17.look(scene, 0, cloud)
    return {'hour': hour, 'cloud': cloud, 'sun': sun, 'exposure': scene.view_settings.exposure}


def camera(scene, key):
    view = VIEWS[key]
    asset = bpy.data.cameras.new(key)
    asset.lens = view['lens']
    asset.sensor_fit = 'HORIZONTAL'
    asset.sensor_width = 36.
    asset.clip_start = .035
    asset.clip_end = 350.
    obj = bpy.data.objects.new(key, asset)
    obj.location = view['eye']
    forward = (Vector(view['aim']) - Vector(view['eye'])).to_track_quat('-Z', 'Y')
    roll = Quaternion((0., 0., 1.), math.radians(view.get('roll_deg', 0.)))
    obj.rotation_euler = (forward @ roll).to_euler()
    scene.collection.objects.link(obj)
    scene.camera = obj


def verify():
    source = trees.sha(LAND)
    scene = new_scene()
    surfaces = signed_surface(scene)
    ok = trees.apply(scene)
    assert ok['passed'], ok
    twice = trees.apply(scene)
    assert twice['passed'] and twice['reused'], twice
    before = trees.review(scene)
    if not before['passed']:
        trees.write(REVIEW, {'passed': False, 'before': before})
        raise ValueError(str(before)[:3500])
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVED), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(SAVED), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    reopened = trees.review(scene)
    linked = sum(len(library.users_id) for library in bpy.data.libraries)
    undone = trees.revert(scene)
    previous = HERE / 'R17.1园东湖岸树群R2.blend'
    with bpy.data.libraries.load(str(previous), link=False) as (known, appended):
        appended.collections = ['R17.1 · 园东湖岸上木与灌团 R2']
    scene.collection.children.link(appended.collections[0])
    upgrade = trees.apply(scene)
    transition = (upgrade.get('replaced') is True and trees.review(scene)['passed']
                  and appended.collections[0].name not in scene.collection.children)
    signed = {'passed': reopened['passed'] and linked == 0 and undone['passed'], 'rooted_stage_sha256': source,
              'independent_fixture_sha256': trees.sha(SAVED), 'materials_and_tree_dependencies_local': linked == 0,
              'native_support_objects': surfaces, 'repeated_apply': twice, 'saved_no_scripts': True,
              'before': before, 'reopened': reopened, 'withdrawal': undone, 'peak': memory(),
              'independent_upgrade_from_r2': transition}
    signed['passed'] &= transition
    assert source == trees.sha(LAND)
    trees.write(REVIEW, signed)
    print('EAST GROVE REOPEN', signed, flush=True)
    assert signed['passed'], signed


def shot(case, width, spp, reuse_baseline):
    scene = new_scene()
    base = signed_surface(scene, preview=True)
    vegetation = steady_sources(scene)
    camera(scene, case)
    lights = sky(scene)
    CAMPUS_VIEW_WINDOWS[case] = WINDOW
    clipped = confine_preview(scene, [case])
    import sward171
    x, y = VIEWS[case]['eye'][:2]
    sward = sward171.apply(scene, bounds=(x-24., y-24., x+24., y+24.))
    if sward.get('passed') is False:
        raise ValueError(sward)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = spp
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .055
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.glossy_bounces = 3
    scene.render.resolution_x, scene.render.resolution_y = ((round(width * 9. / 16.), width) if case == 'R03'
                                                            else (width, round(width * .625)))
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_persistent_data = False
    assert min(mem()) > 2.8
    images = {}
    print('EAST BANK STILL', case, base, vegetation, clipped, memory(), mem(), flush=True)
    for phase in ('改前', '改后'):
        dst = OUT / f'{case}_{phase}.png'
        if phase == '改前' and reuse_baseline:
            previous = trees.read(PREVIOUS_SHOTS / f'{case}.json')
            prior = PREVIOUS_SHOTS / dst.name
            assert previous['read_only_source'] == trees.sha(LAND)
            assert trees.sha(prior) == previous['images']['改前']['sha256']
            assert json.dumps(previous['camera']) == json.dumps(VIEWS[case])
            shutil.copyfile(prior, dst)
            images[phase] = {'file': dst.name, 'sha256': previous['images']['改前']['sha256'], 'same_verified_baseline': True}
            continue
        if phase == '改后':
            state = trees.apply(scene)
            assert state['passed'], state
            proof = trees.review(scene)
            assert proof['passed'], proof
        scene.render.filepath = str(dst)
        bpy.ops.render.render(write_still=True)
        images[phase] = {'file': dst.name, 'sha256': trees.sha(dst)}
    proof = {'camera': VIEWS[case], 'sky': lights, 'images': images, 'read_only_source': trees.sha(LAND),
             'native_sward': sward, 'crop': clipped, 'root_probe': proof, 'local_stage_memory': memory()}
    trees.write(OUT / f'{case}.json', proof)
    print('EAST BANK STILL DONE', case, len(images), memory(), flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['verify']
    if args[0] == 'verify':
        verify()
    else:
        OUT.mkdir(exist_ok=True)
        for key in args[3:]:
            shot(key, int(args[1]), int(args[2]), args[0] == 'shot_after')


if __name__ == '__main__':
    main()

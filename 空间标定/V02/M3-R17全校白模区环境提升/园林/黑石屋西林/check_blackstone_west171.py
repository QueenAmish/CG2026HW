"""Reopen the Blackstone root add-on and compare the actual H10 and H12 cameras."""

import hashlib
from pathlib import Path
import shutil
import sys
import time

sys.dont_write_bytecode = True

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
ROOT = GARDEN.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(ROOT)]

import blackstone_west171 as revision
import daylight171
from metrics17 import mem
from preview_north_landmarks_r17 import CAMPUS_VIEW_WINDOWS, confine_preview
import sky17
from survey_blackstone171 import SOURCE, is_ground, is_planted, load_objects, matrix_vertices, read, sha, write


OUT = HERE / '原机位近照R2'
ORIGINAL_PICTURES = HERE / '原机位近照'
FIX = HERE / '西林现场独立回读R2.blend'
SKY = ROOT / '实景精修/装配/日照与远岸.blend'
ARCH = ROOT / '实景精修/装配/实网格/000091.blend'
WINDOW = (112., -127., 177., -74.)
HERO = {'eye': (137.2, -108.2, 21.93), 'aim': (141., -107.5, 21.0), 'lens': 47., 'cloud': .2, 'local_hour': 14.82}


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    pref = bpy.context.preferences
    pref.edit.use_global_undo = False
    pref.filepaths.save_version = 0
    pref.filepaths.file_preview_type = 'NONE'
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    return scene


def known_shell(scene, *, link):
    with bpy.data.libraries.load(str(ARCH), link=link) as (catalog, chosen):
        assert 'R17_Out_000091' in catalog.collections
        chosen.collections = ['R17_Out_000091']
    scene.collection.children.link(chosen.collections[0])


def ground_and_plants(scene):
    ground = load_objects(scene, SOURCE, is_ground, '黑石屋西林真实软硬地表')
    original = load_objects(scene, SOURCE, is_planted, '原根颈、乔木和林下')
    return len(ground), len(original)


def matrix_hash(scene):
    signature = hashlib.sha256()
    for obj in sorted(scene.objects, key=lambda o: o.name):
        if not obj.get('r17_garden_role') or obj.type != 'MESH':
            continue
        signature.update(obj.name.encode('utf-8'))
        signature.update(matrix_vertices(obj).tobytes())
    return signature.hexdigest()


def verify():
    scene = new_scene()
    base = sha(SOURCE)
    scopes = ground_and_plants(scene)
    scene.view_layers[0].update()
    starts = matrix_hash(scene)
    first = revision.apply(scene)
    assert first['passed'], first
    after = revision.apply(scene)
    assert after['passed'] and after['reused'], after
    initial = revision.review(scene)
    assert initial['passed'], initial
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(FIX), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(FIX), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    tested = revision.review(scene)
    old_exact = starts == matrix_hash(scene)
    files = sum(len(lib.users_id) for lib in bpy.data.libraries)
    rolled = revision.revert(scene)
    report = {'passed': tested['passed'] and old_exact and files == 0 and rolled['passed'], 'parent_meshes': scopes,
              'target_base_sha256': base, 'variant_asset_sha256': sha(revision.LICENSED_LIBRARY),
              'original_mesh_world_hash_equal': old_exact, 'readonly_sources_untouched': sha(SOURCE) == base,
              'no_script_reopen': True, 'true_external_linked_ids': files,
              'initial': initial, 'reopen': tested, 'revert': rolled, 'fixture_sha256': sha(FIX)}
    write(HERE / '黑石屋西林R2保存复验.json', report)
    print('BLACKSTONE_REOPEN', report, flush=True)
    assert report['passed'], report


def light(scene, settings):
    sky17.install(scene)
    daylight171.controls(scene, settings.get('local_hour', daylight171.HOUR))
    daylight171.exposure(scene)
    scene['场地 · 铺面湿润'] = .13
    with bpy.data.libraries.load(str(SKY), link=False) as (catalog, chosen):
        chosen.worlds = [sky17.WNAME]
        chosen.objects = [next(name for name in catalog.objects if name.startswith('南校园 · 日照方位'))]
    scene.world = chosen.worlds[0]
    scene.collection.objects.link(chosen.objects[0])
    sun = sky17.look(scene, 0, settings.get('cloud', .2))
    return {'sun': sun, 'cloud': settings.get('cloud'), 'exposure': scene.view_settings.exposure,
            'hour': settings.get('local_hour')}


def stage_view(scene, label, options, width, samples):
    data = bpy.data.cameras.new(label)
    data.lens = options['lens']
    data.clip_start = .025; data.clip_end = 120.
    view = bpy.data.objects.new(label, data)
    scene.collection.objects.link(view)
    view.location = options['eye']
    view.rotation_euler = (Vector(options['aim']) - Vector(options['eye'])).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = view
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .05
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.cycles.transmission_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.sample_clamp_indirect = 7.
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .625)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_persistent_data = False


def paired(label, width, samples):
    start = time.monotonic()
    opts = HERO if label == '老榕根颈' else read(ROOT / '工作/精修/站位初样' / (label + '_草土物性.json'))
    scene = new_scene()
    scopes = ground_and_plants(scene)
    known_shell(scene, link=True)
    stage_view(scene, label, opts, width, samples)
    atmosphere = light(scene, opts)
    CAMPUS_VIEW_WINDOWS[label] = WINDOW
    used = confine_preview(scene, [label])
    from sward171 import apply as add_original_short_grass
    eye_x, eye_y, _ = opts['eye']
    short_grass = add_original_short_grass(scene, bounds=(eye_x-16., eye_y-16., eye_x+16., eye_y+16.))
    assert min(mem()) > 2.8
    pictures = {}
    prior = ORIGINAL_PICTURES / f'{label}.json'
    phases = ('改前', '改后')
    if prior.is_file():
        old = read(prior)
        wanted = {k: opts[k] for k in ('eye', 'aim', 'lens')}
        if (old['environment_sha256'] == sha(SOURCE) and old['exterior_sha256'] == sha(ARCH)
                and old['views'] == wanted and old['light'] == atmosphere and old['short_grass'] == short_grass
                and old['samples'] == samples):
            image = old['images']['改前']
            if sha(ORIGINAL_PICTURES / image['file']) == image['sha256']:
                shutil.copy2(ORIGINAL_PICTURES / image['file'], OUT / image['file'])
                pictures['改前'] = {**image, 'reused_unchanged_fixture': True}
                phases = ('改后',)
    for phase in phases:
        if phase == '改后':
            result = revision.apply(scene)
            assert result['passed'], result
            tested = revision.review(scene)
            assert tested['passed'], tested
        file = OUT / f'{label}_{phase}.png'
        scene.render.filepath = str(file)
        bpy.ops.render.render(write_still=True)
        pictures[phase] = {'file': file.name, 'sha256': sha(file)}
    write(OUT / f'{label}.json', {'views': {k: opts[k] for k in ('eye', 'aim', 'lens')}, 'environment_sha256': sha(SOURCE),
                                 'exterior_sha256': sha(ARCH), 'light': atmosphere, 'site_objects': scopes, 'short_grass': short_grass,
                                 'preview_only_crop': used, 'images': pictures, 'review': tested,
                                 'duration_s': round(time.monotonic() - start, 2), 'samples': samples})
    print('BLACKSTONE PAIR', label, round(time.monotonic() - start, 2), mem(), flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['verify']
    if args[0] == 'verify':
        verify()
    else:
        OUT.mkdir(exist_ok=True)
        for name in args[3:]:
            paired(name, int(args[1]), int(args[2]))


if __name__ == '__main__':
    main()

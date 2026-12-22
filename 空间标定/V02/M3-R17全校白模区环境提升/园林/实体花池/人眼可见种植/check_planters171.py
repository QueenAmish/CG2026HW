"""Verify independently saved physical planters and render front and individual stills."""

import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True

import bpy


HERE = Path(__file__).resolve().parent
OLD = HERE.parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(OLD), str(ROOT)]

from render_planters17 import RAYS, TILES, draw, individual, setup
from sample_planter_context17 import NORTH_APPROACH
import planter17 as micro
import planter_quality171 as mature


EXTERIORS = ROOT / '实景精修/装配/实网格'
PATH = ROOT / '实景精修/装配/南校园地表与景观.blend'
FRAMES = HERE / '同机位与逐池'
BUILT = HERE / '成株保存独立复验.blend'
PLAN, read, sha = mature.PLAN, mature.read, mature.sha


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def init():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    prefs = bpy.context.preferences
    prefs.edit.use_global_undo = False
    prefs.filepaths.save_version = 0
    prefs.filepaths.file_preview_type = 'NONE'
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    return scene


def exterior(scene, part, link=False):
    door = 'R17_Out_' + part
    path = EXTERIORS / (part + '.blend')
    if not path.is_file():
        path = ROOT / '装配/实网格' / path.name
    with bpy.data.libraries.load(str(path), link=link) as (catalog, chosen):
        if door not in catalog.collections:
            raise ValueError((door, path))
        chosen.collections = [door]
    scene.collection.children.link(chosen.collections[0])
    return sha(path)


def small_site(scene, part):
    names = set(NORTH_APPROACH) if part == '000289' else set()
    if part == '000292':
        names.add('中轴东道 · 一教及北草坪 · 花岗岩与平接边石')
    with bpy.data.libraries.load(str(PATH), link=False) as (catalog, chosen):
        chosen.objects = [n for n in catalog.objects if n in names or (n.startswith(TILES[part]) and
                          any(field in n for field in ('接地与绿地', '道路与广场')))]
    for obj in chosen.objects:
        scene.collection.objects.link(obj)
    return len(chosen.objects)


def verify():
    old_fingerprint = sha(micro.LIBRARY)
    scene = init()
    provenance = {part: exterior(scene, part) for part in read(PLAN)['counts']}
    scene.view_layers[0].update()
    first = mature.apply(scene)
    assert first['passed'] and first['beds'] == 16, first
    second = mature.apply(scene)
    assert second['passed'] and not second['added_soil_groups'] and not second['added_growth_groups'], second
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BUILT), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(BUILT), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    proof = mature.review(scene)
    proof.update(source_buildings=provenance, first=first, repeated=second,
                 independent_reopen=True, disabled_scripts=True,
                 real_external_links=sum(len(lib.users_id) for lib in bpy.data.libraries),
                 original_library_sha256=old_fingerprint, new_library_sha256=sha(mature.PACKAGE),
                 saved_fixture_sha256=sha(BUILT), peak_working_mib=micro.peak_rss_mib())
    write(HERE / '成株保存独立复验.json', proof)
    print('PLANTERS_171', proof['passed'], proof['beds'], proof['plants'], proof['real_external_links'],
          proof['peak_working_mib'], flush=True)
    for bed, row in proof['growth_check'].items():
        print(bed, row, flush=True)
    if not proof['passed']:
        missed = {code: status for code, status in proof['retained_original_layer']['beds'].items() if not status['passed']}
        print('ORIGINAL_LAYER_ISSUES', missed, flush=True)
        raise RuntimeError('A saved planter-layer check failed')
    assert proof['real_external_links'] == 0
    assert sha(micro.LIBRARY) == old_fingerprint == mature.OLD_SHA


def verify_linked():
    scene = init()
    paths = {part: exterior(scene, part, link=True) for part in read(PLAN)['counts']}
    scene.view_layers[0].update()
    original = micro.apply(scene)
    links_before = sum(len(lib.users_id) for lib in bpy.data.libraries)
    roots_before = {obj.name: hashlib.sha256(micro.world_coords(obj).tobytes()).hexdigest() for obj in scene.objects
                    if obj.get(micro.ROLE) in ('soil', 'seed_points', 'litter')}
    activation = mature.apply(scene)
    assert not activation['added_soil_groups'] and len(activation['added_growth_groups']) == 4, activation
    proof = mature.review(scene)
    roots_after = {obj.name: hashlib.sha256(micro.world_coords(obj).tobytes()).hexdigest() for obj in scene.objects
                   if obj.get(micro.ROLE) in ('soil', 'seed_points', 'litter')}
    detached = mature.revert(scene)
    restored = mature.apply(scene)
    links_after = sum(len(lib.users_id) for lib in bpy.data.libraries)
    passed = (original['passed'] and proof['passed'] and roots_before == roots_after and links_before == links_after
              and detached['passed'] and not restored['added_soil_groups'] and restored['grown_plants'] == 282)
    write(HERE / '合批展现兼容回读.json', {'passed': passed, 'building_libraries': paths, 'old_present': original,
          'added': activation, 'model_has_linked_ids': links_before > 0, 'additional_linked_ids': links_after - links_before,
          'old_layer_vertices_exact': roots_before == roots_after, 'saved_mesh_checks': proof,
          'detached': detached, 'restored': restored, 'peak_working_mib': micro.peak_rss_mib()})
    print('PLANTERS_LINKED_STAGE', passed, sorted(paths), proof['plants'], links_before, links_after, flush=True)
    assert passed, proof


def active_sky(scene):
    import sky17

    sky17.install(scene)
    with bpy.data.libraries.load(str(sky17.SKY), link=False) as (catalog, chosen):
        chosen.worlds = [sky17.WNAME]
        chosen.objects = [next(name for name in catalog.objects if name.startswith('南校园 · 日照方位'))]
    scene.world = chosen.worlds[0]
    scene.collection.objects.link(chosen.objects[0])
    sky17.exposure(scene)
    sky17.look(scene, 0, .19)


def capture(part, frame_mode):
    start = time.monotonic()
    scene = init()
    building = exterior(scene, part, link=True)
    static_ground = small_site(scene, part)
    cam, neutral = setup(scene)
    scene.cycles.use_adaptive_sampling = True
    scene.render.use_persistent_data = True
    if part == '000289':
        # The main N14 comparison uses the current campus sky and the recorded eye, aim and lens.
        for obj in list(scene.objects):
            if obj.type == 'LIGHT':
                for collection in tuple(obj.users_collection):
                    collection.objects.unlink(obj)
        active_sky(scene)
    elif part == '000287':
        # Adapt the inspection exposure to the shaded inner court and keep it fixed across the pair.
        scene.view_settings.exposure = 1.61
    folder = FRAMES / part
    folder.mkdir(parents=True, exist_ok=True)
    scene.view_layers[0].update()
    old = micro.apply(scene)
    assert old['passed'] and old['beds'] > 0, old
    frames = []
    normal_views = RAYS[part]
    if frame_mode in ('all', 'front'):
        for name, eye, aim, lens in normal_views:
            frames.append(draw(scene, cam, neutral, folder, name, (eye, aim, lens), '旧叶层', 704, 440, 9))
    result = mature.apply(scene)
    scene.view_layers[0].update()
    assert result['passed'], result
    if frame_mode in ('all', 'front'):
        for name, eye, aim, lens in normal_views:
            frames.append(draw(scene, cam, neutral, folder, name, (eye, aim, lens), '成株', 704, 440, 9))
    if frame_mode in ('all', 'beds'):
        for row in read(PLAN)['beds']:
            if row['part'] != part:
                continue
            label = row['id'].rsplit('/', 1)[1]
            # Lower the old survey camera a little so a higher stem can be checked against the adjacent opening.
            eye, aim, lens = individual(row)
            eye = (eye[0], eye[1], max(eye[2] - .26, aim[2] + .77))
            frames.append(draw(scene, cam, neutral, folder, '逐池_' + label, (eye, aim, lens), '成株', 432, 300, 5))
    write(folder / '机位.json', {'part': part, 'building_sha256': building, 'ground_count': static_ground,
                                 'root_stem_library_sha256': sha(mature.PACKAGE), 'frames': frames,
                                 'inspection_exposure_ev': scene.view_settings.exposure,
                                 'seconds': time.monotonic() - start, 'peak_working_mib': micro.peak_rss_mib()})
    print('PLANTER_STILLS', part, len(frames), round(time.monotonic() - start, 2), flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['verify']
    if args[0] == 'verify':
        verify()
    elif args[0] == 'linked':
        verify_linked()
    else:
        for part in args[1:]:
            capture(part, args[0])


if __name__ == '__main__':
    main()

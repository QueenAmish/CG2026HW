"""Selective native append, save, and an independent reopen for the reversible 162 filter."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import zero_width162171 as clean
from capture162_lines171 import BASE, RECORD as META, sha, shape

FIXTURE = HERE / '162零面积余片局部保存验.blend'
AUDIT = HERE / '162余片保存回读.json'
COVER = HERE.parent / '162庭面下双车槽盖板.blend'
RETURN = HERE.parent / '162车槽侧缘补件.blend'
NAMES = {
    BASE: ['162 · 留土裁边与车槽短接'],
    COVER: ['162 · 东车槽庭下盖板', '162 · 西车槽庭下盖板'],
    RETURN: [f'162 {side} 槽 · {edge} 地下直收边' for side in ('EAST', 'WEST') for edge in ('EAST', 'WEST')],
}


def write(payload):
    AUDIT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def protected(scene):
    layer = scene.view_layers[0]
    layer.update()
    result = {}
    for obj in scene.objects:
        component = obj.get('component_id', '')
        if not component.startswith('R171/162/COVER/'):
            continue
        faces, _ = shape(obj.evaluated_get(layer.depsgraph))
        result[component] = {'triangles': len(faces),
                             'exact_world_geometry_sha256': hashlib.sha256(np.asarray(faces, '<f8').tobytes()).hexdigest()}
    assert len(result) == 6
    return result


def stage():
    readback = json.loads(META.read_text(encoding='utf-8'))
    assert sha(BASE) == readback['environment_sha256']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    assert sha(COVER) == json.loads((HERE.parent / '162庭面下双车槽盖板小库.json').read_text(encoding='utf-8'))['sha256']
    assert sha(RETURN) == json.loads((HERE.parent / '162车槽侧缘补件指纹.json').read_text(encoding='utf-8'))['sha256']
    for library, names in NAMES.items():
        with bpy.data.libraries.load(str(library), link=False) as (available, selected):
            assert set(names) <= set(available.objects), sorted(set(names) - set(available.objects))
            selected.objects = names
        for obj in selected.objects:
            scene.collection.objects.link(obj)
            # The compact fixture checks geometry and its node group.
            obj.data.materials.clear()
    scene.view_layers[0].update()
    original = protected(scene)
    first = clean.apply(scene)
    assert first['passed'], first
    assert clean.apply(scene) == first
    assert clean.review(scene) == first
    assert protected(scene) == original
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(FIXTURE), compress=True)
    assert sha(BASE) == readback['environment_sha256']
    report = {'source_public_scene_sha256': sha(BASE), 'fixture_sha256': sha(FIXTURE),
              'protected_source_library_sha256': {library.name: sha(library) for library in (COVER, RETURN)},
              'apply_and_idempotent_review': first, 'protected_cover_and_shoulders': original,
              'fixture_bytes': FIXTURE.stat().st_size}
    write(report)


def reopen():
    assert Path(bpy.data.filepath).resolve() == FIXTURE
    saved = json.loads(AUDIT.read_text(encoding='utf-8'))
    assert sha(FIXTURE) == saved['fixture_sha256']
    scene = bpy.context.scene
    reopened = clean.review(scene)
    assert reopened == saved['apply_and_idempotent_review'], reopened
    assert not list(bpy.data.libraries)
    assert protected(scene) == saved['protected_cover_and_shoulders']
    reverted = clean.revert(scene)
    assert reverted['passed'] and reverted['original_faces'] == 2965, reverted
    assert reverted['original_mesh_sha256'] == reopened['original_mesh_sha256']
    assert clean.revert(scene) == {'passed': True, 'removed': False, 'original_faces': 2965}
    assert clean.apply(scene) == reopened
    assert protected(scene) == saved['protected_cover_and_shoulders']
    saved['independent_reopen_with_autoexec_disabled'] = reopened
    saved['revert_then_reapply'] = reverted
    saved['external_blender_libraries'] = len(bpy.data.libraries)
    write(saved)
    print('162 verified:', reopened, 'with six protected objects checked unchanged.')


if __name__ == '__main__':
    action = sys.argv[sys.argv.index('--') + 1]
    {'stage': stage, 'reopen': reopen}[action]()

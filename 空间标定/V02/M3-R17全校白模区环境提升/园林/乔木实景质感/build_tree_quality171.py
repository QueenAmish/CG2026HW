"""Build and fingerprint the fixed, portable R17.1 tree dependencies."""

import ctypes
import hashlib
import json
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode = True

import bpy


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
ROOT = GARDEN.parent
sys.path[:0] = [str(HERE), str(GARDEN)]
BASE = ROOT / '装配/校园连续地表.blend'
LIBRARY = HERE / 'R17.1乔木独立原型.blend'

from tree_materials171 import PREFIX, bark
from tree_prototypes171 import FORMS, TIERS, bank, hero_name, tree


def peak_memory():
    class Counters(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong), ('page_faults', ctypes.c_ulong)] + [
            (name, ctypes.c_size_t) for name in ('peak', 'current', 'pool1', 'pool2', 'pool3', 'pool4', 'commit', 'commit_peak')]
    data = Counters()
    data.cb = ctypes.sizeof(data)
    get_process = ctypes.windll.kernel32.GetCurrentProcess
    get_process.restype = ctypes.c_void_p
    sample = ctypes.windll.psapi.GetProcessMemoryInfo
    sample.argtypes = (ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong)
    if not sample(get_process(), ctypes.byref(data), data.cb):
        raise OSError('Unable to read Blender working-set counters')
    return {k + '_mib': round(getattr(data, k) / 2**20, 2) for k in ('peak', 'current', 'commit_peak')}


def exact_hero_variants():
    candidates = json.loads((GARDEN / '接地复筛/tree_candidates.json').read_text(encoding='utf-8'))['proposed']
    checked = {item['id']: item for item in candidates if item['visual_band'] == 'hero' and item['form'].startswith('fig_')}
    names = {f'R17 · {row["label"]}' for row in checked.values()}
    with bpy.data.libraries.load(str(BASE), link=True) as (catalog, selected):
        selected.objects = sorted(names.intersection(catalog.objects))
    rows = []
    for anchor in selected.objects:
        identifier = anchor['r17_tree_id']
        row = checked[identifier]
        original = anchor.instance_collection
        assert original['r17_form'] == row['form']
        index = int(re.search(r' · (\d+)(?:\.\d+)?$', original.name).group(1)) - 100
        setup = tuple(float(row[field]) for field in ('height_m', 'crown_radius_m', 'diameter_m', 'clear_bole_m'))
        assert max(abs(a - b) for a, b in zip(setup, original['r17_prototype_size_m'])) < .00001
        rows.append((identifier, index, row, original.name))
    assert {r[0] for r in rows} == set(checked), (names, rows)
    return rows


def mechanics():
    collection_rows = {}
    kinds = {'mesh': 0, 'shoots': 0, 'leaves': 0}
    for collection in bpy.data.collections:
        if not (collection.name.startswith(PREFIX) and 'r171_shoot_count' in collection):
            continue
        collection_rows[collection.name] = {k: collection[k] for k in (
            'r171_wood_vertices', 'r171_shoot_count', 'r171_shoot_anchor_min_m', 'r171_shoot_anchor_max_m')}
    for mesh in bpy.data.meshes:
        if 'shoot_scale' in mesh.attributes and mesh.name.startswith(PREFIX):
            kinds['shoots'] += len(mesh.vertices)
        elif mesh.name.startswith(PREFIX):
            kinds['mesh'] += len(mesh.vertices)
            kinds['leaves'] += int(mesh.get('r171_leaf_count', 0))
    return collection_rows, kinds


def checksum(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    start = time.monotonic()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    heroes = exact_hero_variants()
    base_hash = checksum(BASE)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.threads_mode = 'FIXED'
    bpy.context.scene.render.threads = 3
    roots = {bark(kind, True) for kind in ('fig', 'rough', 'pale', 'scar')}
    depends = set(roots)
    for form in FORMS:
        for tier in TIERS:
            depends.add(bank(form, tier))
        print('Built', form, peak_memory(), flush=True)
    for identifier, index, row, _ in heroes:
        depends.add(tree(row['form'], 'near', 0, hero_name(identifier), row=row, hero_index=index))
    collection_rows, counts = mechanics()
    assert all(im.packed_file for im in bpy.data.images if im.users and im.source == 'FILE')
    bpy.data.libraries.write(str(LIBRARY), depends, fake_user=True, compress=True)
    record = {
        'file': LIBRARY.name,
        'sha256': checksum(LIBRARY),
        'bytes': LIBRARY.stat().st_size,
        'input_for_hero_indices': {'file': str(BASE.relative_to(ROOT)), 'sha256': base_hash},
        'preserved_hero_sources': {identifier: old for identifier, _, _, old in heroes},
        'banks': sorted(collection.name for collection in depends if isinstance(collection, bpy.types.Collection)),
        'forms': list(FORMS),
        'tiers': list(TIERS),
        'counts': counts,
        'prototypes': collection_rows,
        'seconds': round(time.monotonic() - start, 2),
        'memory': peak_memory(),
    }
    (HERE / '原型和资源指纹.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('R171_DEPENDENCIES', record['sha256'], counts, record['memory'], flush=True)


if __name__ == '__main__':
    main()

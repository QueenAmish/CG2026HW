"""Extract the signed metre-based 348 porch surroundings without opening the campus mainfile."""

import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
ROOT = GARDEN.parent
sys.path[:0] = [str(HERE), str(GARDEN / '西区餐厅林缘')]

from w01_source171 import load_objects, matrix_vertices


LAND = ROOT / '工作/精修/联合景观.blend'
BUILDING = ROOT / '实景精修/装配/实网格/000291.blend'
ARCHIVE = HERE / '348西廊局部支承.npz'
MEAS = HERE / '348西廊局部支承.json'
ZONE = (116., 228., 145., 275.)


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def exterior(scene):
    with bpy.data.libraries.load(str(BUILDING), link=False) as (source, chosen):
        assert 'R17_Out_000291' in source.collections
        chosen.collections = ['R17_Out_000291']
    col = chosen.collections[0]
    scene.collection.children.link(col)
    scene.view_layers[0].update()
    return list(col.all_objects)


def actual_ground(name):
    if name.startswith(('E+00 N+00', 'E+00 N+01')) and any(label in name for label in ('接地与绿地', '道路与广场')):
        return True
    return name.startswith(('R17/BANK/000291', '中轴东道 · 一教及北草坪', '一教西阶', '一教高侧压边'))


def kind(obj, material, campus_body):
    declared = str(obj.get('r17_contact_surface_kind') or obj.get('r17_bank_surface') or '')
    line = material.lower() + ' ' + obj.name
    if campus_body or declared in ('hard', 'paving', 'stone'):
        return 'hard'
    if any(label in line for label in ('沥青', '硬面', '硬地', '压边', '铺装', 'pave', '道路与广场', '道路', '台阶', '石板', '花岗岩')):
        return 'hard'
    if any(label in material for label in ('土草', '草坡', '草地', '土壤', '草皮', '软地')):
        return 'soil'
    return 'unknown'


def mesh_extract(objects):
    triangles, descriptor, labels = [], [], []
    x0, y0, x1, y1 = ZONE
    for obj in objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        obj.data.calc_loop_triangles()
        count = len(obj.data.loop_triangles)
        face = np.empty((count, 3), np.int32)
        index = np.empty(count, np.int32)
        obj.data.loop_triangles.foreach_get('vertices', face.ravel())
        obj.data.loop_triangles.foreach_get('polygon_index', index)
        geometry = matrix_vertices(obj)[face]
        low, high = geometry.min(axis=1), geometry.max(axis=1)
        keep = ((high[:, 0] >= x0) & (low[:, 0] <= x1) & (high[:, 1] >= y0) & (low[:, 1] <= y1)
                & (low[:, 2] < 21.4) & (high[:, 2] > 14.9))
        data, face_indices = geometry[keep], index[keep]
        if not len(data):
            continue
        mats = np.empty(len(obj.data.polygons), np.int32)
        obj.data.polygons.foreach_get('material_index', mats)
        codes = np.full(len(mats), -1, dtype=np.int32)
        attr = obj.data.attributes.get('source_surface_code')
        if attr is not None and attr.domain == 'FACE':
            attr.data.foreach_get('value', codes)
        item_code = obj.get('feature_id') or obj.get('component_id') or obj.name
        for slot, code in np.unique(np.c_[mats[face_indices], codes[face_indices]], axis=0):
            material = obj.material_slots[slot].material if len(obj.material_slots) > slot else None
            selected = (mats[face_indices] == slot) & (codes[face_indices] == code)
            label = material.name if material else ''
            surf = kind(obj, label, obj.name.startswith('R17_Out_000291_'))
            triangles.append(data[selected])
            descriptor.append(np.full(int(selected.sum()), len(labels), dtype='i4'))
            labels.append({'obj': obj.name, 'id': item_code, 'material': label, 'kind': surf,
                           'surface_code': int(code), 'triangles': int(selected.sum())})
    return np.concatenate(triangles), np.concatenate(descriptor), labels


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    original = digest(LAND)
    site = load_objects(scene, LAND, actual_ground, '一教旧坡及公共路面选读')
    facade = exterior(scene)
    tris, props, labels = mesh_extract(site + facade)
    np.savez_compressed(ARCHIVE, triangles=tris, owner=props)
    status = {'coordinates': 'V01 / EPSG:32649 metres with EGM2008 display heights', 'scene_sha256': original,
              'scene': str(LAND.relative_to(ROOT)), 'building_sha256': digest(BUILDING), 'archive_sha256': digest(ARCHIVE),
              'selection_bounds': ZONE, 'triangles': len(tris), 'surface_classes': labels}
    write(MEAS, status)
    assert original == digest(LAND)
    print('348 frame area extract', len(site), len(facade), len(tris), labels[:12], flush=True)


if __name__ == '__main__':
    main()

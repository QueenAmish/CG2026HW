"""Select and measure only the signed 609 surroundings from the local environment library."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / '工作/精修/联合景观.blend'
MEASURE = HERE / '餐厅已保存支承.npz'
RECORD = HERE / '餐厅已保存支承.json'
ZONE = (-485., -450., -382., -359.)
LOCAL_TILES = ('E-03 N-02', 'E-02 N-02')
ROLE_TREE = 'tree_point_instances'
ROLE_GROUND = 'ground_point_instances'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def ground_name(name):
    if name.startswith(LOCAL_TILES) and any(s in name for s in ('接地与绿地', '道路与广场', '水面')):
        return True
    return any(s in name for s in ('园西湖连续水面', '园西湖水面', '园西湖/试显水面', '园西湖桥',
                                    '园西湖石拱桥', 'R17/BRIDGE/WESTLAKE'))


def foliage_name(name):
    return ('west_lake_gate' in name and 'R17' in name) or '与地形相接的根' in name


def load_objects(scene, path, predicate, name):
    with bpy.data.libraries.load(str(path), link=False) as (catalog, chosen):
        names = sorted(item for item in catalog.objects if predicate(item))
        chosen.objects = list(names)
    picked = [obj for obj in chosen.objects if obj is not None]
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    for obj in picked:
        chain = [obj]
        while chain[-1].parent is not None:
            chain.append(chain[-1].parent)
        for ancestor in reversed(chain):
            if ancestor.name not in group.objects:
                group.objects.link(ancestor)
    scene.view_layers[0].update()
    return picked


def matrix_vertices(obj):
    raw = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get('co', raw.ravel())
    transform = np.asarray(obj.matrix_world, np.float64)
    return raw @ transform[:3, :3].T + transform[:3, 3]


def face_kind(obj, material):
    explicit = str(obj.get('r17_bank_surface') or obj.get('r17_contact_surface_kind') or obj.get('r17_extra_surface_kind') or '')
    if explicit.lower() in ('soft', 'soil', 'grass'):
        return 'soil'
    if explicit.lower() in ('paving', 'stone', 'hard', 'bank_stone'):
        return 'hard'
    key = (obj.name + ' ' + material).lower()
    if any(word in key for word in ('湖水', '水面', 'water', '观赏水体', '路水 · 园西湖')):
        return 'water'
    if any(word in key for word in ('石拱桥', '园西湖桥', 'road', 'paving', '道路与广场', '花岗岩', '沥青', '车行', '校道',
                                    '路缘', '硬面', '硬地', '石板', '铺装', '桥台', '临水石面')):
        return 'hard'
    if any(word in material.lower() for word in ('草地', '草皮', '土壤', '土草', '低岸湿土', '软地', 'lawn', 'soil')):
        return 'soil'
    return 'unknown'


def face_rows(objects):
    metadata, batches, owners = [], [], []
    left, bottom, right, top = ZONE
    for obj in objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        xyz = matrix_vertices(obj)
        indexes = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get('vertices', indexes.ravel())
        owner = np.empty(len(mesh.loop_triangles), dtype=np.int32)
        mesh.loop_triangles.foreach_get('polygon_index', owner)
        world = xyz[indexes]
        lo, hi = world.min(axis=1), world.max(axis=1)
        accepted = (hi[:, 0] >= left) & (lo[:, 0] <= right) & (hi[:, 1] >= bottom) & (lo[:, 1] <= top)
        if not accepted.any():
            continue
        pmat = np.empty(len(mesh.polygons), dtype=np.int32)
        mesh.polygons.foreach_get('material_index', pmat)
        source = obj.get('feature_id') or obj.get('component_id') or obj.get('stable_id') or obj.name
        face_code = mesh.attributes.get('source_surface_code')
        codes = np.full(len(mesh.polygons), -1, dtype=np.int32)
        if face_code and face_code.domain == 'FACE':
            face_code.data.foreach_get('value', codes)
        material_index = pmat[owner[accepted]]
        face_code = codes[owner[accepted]]
        triangles = world[accepted]
        for material_id, code in np.unique(np.c_[material_index, face_code], axis=0):
            mat = obj.material_slots[material_id].material if len(obj.material_slots) > material_id else None
            tag = mat.name if mat else ''
            kind = face_kind(obj, tag)
            mask = (material_index == material_id) & (face_code == code)
            chosen = triangles[mask]
            owners.append(np.full(len(chosen), len(metadata), dtype=np.int16))
            metadata.append({'obj': obj.name, 'component': source, 'material': tag, 'kind': kind,
                             'source_code': int(code), 'triangles': len(chosen)})
            batches.append(chosen)
    if not batches:
        raise RuntimeError('No actual saved 609 terrain mesh')
    return np.concatenate(batches), np.concatenate(owners), metadata


def plant_points(objects):
    left, bottom, right, top = ZONE
    result = []
    for obj in objects:
        role = obj.get('r17_garden_role')
        if obj.hide_render or obj.type != 'MESH' or role not in (ROLE_TREE, ROLE_GROUND):
            continue
        xyz = matrix_vertices(obj)
        visible = ((xyz[:, 0] >= left) & (xyz[:, 0] <= right) & (xyz[:, 1] >= bottom) & (xyz[:, 1] <= top))
        known = obj.get('r17_tree_ids', ()) if role == ROLE_TREE else obj.get('r17_ground_ids', ())
        masks = {}
        for attr in obj.data.attributes:
            if attr.domain == 'POINT' and attr.data_type == 'BOOLEAN' and ('omit' in attr.name or 'exclude' in attr.name):
                flags = np.empty(len(attr.data), dtype=bool)
                attr.data.foreach_get('value', flags)
                masks[attr.name] = flags
        for index in np.flatnonzero(visible):
            result.append({'index': int(index), 'obj': obj.name, 'role': role, 'form': obj.get('r17_tree_form'),
                           'id': known[index] if len(known) == len(xyz) else None,
                           'xyz': xyz[index].round(6).tolist(),
                           'masks': {name: bool(value[index]) for name, value in masks.items()}})
    return result


def survey():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    sign = sha(BASE)
    needed = load_objects(scene, BASE, ground_name, '609 周边公共实网格')
    vegetation = load_objects(scene, BASE, foliage_name, '609 原树与地被定位')
    triangles, owners, faces = face_rows(needed)
    plants = plant_points(vegetation)
    np.savez_compressed(MEASURE, triangles=triangles, owner=owners)
    status = {'source': str(BASE.relative_to(ROOT)), 'source_sha256': sign, 'mesh_file_sha256': sha(MEASURE),
              'bounds': ZONE, 'hard_soft_and_water_from_signed_mesh': faces, 'original_plant_points': plants}
    write(RECORD, status)
    print('609 survey boxes', len(needed), len(triangles), dict(Counter(r['kind'] for r in faces)),
          dict(Counter(r['role'] for r in plants)), flush=True)
    for row in faces:
        print(row, flush=True)
    assert sign == sha(BASE)


if __name__ == '__main__':
    survey()

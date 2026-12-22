"""Read the signed campus and 162/161 mesh fragments without opening either whole scene."""

import gzip
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent
ENV = ROOT / '实景精修/装配/南校园地表与景观.blend'
ARCHIVE = ROOT / '实景精修/装配/实网格'
INDEX = ROOT / '实景精修/装配/构件定位'
WHITE = V02 / '全校高精度白模/批次24/000282_162栋'
GIVEN = ROOT / '工作/精修/分栋查地'
EXPECTED_LAND = '493fc1b55e74c655c6a955e92f2f1c72c034b798ea5f9a9d1f4c481555a4d950'
ENV_KEYS = ('CAMPUS/TERRAIN/2/1/0', 'CAMPUS/TERRAIN/2/1/1', 'CAMPUS/TERRAIN/2/1/3')
L1_KEYS = ('L1-FLOOR-PLATE', 'SITE-PLINTH', 'SITE-ENTRY-WALK', 'SITE-NORTH-PORCH-LANDING',
           'SITE-NORTH-PORCH-FOUNDATION')
B1_KEYS = ('B1-FLOOR', 'B1-ROOF-DECK', 'B1-DRIVE-EAST', 'B1-DRIVE-WEST',
           'B1-DRIVE-EAST-WALLS', 'B1-DRIVE-WEST-WALLS', 'B1-CLOSING-WALLS')


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def json_read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def matrix_vertices(obj):
    raw = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get('co', raw.ravel())
    matrix = np.asarray(obj.matrix_world, np.float64)
    return raw @ matrix[:3, :3].T + matrix[:3, 3]


def triangle_indices(mesh):
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    vertices = np.empty((count, 3), np.int32)
    owners = np.empty(count, np.int32)
    mesh.loop_triangles.foreach_get('vertices', vertices.ravel())
    mesh.loop_triangles.foreach_get('polygon_index', owners)
    return vertices, owners


def append(path, names, collection):
    names = set(names)
    with bpy.data.libraries.load(str(path), link=False) as (available, destination):
        missing = names - set(available.objects)
        if missing:
            raise ValueError(('signed requested mesh disappeared', sorted(missing), str(path)))
        destination.objects = sorted(names)
    for obj in destination.objects:
        collection.objects.link(obj)
    bpy.context.view_layer.update()
    return {obj.name: obj for obj in destination.objects}


def capture_key(code, selectors, arrays, records):
    f = ARCHIVE / (code + '.blend')
    with gzip.open(INDEX / (code + '.json.gz'), 'rt', encoding='utf-8') as handle:
        chunks = json.load(handle)['parts']
    get = [row for chunk in chunks.values() for row in chunk if selectors(row)]
    group = bpy.data.collections.new(code)
    bpy.context.scene.collection.children.link(group)
    obj = append(f, [row[2] for row in get], group)
    cached = {}
    for name, ob in obj.items():
        verts, owners = triangle_indices(ob.data)
        cached[name] = (matrix_vertices(ob), verts, owners)
    for identity, role, name, start, number, face, face_count, room in get:
        xyz, idx, owners = cached[name]
        displayed = xyz[idx[(owners >= face) & (owners < face + face_count)]]
        key = 'tri_%03d' % len(records)
        arrays[key] = displayed
        records.append({'role': role, 'code': code, 'id': identity, 'host': name, 'mesh_key': key,
                        'faces': len(displayed), 'lo': xyz[start:start + number].min(0).tolist(),
                        'hi': xyz[start:start + number].max(0).tolist()})


def main():
    root_scene = bpy.context.scene
    root_scene.render.threads_mode = 'FIXED'
    root_scene.render.threads = 3
    assert sha(ENV) == EXPECTED_LAND
    expected = json_read(ROOT / '实景精修/复核/实网格分库/000282.json')['sha256']
    assert sha(ARCHIVE / '000282.blend') == expected
    arrays, records = {}, []
    capture_key('000282', lambda row: (row[0] in L1_KEYS + B1_KEYS
                                      or 'CENTRAL-B1-L1' in row[0] or 'B1-CENTRAL' in row[0]
                                      or row[0].startswith(('L1-N-', 'L1-S-', 'L1-PORCH'))
                                      and row[1] in ('wall', 'door', 'column', 'ceiling')), arrays, records)
    capture_key('000283', lambda row: (row[0] in ('L1-STRUCTURAL-SLAB', 'L1-S-PORCH-DECK', 'L1-S-PORCH-PIERS')
                                      or row[1] == 'foundation'), arrays, records)
    source_objects = json_read(GIVEN / '场地索引.json')['objects']
    terrain_names = [row['name'] for row in source_objects if row['key'] in ENV_KEYS]
    site = bpy.data.collections.new('Public local source')
    root_scene.collection.children.link(site)
    originals = append(ENV, terrain_names, site)
    for row in source_objects:
        if row['key'] not in ENV_KEYS:
            continue
        ob = originals[row['name']]
        points = matrix_vertices(ob)
        idx, owners = triangle_indices(ob.data)
        t = points[idx]
        hit = (t[:, :, 0].max(1) >= 580.) & (t[:, :, 0].min(1) <= 711.) & (t[:, :, 1].max(1) >= 313.) & (t[:, :, 1].min(1) <= 408.)
        name = 'tri_%03d' % len(records)
        arrays[name] = t[hit]
        arrays[name + '_faces'] = owners[hit]
        codes = ob.data.attributes.get('source_surface_code')
        source_code = np.full(len(ob.data.polygons), -1, dtype=np.int32)
        if codes is not None:
            codes.data.foreach_get('value', source_code)
        material = np.empty(len(ob.data.polygons), dtype=np.int32)
        ob.data.polygons.foreach_get('material_index', material)
        arrays[name + '_codes'] = source_code[owners[hit]]
        arrays[name + '_mat'] = material[owners[hit]]
        records.append({'role': 'terrain', 'code': 'ENV', 'id': row['key'], 'host': ob.name,
                        'mesh_key': name, 'faces': int(hit.sum()), 'material_names': row['slots'],
                        'data_attributes': [(a.name, a.domain, a.data_type) for a in ob.data.attributes]})
    with bpy.data.libraries.load(str(WHITE / 'model.blend'), link=False) as (available, loaded):
        names = [name for name in available.objects if '162 场地连续显示补片' in name]
        if len(names) != 1:
            raise ValueError(('No exactly identified SITE-GRADE in original white model', names))
        loaded.objects = names
    site.objects.link(loaded.objects[0])
    bpy.context.view_layer.update()
    ground = loaded.objects[0]
    idx, owners = triangle_indices(ground.data)
    name = 'tri_%03d' % len(records)
    arrays[name] = matrix_vertices(ground)[idx]
    records.append({'role': 'white_site_reference', 'code': '162-original', 'id': ground.get('component_id', 'SITE-GRADE'),
                    'host': ground.name, 'mesh_key': name, 'faces': len(idx)})
    output = HERE / '162局部实网格.npz'
    np.savez_compressed(output, **arrays)
    record = {'its_sha256': sha(output), 'environment_sha256': EXPECTED_LAND, '162_mesh_sha256': expected,
              '161_mesh_sha256': sha(ARCHIVE / '000283.blend'), 'original_162_white_sha256': sha(WHITE / 'model.blend'),
              'components': records}
    (HERE / '162局部实网格索引.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('162/161 independent arrays', record['its_sha256'], len(records), output.stat().st_size, flush=True)


if __name__ == '__main__':
    main()

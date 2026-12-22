"""Extract only the signed ground tile and the three local entrance exteriors."""

import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GROUND = ROOT / '装配/校园连续地表.blend'
PARTS = ROOT / '装配/实网格'
GROUND_NAMES = ('E+01 N+01 · 接地与绿地', 'E+01 N+01 · 地面道路与广场')
RECTANGLES = {'278_south': (375., 295., 429., 311.), '277_east': (463., 442., 478., 452.),
              '277_west': (371.5, 449.5, 381., 459.), '274_south': (341., 362.5, 356.5, 374.)}


def file_sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def active_ground(scene):
    with bpy.data.libraries.load(str(GROUND), link=False) as (available, loaded):
        missing = set(GROUND_NAMES) - set(available.objects)
        if missing:
            raise ValueError(f'Current ground library renamed the original local tile: {sorted(missing)}')
        loaded.objects = list(GROUND_NAMES)
    parent = bpy.data.collections.new('松园湖出入口 · 保存的公共地表抽取')
    scene.collection.children.link(parent)
    for obj in loaded.objects:
        parent.objects.link(obj)
    return [(obj, 'public') for obj in loaded.objects]


def exterior(scene, code):
    path = PARTS / (code + '.blend')
    name = 'R17_Out_' + code
    with bpy.data.libraries.load(str(path), link=False) as (available, loaded):
        if name not in available.collections:
            raise ValueError(f'{path.name} has no released {name} collection')
        loaded.collections = [name]
    group = loaded.collections[0]
    scene.collection.children.link(group)
    return [(obj, code) for obj in group.all_objects]


def binary(seq, field, dtype, width=1):
    data = np.empty(len(seq) * width, dtype=dtype)
    seq.foreach_get(field, data)
    return data.reshape(-1, width) if width > 1 else data


def world_triangles(obj):
    source = obj.data
    source.calc_loop_triangles()
    coords = binary(source.vertices, 'co', 'f4', 3)
    matrix = np.asarray(obj.matrix_world, dtype=np.float64)
    xyz = coords @ matrix[:3, :3].T + matrix[:3, 3]
    triangles = xyz[binary(source.loop_triangles, 'vertices', 'i4', 3)]
    parent = binary(source.loop_triangles, 'polygon_index', 'i4')
    return triangles, parent


def overlap(lo, hi, rect):
    return (lo[..., 0] <= rect[2] + .001) & (hi[..., 0] >= rect[0] - .001) & (lo[..., 1] <= rect[3] + .001) & (hi[..., 1] >= rect[1] - .001)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    objects = active_ground(scene)
    for code in ('000274', '000277', '000278'):
        objects.extend(exterior(scene, code))
    scene.view_layers[0].update()
    output = {}
    rows = []
    for obj, role in objects:
        if obj.type != 'MESH' or not obj.data.polygons:
            continue
        bounds = np.asarray([obj.matrix_world @ Vector(x) for x in obj.bound_box])
        bounds_low, bounds_high = bounds.min(0), bounds.max(0)
        if bounds_low[2] > 16.6 or bounds_high[2] < 6.8:
            continue
        zones = [k for k, rect in RECTANGLES.items() if overlap(bounds_low, bounds_high, rect)]
        if not zones:
            continue
        tri, parents = world_triangles(obj)
        lo, hi = tri.min(axis=1), tri.max(axis=1)
        indices = np.logical_or.reduce([overlap(lo, hi, RECTANGLES[k]) for k in zones])
        indices &= (lo[:, 2] < 16.60) & (hi[:, 2] > 6.80)
        if not indices.any():
            continue
        code = f'm{len(rows):03d}'
        face = parents[indices]
        positions = tri[indices]
        materials = [v.material.name if v.material else None for v in obj.material_slots]
        key = str(obj.get('component_id') or obj.get('feature_id') or obj.name)
        rows.append(dict(object=obj.name, id=key, group=role, token=code, windows=zones, hide_render=bool(obj.hide_render),
                         hide_viewport=bool(obj.hide_viewport), materials=materials, bounds=[bounds_low.tolist(), bounds_high.tolist()],
                         face_count=len(positions)))
        output[code] = positions
        output[code + '_face_index'] = face
        output[code + '_material'] = binary(obj.data.polygons, 'material_index', 'i4')[face]
        slot = obj.data.attributes.get('source_surface_code')
        if slot and slot.domain == 'FACE':
            output[code + '_surface_code'] = binary(slot.data, 'value', 'i4')[face]
    np.savez_compressed(HERE / '实际接地及门阶抽取.npz', **output)
    inputs = [GROUND, *(PARTS / (p + '.blend') for p in ('000274', '000277', '000278'))]
    inputs.extend(ROOT / '装配/构件定位' / (p + '.json.gz') for p in ('000274', '000277', '000278'))
    hashes = {str(path.relative_to(ROOT)): file_sha(path) for path in inputs}
    record = dict(source_sha256=hashes, windows=RECTANGLES, objects=rows, asset_sha256=file_sha(HERE / '实际接地及门阶抽取.npz'))
    (HERE / '实际接地及门阶抽取.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Saved local world triangles:', len(rows), sum(r['face_count'] for r in rows), flush=True)


if __name__ == '__main__':
    main()

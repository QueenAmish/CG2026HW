"""Read only the local saved mesh pages that contain a candidate basin or its edge."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from identify_planters17 import CATALOGUE, INDEX, read, sha


def binary(seq, name, dtype, width=1):
    a = np.empty(len(seq) * width, dtype=dtype)
    seq.foreach_get(name, a)
    return a.reshape(-1, width) if width > 1 else a


def geometry(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    coords = binary(mesh.vertices, 'co', 'f4', 3)
    matrix = np.asarray(obj.matrix_world, dtype=np.float64)
    xyz = coords @ matrix[:3, :3].T + matrix[:3, 3]
    faces = binary(mesh.loop_triangles, 'polygon_index', 'i4')
    return xyz[binary(mesh.loop_triangles, 'vertices', 'i4', 3)], faces, binary(mesh.polygons, 'material_index', 'i4')


def focus(code, records, original):
    source = {r['id']: r for r in original}
    bounds = []
    for rule in records:
        item = rule['id']
        if rule['source_hidden']:
            continue
        if code == '000051' and not any(item.endswith('.'+s) for s in ('stone', 'ground', 'granite')):
            continue
        if code == '000277' and 'low-planting' in item:
            continue
        site = np.asarray(rule['bounds'])
        pad = np.asarray([.48, .48, .59])
        bounds.append((site[0] - pad, site[1] + pad))
    return source, [(lo, hi) for lo, hi in bounds]


def overlapping(lo, hi, boxes):
    if not boxes:
        return np.zeros(lo.shape[:-1], dtype=bool)
    return np.logical_or.reduce([np.all((hi >= a) & (lo <= b), axis=-1) for a, b in boxes])


def extract_part(code, candidates, orig, results, arrays):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    lookup_path = ROOT / '装配/构件定位' / (code + '.json.gz')
    library_path = ROOT / '装配/实网格' / (code + '.blend')
    geometry_map = read(lookup_path)['parts']['R17_Out_' + code]
    source, focus_boxes = focus(code, candidates, orig)
    matched = set(c['id'] for c in candidates)
    entries = []
    for row in geometry_map:
        key = row[0]
        mesh = source.get(key)
        if not mesh or mesh['hidden']:
            continue
        near = overlapping(*np.asarray(mesh['bounds']), focus_boxes)
        if key in matched or bool(near):
            entries.append(row)
    names = sorted({row[2] for row in entries})
    with bpy.data.libraries.load(str(library_path), link=False) as (available, data):
        if set(names) - set(available.objects):
            raise ValueError(f'Local mesh-page records changed for {code}')
        data.objects = list(names)
    for o in data.objects:
        scene.collection.objects.link(o)
    scene.view_layers[0].update()
    by_name = {name: obj for name,obj in zip(names, data.objects)}
    count_before = len(arrays)
    result = []
    for name in names:
        obj = by_name[name]
        if not obj or obj.type != 'MESH' or obj.hide_render:
            continue
        triangles, face_owner, materials = geometry(obj)
        lower, upper = triangles.min(1), triangles.max(1)
        near_triangles = overlapping(lower, upper, focus_boxes)
        materials_local = [dict(name=slot.material.name, rgba=list(slot.material.diffuse_color)) if slot.material else None
                           for slot in obj.material_slots]
        for uid, role, page_name, _, _, start, count, room in entries:
            if page_name != name:
                continue
            area = (face_owner >= start) & (face_owner < start + count)
            chosen = area & near_triangles
            if not chosen.any():
                continue
            local = triangles[chosen]
            token = f'p{code}_{len(result):03d}'
            arrays[token] = local
            arrays[token + '_material'] = materials[face_owner[chosen]]
            result.append(dict(id=uid, role=role, source_room=room, mesh=name, token=token, candidates=uid in matched,
                               materials=materials_local, triangle_count=len(local),
                               bounds=[local.min(axis=(0, 1)).tolist(), local.max(axis=(0, 1)).tolist()]))
    results[code] = dict(library_source_sha256=sha(library_path), component_lookup_sha256=sha(lookup_path),
                         local_saved_mesh_objects=len(names), candidate_triangles=sum(r['triangle_count'] for r in result if r['candidates']),
                         records=result)
    print(code, len(candidates), 'checked components', len(result), 'triangle sets saved', (len(arrays) - count_before) // 2, flush=True)


def main():
    inventory = read(INDEX)
    if inventory['source_mesh_index_sha256'] != sha(CATALOGUE):
        raise ValueError('Update the building inventory before extraction.')
    original = read(CATALOGUE)
    keys = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    arrays, results = {}, {}
    for code, info in inventory['buildings'].items():
        if info['candidates'] and (not keys or code in keys):
            extract_part(code, info['candidates'], original[code], results, arrays)
    target = HERE / '候选池体实际三角.npz'
    np.savez_compressed(target, **arrays)
    receipt = dict(inventory_sha256=sha(INDEX), cached_arrays_sha256=sha(target), parts=results,
                   local_saved_components=sum(len(r['records']) for r in results.values()))
    (HERE / '候选池体实际三角.json').write_text(json.dumps(receipt, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()

"""Probe the two Blackstone root photographs against the signed local terrain and original roots."""

from collections import Counter
from pathlib import Path
import json
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
ROOT = GARDEN.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(GARDEN / '西区餐厅林缘')]

from w01_source171 import face_kind, load_objects, matrix_vertices, read, sha, write


SOURCE = ROOT / '工作/精修/根土和花境.blend'
RECEIPT = HERE / '西林根脚取证.json'
SHAPES = HERE / '西林实际地表与旧根.npz'
BOUNDS = (121., -121., 149., -87.)
TARGETS = ('BLACKSTONE_W_N', 'BLACKSTONE_W_S', 'R17_CHM_13181', 'R17_CHM_13182')


def is_ground(name):
    return name.startswith('E+00 N-01') and any(s in name for s in ('接地与绿地', '道路与广场'))


def is_planted(name):
    return ((name.startswith('R17 · heritage_axis ·') and (' 株' in name or '地被' in name))
            or name.startswith('R17 · 黑石屋') or '与地形相接的根' in name)


def relevant_meshes(ground):
    a, b, c, d = BOUNDS
    ts, key, labels = [], [], []
    for obj in ground:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        mesh = obj.data; mesh.calc_loop_triangles()
        xyz = matrix_vertices(obj)
        tri = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        poly = np.empty(len(tri), dtype=np.int32)
        mesh.loop_triangles.foreach_get('vertices', tri.ravel())
        mesh.loop_triangles.foreach_get('polygon_index', poly)
        faces = xyz[tri]
        lo, hi = faces.min(axis=1), faces.max(axis=1)
        flag = (hi[:, 0] >= a) & (hi[:, 1] >= b) & (lo[:, 0] <= c) & (lo[:, 1] <= d)
        if not flag.any():
            continue
        mats = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get('material_index', mats)
        idx = mats[poly[flag]]
        tris = faces[flag]
        ident = obj.get('feature_id') or obj.get('component_id') or obj.name
        for at in np.unique(idx):
            mat = obj.material_slots[at].material if len(obj.material_slots) > at else None
            word = mat.name if mat else ''
            pick = tris[idx == at]
            ts.append(pick)
            key.append(np.full(len(pick), len(labels), dtype=np.int16))
            labels.append({'name': obj.name, 'feature': ident, 'material': word, 'category': face_kind(obj, word)})
    return np.concatenate(ts), np.concatenate(key), labels


def original_roots(vegetation):
    spans, shapes = [], {}
    for obj in vegetation:
        raw = obj.get('r17_root_support_controls')
        if not raw or obj.type != 'MESH' or obj.hide_render:
            continue
        mesh = obj.data
        xyz = matrix_vertices(obj)
        mesh.calc_loop_triangles()
        tri = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get('vertices', tri.ravel())
        end = 0
        for order, descriptor in enumerate(json.loads(raw)):
            start = end
            end = descriptor['tip_ring_start'] + descriptor['tip_ring_vertices']
            if descriptor['tree'] not in TARGETS or end <= start:
                continue
            points = xyz[start:end]
            indices = tri[(tri.min(axis=1) >= start) & (tri.max(axis=1) < end)] - start
            key = f'R{len(spans):02d}'
            shapes[key] = points
            shapes[key + '_f'] = indices
            spans.append({'key': key, 'obj': obj.name, 'tree': descriptor['tree'], 'vertex_index_start': start,
                          'vertex_index_end_exclusive': end, 'sequence': order, 'tip': descriptor['tip'],
                          'source_vertices_in_object': len(xyz), 'source_faces_in_object': len(mesh.polygons),
                          'bbox': [points.min(axis=0).tolist(), points.max(axis=0).tolist()]})
    return spans, shapes


def adopted_trees(vegetation):
    result = {}
    for obj in vegetation:
        hero = obj.get('r17_tree_id')
        if hero in TARGETS:
            result[hero] = {'xyz': list(obj.matrix_world.translation), 'obj': obj.name, 'role': 'hero',
                            'prototype': obj.instance_collection.name, 'radius_hint_m': .49 if hero.endswith('N') else .89}
        keys = obj.get('r17_tree_ids', [])
        if not keys or obj.type != 'MESH':
            continue
        for identity in TARGETS:
            if identity not in keys:
                continue
            idx = list(keys).index(identity)
            host = obj.data.attributes['plant_scale'].data[idx].vector
            var = obj.data.attributes['plant_variant'].data[idx].value
            point = obj.matrix_world @ obj.data.vertices[idx].co
            result[identity] = {'xyz': list(point), 'obj': obj.name, 'role': 'ordinary', 'index': idx,
                                'form': obj.get('r17_tree_form'), 'scale': list(host), 'variant': var,
                                'radius_hint_m': .298 * max(host.x, host.y)}
    assert set(result) == set(TARGETS), result
    return result


def stem_slices(trees):
    levels = (.025, .16, .34, .56, .83, 1.17, 1.65, 2.18, 2.72)
    angles = np.linspace(0., 2. * np.pi, 40, endpoint=False)
    result = {}
    for key, declared in trees.items():
        obj = bpy.data.objects[declared['obj']]
        if declared['role'] == 'hero':
            prototype = obj.instance_collection
            transform = obj.matrix_world.copy()
        else:
            infos = [node.inputs['Collection'].default_value for modifier in obj.modifiers
                     if modifier.type == 'NODES' and modifier.node_group for node in modifier.node_group.nodes
                     if node.bl_idname == 'GeometryNodeCollectionInfo' and node.inputs['Collection'].default_value is not None]
            collection = next(c for c in infos if ' · near · ' in c.name)
            choice = sorted(collection.objects, key=lambda item: item.name)[declared['variant']]
            prototype = choice.instance_collection
            which = declared['index']
            point = obj.data.vertices[which].co
            euler = Euler(obj.data.attributes['plant_rotation'].data[which].vector).to_matrix().to_4x4()
            s = declared['scale']
            transform = obj.matrix_world @ Matrix.Translation(point) @ euler @ Matrix.Diagonal((*s, 1.))
        trunk = next(o for o in prototype.all_objects if o.type == 'MESH' and '木质' in o.name)
        matrix = np.asarray(transform @ trunk.matrix_world, dtype=float)
        raw = np.array([v.co for v in trunk.data.vertices])
        xyz = raw @ matrix[:3, :3].T + matrix[:3, 3]
        trunk.data.calc_loop_triangles()
        query = BVHTree.FromPolygons(xyz.tolist(), [tuple(row.vertices) for row in trunk.data.loop_triangles], all_triangles=True)
        record = []
        for height in levels:
            cross = []
            for angle in angles:
                outward = Vector((np.cos(angle), np.sin(angle), 0.))
                at = Vector(declared['xyz']) + Vector((0, 0, height)) + outward * 2.6
                found = query.ray_cast(at, -outward, 2.6)[0]
                cross.append(None if found is None else min(1.85, (found - (at - outward * 2.6)).length))
            record.append(cross)
        result[key] = {'level_heights': list(levels), 'azimuth_count': len(angles), 'radii_m': record,
                       'mesh_name': trunk.name, 'mat': [m.name for m in trunk.data.materials],
                       'root_hint_m': declared['radius_hint_m']}
    return result


def ray_photo(scene, name, source_indices):
    path = ROOT / '工作/精修/站位初样' / (name + '_草土物性.json')
    data = read(path)
    eye, aim = Vector(data['eye']), Vector(data['aim'])
    q = (aim - eye).to_track_quat('-Z', 'Y')
    camera = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    scene.collection.objects.link(camera)
    camera.location = eye
    camera.rotation_mode = 'QUATERNION'; camera.rotation_quaternion = q
    scene.camera = camera; scene.view_layers[0].update()
    result = []
    aspect = .625
    for u, v in ((.44, .69), (.5, .71), (.62, .70), (.68, .68), (.79, .66), (.84, .66), (.91, .66), (.95, .65),
                 (.79, .47), (.9, .47), (.96, .47), (.47, .55), (.30, .77), (.51, .81), (.61, .82)):
        width = 36. / data['lens']
        direction = q @ Vector(((u - .5) * width, (.5 - v) * width * aspect, -1.)).normalized()
        found, pos, normal, face, ob, _ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), eye, direction, distance=22.)
        if not found:
            continue
        key = None
        if ob.type == 'MESH' and ob.name in source_indices and face < len(ob.data.polygons):
            head = min(ob.data.polygons[face].vertices)
            key = next((r['key'] for r in source_indices[ob.name]
                        if r['vertex_index_start'] <= head < r['vertex_index_end_exclusive']), None)
        result.append({'uv': [u, v], 'xyz': tuple(pos), 'object': ob.name, 'polygon': face, 'root_segment': key})
    return {'camera': {'eye': list(eye), 'aim': list(aim), 'lens': data['lens']}, 'rays': result}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'; scene.render.threads = 3
    terrain = load_objects(scene, SOURCE, is_ground, '西林实际地面选读')
    plants = load_objects(scene, SOURCE, is_planted, '西林旧根与乔木选读')
    layers = {k: v for k, v in read(ROOT / '工作/精修/站位初样/H10_草土物性.json').items() if k in ('whole_source', 'asset')}
    assert sha(SOURCE) == layers['whole_source']
    triangles, indices, labels = relevant_meshes(terrain)
    segments, cache = original_roots(plants)
    idx = {}
    for row in segments:
        idx.setdefault(row['obj'], []).append(row)
    shots = {k: ray_photo(scene, k, idx) for k in ('H10', 'H12')}
    trees = adopted_trees(plants)
    radial_profiles = stem_slices(trees)
    np.savez_compressed(SHAPES, terrain=triangles, faces=indices, **cache)
    result = {'source': str(SOURCE.relative_to(ROOT)), 'source_sha256': sha(SOURCE), 'figures': shots, 'tree_poses': trees,
              'root_segments': segments, 'terrain_categories': labels, 'actual_stem_cross_sections': radial_profiles,
              'geometry_sha256': sha(SHAPES)}
    write(RECEIPT, result)
    print('Blackstone', len(segments), dict(Counter(row['tree'] for row in segments)), 'trees', trees, flush=True)
    print('rays', {k: [(r['uv'], r['object'], r['root_segment']) for r in v['rays']] for k, v in shots.items()}, flush=True)


if __name__ == '__main__':
    main()

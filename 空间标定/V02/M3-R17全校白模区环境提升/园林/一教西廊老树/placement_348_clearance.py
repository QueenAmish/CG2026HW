"""Find a real 348/347 clearance for the right foreground tree and audit the resulting meshes."""

from collections import Counter, defaultdict
import gzip
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils import Euler
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from survey_348_trees import ROOT, digest, read, write


ASSEMBLY = ROOT / '实景精修/装配'
PARK = ROOT / '工作/精修/一教西廊单车及线位.blend'
PARK_GROUP = 'R17.1 · 一教西廊车位与通勤车'
REFERENCE = HERE / 'R17.1一教西廊老树R3.blend'
REFERENCE_GROUP = 'R17.1 · 一教西廊老树 · 旧木及垂根'
OUT = HERE / '右树调位与邻建筑排让.json'
PHOTO_VIEW = ROOT / '实景精修/复核/一教两楼联立视向.json'
RIGHT = '一教西廊右近景老树'
LEFT = '一教西廊左侧错节老树'
LOCATIONS = [(131.4, 244.9), (131.8, 245.4), (131.66, 245.15), (132.20, 245.70),
             (131.22, 245.15), (131.58, 245.50), (131.41, 245.65), (130.8, 245.7),
             (131.1, 246.00), (130.9, 246.35)]


def vertices(mesh):
    data = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get('co', data.ravel())
    return data


def triangles(mesh):
    mesh.calc_loop_triangles()
    indices = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
    provenance = np.empty(len(indices), dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices', indices.ravel())
    mesh.loop_triangles.foreach_get('polygon_index', provenance)
    return indices, provenance


def world(vertices, matrix):
    m = np.asarray(matrix, dtype=np.float64)
    return vertices @ m[:3, :3].T + m[:3, 3]


def closed_bvh(points, faces):
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


def raw_tree(points):
    return closed_bvh(points.reshape(-1, 3), np.arange(points.shape[0] * 3).reshape(-1, 3))


def boxes_meet(a, b):
    return np.all(a[0] <= b[1] + .001) and np.all(b[0] <= a[1] + .001)


def bounds(points):
    return points.min(axis=0), points.max(axis=0)


def geometry_for_child(obj):
    label = obj.get('r171_348_tree_role')
    coords = vertices(obj.data)
    if label != 'leaves':
        indices, owners = triangles(obj.data)
        attr = obj.data.attributes.get('r171_348_aerial_face')
        if label == 'wood' and attr is not None:
            mask = np.empty(len(attr.data), dtype=bool)
            attr.data.foreach_get('value', mask)
            yield label, coords, indices[~mask[owners]]
            yield 'aerial_roots', coords, indices[mask[owners]]
        else:
            yield label, coords, indices
        return
    nodes = obj.modifiers[0].node_group.nodes
    collection = next(node.inputs['Collection'].default_value for node in nodes if node.bl_idname == 'GeometryNodeCollectionInfo')
    base = []
    for piece in sorted(collection.objects, key=lambda item: item.name):
        base.append((vertices(piece.data), triangles(piece.data)[0]))
    mode = obj.data.attributes['shoot_variant'].data
    scale = obj.data.attributes['shoot_scale'].data
    orientation = obj.data.attributes['shoot_angles'].data
    cloud, faces, index = [], [], 0
    for i, point in enumerate(coords):
        mesh, tri = base[mode[i].value]
        roll = np.asarray(Euler(orientation[i].vector).to_matrix())
        canopy = (mesh * tuple(scale[i].vector)) @ roll.T + point
        cloud.append(canopy)
        faces.append(tri + index)
        index += len(mesh)
    yield 'leaves', np.concatenate(cloud), np.concatenate(faces)


def load_buildings(scene, link=True):
    result = {}
    for part in ('000047', '000291'):
        path = ASSEMBLY / '实网格' / (part + '.blend')
        key = 'R17_Out_' + part
        if not any(collection.name == key for collection in scene.collection.children_recursive):
            with bpy.data.libraries.load(str(path), link=link) as (catalog, chosen):
                if key not in catalog.collections:
                    raise ValueError(f'Missing accepted exterior {part}')
                chosen.collections = [key]
            scene.collection.children.link(chosen.collections[0])
        result[part] = digest(path)
    scene.view_layers[0].update()
    return result


def load_parking(scene, link=True):
    current = next((c for c in scene.collection.children_recursive if c.name == PARK_GROUP), None)
    if current is None:
        with bpy.data.libraries.load(str(PARK), link=link) as (catalog, chosen):
            if PARK_GROUP not in catalog.collections:
                raise ValueError('Missing actual parking and bike kit')
            chosen.collections = [PARK_GROUP]
        current = chosen.collections[0]
        scene.collection.children.link(current)
    scene.view_layers[0].update()
    return current


def address(part):
    path = ASSEMBLY / '构件定位' / (part + '.json.gz')
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        entries = __import__('json').load(stream)['parts']['R17_Out_' + part]
    groups = defaultdict(list)
    for ident, role, mesh, _, _, first, count, _ in entries:
        groups[mesh].append((int(first), int(count), str(ident), str(role)))
    return groups


def role_of(ident, role):
    lower = ident.lower().replace('_', '-').replace('.', '-')
    if 'display-patch' in lower or any(key in lower for key in ('display-terrain', 'local-site-mesh', 'surface-reference')):
        return 'existing_ground_skin'
    if ('site' in role or 'terrain' in role) and any(key in lower for key in ('terrain', 'soil', 'turf', 'grass', 'surface')):
        return 'existing_ground_skin'
    return 'structure'


class Obstacle:
    def __init__(self, name, category, points, labels):
        self.name, self.category = name, category
        self.bvh = raw_tree(points)
        self.bounds = bounds(points.reshape(-1, 3))
        self.labels = labels


def obstacles(scene, parking):
    output = []
    for part in ('000047', '000291'):
        groups = address(part)
        for obj in scene.objects:
            if not obj.name.startswith('R17_Out_' + part + '_') or obj.type != 'MESH' or obj.hide_render:
                continue
            face, poly = triangles(obj.data)
            data = world(vertices(obj.data), obj.matrix_world)[face]
            keys = np.empty((len(data),), dtype=object); keys[:] = obj.name
            overlay = np.zeros(len(data), dtype=bool)
            for first, count, ident, role in groups.get(obj.name.split('.')[0], []):
                area = (poly >= first) & (poly < first + count)
                keys[area] = ident
                if role_of(ident, role) == 'existing_ground_skin':
                    overlay[area] = True
            for selects, category in ((~overlay, 'structure'), (overlay, 'existing_ground_skin')):
                if selects.any():
                    output.append(Obstacle(part, category, data[selects], keys[selects]))
    relevant = {obj.name for obj in parking.all_objects}
    for wrapped in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = wrapped.object.original
        parent = wrapped.parent.original if wrapped.parent else None
        if obj.name not in relevant and (parent is None or parent.name not in relevant):
            continue
        if obj.type != 'MESH' or obj.hide_render:
            continue
        ident = str(obj.get('component_id', obj.name))
        if any(word in ident.lower() for word in ('stripe', 'line', 'marking', 'ground', 'flat', 'pav', '黄线')):
            continue
        points = world(vertices(obj.data), wrapped.matrix_world)[triangles(obj.data)[0]]
        if len(points):
            category = 'existing_ground_skin' if ident.endswith('/PARK/SOUTH') else 'parked_cycle_or_rail'
            output.append(Obstacle(ident, category, points, [ident] * len(points)))
    return output


def intersections(coords, faces, targets):
    if not len(faces):
        return []
    limits = bounds(coords)
    selected = [target for target in targets if boxes_meet(limits, target.bounds)]
    if not selected:
        return []
    own = closed_bvh(coords, faces)
    report = []
    for target in selected:
        hits = target.bvh.overlap(own)
        if hits:
            family = Counter(str(target.labels[row[0]]) for row in hits)
            report.append({'owner': target.name, 'category': target.category, 'intersections': len(hits),
                           'components': dict(family)})
    return report


def placement_angle(x, y, z):
    p = read(PHOTO_VIEW)
    eye = np.asarray(p['eye'])
    axis = np.asarray(p['target']) - eye; axis /= np.linalg.norm(axis)
    right = np.cross(axis, (0., 0., 1.)); right /= np.linalg.norm(right)
    up = np.cross(right, axis)
    roll = math.radians(p['roll_deg'])
    gauge = (right * math.cos(roll) - up * math.sin(roll))
    ray = np.array([x, y, z]) - eye
    return float(450 + (900 * p['lens'] / 36.) * (ray @ gauge) / (ray @ axis))


def trial(tree, targets, support):
    world_origin = np.asarray(tree.matrix_world.translation)
    parts = []
    for obj in tree.children:
        for role, points, faces in geometry_for_child(obj):
            parts.append((role, world(points, obj.matrix_world) - world_origin, faces))
    structural = [o for o in targets if o.category != 'existing_ground_skin']
    proposals = []
    for x, y in LOCATIONS:
        base = support((x, y))
        if base is None or base['kind'] == 'hard':
            continue
        u = placement_angle(x, y, base['z'])
        for deg in (115., 128., 141., 155., 172., 186., 100., 202.):
            for scaled in (.68, .62, .73, .57, .78):
                score = abs(u - 815.) / 380. + abs(deg - 141) * .003 + abs(scaled - .70) * 1.55 + math.dist((131.42, 244.95), (x, y)) * .081
                proposals.append((score, x, y, deg, scaled, base, u))
    checked, possibilities = [], []
    for _, x, y, degree, thickness, base, u in sorted(proposals, key=lambda row: row[0]):
        new = np.array([x, y, base['z']])
        size = np.array([thickness, thickness, .97])
        angle = math.radians(degree)
        c, s = math.cos(angle), math.sin(angle)
        matrix = np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])
        argument = {'anchor': new.tolist(), 'rotate_degrees': degree, 'scale': size.tolist(), 'terrain': base,
                    'camera_x_px': u, 'approx_geometry': {}}
        for group in ('roots', 'wood', 'leaves'):
            rows = []
            for name, coords, faces in parts:
                if name == group:
                    rows.extend(intersections((coords * size) @ matrix.T + new, faces, structural))
            argument['approx_geometry'][group] = rows
            if rows:
                break
        checked.append(argument)
        if all(not rows for rows in argument['approx_geometry'].values()) and len(argument['approx_geometry']) == 3:
            possibilities.append(argument)
            if len(possibilities) >= 3:
                break
    if not possibilities:
        write(OUT, {'passed': False, 'candidate_checks': checked})
        raise RuntimeError('No collision-free trial found around the intended 348 root stance')
    return possibilities[0], checked


def all_shapes(scene, trees, extra=None):
    park = load_parking(scene) if extra is None else extra
    loaded = obstacles(scene, park)
    result, geometry = {}, {}
    for tree in (obj for obj in trees.objects if obj.get('r171_348_old_tree')):
        name = tree.get('r171_348_tree_key') or tree.name
        proof, nearby = defaultdict(list), defaultdict(int)
        for body in tree.children:
            for role, coords, face in geometry_for_child(body):
                proof[role].extend(intersections(world(coords, body.matrix_world), face, loaded))
                nearby[role] += len(face)
        result[name] = dict(proof)
        geometry[name] = dict(nearby)
    blocked = [piece for roles in result.values() for related in roles.values() for piece in related if piece['category'] != 'existing_ground_skin']
    return {'passed': not blocked and len(result) == 2, 'by_tree_and_mesh_role': result, 'verified_triangles': geometry,
            'blocking_hits': blocked, 'actual_parking_sha256': digest(PARK),
            'obstacle_shells': dict(Counter(a.category for a in loaded))}


def main():
    from west_lecture_trees171 import snapshot_probe

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    donors = load_buildings(scene)
    park = load_parking(scene)
    with bpy.data.libraries.load(str(REFERENCE), link=False) as (a, d):
        assert REFERENCE_GROUP in a.collections
        d.collections = [REFERENCE_GROUP]
    tree_col = d.collections[0]
    scene.collection.children.link(tree_col)
    scene.view_layers[0].update()
    right = tree_col.objects[RIGHT]
    pose, stress = trial(right, obstacles(scene, park), snapshot_probe())
    write(OUT, {'passed': True, 'source_architectures': donors, 'parking_sha256': digest(PARK), 'source_tree_sha256': digest(REFERENCE),
                'candidate_checks': stress, 'selected': pose, 'approach_camera': read(PHOTO_VIEW)})
    print('348 right tree selected', pose, 'trials', len(stress), flush=True)


if __name__ == '__main__':
    main()

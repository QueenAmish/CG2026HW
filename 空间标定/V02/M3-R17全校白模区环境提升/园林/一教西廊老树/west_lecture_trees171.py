"""Apply, verify and detach the two independent old-tree figures beside building 348."""

from collections import Counter
from pathlib import Path
import json
import math
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(GARDEN / '乔木实景质感')]

from survey_348_trees import ARCHIVE, MEAS, actual_ground, digest, mesh_extract, read, write


GROUP = 'R17.1 · 一教西廊老树 · 两楼排让定稿'
LIBRARY = HERE / 'R17.1一教西廊老树R6.blend'
PLAN = HERE / '一教老树两楼联立定位R4.json'
PRIOR_PLAN = HERE / '一教老树照片定位.json'
SIGN = HERE / '一教两株老树R6指纹.json'
TAG = 'r171_old_trees_348'
EDITION = 'R6'
if not LIBRARY.is_file() or not SIGN.is_file():
    GROUP = 'R17.1 · 一教西廊老树 · 两楼排让 · 枝叶收边'
    LIBRARY = HERE / 'R17.1一教西廊老树R5.blend'
    SIGN = HERE / '一教两株老树R5指纹.json'
    EDITION = 'R5'


def stamp_value():
    return digest(PLAN) + '/' + EDITION


def ground_index(triangles, sources):
    coordinates = triangles.reshape(-1, 3)
    indices = np.arange(len(coordinates)).reshape(-1, 3)
    tree = BVHTree.FromPolygons(coordinates.tolist(), indices.tolist(), all_triangles=True)

    def ray(point):
        x, y = point
        hit, normal, index, _ = tree.ray_cast((x, y, 19.6), (0., 0., -1.), 5.1)
        if hit is None:
            return None
        return {**sources[index], 'z': float(hit.z), 'normal': tuple(normal)}

    return ray


def snapshot_probe():
    record = read(MEAS)
    if digest(ARCHIVE) != record['archive_sha256']:
        raise ValueError('348 local support mesh differs from its extraction receipt')
    with np.load(ARCHIVE, allow_pickle=False) as source:
        data = source['triangles']
        tags = [record['surface_classes'][n] for n in source['owner']]
    return ground_index(data, tags)


def active_group(scene):
    groups = {group for group in scene.collection.children_recursive if group.get(TAG)}
    if len(groups) > 1:
        raise ValueError('More than one active 348 old-tree layer')
    return next(iter(groups), None)


def apply(scene):
    stamp = stamp_value()
    present = active_group(scene)
    replacing = False
    if present is not None:
        if present.get(TAG) == stamp:
            return {'passed': True, 'trees': 2, 'reused': True}
        old = digest(PRIOR_PLAN)
        refined = digest(PLAN)
        if present.get(TAG) not in (old, old + '/R2', old + '/R3', refined + '/R4', refined + '/R5') or present.name not in scene.collection.children:
            return {'passed': False, 'reason': 'Apply the revised trees to the editable environment layer'}
        replacing = True
    if not any(actual_ground(obj.name) for obj in scene.objects):
        return {'passed': False, 'reason': 'First Teaching Building public terrain is not active'}
    signed = read(SIGN)
    if digest(LIBRARY) != signed['sha256'] or digest(PLAN) != signed['plan_sha256']:
        return {'passed': False, 'reason': '348 tree placement and geometry source signatures differ'}
    col = bpy.data.collections.get(GROUP)
    if col and (col.get(TAG) != stamp or col.library):
        return {'passed': False, 'reason': 'Existing 348 tree asset differs from approved local dependencies'}
    if not col:
        with bpy.data.libraries.load(str(LIBRARY), link=False) as (catalog, chosen):
            if GROUP not in catalog.collections:
                raise RuntimeError('348 old-tree collection is missing from the signed release')
            chosen.collections = [GROUP]
        col = chosen.collections[0]
    if not col or col.get(TAG) != stamp:
        return {'passed': False, 'reason': 'Old-tree placement does not match its reference survey'}
    scene.collection.children.link(col)
    if replacing:
        scene.collection.children.unlink(present)
    return {'passed': True, 'trees': 2, 'reused': False, 'prior_preview_replaced': replacing, 'group': col.name}


def revert(scene):
    grouping = active_group(scene)
    if grouping is None:
        return {'passed': True, 'removed': False}
    if grouping.name not in scene.collection.children:
        return {'passed': False, 'reason': 'Detach at the local editable environment stage'}
    scene.collection.children.unlink(grouping)
    return {'passed': True, 'removed': True}


def xyz(obj):
    layout = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get('co', layout.ravel())
    m = np.asarray(obj.matrix_world, np.float64)
    return layout @ m[:3, :3].T + m[:3, 3]


def leaf_geometry_over_entry(obj, limits):
    x0, y0, x1, y1 = limits
    sites = xyz(obj)
    close = np.flatnonzero((sites[:, 0] >= x0 - 1.7) & (sites[:, 0] <= x1 + 1.7)
                           & (sites[:, 1] >= y0 - 1.7) & (sites[:, 1] <= y1 + 1.7))
    group = obj.modifiers[0].node_group
    source = next(node.inputs['Collection'].default_value for node in group.nodes if node.bl_idname == 'GeometryNodeCollectionInfo')
    banks = [xyz(d) for d in sorted(source.objects, key=lambda k: k.name)]
    choice = obj.data.attributes['shoot_variant'].data
    spin = obj.data.attributes['shoot_angles'].data
    scale = obj.data.attributes['shoot_scale'].data
    matrix = np.asarray(obj.matrix_world.to_3x3(), dtype=np.float64)
    lowest = None
    for index in close:
        points = banks[choice[index].value] * tuple(scale[index].vector)
        rot = np.asarray(Euler(spin[index].vector).to_matrix())
        world = points @ rot.T @ matrix.T + sites[index]
        inside = ((world[:, 0] >= x0) & (world[:, 0] <= x1) & (world[:, 1] >= y0) & (world[:, 1] <= y1))
        if inside.any():
            z = float(world[inside, 2].min())
            lowest = z if lowest is None else min(z, lowest)
    return lowest


def review(scene):
    present = active_group(scene)
    if not present or present.get(TAG) != stamp_value():
        return {'passed': False, 'reason': '348 old-tree scene layer is missing or not from the signed plan'}
    scene.view_layers[0].update()
    sources = [obj for obj in scene.objects if actual_ground(obj.name) or obj.name.startswith('R17_Out_000291_')]
    data, owner, labels = mesh_extract(sources)
    measure = ground_index(data, [labels[i] for i in owner])
    plan = read(PLAN)
    x0, y0, x1, y1 = plan['protected_front_entrance_bounds_v01_m']
    fails, checks, counters = [], {}, Counter()
    minimum = None
    for name, row in plan['root_candidates'].items():
        tree = next((obj for obj in present.objects if obj.get('r171_348_tree_key') == name), None)
        if tree is None:
            fails.append((name, 'tree absent'))
            continue
        current = tree.matrix_world.translation
        target = np.array(row['xyz'])
        support = measure(tuple(target[:2]))
        if support is None or abs(support['z'] - target[2]) > .028:
            fails.append((name, 'root support differs from approved surface', support))
        drift = float(np.linalg.norm(np.asarray(current) - target))
        if drift > .001:
            fails.append((name, 'old-tree displayed anchor shifted', drift))
        anchors = read_anchors(tree)
        for foot in anchors:
            where = measure(tuple(foot['finish_xyz_m'][:2]))
            if where is None or abs(where['z'] - foot['expected_soil_z_m']) > .045:
                fails.append((name, 'buttress has no close support', foot['finish_xyz_m']))
        near_ground = []
        for child in tree.children:
            tag = child.get('r171_348_tree_role')
            points = xyz(child)
            if tag in ('roots', 'wood'):
                low_vertices = points[points[:, 2] < target[2] + .40]
                if len(low_vertices):
                    near_ground.extend(low_vertices)
            region = (points[:, 0] >= x0) & (points[:, 0] <= x1) & (points[:, 1] >= y0) & (points[:, 1] <= y1)
            counters[tag] += len(points)
            if region.any():
                lowest = float(points[region, 2].min())
                minimum = lowest if minimum is None else min(lowest, minimum)
                if lowest < 20.25:
                    fails.append((name, tag, 'low branch or root in protected entrance prism', lowest))
            if tag == 'leaves':
                lowest_leaf = leaf_geometry_over_entry(child, (x0, y0, x1, y1))
                if lowest_leaf is not None:
                    minimum = lowest_leaf if minimum is None else min(minimum, lowest_leaf)
                    if lowest_leaf < 20.15:
                        fails.append((name, 'closed leaf geometry in pedestrian space', lowest_leaf))
        checks[name] = {'site': support, 'position_delta_m': drift, 'buttresses': len(anchors),
                        'aerial_roots': tree['r171_348_aerial_root_count'], 'shoots': tree['r171_348_leaf_shoots']}
        if near_ground:
            points = np.asarray(near_ground)
            checks[name]['lowest_stem_and_buttress_xy_bounds_m'] = [*points[:, :2].min(axis=0), *points[:, :2].max(axis=0)]
    from placement_348_clearance import PARK_GROUP, all_shapes
    scene_collections = {col.name: col for col in scene.collection.children_recursive}
    latest_context = {'R17_Out_000047', 'R17_Out_000291', PARK_GROUP} <= set(scene_collections)
    overlaps = all_shapes(scene, present, scene_collections[PARK_GROUP]) if latest_context else None
    return {'passed': not fails and len(checks) == 2 and (overlaps is None or overlaps['passed']), 'issues': fails,
            'two_trees': checks, 'physical_overlap_with_active_neighbours': overlaps,
            'lowest_geometry_over_protected_entry_z_m': minimum, 'surface_triangles': len(data), 'vertex_counts': dict(counters)}


def read_anchors(tree):
    return json.loads(tree.get('r171_348_root_support', '[]'))


def replant_right(scene, group, row, pose, sample):
    from geometry_348_old_trees import OldWood
    from tree_materials171 import bark

    right = next(obj for obj in group.objects if obj.get('r171_348_tree_key') == '一教西廊右近景老树')
    foot = next(obj for obj in right.children if obj.get('r171_348_tree_role') == 'roots')
    bpy.data.objects.remove(foot, do_unlink=True)
    right.location = row['xyz']
    right.rotation_euler[2] = math.radians(row['right_rotation_degrees_contour_clearance'])
    right.scale = row['right_scale_for_contour_clearance']
    root = OldWood(row, pose, sample, 4093481)
    root.feet_support(.77, 8, .93)
    mesh = root.feet.bark_mesh('一教西廊右近景老树 · 实地面伏根', [bark('fig', roots=True)])
    obj = bpy.data.objects.new(mesh.name, mesh)
    obj['r171_348_tree_role'] = 'roots'
    group.objects.link(obj)
    scene.collection.children.link(group)
    scene.view_layers[0].update()
    obj.parent = right
    obj.matrix_parent_inverse = right.matrix_world.inverted() @ Matrix.Translation(Vector(row['xyz']))
    right['r171_348_root_support'] = json.dumps(root.root_clearance, separators=(',', ':'))
    scene.collection.children.unlink(group)
    return len(root.root_clearance)


def build():
    from geometry_348_old_trees import build_tree

    plan = read(PLAN)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    context = bpy.context.scene
    context.render.threads_mode = 'FIXED'
    context.render.threads = 3
    group = bpy.data.collections.new('R17.1 · 一教西廊老树 · 两楼排让')
    group[TAG] = digest(PLAN) + '/R4'
    sample = snapshot_probe()
    result = {}
    prior = read(PRIOR_PLAN)
    for name, row in prior['root_candidates'].items():
        result[name] = build_tree(group, row, prior['camera_controls']['photo'], sample, '右' in name)
    target = '一教西廊右近景老树'
    result[target]['buttress_roots'] = replant_right(context, group, plan['root_candidates'][target],
                                                  prior['camera_controls']['photo'], sample)
    for image in bpy.data.images:
        if image.source == 'FILE' and image.users and not image.packed_file:
            raise ValueError((image.name, 'unpacked tree scan'))
    geometry_revision = HERE / 'R17.1一教西廊老树R4.blend'
    bpy.data.libraries.write(str(geometry_revision), {group}, fake_user=True, compress=True)
    signed = {'sha256': digest(geometry_revision), 'bytes': geometry_revision.stat().st_size, 'plan_sha256': digest(PLAN),
              'source_support_sha256': plan['source_support_sha256'], 'editable_live_branches': result,
              'original_reference_image_packed': False, 'bark_scan_license': 'CC0, Poly Haven through R16.2 wood scan registry'}
    write(HERE / '一教两株老树R4指纹.json', signed)
    print('348 old trees', signed, flush=True)


if __name__ == '__main__':
    build()

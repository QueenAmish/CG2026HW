"""Refit only the left tree's wall-intersecting leaf tips on a new editable copy."""

from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils import Euler
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from placement_348_clearance import (LEFT, all_shapes, intersections, load_buildings, load_parking, obstacles,
                                     triangles, vertices, world)
from survey_348_trees import digest, read, write


BEFORE = HERE / 'R17.1一教西廊老树R4.blend'
GROUP4 = 'R17.1 · 一教西廊老树 · 两楼排让'
GROUP5 = GROUP4 + ' · 枝叶收边'
RESULT = HERE / 'R17.1一教西廊老树R5.blend'
PLAN = HERE / '一教老树两楼联立定位R4.json'
TAG = 'r171_old_trees_348'


def write_shoots(obj, positions, stock, scale, orientation):
    copy = bpy.data.meshes.new(obj.data.name + ' · 347墙外枝叶')
    copy.from_pydata(positions.tolist(), [], [])
    for field, kind, values, channel in (('shoot_variant', 'INT', stock, 'value'),
                                         ('shoot_scale', 'FLOAT_VECTOR', scale, 'vector'),
                                         ('shoot_angles', 'FLOAT_VECTOR', orientation, 'vector')):
        attr = copy.attributes.new(field, kind, 'POINT')
        attr.data.foreach_set(channel, np.asarray(values).ravel())
    copy.update()
    obj.data = copy


def fit_leaf_shoots(obj, fixed):
    points = vertices(obj.data)
    index = np.array([s.value for s in obj.data.attributes['shoot_variant'].data])
    sizes = np.array([list(s.vector) for s in obj.data.attributes['shoot_scale'].data])
    tilts = np.array([list(s.vector) for s in obj.data.attributes['shoot_angles'].data])
    collection = next(n.inputs['Collection'].default_value for n in obj.modifiers[0].node_group.nodes
                      if n.bl_idname == 'GeometryNodeCollectionInfo')
    cache = [(vertices(item.data), triangles(item.data)[0]) for item in sorted(collection.objects, key=lambda ob: ob.name)]
    hide = np.zeros(len(points), dtype=bool)
    changes = []
    for i, position in enumerate(points):
        organic, crowd = cache[index[i]]

        def obstruction(factor, spin):
            a, b, c = tilts[i]; rot = np.asarray(Euler((a, b, c + spin)).to_matrix())
            cloud = ((organic * (sizes[i] * factor)) @ rot.T) + position
            return intersections(world(cloud, obj.matrix_world), crowd, fixed)

        earlier = obstruction(1., 0.)
        if not earlier:
            continue
        selected = None
        for factor, spin in ((1., -.38), (1., .38), (1., -.71), (1., .71), (.85, 0.), (.85, .41), (.85, -.41),
                             (.71, 0.), (.71, .55), (.71, -.55), (.56, 0.), (.56, .48), (.56, -.48)):
            if obstruction(factor, spin):
                continue
            selected = (factor, spin)
            break
        if selected is None:
            hide[i] = True
        else:
            sizes[i] *= selected[0]
            tilts[i, 2] += selected[1]
        changes.append({'shoot_index': i, 'prior_overlaps': earlier, 'retained_transform': selected})
    use = ~hide
    if changes:
        write_shoots(obj, points[use], index[use], sizes[use], tilts[use])
    return changes


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    buildings = load_buildings(scene)
    parking = load_parking(scene)
    with bpy.data.libraries.load(str(BEFORE), link=False) as (library, chosen):
        assert GROUP4 in library.collections
        chosen.collections = [GROUP4]
    group = chosen.collections[0]
    group.name = GROUP5
    group[TAG] = digest(PLAN) + '/R5'
    scene.collection.children.link(group)
    scene.view_layers[0].update()
    tree = next(obj for obj in group.objects if obj.get('r171_348_tree_key') == LEFT)
    leaf_emitter = next(obj for obj in tree.children if obj.get('r171_348_tree_role') == 'leaves')
    before = digest(BEFORE)
    stable = [item for item in obstacles(scene, parking) if item.category == 'structure']
    modified = fit_leaf_shoots(leaf_emitter, stable)
    tree['r171_348_leaf_shoots'] = len(leaf_emitter.data.vertices)
    scene.view_layers[0].update()
    verdict = all_shapes(scene, group, parking)
    report = {'passed': verdict['passed'], 'modified_shoots': modified, 'verified_after': verdict,
              'source_buildings': buildings, 'baseline_sha256': before, 'remaining_left_leaf_shoots': len(leaf_emitter.data.vertices)}
    write(HERE / '左树枝端实叶排让.json', report)
    assert verdict['passed'], verdict['blocking_hits']
    bpy.data.libraries.write(str(RESULT), {group}, fake_user=True, compress=True)
    sign = {'sha256': digest(RESULT), 'bytes': RESULT.stat().st_size, 'plan_sha256': digest(PLAN),
            'source_trim_sha256': digest(HERE / '左树枝端实叶排让.json'),
            'variant_ancestry_sha256': before, 'modified_left_leaf_shoots': len(modified), 'verified_fixed_sources': buildings}
    write(HERE / '一教两株老树R5指纹.json', sign)
    assert before == digest(BEFORE)
    print('348 completed audited left foliage', sign, 'remaining', len(leaf_emitter.data.vertices), verdict['obstacle_shells'], flush=True)


if __name__ == '__main__':
    main()

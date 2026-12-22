"""Tune the exposed right stem while retaining the cleared root and the roadward upper crown."""

from pathlib import Path
import math
import sys

sys.dont_write_bytecode = True

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(GARDEN / '乔木实景质感')]
from geometry_348_old_trees import photographic_xyz
from placement_348_clearance import RIGHT, all_shapes, geometry_for_child, intersections, load_buildings, load_parking, obstacles, vertices, world
from survey_348_trees import digest, read, write


OLD = HERE / 'R17.1一教西廊老树R5.blend'
OLD_GROUP = 'R17.1 · 一教西廊老树 · 两楼排让 · 枝叶收边'
NEW = HERE / 'R17.1一教西廊老树R6.blend'
NEW_GROUP = 'R17.1 · 一教西廊老树 · 两楼排让定稿'
PLAN = HERE / '一教老树两楼联立定位R4.json'
TAG = 'r171_old_trees_348'
ARCHIVE = HERE / '一教老树照片定位.json'
CENTRES = [(841., 602., 7.58), (862., 536., 7.72), (888., 468., 7.9), (924., 399., 8.16),
           (964., 331., 8.44), (991., 250., 8.82), (1032., 166., 9.17), (1063., 76., 9.55),
           (1104., -33., 10.1), (1103., -133., 10.44), (1035., -261., 11.1), (934., -340., 12.19)]
DESIRED = ((132.18, 245.66), (132.38, 245.56), (132.48, 245.50), (132.57, 245.47), (132.63, 245.38),
           (132.69, 245.31), (132.71, 245.26), (132.68, 245.22), (132.46, 245.33),
           (131.65, 245.70), (129.90, 245.80), None)


def correction(actor):
    source = read(ARCHIVE)
    old = np.asarray(source['root_candidates'][RIGHT]['xyz'])
    positions = np.array([tuple(photographic_xyz(v, source['camera_controls']['photo'])) for v in CENTRES])
    spine = world(positions - old, actor.matrix_world)
    aim = np.array([spine[i, :2] if v is None else v for i, v in enumerate(DESIRED)])
    height = np.r_[actor.location.z, spine[:, 2]]
    original = np.vstack((np.asarray(actor.location)[:2], spine[:, :2]))
    correction = np.vstack((np.zeros(2), aim - spine[:, :2]))

    def move(points, gain):
        z = points[:, 2]
        offset = np.c_[np.interp(z, height, correction[:, 0]), np.interp(z, height, correction[:, 1])]
        centre = np.c_[np.interp(z, height, original[:, 0]), np.interp(z, height, original[:, 1])]
        radial = np.linalg.norm(points[:, :2] - centre, axis=1)
        edge = np.exp(-(radial / 1.75) ** 4)
        altered = np.array(points, copy=True)
        altered[:, :2] += offset * edge[:, None] * gain
        return altered

    return move


def transfer_points(obj, changed):
    matrix = np.asarray(obj.matrix_world.inverted(), dtype=np.float64)
    local = changed @ matrix[:3, :3].T + matrix[:3, 3]
    obj.data.vertices.foreach_set('co', local.astype(np.float32).ravel())
    obj.data.update()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    sources = load_buildings(scene)
    parking = load_parking(scene)
    with bpy.data.libraries.load(str(OLD), link=False) as (catalog, chosen):
        assert OLD_GROUP in catalog.collections
        chosen.collections = [OLD_GROUP]
    group = chosen.collections[0]
    group.name = NEW_GROUP
    group[TAG] = digest(PLAN) + '/R6'
    scene.collection.children.link(group)
    scene.view_layers[0].update()
    actor = next(obj for obj in group.objects if obj.get('r171_348_tree_key') == RIGHT)
    shapes = [obj for obj in actor.children if obj.get('r171_348_tree_role') in ('wood', 'leaves')]
    original = {obj: world(vertices(obj.data), obj.matrix_world) for obj in shapes}
    morph = correction(actor)
    verdict = None
    passes = []
    for gain in (1., .88, .76, .64, .50, .40):
        for obj, points in original.items():
            transfer_points(obj, morph(points, gain))
        scene.view_layers[0].update()
        result = all_shapes(scene, group, parking)
        passes.append({'gain': gain, 'passed': result['passed'], 'blocking_hits': result['blocking_hits']})
        if result['passed']:
            verdict = result
            break
    write(HERE / '右树干态与双楼定稿核对.json', {'passed': verdict is not None, 'trials': passes,
              'geometry': verdict, 'sources': sources, 'base_signed_sha256': digest(OLD)})
    assert verdict is not None, passes
    bpy.data.libraries.write(str(NEW), {group}, fake_user=True, compress=True)
    signed = {'sha256': digest(NEW), 'bytes': NEW.stat().st_size, 'plan_sha256': digest(PLAN),
              'shape_report_sha256': digest(HERE / '右树干态与双楼定稿核对.json'),
              'ancestor_sha256': digest(OLD), 'applied_correction': gain, 'tested_exteriors': sources}
    write(HERE / '一教两株老树R6指纹.json', signed)
    print('348 physically constrained stem correction', signed, passes, flush=True)


if __name__ == '__main__':
    main()

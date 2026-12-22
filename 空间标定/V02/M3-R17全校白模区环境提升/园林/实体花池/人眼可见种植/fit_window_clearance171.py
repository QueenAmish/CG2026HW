"""Refit the window-box plants against the actual sill, coping and glazed geometry."""

from collections import Counter
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from check_planters171 import BUILT
import planter_quality171 as mature


def options():
    shifts = [(0., 0.)]
    for radius in (.018, .033, .053, .080, .113, .144, .183):
        for k in range(12):
            angle = k * math.tau / 12 + radius * 3.1
            shifts.append((radius * math.cos(angle), radius * math.sin(angle)))
    proposals = []
    for dx, dy in shifts:
        for width in (1., .91, .82, .74, .65):
            for height in (1., .94, .85, .76):
                rating = math.hypot(dx, dy) + (1. - width) * .102 + (1. - height) * .135
                proposals.append((rating, dx, dy, width, height))
    return sorted(proposals)


def soil_tree(obj):
    points = mature.previous.world_coords(obj)
    count = obj['r17_planter_top_face_count']
    faces = [tuple(face.vertices) for face in list(obj.data.polygons)[:count]]
    return BVHTree.FromPolygons(points.tolist(), faces, all_triangles=True)


def make_collision_test(batch, base, prototypes, skin, hard, tags):
    field = base['planting_domain']
    measured_cap = [p['z_m'] for p in base['source_coping_check']]
    assert max(measured_cap) - min(measured_cap) <= .006, base['id']
    lid = float(np.median(measured_cap))

    def try_place(p, shift=(0., 0.), width=1., height=1.):
        x, y, z = p['xyz_m']
        x, y = x + shift[0], y + shift[1]
        dim = np.asarray(p['size_m']) * (width, width, height)
        if z + dim[2] - lid < .031:
            return None, None
        centres = np.array([[x, y]])
        if not mature.previous.contains(centres, field)[0]:
            return None, None
        edge = float(mature.previous.clearance(centres, field)[0])
        if edge < dim[0] + .009:
            return None, None
        root = skin.ray_cast((x, y, z + 1.), (0., 0., -1.), 2.)[0]
        if root is None:
            return None, None
        anchor = np.array((x, y, root.z - .0018))
        stock = mature.previous.FORMS.index(p['form']) * 3 + p['variant']
        local, faces = prototypes[stock]
        verts = mature.world_plant(local, dim, p['yaw_rad'], anchor)
        rise = float(verts[:, 2].max() - lid)
        if rise < .033 or not mature.previous.contains(verts[:, :2], field).all():
            return None, None
        overlaps = mature.triangle_tree(verts[faces]).overlap(hard)
        if overlaps:
            return None, Counter(tags[face] for _, face in overlaps)
        changed = dict(p, xyz_m=anchor.tolist(), size_m=dim.tolist(), opening_clearance_m=edge,
                       soil_z_m=root.z, coping_z_m=lid, visible_above_coping_m=rise)
        return changed, None

    return try_place


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BUILT), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    source = mature.source_fit(scene)
    growth = mature.read(mature.GROWTH)
    original = mature.read(mature.PLAN)
    measured = {r['id']: r for r in original['beds']}
    stock_hosts = {o[mature.BED]: o for o in scene.objects if o.get(mature.ROLE) == 'mature_foliage'}
    soil_hosts = {o[mature.BED]: o for o in scene.objects if o.get(mature.previous.ROLE) == 'soil'}
    actions, collision_kinds = [], Counter()
    proposals = options()
    for row in growth['beds']:
        if row['part'] != '000051':
            continue
        target = measured[row['id']]
        anchors = np.asarray([p['xyz_m'] for p in row['new']])
        top = max(p['xyz_m'][2] + p['size_m'][2] for p in row['new'])
        obstacles, tags = mature.local_obstacles(source, target, anchors[:, 2].min() + .005, top + .034)
        hard = mature.triangle_tree(obstacles)
        soil = soil_tree(soil_hosts[row['id']])
        prototypes = mature.prototype_meshes(stock_hosts[row['id']])
        choose = make_collision_test(row, target, prototypes, soil, hard, tags)
        intact, pending = {}, []
        for p in row['new']:
            valid, hits = choose(p)
            if valid is None:
                pending.append((p, hits))
                if hits:
                    collision_kinds.update(hits)
            else:
                intact[p['id']] = p
        for p, hits in pending:
            for _, dx, dy, width, height in proposals:
                nearby = p['xyz_m'][0] + dx, p['xyz_m'][1] + dy
                if any(math.dist(nearby, q['xyz_m'][:2]) < .41 * (p['size_m'][0] * width + q['size_m'][0])
                       for q in intact.values()):
                    continue
                update, _ = choose(p, (dx, dy), width, height)
                if update is not None:
                    intact[p['id']] = update
                    actions.append({'plant': p['id'], 'old_overlap': dict(hits or {}),
                                    'shift_m': [dx, dy], 'size_factors': [width, height],
                                    'above_coping_m': update['visible_above_coping_m']})
                    break
            else:
                raise RuntimeError(('No geometry-safe placement in the available window box', p['id'], hits))
        row['new'] = [intact[p['id']] for p in row['new']]
        print(row['id'], 'retained', len(row['new']), 'refitted', len(pending), flush=True)
    relation = {'refitted': len(actions), 'old_overlap_counts_by_actual_component': dict(collision_kinds), 'changes': actions}
    (HERE / '荣光堂窗槽实体排让.json').write_text(json.dumps(relation, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    growth['window_correction'] = '荣光堂窗槽实体排让.json'
    mature.GROWTH.write_text(json.dumps(growth, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('WINDOW_FIT', relation['refitted'], relation['old_overlap_counts_by_actual_component'], flush=True)


if __name__ == '__main__':
    main()

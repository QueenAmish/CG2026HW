"""Compose the signed 609 understory with the two documented lakeside crown masses."""

from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from w01_source171 import face_rows, ground_name, read, sha, write
import west_dining171 as floor


ARCHIVE = HERE.parent / '乔木实景质感/R17.1乔木独立原型.blend'
ARCHIVE_SHA = '0a261e26e2ebaf35b0bc86788d6f11659ef45f7f6b7b1d34723e3fac19856730'
PAIR_FILE = HERE / 'R17.1西区餐厅临湖两树.blend'
PLAN = HERE / '609临湖两处阔叶冠定位.json'
RECEIPT = HERE / '临湖两树小库指纹.json'
TAG = 'r171_w01_lake_grove'
GROUP = 'R17.1 · 西区餐厅 · 临湖两冠'


def collection(scene):
    found = {c for c in scene.collection.children_recursive if c.get(TAG)}
    if len(found) > 1:
        raise ValueError('Duplicate 609 lakeside crown groups in the active scene')
    return next(iter(found), None)


def apply(scene):
    both = floor.apply(scene)
    if not both['passed']:
        return both
    plan_stamp = sha(PLAN)
    target = collection(scene)
    if target is not None:
        return {**both, 'passed': target.get(TAG) == plan_stamp, 'shore_trees': len(target.objects), 'trees_reused': True}
    signed = read(RECEIPT)
    if sha(PAIR_FILE) != signed['sha256'] or plan_stamp != signed['plan_sha256']:
        return {'passed': False, 'reason': '609 lakeside tree asset differs from its receipt'}
    target = bpy.data.collections.get(GROUP)
    if target and target.get(TAG) != plan_stamp:
        return {'passed': False, 'reason': '609 lakeside tree placement collision'}
    if not target:
        with bpy.data.libraries.load(str(PAIR_FILE), link=False) as (catalog, chosen):
            if GROUP not in catalog.collections:
                raise ValueError('Signed 609 lakeside tree group unavailable')
            chosen.collections = [GROUP]
        target = chosen.collections[0]
    if not target or target.get(TAG) != plan_stamp:
        return {'passed': False, 'reason': '609 lakeside tree plan mismatch'}
    scene.collection.children.link(target)
    return {**both, 'shore_trees': len(target.objects), 'trees_reused': False}


def revert(scene):
    target = collection(scene)
    if target is not None:
        if target.name not in scene.collection.children:
            return {'passed': False, 'reason': 'remove this overlay from the editable environment stage'}
        scene.collection.children.unlink(target)
    other = floor.revert(scene)
    return {**other, 'removed_shore_trees': target is not None}


def review(scene):
    low = floor.review(scene)
    col = collection(scene)
    if col is None or col.get(TAG) != sha(PLAN):
        return {**low, 'passed': False, 'reason': '609 two lakeside crowns are absent'}
    scene.view_layers[0].update()
    triangles, owners, labels = face_rows([o for o in scene.objects if ground_name(o.name)])
    soft = [i for i, row in enumerate(labels) if row['kind'] == 'soil']
    keep = [i in soft for i in owners]
    soil = floor.bvh(triangles[keep])
    hard = floor.bvh(triangles[[not ok for ok in keep]])
    plan = read(PLAN)
    defects = []
    worst = 0.
    for row in plan['trees']:
        obj = col.objects.get(row['id'])
        if obj is None or not obj.instance_collection:
            defects.append([row['id'], 'woody instance missing'])
            continue
        xyz = obj.matrix_world.translation
        x, y, z = row['xyz_m']
        site = soil.ray_cast((x, y, z + .30), (0., 0., -1.), .6)[0]
        roof = hard.ray_cast((x, y, z + .30), (0., 0., -1.), .6)[0]
        error = max(abs(xyz[0] - x), abs(xyz[1] - y), abs(xyz[2] - z), abs(site.z - z) if site else 1.)
        worst = max(error, worst)
        if error > .012 or (roof and site and roof.z >= site.z - .009):
            defects.append([row['id'], 'root collides with paved material or moved off soil', error])
        if obj.instance_collection.get('r17_form') != row['shape_model']:
            defects.append([row['id'], 'authored branch family missing'])
    return {**low, 'passed': low['passed'] and not defects and len(col.objects) == plan['counts'],
            'shore_trees': len(col.objects), 'shore_tree_root_max_error_m': worst, 'shore_tree_issues': defects}


def build():
    if sha(ARCHIVE) != ARCHIVE_SHA:
        raise ValueError('The prior release tree prototypes differ from their signed library')
    plan = read(PLAN)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names = [f'R17.1 · 乔木 · {row["shape_model"]} · near · {row["variant"]:02d}' for row in plan['trees']]
    with bpy.data.libraries.load(str(ARCHIVE), link=False) as (catalog, chosen):
        if set(names) - set(catalog.collections):
            raise ValueError('One of the signed tree archetypes is unavailable')
        chosen.collections = list(names)
    col = bpy.data.collections.new(GROUP)
    col[TAG] = sha(PLAN)
    for row, source in zip(plan['trees'], chosen.collections):
        obj = bpy.data.objects.new(row['id'], None)
        obj.instance_type = 'COLLECTION'
        obj.instance_collection = source
        obj.location = row['xyz_m']
        obj.scale = (row['crown_radii_estimate_m'][0] / 4., row['crown_radii_estimate_m'][1] / 4., row['height_estimate_m'] / 10.)
        obj.rotation_euler[2] = row['yaw_rad']
        obj.empty_display_size = .15
        obj['r171_w01_tree_evidence'] = row['evidence']
        col.objects.link(obj)
    bpy.data.libraries.write(str(PAIR_FILE), {col}, fake_user=True, compress=True)
    result = {'sha256': sha(PAIR_FILE), 'bytes': PAIR_FILE.stat().st_size, 'plan_sha256': sha(PLAN),
              'retained_archive_sha256': ARCHIVE_SHA, 'tree_count': len(col.objects)}
    write(RECEIPT, result)
    print('609 lake-side crowns', result, flush=True)


if __name__ == '__main__':
    build()

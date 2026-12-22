"""Install and independently read back the released R17 garden on an R09-compatible scene."""

from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from garden_ground_r17 import continuous_ground_material, ground_batch, packed_ground_fields
from garden_instances_r17 import activate_tree_view, hero_tree, root_batches, tree_batch
from survey_candidates import BASE_GROUPS, CONTACT_HARD, CONTACT_WATER, cast, classification, saved_surface_kind, source_grid
from survey_contacts_r17 import authored_sources, teaching_check
from ecology_r17 import authored_soil_habitat, habitat


R09 = HERE.parents[1] / 'M3-核心区步行接合R09'
RELEASE = HERE.parent / '预审/分区放行.json'
PLAN = HERE / '布局草案'
CONTACT = HERE / '接地复筛'
CONTACT_SCENE = HERE.parent / '预审/接合地表白模.blend'
COLLECTION = 'R17 · 全校园林'
OLD_TREES = '全校林荫 · 分枝树冠试配'
AUDIT_PROP = 'r17_garden_installation'
RESET_KEY = 'r17_original_canopy_visibility'
WHOLE_PROXY_KEY = 'r17_original_canopy_collection_visibility'
VALID_ROOT = 'soil_candidate'


def load(path):
    with (gzip.open if path.suffix == '.gz' else open)(path, 'rt', encoding='utf-8-sig') as stream:
        return json.load(stream)


def hash_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def part_tail(value):
    return str(value).split('-')[-1].zfill(6)


def active_scope():
    if not RELEASE.is_file():
        return set()
    gate = load(RELEASE)
    return {part_tail(v) for v in gate.get('eligible_parts', ())} if gate.get('garden') is True else set()


def detail_regions(scene, config):
    values = scene.get('r17_active_regions', scene.get('r17_active_region', ()))
    if isinstance(values, str):
        values = values.split(',')
    return {v.strip() for v in values if v.strip() in config['regions']} if values else set(config['regions'])


def add_group(parent, name):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


def current_contact():
    names = ('整合保存面复验.json', '接地材料及脚点计划.json', '保存环境试算.json',
             'ground_surface_eligibility.npz', '建筑场地树脚复核.json', 'ground_building_eligibility.npz')
    if not CONTACT_SCENE.is_file() or any(not (CONTACT / name).is_file() for name in names):
        return None
    proof = load(CONTACT / '整合保存面复验.json')
    if (not proof.get('passed') or proof['surface_sha256'] != hash_file(CONTACT_SCENE)
            or proof['input_plan_sha256'] != hash_file(CONTACT / '接地材料及脚点计划.json')
            or proof['tree_result_sha256'] != hash_file(CONTACT / '保存环境试算.json')
            or proof['ground_result_sha256'] != hash_file(CONTACT / 'ground_surface_eligibility.npz')):
        return None
    survey = load(CONTACT / '建筑场地树脚复核.json')
    if survey['saved_environment_sha256'] != proof['surface_sha256']:
        return None
    return proof


def saved_cases(folder):
    survey = load(folder / '保存环境试算.json')
    contacts = load(folder / '建筑场地树脚复核.json')
    rows = {t['id']: t for t in survey['points']}
    blockers = {t['id']: t['state'] for t in contacts['matches_and_exceptions'] if t['state'] != VALID_ROOT}
    return rows, blockers, survey['sha256']


def saved_ground(folder):
    site = folder / 'ground_candidates.npz'
    signature = hash_file(site)
    with np.load(site, allow_pickle=False) as dataset:
        points = {k: dataset[k] for k in dataset.files}
    allowed = np.ones(len(points['xyz']), dtype=bool)
    for name in ('ground_surface_eligibility.npz', 'ground_building_eligibility.npz'):
        with np.load(folder / name, allow_pickle=False) as replay:
            if replay['input_sha256'].item() != signature or replay['valid'].shape != allowed.shape:
                raise ValueError(f'Ground cover {name} was checked against a different candidate mesh')
            allowed &= replay['valid']
            if name == 'ground_surface_eligibility.npz' and 'xyz' in replay:
                points['xyz'] = replay['xyz']
                points['normal'] = replay['normal']
    return points, allowed


def original_tree_changes(scene, replace):
    source = scene.collection.children.get(OLD_TREES)
    if source is None:
        raise ValueError(f'R09 source tree collection is absent: {OLD_TREES}')
    # A visibility assignment invalidates Blender's live all_objects RNA iterator.
    original = list(source.all_objects)
    selected = [obj for obj in original if obj.get('feature_id') in replace]
    if original and len(selected) == len(original):
        source[WHOLE_PROXY_KEY] = [int(source.hide_render), int(source.hide_viewport)]
        source.hide_render = True
        source.hide_viewport = True
        return len(selected)
    for obj in selected:
        if RESET_KEY not in obj:
            obj[RESET_KEY] = [int(obj.hide_render), int(obj.hide_viewport)]
        obj.hide_render = True
        obj.hide_viewport = True
    return len(selected)


def ground_field(eligible, gate_fingerprint):
    field_path = PLAN / 'layout_fields.npz'
    with np.load(field_path) as f:
        part_index = np.asarray([False] + [p in eligible for p in f['part_ids']], dtype=bool)
        eligible_field = part_index[f['part_owner']]
        y, x = eligible_field.shape
        origin_x, north = f['upper_left_xy_m']
        pitch = float(f['pixel_m'])
    image = packed_ground_fields(field_path, eligibility=eligible_field, label=f'R17 · 地表水分和树荫 {gate_fingerprint}')
    origin = (float(origin_x), float(north) - y * pitch)
    dimensions = (x * pitch, y * pitch)
    return image, origin, dimensions, habitat(image, origin, dimensions, gate_fingerprint)


def ground_material_apply(scene, field_data, gate_fingerprint, config, eligible, contact_owners):
    image, origin, dimensions, field = field_data
    palette = load(R09 / 'R09接地措施.json.gz')['palette']
    allowed = {palette[i]['name'] for i in config['confirmed_ground_material_candidates']}
    changed = 0
    typed = []
    for obj in list(scene.objects):
        if obj.type != 'MESH' or obj.hide_render:
            continue
        kind = saved_surface_kind(obj)
        if kind in CONTACT_HARD or kind in CONTACT_WATER:
            continue
        tag = str(obj.get('component_id') or '')
        is_green_contact = kind in {'soft', 'bank', 'contact_soft'} and contact_owners.get(tag) in eligible
        if not is_green_contact and obj.get('environment_role') != 'continuous_surface':
            continue
        own_field = authored_soil_habitat(field, kind) if is_green_contact else field
        count = len(obj.material_slots)
        for slot in obj.material_slots:
            old = slot.material
            if old is None or not is_green_contact and old.name.removeprefix('全校 · ') not in allowed:
                continue
            style = (' · 缓岸' if kind == 'bank' else ' · 补草坡') if is_green_contact else ''
            new = continuous_ground_material(old, image, origin, dimensions,
                                             label=f'R17 · 校园土草过渡 {gate_fingerprint}{style}', field=own_field)
            new['r17_soft_surface_source'] = old.name
            slot.link = 'OBJECT'
            slot.material = new
            changed += 1
            if is_green_contact and tag not in typed:
                typed.append(tag)
        if len(obj.material_slots) != count:
            raise RuntimeError(f'Material slot indices changed for {obj.name}')
    return changed, typed


def apply(scene, progress=None):
    if progress is None:
        progress = lambda name: None
    eligible = active_scope()
    if not eligible:
        return {'passed': False, 'state': 'white_model_review_pending', 'applied': False}
    support_proof = current_contact()
    if support_proof is None:
        return {'passed': False, 'state': 'joined_saved_surface_vegetation_readback_pending', 'applied': False}
    existing = scene.collection.children.get(COLLECTION)
    current_audit = scene.get(AUDIT_PROP)
    if existing is not None and current_audit:
        return json.loads(current_audit)
    needed = (*BASE_GROUPS, OLD_TREES)
    absent = [name for name in needed if scene.collection.children.get(name) is None]
    if absent:
        return {'passed': False, 'state': 'expected_R09_display_groups_missing', 'absent': absent, 'applied': False}
    config = load(HERE / 'layout_controls.json')
    detail = detail_regions(scene, config)
    candidates = load(CONTACT / 'tree_candidates.json')
    contact_plan = load(CONTACT / '接地材料及脚点计划.json')
    authored_sources(scene, contact_plan)
    teaching_check(scene, contact_plan['teaching_base_feature'])
    progress('support_manifest_checked')
    ready, blocked, saved_env_sha256 = saved_cases(CONTACT)
    owned = [row for row in candidates['proposed'] if row.get('r17_contact_owner', row['nearest_building_part']) in eligible]
    allowed = [{**row, 'xy_z_m': ready[row['id']]['resolved_xyz_m']}
               for row in owned if row['id'] in ready and ready[row['id']]['state'] == VALID_ROOT and row['id'] not in blocked]
    if not allowed:
        return {'passed': False, 'state': 'no_eligible_supported_roots', 'applied': False}
    if existing is not None:
        raise RuntimeError('R17 garden collection exists without its installation record')
    points, ground_ready = saved_ground(CONTACT)
    digest = hashlib.sha256(','.join(sorted(eligible)).encode('ascii')).hexdigest()[:10]
    field_data = ground_field(eligible, digest)
    progress('shared_ground_field_created')
    root = add_group(scene.collection, COLLECTION)
    root['r17_source_frame'] = 'V01 local metres, EPSG:32649, EGM2008 project display'
    root['r17_source_environment_sha256'] = saved_env_sha256
    camera = scene.camera
    if camera is None:
        camera = bpy.data.objects.new('R17 · 通行视点参考', None)
        first = allowed[0]['xy_z_m']
        camera.location = (first[0], first[1], first[2] + 1.65)
        camera.empty_display_size = .12
        root.objects.link(camera)
    grouped = defaultdict(list)
    for r in allowed:
        grouped[r['district']].append(r)
    stem_count, roots, grass_count, heroes = 0, 0, 0, 0
    owner = np.asarray([False] + [p in eligible for p in points['part_ids']], dtype=bool)
    for region in config['focus_order']:
        rows = grouped[region]
        if not rows:
            continue
        label = config['regions'][region]['name']
        district = add_group(root, 'R17 · ' + label + ' · 园林')
        district['r17_region'] = region
        species = defaultdict(list)
        for i, row in enumerate(rows):
            if row['visual_band'] == 'hero' and region in detail:
                hero_tree(row, district, i)
                heroes += 1
            else:
                species[row['form']].append(row)
        for form, items in species.items():
            tree_batch(district, region, form, items, camera, 'adaptive' if region in detail else 'context')
            stem_count += 1
        progress(f'{region}_tree_instances')
        if region not in detail:
            continue
        for obj, sectors in root_batches(district, rows, ready):
            obj['r17_root_support_controls'] = json.dumps(sectors, ensure_ascii=False, separators=(',', ':'))
            roots += len(sectors)
        belongs = points['district'] == config['focus_order'].index(region)
        keep = np.flatnonzero(belongs & owner[points['part_owner']] & ground_ready)
        if keep.size:
            ground_batch(district, region, points, keep, camera, field=field_data[-1])
            grass_count += len(keep)
        progress(f'{region}_roots_and_grass')
    plan_by_id = {r['id']: r for r in allowed}
    replaced = {r['source_tree_id'] for r in allowed if r.get('source_tree_id')}
    # The confirmed open turf and hard-edge decisions belong to the nearest released building.
    for r in candidates['excluded_r09_proxies']:
        if r.get('nearest_building_part') in eligible:
            replaced.add(r['id'])
    old_hidden = original_tree_changes(scene, replaced)
    materials, typed = ground_material_apply(scene, field_data, digest, config, eligible, contact_plan['contact_owners'])
    progress('soft_ground_materials_installed')
    report = dict(passed=True, applied=True, state='installed_requires_saved_review', eligible_parts=sorted(eligible),
                  detailed_regions=sorted(detail.intersection(grouped)), candidate_count=len(plan_by_id),
                  tree_batches=stem_count, hero_trees=heroes, saved_root_fans=roots, ground_cover_candidates=grass_count,
                  modified_ground_material_slots=materials, replaced_original_proxies=old_hidden,
                  authored_soft_contact_materials=sorted(typed),
                  garden_contact_water_z_m=contact_plan['wet_bank_display_water_z_m'],
                  display_source_triage=dict(Counter(blocked[row['id']] for row in owned if row['id'] in blocked)),
                  layout_sha256=hash_file(CONTACT / 'tree_candidates.json'),
                  ground_mask_sha256=hash_file(PLAN / 'layout_fields.npz'),
                  excluded_ground_cover_candidates=int((~ground_ready).sum()),
                  saved_environment_sha256=saved_env_sha256)
    scene[AUDIT_PROP] = json.dumps(report, ensure_ascii=False)
    scene['r17_garden_view_object'] = camera.name
    return report


def set_view(scene, camera):
    if isinstance(camera, str):
        camera = scene.objects[camera]
    if camera.type == 'CAMERA':
        scene.camera = camera
    activate_tree_view(camera)
    scene['r17_garden_view_object'] = camera.name


def review(scene):
    group = scene.collection.children.get(COLLECTION)
    raw = scene.get(AUDIT_PROP)
    if not group or not raw:
        return {'passed': False, 'state': 'saved_garden_collection_missing'}
    expected = json.loads(raw)
    actual_tree_ids = []
    read_points = []
    stored_roots = []
    grass_controls = []
    grass_count, ground_batches, stem_count, hero_count = 0, 0, 0, 0
    for obj in group.all_objects:
        role = obj.get('r17_garden_role')
        if role == 'tree_point_instances':
            ids = list(obj.get('r17_tree_ids', ()))
            if len(ids) != len(obj.data.vertices):
                return {'passed': False, 'state': 'tree_ids_do_not_match_point_mesh', 'object': obj.name}
            actual_tree_ids.extend(ids)
            read_points.extend((key, obj.matrix_world @ v.co) for key, v in zip(ids, obj.data.vertices))
            stem_count += 1
        elif role == 'hero_tree_instance':
            actual_tree_ids.append(obj['r17_tree_id'])
            read_points.append((obj['r17_tree_id'], obj.matrix_world.translation))
            hero_count += 1
        elif role == 'ground_point_instances':
            grass_count += len(obj.data.vertices)
            ground_batches += 1
            for i in np.linspace(0, len(obj.data.vertices) - 1, min(len(obj.data.vertices), 28), dtype=int):
                p = obj.matrix_world @ obj.data.vertices[i].co
                grass_controls.append((obj.name, int(i), p + Vector((0., 0., .0048))))
        elif role == 'seated_wood_roots':
            for record in json.loads(obj['r17_root_support_controls']):
                n = record['tip_ring_vertices']
                start = record['tip_ring_start']
                centre = sum((obj.matrix_world @ obj.data.vertices[i].co for i in range(start, start + n)),
                             Vector((0.0, 0.0, 0.0))) / n
                stored_roots.append((record, centre))
    held = []
    grid = source_grid(scene)
    deps = bpy.context.evaluated_depsgraph_get()
    soft = set(load(HERE / 'layout_controls.json')['soft_terrain_codes'])
    max_error = 0.
    for key, (x, y, z) in read_points:
        hit = cast(x, y, z, grid, deps)
        state = classification(hit, soft, woody=True)
        dz = abs(z - hit['z_m']) if hit is not None else None
        if state != VALID_ROOT or dz is None or dz > .030:
            held.append({'id': key, 'state': state, 'dz_m': dz, 'hit': hit})
        elif dz > max_error:
            max_error = dz
    root_failures = []
    for r, centre in stored_roots:
        x, y, z = r['tip']
        hit = cast(x, y, z, grid, deps)
        state = classification(hit, soft, woody=True)
        actual_delta = (centre - Vector(r['centreline_end'])).length
        if state != VALID_ROOT or abs(z - hit['z_m']) > .030 or actual_delta > .017:
            root_failures.append({'id': r['tree'], 'tip': r['tip'], 'hit': hit, 'saved_ring_delta_m': actual_delta})
    grass_exceptions = []
    for name, index, (x, y, z) in grass_controls:
        hit = cast(x, y, z, grid, deps)
        root_state = classification(hit, soft)
        shore_low = bool(hit and hit.get('saved_surface_kind') == 'bank'
                         and hit['z_m'] < expected['garden_contact_water_z_m'] + .021)
        if root_state != VALID_ROOT or abs(z - hit['z_m']) > .030 or shore_low:
            grass_exceptions.append({'object': name, 'vertex': index, 'input_xyz_m': [x, y, z], 'hit': hit})
    hidden_sources = 0
    source = scene.collection.children.get(OLD_TREES)
    if source:
        if WHOLE_PROXY_KEY in source and source.hide_viewport and source.hide_render:
            hidden_sources = len(source.all_objects)
        else:
            hidden_sources = sum(1 for o in source.all_objects if RESET_KEY in o and o.hide_viewport and o.hide_render)
    valid = (len(actual_tree_ids) == len(set(actual_tree_ids)) == expected['candidate_count']
             and hero_count == expected['hero_trees'] and stem_count == expected['tree_batches']
             and grass_count == expected['ground_cover_candidates'] and hidden_sources == expected['replaced_original_proxies']
             and len(stored_roots) == expected['saved_root_fans'] and not held and not root_failures
             and not grass_exceptions)
    return dict(passed=valid, installed_trees=len(actual_tree_ids), tree_batches=stem_count, hero_trees=hero_count,
                ground_cover_candidates=grass_count, ground_batches=ground_batches, root_sectors=len(stored_roots),
                old_proxies_hidden=hidden_sources, maximum_root_height_error_m=round(max_error, 6),
                invalid_support=held, root_fan_support_exceptions=root_failures, grass_support_controls=len(grass_controls),
                grass_support_exceptions=grass_exceptions,
                white_model_released_parts=expected['eligible_parts'], dedicated_detail_regions=expected['detailed_regions'])

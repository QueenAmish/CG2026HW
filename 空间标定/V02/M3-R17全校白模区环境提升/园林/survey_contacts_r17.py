"""Independently read the published joined white-model surfaces and reseat candidate roots."""

from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUTPUT = HERE / '接地复筛'
PUBLISHED = ROOT / '预审/接合地表白模.blend'
TEACHING_DRY_ID = 'R17/BANK/000291/WEST/RESEATED_TIN'
EAST_DRY_ID = 'R17/EASTLAKE/DRY-EDGE-GROUNDCOVER'
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from survey_candidates import cast, classification, read, root_trials, saved_surface_kind, source_grid


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def teaching_check(scene, expected):
    if not expected:
        raise ValueError('Read the authored teaching-building edit record and rebuild the preliminary garden first.')
    path = ROOT / '预审/一教坡面与压边.json.gz'
    recorded = json.loads(gzip.decompress(path.read_bytes()).decode('utf-8-sig'))
    surface = next((o for o in scene.objects if o.get('feature_id') == expected and not o.hide_render), None)
    edge = next((o for o in scene.objects if o.get('component_id') == recorded['key'] and not o.hide_render), None)
    if surface is None or edge is None or saved_surface_kind(edge) not in {'hard', 'contact_hard'}:
        raise ValueError('Joined white-model file has not exposed both the revised teaching terrain and tagged pressure edge')
    v = np.empty(len(surface.data.vertices) * 3, dtype='f4')
    surface.data.vertices.foreach_get('co', v)
    m = np.asarray(surface.matrix_world, dtype=float)
    v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    edits = np.asarray(recorded['edits'], dtype=float)
    lo, hi = edits[:, 1:3].min(axis=0) - .002, edits[:, 1:3].max(axis=0) + .002
    v = v[np.all((v[:, :2] >= lo) & (v[:, :2] <= hi), axis=1)]
    by_xy = defaultdict(list)
    for x, y, z in v:
        by_xy[(round(x, 3), round(y, 3))].append(z)
    failures = []
    errors = []
    for i, x, y, before, z in edits:
        candidates = by_xy[(round(x, 3), round(y, 3))]
        error = min(abs(variant - z) for variant in candidates) if candidates else None
        if error is None or error > .003:
            failures.append({'index': int(i), 'xy_m': [x, y], 'expected_z_m': z, 'error_m': error})
        else:
            errors.append(error)
    if failures:
        raise ValueError(f'The teaching slope is unverified in the saved terrain: {failures[:3]}')
    return {'feature': expected, 'edge': recorded['key'], 'control_count': len(edits), 'max_error_m': max(errors)}


def authored_sources(scene, expected):
    surfaces = {str(o.get('component_id')): saved_surface_kind(o) for o in scene.objects
                if o.type == 'MESH' and not o.hide_render and saved_surface_kind(o)}
    missing = [key for key in expected['extra_components'] if key not in surfaces]
    if missing:
        raise ValueError(f'Joined white-model file is missing the authored road faces: {missing}')
    green = {k for k in expected['extra_components'] if surfaces[k] in {'soft', 'bank'}}
    if green != set(expected['expected_green_components']):
        raise ValueError('Soft patch roles in the joined file do not match the authored road package')
    bridge = [key for key, role in surfaces.items() if role == 'bridge']
    if not bridge:
        raise ValueError('Joined white-model file is missing the new West Lake bridge body')
    hidden = {}
    for part, ids in expected['omitted_legacy_surfaces'].items():
        found = [o for o in scene.objects if o.get('component_id') in ids
                 and str(o.get('part_id', part)).endswith(part)]
        if any(not o.hide_render for o in found):
            raise ValueError(f'Vegetation must read public support for {part}, but a retired slope object remains visible')
        hidden[part] = {'saved_hidden_matches': len(found), 'component_ids': ids}
    return {'extra': {k: surfaces[k] for k in expected['extra_components']},
            'bridge': sorted(bridge), 'retired_building_support': hidden}


def reclassify(hit, soft, seed, original_z, design_z, *, teaching_surface, water_z, woody=False, new=False):
    state = classification(hit, soft, woody=woody)
    if state != 'soil_candidate':
        return state, False
    key = hit['feature_id']
    kind = hit.get('saved_surface_kind')
    if kind == 'bank' and hit['z_m'] < water_z + .021:
        return 'waterline_clearance_too_low', False
    if seed == EAST_DRY_ID and hit['z_m'] < water_z + .044:
        return 'waterline_clearance_too_low', False
    matched = bool(seed and (seed == key or seed == TEACHING_DRY_ID and key == teaching_surface))
    if new and seed and seed != EAST_DRY_ID and not matched:
        return 'authored_target_surface_not_visible', False
    if matched and np.isfinite(design_z) and abs(hit['z_m'] - design_z) > .035:
        return 'edited_surface_does_not_match_design_probe', False
    shifted = abs(hit['z_m'] - original_z) > .03
    if shifted and not matched:
        return 'unexpected_source_height_delta', False
    return 'soil_candidate', shifted


def scan_trees(cast_here, soft, expected):
    trees = read(OUTPUT / 'tree_candidates.json')
    reports = []
    for row in trees['proposed']:
        x, y, z = row['xy_z_m']
        key = row.get('r17_contact_source') or ''
        design = row.get('r17_contact_design_top_z_m', np.nan)
        point = cast_here(x, y, z)
        state, shifted = reclassify(point, soft, key, z, design, woody=True,
                                     teaching_surface=expected['teaching_base_feature'],
                                     water_z=expected['wet_bank_display_water_z_m'])
        final = [x, y, float(point['z_m'])] if state == 'soil_candidate' else [x, y, z]
        record = {'id': row['id'], 'xyz_m': [x, y, z], 'resolved_xyz_m': final, 'state': state,
                  'visual_band': row['visual_band'], 'saved_surface': point,
                  'absolute_offset_m': round(abs(final[2] - z), 6), 'reseated_on_repair': shifted}
        if state == 'soil_candidate' and row['visual_band'] in {'hero', 'near'}:
            record['root_trials'] = root_trials({**row, 'xy_z_m': final}, cast_here, soft)
        reports.append(record)
    return reports


def scan_ground(cast_here, soft, expected):
    source = OUTPUT / 'ground_candidates.npz'
    with np.load(source, allow_pickle=False) as data:
        points = data['xyz']
        normals = data['normal']
        seeds = data['contact_seed']
        design = data['design_z_m']
        fresh = data['new_instance']
        planned = data['plan_eligible']
    state_counts = Counter()
    per_contact = defaultdict(Counter)
    approved = np.zeros(len(points), dtype=bool)
    held_examples = []
    for idx, p in enumerate(points):
        seed = str(seeds[idx])
        if not planned[idx]:
            state_counts['layout_exclusion'] += 1
            if seed:
                per_contact[seed]['layout_exclusion'] += 1
            continue
        x, y, display_z = map(float, p)
        z = display_z + .0048
        hit = cast_here(x, y, z)
        state, reseated = reclassify(hit, soft, seed, z, design[idx], new=bool(fresh[idx]),
                                      teaching_surface=expected['teaching_base_feature'],
                                      water_z=expected['wet_bank_display_water_z_m'])
        state_counts[state] += 1
        if seed:
            per_contact[seed][state] += 1
            per_contact[seed]['reseated_more_than_3cm'] += int(reseated)
        if state == 'soil_candidate':
            points[idx, 2] = hit['z_m'] - .0048
            normals[idx] = hit['normal_xyz']
            approved[idx] = True
        elif len(held_examples) < 64:
            held_examples.append({'candidate_index': idx, 'name': seed, 'expected_top_z_m':
                                  None if not np.isfinite(design[idx]) else float(design[idx]),
                                  'input_xyz_m': [x, y, z], 'support': hit, 'state': state})
    np.savez_compressed(OUTPUT / 'ground_surface_eligibility.npz', valid=approved, xyz=points, normal=normals,
                        input_sha256=digest(source))
    return {'total': len(points), 'summary': dict(state_counts),
            'contacts': {k: dict(v) for k, v in per_contact.items()}, 'examples': held_examples}


def main():
    loaded = Path(bpy.data.filepath).resolve()
    if not PUBLISHED.is_file() or digest(loaded) != digest(PUBLISHED):
        raise ValueError('Open the published 预审/接合地表白模.blend to perform the final garden contact reading.')
    expected = read(OUTPUT / '接地材料及脚点计划.json')
    if any(digest(ROOT / f) != h for f, h in expected['input_sha256'].items()):
        raise ValueError('The published planning sources have changed. Re-run plan_contacts_r17.py first.')
    scene = bpy.context.scene
    source = authored_sources(scene, expected)
    source['teaching'] = teaching_check(scene, expected['teaching_base_feature'])
    grid = source_grid(scene)
    deps = bpy.context.evaluated_depsgraph_get()
    soft = set(read(HERE / 'layout_controls.json')['soft_terrain_codes'])
    cast_here = lambda x, y, z: cast(x, y, z, grid, deps)
    trees = scan_trees(cast_here, soft, expected)
    surface_hash = digest(loaded)
    tree_result = dict(phase='R17_joined_saved_contact', file=loaded.name, sha256=surface_hash,
                       summary=dict(Counter(row['state'] for row in trees)), points=trees)
    write(OUTPUT / '保存环境试算.json', tree_result)
    grass = scan_ground(cast_here, soft, expected)
    write(OUTPUT / '地被保存环境复核.json', {'status': 'R17_joined_saved_contact', 'sha256': surface_hash, **grass})
    proof = dict(passed=True, scene=loaded.name, surface_sha256=surface_hash, input_plan_sha256=digest(OUTPUT / '接地材料及脚点计划.json'),
                 tree_result_sha256=digest(OUTPUT / '保存环境试算.json'), ground_result_sha256=digest(OUTPUT / 'ground_surface_eligibility.npz'),
                 sources=source, trees=tree_result['summary'], ground=grass['summary'], prepared_geometry_mutations=0)
    write(OUTPUT / '整合保存面复验.json', proof)
    print('R17 joined planting support:', proof['trees'], proof['ground'], flush=True)


if __name__ == '__main__':
    main()

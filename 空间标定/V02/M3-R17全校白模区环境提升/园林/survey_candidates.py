"""Read vegetation support from the separately extracted R09 environment in Blender."""

from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
BASE_GROUPS = ('连续地表与道路水体', '实景支持的石板与场地细部',
               '园东湖东岸 R03 · 精修接入', '亲新广场与样段接续')
REPAIR_GROUP = 'R17 · 道路与岸线白模补件'
EXTRA_ROLE = 'r17_extra_road_geometry'
CONTACT_HARD = {'hard', 'bank_stone', 'paving', 'wall_cap', 'stone', 'bridge', 'contact_hard'}
CONTACT_SOFT = {'soft', 'bank', 'soil', 'grass', 'verge', 'contact_soft'}
CONTACT_WATER = {'water', 'lake'}
DRY_MATERIAL_WORDS = ('草地', '草坡', '绿地', '地表', '草坪', 'grass', 'lawn', 'soil', 'ground', 'garden',
                      'terrain', 'earth', '透水', '过渡')
HARD_MATERIAL_WORDS = ('水面', '花岗岩', '石板', '车行道', '铺面', '铺地', '沥青', '混凝土',
                       '石砖', '压顶', 'paving', 'paver', 'stone', 'concrete', 'asphalt', 'water',
                       '墩', '基座', '石缝', '操场', '场部', '运动场', 'walk', 'road', 'tile')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def saved_surface_kind(obj):
    explicit = (obj.get('r17_extra_surface_kind') or obj.get('r17_contact_surface_kind')
                or obj.get('r17_garden_surface_kind') or obj.get('r17_bank_surface'))
    if explicit:
        return str(explicit).lower()
    key = str(obj.get('component_id') or obj.get('feature_id') or '')
    if key.startswith('CAMPUS/R17/BRIDGE/WESTLAKE/'):
        return 'bridge'
    return None


def collection_meshes(collection):
    if collection is None or collection.hide_render:
        return
    for mesh in collection.objects:
        if mesh.type == 'MESH' and not mesh.hide_render and mesh.data.polygons:
            yield mesh
    for child in collection.children:
        yield from collection_meshes(child)


def source_grid(scene, *, additional_collections=()):
    by_tile = defaultdict(list)
    original = {}
    groups = BASE_GROUPS + (REPAIR_GROUP,) if scene.collection.children.get(REPAIR_GROUP) else BASE_GROUPS
    groups += tuple(additional_collections)
    for group in groups:
        collection = scene.collection.children.get(group)
        if collection is None and group == BASE_GROUPS[0]:
            raise ValueError(f'Saved environment is missing {group}')
        for obj in collection_meshes(collection):
            original[obj] = group == BASE_GROUPS[0]
    for obj in scene.objects:
        if obj.type == 'MESH' and not obj.hide_render and saved_surface_kind(obj) and obj.data.polygons:
            original.setdefault(obj, False)
    inverse_down = Vector((0, 0, -1))
    for obj, is_base in original.items():
        corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
        x0, y0, z0 = (min(c[i] for c in corners) for i in range(3))
        x1, y1, z1 = (max(c[i] for c in corners) for i in range(3))
        kind = saved_surface_kind(obj)
        role = str(obj.get('environment_role', ''))
        key = (obj.get('component_id') or obj.get('feature_id') if kind else
               obj.get('feature_id') or obj.get('component_id')) or obj.name
        inverse = obj.matrix_world.inverted()
        direction = (inverse.to_3x3() @ inverse_down).normalized()
        row = (obj, inverse, direction, (x0, y0, z0, x1, y1, z1), str(key), role, is_base, kind)
        for x in range(math.floor(x0 / 12), math.floor(x1 / 12) + 1):
            for y in range(math.floor(y0 / 12), math.floor(y1 / 12) + 1):
                by_tile[(x, y)].append(row)
    return by_tile


def surface_priority(kind, material):
    if kind in CONTACT_HARD or kind in CONTACT_WATER:
        return 4
    if kind in CONTACT_SOFT:
        return 2
    if material and any(k in material.lower() for k in HARD_MATERIAL_WORDS):
        return 3
    return 1


def cast(x, y, z, grid, deps, *, above=2.9, below=None, surface_kind_for_face=None):
    best = None
    world = Vector((x, y, z + above))
    depth = 2.99 if below is None else below
    bound = 1.8 if below is None else below
    for obj, inverse, downward, bounds, key, role, is_base, kind in grid.get((math.floor(x / 12), math.floor(y / 12)), ()):
        x0, y0, z0, x1, y1, z1 = bounds
        if not (x0 - .005 <= x <= x1 + .005 and y0 - .005 <= y <= y1 + .005 and z - bound <= z1 and z0 <= z + above):
            continue
        found, local, normal, index = obj.ray_cast(inverse @ world, downward, distance=above + depth, depsgraph=deps)
        if not found or index < 0 or index >= len(obj.data.polygons):
            continue
        floor = (obj.matrix_world @ local).z
        actual_normal = (inverse.transposed().to_3x3() @ normal).normalized()
        up = actual_normal.z
        if up < .52 or (best and floor < best['z_m'] - .00012):
            continue
        mesh = obj.data
        attribute = mesh.attributes.get('source_surface_code')
        code = int(attribute.data[index].value) if attribute and attribute.domain == 'FACE' else None
        surface = mesh.polygons[index].material_index
        material = obj.material_slots[surface].material if surface < len(obj.material_slots) else None
        if obj.get('r17_bank_surface') == 'soil' and material:
            # The south transition tile also carries preserved paving faces in their original slots.
            original = material.get('r17_soft_surface_source', material.name).lower()
            if any(word in original for word in HARD_MATERIAL_WORDS):
                kind = 'paving'
        if surface_kind_for_face is not None:
            kind = surface_kind_for_face(obj, index, kind, material)
        priority = surface_priority(kind, material.name if material else None)
        if best and abs(floor - best['z_m']) <= .00012 and priority <= best['priority']:
            continue
        best = {'z_m': round(float(floor), 6), 'normal_z': round(float(up), 6), 'feature_id': key,
                'triangle_or_face': index, 'source_surface_code': code, 'environment_role': role,
                'material': material.name if material else None, 'baseline_triangle_layer': is_base,
                'saved_surface_kind': kind, 'normal_xyz': list(actual_normal), 'priority': priority}
    return best


def classification(hit, soft, *, woody=False):
    if hit is None:
        return 'no_visible_environment_surface'
    kind = hit.get('saved_surface_kind')
    if kind in CONTACT_HARD or kind in CONTACT_WATER:
        return 'blocked_by_saved_hard_surface'
    if kind == 'bank' and woody:
        return 'soft_shore_reserved_for_low_growth'
    if kind in CONTACT_SOFT:
        return 'soil_candidate'
    code = hit['source_surface_code']
    if code is not None:
        return 'soil_candidate' if code in soft else 'blocked_by_saved_hard_surface'
    if hit['baseline_triangle_layer'] and hit['material'] == '全校 · land' and 42 in soft:
        return 'soil_candidate'
    description = (hit['environment_role'] + ' ' + str(hit['material'])).lower()
    if any(word in description for word in HARD_MATERIAL_WORDS):
        return 'blocked_by_saved_hard_surface'
    if any(word in description for word in DRY_MATERIAL_WORDS):
        return 'soil_candidate'
    return 'unclassified_surface'


def root_trials(row, cast_here, soft):
    max_length = max(.3, min(2.12, row['diameter_m'] * (1.40 if 'fig' in row['form'] else .93)))
    old_heritage = row['candidate_origin'] == 'photo_site' and row['form'] == 'fig_buttressed'
    if old_heritage:
        max_length = min(3.48, row['diameter_m'] * 2.20)
    if row['form'].startswith('palm'):
        max_length = min(max_length, .32)
    x, y, z = row['xy_z_m']
    skew = (int.from_bytes(hashlib.sha256(row['id'].encode('utf-8')).digest()[:2], 'little') / 65536) * .6
    results = []
    for branch in range(8):
        reach = min(max_length, row.get('root_sector_allowance_m', [max_length] * 8)[branch])
        if reach < .11:
            continue
        bearing = branch * math.tau / 8 + skew
        d = (math.cos(bearing), math.sin(bearing))
        anchors = []
        before = z
        steps = (.14, .29, .46, .62, .76, .89, 1.0) if old_heritage else (.19, .38, .58, .79, 1.0)
        for fraction in steps:
            p = tuple(a + delta * reach * fraction for a, delta in zip((x, y), d))
            hit = cast_here(*p, z)
            if classification(hit, soft, woody=True) != 'soil_candidate' or abs(hit['z_m'] - before) > max(.15, reach * .20):
                break
            before = hit['z_m']
            anchors.append(dict(xy_z_m=[round(p[0], 4), round(p[1], 4), round(before, 5)],
                                source_surface_code=hit['source_surface_code'], feature_id=hit['feature_id']))
        if len(anchors) >= 3:
            results.append(dict(azimuth_deg=round(math.degrees(bearing) % 360, 2), anchors=anchors))
    return results


def run(file_path, output):
    choices = read(HERE / '布局草案/tree_candidates.json')
    config = read(HERE / 'layout_controls.json')
    soft = set(config['soft_terrain_codes'])
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    grid = source_grid(scene)

    def cast_here(x, y, z):
        return cast(x, y, z, grid, deps)

    audited = []
    for row in choices['proposed']:
        x, y, z = row['xy_z_m']
        hit = cast_here(x, y, z)
        status = classification(hit, soft, woody=True)
        tx = None if hit is None else abs(z - hit['z_m'])
        if status == 'soil_candidate' and tx > .03:
            status = 'soil_higher_or_lower_than_tin'
        result = {'id': row['id'], 'xyz_m': row['xy_z_m'], 'visual_band': row['visual_band'], 'state': status,
                  'saved_surface': hit, 'absolute_offset_m': None if tx is None else round(tx, 6)}
        if status == 'soil_candidate' and row['visual_band'] in ('hero', 'near'):
            result['root_trials'] = root_trials(row, cast_here, soft)
        audited.append(result)

    inherited_walk = 'SYSU-SC/B3A-01/legacy-walk'
    old_walk = next((obj for obj in scene.objects if obj.get('feature_id') == inherited_walk), None)
    if old_walk is None:
        raise ValueError(f'Independent approach geometry {inherited_walk} is missing')
    mesh = old_walk.data
    mesh.calc_loop_triangles()
    walk_triangles = []
    for triangle in mesh.loop_triangles:
        world_points = [old_walk.matrix_world @ mesh.vertices[i].co for i in triangle.vertices]
        xy = [[round(p.x, 6), round(p.y, 6)] for p in world_points]
        if (world_points[1] - world_points[0]).cross(world_points[2] - world_points[0]).z > 1e-7:
            walk_triangles.append(xy)

    with file_path.open('rb') as stream:
        base_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    result = dict(phase='saved_environment_evidence', file=file_path.name, sha256=base_hash,
                  summary=dict(Counter(a['state'] for a in audited)), points=audited,
                  independent_hard_elements=[dict(feature_id=inherited_walk, triangles_xy=walk_triangles)])
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    roots = sum(len(a.get('root_trials', [])) for a in audited)
    print('Garden source survey:', result['summary'], 'root sectors with actual support:', roots, flush=True)


if __name__ == '__main__':
    base = Path(bpy.data.filepath).resolve()
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    output = Path(args[0]).resolve() if args else HERE / '布局草案/保存环境试算.json'
    run(base, output)

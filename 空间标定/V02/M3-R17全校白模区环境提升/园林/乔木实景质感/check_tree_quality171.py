"""Append actual tree batches and per-view site objects without opening the campus mainfile."""

from collections import Counter
import gzip
import json
from pathlib import Path
import re
import shutil
import sys
import time

sys.dont_write_bytecode = True

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
ROOT = GARDEN.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(ROOT)]

from build_tree_quality171 import peak_memory
from metrics17 import mem
from preview_north_landmarks_r17 import CAMPUS_VIEW_WINDOWS, confine_preview
import sky17
import tree_quality171 as revision
from views17 import steps


BASE = ROOT / '实景精修/装配/南校园地表与景观.blend'
FALLBACK = ROOT / '装配/校园连续地表.blend'
EXTERIORS = ROOT / '实景精修/装配/实网格'
FRAMES = HERE / '同机位'
FINAL_FRAMES = HERE / '定稿同机位'
RESULT = HERE / '乔木保存版复验.json'
PART = re.compile(r'^(?:R17(?: 北湖)?)[ ·]+.* · (?:[a-z_]+ · )?\d+ 株(?:\.\d+)?$')
BASE_MAT = ('CAMPUS/TERRAIN/', 'CAMPUS/PAVE/', 'CAMPUS/OPEN/', 'SYSU-SC/B3A-01/', 'R03-CAMPUS/', 'CAMPUS/R17/EXTRA/')
WINDOWS = {
    'E07': (461., -149., 623., 12.),
    'E04': (461., -149., 623., 12.),
    'H06': (94., -148., 225., -54.),
    'H06_根颈': (109., -126., 175., -83.),
    'C01': (-94., -60., 6., 54.),
    'C01_枝下': (-94., -60., 6., 54.),
    'W01': (-456., -485., -318., -346.),
}
PAGES = {
    'E07': ('000295',), 'E04': ('000295',), 'H06': ('000001', '000091', '000139'),
    'H06_根颈': ('000091',), 'C01': ('000006', '000007', '000067'),
    'C01_枝下': ('000006', '000007', '000067'), 'W01': ('000218', '000267'),
}
CROPS = {
    'H06_根颈': {'eye': (137.6, -99.25, 21.92), 'aim': (141.49, -96.8, 20.81), 'lens': 46.},
    'C01_枝下': {'eye': (-47.9, -39.1, 18.99), 'aim': (-45.06, -33.4, 23.01), 'lens': 31.},
}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.use_global_undo = False
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    return scene


def pull_objects(scene, path, predicate, label):
    with bpy.data.libraries.load(str(path), link=False) as (catalog, local):
        names = [name for name in catalog.objects if predicate(name)]
        local.objects = names.copy()
    collection = bpy.data.collections.new(label)
    scene.collection.children.link(collection)
    linked = []
    for obj in local.objects:
        if obj is None:
            continue
        chain = [obj]
        while chain[-1].parent is not None:
            chain.append(chain[-1].parent)
        for parent in reversed(chain):
            if parent.name not in collection.objects:
                collection.objects.link(parent)
        linked.append(obj)
    return linked


def is_tree(name):
    return (bool(PART.fullmatch(name)) or name.startswith('R17 · 黑石屋') or name.startswith('R17 · 图书馆西')
            or '与地形相接的根' in name or name.startswith('R17 北湖 · tall_palm')
            or name.startswith('R17 北湖 · low_palm') or name.startswith('R17 北湖 · fan_palm'))


def garden_objects(scene, path):
    selected = pull_objects(scene, path, is_tree, '验收 · 乔木原实例')
    selected = [obj for obj in selected if obj.get('r17_garden_role') or obj.get('r17_north_role')]
    scene.view_layers[0].update()
    return selected


def layout_camera(scene, key):
    q = CROPS.get(key) or steps()[key]
    camera = bpy.data.cameras.new(key)
    camera.lens = q['lens']
    camera.clip_start = .03
    camera.clip_end = 350.
    obj = bpy.data.objects.new(key, camera)
    scene.collection.objects.link(obj)
    obj.location = q['eye']
    obj.rotation_euler = (Vector(q['aim']) - Vector(q['eye'])).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = obj
    return q


def overlaps(bounds, window):
    lo, hi = bounds
    return hi[0] > window[0] and hi[1] > window[1] and lo[0] < window[2] and lo[1] < window[3]


def actual_ground(scene, path, key):
    scope = WINDOWS[key]
    with gzip.open(ROOT / '工作/环境构件索引.json.gz', 'rt', encoding='utf-8') as file:
        indexed = json.load(file)
    names = {r['name'] for r in indexed if r['kind'] == 'MESH' and r['visible'] and
             r['id'].startswith(BASE_MAT) and overlaps(r['bounds'], scope)}
    current = (('园东湖', '写入R03东岸', 'R17 · 东湖', 'R17 E03', 'R17 E04') if key.startswith('E')
               else ('黑石屋', '红楼接地') if key.startswith('H')
               else ('园西湖', '西门下沉', '明晖园') if key.startswith('W') else ('政管',))
    selected = pull_objects(scene, path, lambda name: name in names or (
        any(part in name for part in current) and not is_tree(name) and name.split('.')[0] != '黑石屋'), '验收 · 签名地表')
    return [obj for obj in selected if obj.type == 'MESH' and not obj.get('r17_garden_role')]


def building_pages(scene, key):
    active = []
    for item in PAGES[key]:
        path = EXTERIORS / f'{item}.blend'
        if not path.is_file():
            path = ROOT / '装配/实网格' / path.name
        with bpy.data.libraries.load(str(path), link=True) as (catalog, linked):
            name = 'R17_Out_' + item
            if name not in catalog.collections:
                raise ValueError((path, name))
            linked.collections = [name]
        scene.collection.children.link(linked.collections[0])
        active.append(item)
    return active


def configure_light(scene, cloud):
    sky17.install(scene)
    with bpy.data.libraries.load(str(sky17.SKY), link=False) as (catalog, local):
        sun = next(name for name in catalog.objects if name.startswith('南校园 · 日照方位'))
        local.objects = [sun]
        local.worlds = [sky17.WNAME]
    sun_obj = local.objects[0]
    scene.collection.objects.link(sun_obj)
    scene.world = local.worlds[0]
    sky17.exposure(scene)
    sky17.look(scene, 0, cloud)
    return {'sun_energy': sun_obj.data.energy, 'cloud': cloud, 'exposure': scene.view_settings.exposure}


def render_config(scene, width, samples):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .060
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.transmission_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .625)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.use_persistent_data = False


def lod_counts(scene, eye):
    counts = Counter()
    for obj in scene.objects:
        if obj.hide_render or obj.get('r17_garden_role') != 'tree_point_instances':
            continue
        for row in range(len(obj.data.vertices)):
            point = obj.matrix_world @ obj.data.vertices[row].co
            a, b, c, d = CAMPUS_VIEW_WINDOWS[scene.camera.name]
            if not (a <= point.x <= c and b <= point.y <= d):
                continue
            if any(obj.data.attributes.get(tag) and obj.data.attributes[tag].data[row].value
                   for tag in ('r17_landmark_omit', 'r17_song_vegetation_omit')):
                continue
            bias = obj.data.attributes.get('plant_lod_bias')
            dist = (point - eye).length + (bias.data[row].value if bias else 0.)
            counts['near' if dist < 26. else 'middle' if dist < 83. else 'context'] += 1
    return dict(counts)


def ray_readback(scene):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    wood_dir = scene.camera.matrix_world.to_quaternion()
    span = scene.camera.data.sensor_width / scene.camera.data.lens
    aspect = scene.render.resolution_y / scene.render.resolution_x
    origin = scene.camera.matrix_world.translation
    cuts = []
    for u, v in ((.50, .36), (.52, .47), (.58, .57), (.73, .57), (.19, .43), (.82, .40)):
        direction = wood_dir @ Vector(((u - .5) * span, (v - .5) * span * aspect, -1.)).normalized()
        hit, pos, _, face, obj, _ = scene.ray_cast(depsgraph, origin, direction, distance=200.)
        if hit:
            cuts.append({'image_uv': [u, v], 'xyz': [round(n, 4) for n in pos],
                         'object': obj.name, 'face': face, 'roles': list(revision.roles(obj)),
                         'owner': obj.get('part_id') or obj.get('component_id') or obj.get('feature_id')})
    return cuts


def render_pair(path, key, width, samples, *, final=False):
    if min(mem()) < 3.5:
        raise MemoryError(('still has insufficient headroom', key, mem()))
    started = time.monotonic()
    scene = new_scene()
    garden_objects(scene, path)
    surfaces = actual_ground(scene, path, key)
    active = building_pages(scene, key)
    camera = layout_camera(scene, key)
    sky = configure_light(scene, .68 if key.endswith('枝下') else .139)
    render_config(scene, width, samples)
    CAMPUS_VIEW_WINDOWS[key] = WINDOWS[key]
    crop = confine_preview(scene, [key])
    visible_tiers = lod_counts(scene, scene.camera.location)
    receipt = {'base': str(path.relative_to(ROOT)), 'source_sha256': revision.bytes_hash(path),
               'eye': list(camera['eye']), 'aim': list(camera['aim']), 'lens': camera['lens'], 'sky': sky,
               'surface_obj_count': len(surfaces), 'exteriors': active, 'roi': WINDOWS[key], 'crop': crop,
               'visible_lod_inside_crop': visible_tiers, 'render': {'width': width, 'samples': samples}, 'frames': {}}
    print('R171_STILL', key, active, len(surfaces), visible_tiers, mem(), peak_memory(), flush=True)
    assert len(surfaces) > 0 and sum(visible_tiers.values()) > 0
    output = FINAL_FRAMES if final else FRAMES
    source_record = FRAMES / f'{key}.json'
    if final and source_record.is_file():
        first = json.loads(source_record.read_text(encoding='utf-8'))
        equal = all(receipt[field] == first[field] for field in ('source_sha256', 'eye', 'aim', 'lens', 'sky', 'exteriors', 'surface_obj_count'))
        candidate = FRAMES / f'{key}_改前.png'
        expected_settings = first.get('render', {'width': 640, 'samples': 8})
        if equal and expected_settings == receipt['render'] and revision.bytes_hash(candidate) == first['frames']['改前']['sha256']:
            shutil.copy2(candidate, output / candidate.name)
            receipt['frames']['改前'] = first['frames']['改前']
            receipt['exact_baseline_reused_from'] = str(source_record.relative_to(HERE))
    cuts = ('改后',) if receipt['frames'] else ('改前', '改后')
    receipt['baseline_rays'] = ray_readback(scene)
    for suffix in cuts:
        if suffix == '改后':
            result = revision.apply(scene)
            if not result['passed']:
                raise RuntimeError(result)
            receipt['binding_review'] = result
            receipt['revision_rays'] = ray_readback(scene)
        frame = output / f'{key}_{suffix}.png'
        scene.render.filepath = str(frame)
        bpy.ops.render.render(write_still=True)
        receipt['frames'][suffix] = {'name': frame.name, 'sha256': revision.bytes_hash(frame)}
    receipt.update(memory=peak_memory(), seconds=round(time.monotonic() - started, 2))
    write(output / f'{key}.json', receipt)
    print('R171_STILL_DONE', key, receipt['seconds'], receipt['memory'], flush=True)


def bank_review():
    vertices, leaves, clips = 0, 0, 0
    materials = Counter()
    source_images = {im.name: im for im in bpy.data.images if im.source == 'FILE' and im.users}
    cross_sections = Counter()
    open_edges = 0
    flat_faces = Counter()
    for mesh in bpy.data.meshes:
        if mesh.name.startswith(revision.PREFIX):
            vertices += len(mesh.vertices)
            leaves += int(mesh.get('r171_leaf_count', 0))
            if mesh.polygons:
                flat_faces['leaf_and_twig' if mesh.get('r171_leaf_count') else 'wood'] += sum(
                    poly.area < 1.e-12 for poly in mesh.polygons)
            if mesh.get('r171_leaf_count'):
                pairs = Counter(tuple(sorted(edge)) for poly in mesh.polygons for edge in poly.edge_keys)
                open_edges += sum(count != 2 for count in pairs.values())
                cross_sections[int(mesh['r171_closed_sections'])] += mesh['r171_leaf_count']
                if not mesh.attributes.get('leaf_sheet_162') or not mesh.attributes.get('r171_leaf_age'):
                    clips += 1
                elif not mesh.attributes.get('leaf_tone'):
                    clips += 1
    for mat in bpy.data.materials:
        if not mat.name.startswith(revision.PREFIX):
            continue
        for node in mat.node_tree.nodes:
            if node.bl_idname in ('ShaderNodeBsdfTranslucent', 'ShaderNodeEmission', 'ShaderNodeBsdfTransparent'):
                materials[node.bl_idname] += 1
        assert mat.node_tree.nodes
    return {'vertices': vertices, 'authored_closed_leaves': leaves, 'deficient_leaf_attributes': clips,
            'blade_cross_sections': dict(sorted(cross_sections.items())), 'open_leaf_and_twig_edges': open_edges,
            'negligible_faces_under_1e_12m2': dict(flat_faces),
            'shaders': dict(materials), 'images': len(source_images),
            'unpacked_scans': sorted(im.name for im in source_images.values() if not im.packed_file)}


def verify(path):
    if min(mem()) < 3.5:
        raise MemoryError(('verification has insufficient headroom', mem()))
    scene = new_scene()
    selected = garden_objects(scene, path)
    layout_camera(scene, 'E07')
    shape = Counter((o.get('r17_garden_role', '') + '/' + o.get('r17_north_role', '')) for o in selected)
    first = revision.apply(scene)
    print('R171_APPLY', first, peak_memory(), flush=True)
    assert first['passed'], first
    again = revision.apply(scene)
    assert again['passed'] and again['reused'], again
    fixture = HERE / '乔木装配保存回读.blend'
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(fixture), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(fixture), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    result = revision.review(scene)
    native_links = sum(len(lib.users_id) for lib in bpy.data.libraries)
    bank = bank_review()
    assert result['passed'] and native_links == 0 and not bank['deficient_leaf_attributes'] and not bank['unpacked_scans'], result
    assert bank['shaders'].get('ShaderNodeBsdfTranslucent', 0) > 0 and not bank['shaders'].get('ShaderNodeEmission', 0)
    rollback = revision.revert(scene, sources=(path, revision.SOURCE, revision.R3))
    assert rollback['passed'] and rollback['restored_objects'] == sum(first['objects'].values()), rollback
    scene = new_scene()
    with bpy.data.libraries.load(str(fixture), link=True) as (catalog, local):
        assert '验收 · 乔木原实例' in catalog.collections
        local.collections = ['验收 · 乔木原实例']
    scene.collection.children.link(local.collections[0])
    scene.view_layers[0].update()
    linked = revision.review(scene)
    assert linked['passed'] and linked['review_scope'] == 'linked object scope' and linked['tree_anchors'] == first['tree_anchors'], linked
    assert bank['open_leaf_and_twig_edges'] == 0, bank
    record = {'passed': True, 'source': str(path.relative_to(ROOT)), 'original_sha256': revision.bytes_hash(path),
              'selected_roles': dict(shape), 'apply': first, 'second_apply_idempotent': True, 'reopen': result,
              'no_external_dependencies': native_links == 0, 'prototype_review': bank,
              'script_disabled_reopen': True, 'rollback_after_orphan_purge_and_reopen': rollback,
              'linked_presentation_review': linked,
              'fixture': fixture.name, 'fixture_sha256': revision.bytes_hash(fixture), 'memory': peak_memory()}
    write(RESULT, record)
    print('R171_REOPEN', result, bank, rollback, record['memory'], flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['verify']
    path = BASE if BASE.is_file() else FALLBACK
    if args[0] == 'verify':
        verify(path)
    else:
        width, samples = int(args[1]), int(args[2])
        final = args[0] == 'final'
        (FINAL_FRAMES if final else FRAMES).mkdir(exist_ok=True)
        for key in args[3:]:
            render_pair(path, key, width, samples, final=final)


if __name__ == '__main__':
    main()

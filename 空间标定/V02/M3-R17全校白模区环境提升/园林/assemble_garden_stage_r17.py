"""Save a portable R17 garden and road copy after the released road base is available."""

import argparse
import ctypes
from collections import Counter
import faulthandler
import hashlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = ROOT / '道路/接合路网材质.blend'
SOURCE_SHA = 'b2256de58dc2d28a06a0f5f681720b0882bcacfa6f36c5c300dba535e2f5ca04'
OUTPUT = HERE / '全校园林环境.blend'
WORK = HERE / '接地复筛'
sys.path.insert(0, str(HERE))
from garden17 import apply, review, set_view


def digest(file):
    with file.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def memory():
    if os.name != 'nt':
        return {}

    class ProcessMemory(ctypes.Structure):
        _fields_ = [('size', ctypes.c_uint32), ('faults', ctypes.c_uint32)] + [
            (name, ctypes.c_size_t) for name in ('peak_rss', 'rss', 'peak_paged', 'paged', 'peak_nonpaged', 'nonpaged',
                                               'pagefile', 'peak_pagefile', 'private')]

    try:
        counters = ProcessMemory()
        counters.size = ctypes.sizeof(counters)
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = ctypes.windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = (ctypes.c_void_p, ctypes.POINTER(ProcessMemory), ctypes.c_uint32)
        if psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.size):
            return {key + '_MiB': round(getattr(counters, key) / 2 ** 20, 1)
                    for key in ('rss', 'peak_rss', 'private', 'peak_pagefile')}
    except (AttributeError, OSError):
        return {}
    return {}


def cameras(scene, preferred):
    table = json.loads((WORK / '园林人眼相机.json').read_text(encoding='utf-8'))
    group = bpy.data.collections.new('R17 · 园林人眼检查')
    scene.collection.children.link(group)
    options = {}
    for identifier, view in sorted(table.items()):
        data = bpy.data.cameras.new('R17 园林 · ' + identifier + ' · ' + view['name'])
        data.lens = view['lens']
        data.clip_start = .045
        data.clip_end = 2500.
        obj = bpy.data.objects.new(data.name, data)
        obj.location = view['eye']
        obj.rotation_euler = (Vector(view['aim']) - obj.location).to_track_quat('-Z', 'Y').to_euler()
        obj['r17_view_id'] = identifier
        obj['r17_garden_region'] = view['group']
        obj['r17_eye_reference'] = view['source']
        obj['r17_eye_default_for_region'] = view['default']
        group.objects.link(obj)
        options[identifier] = obj
    if preferred not in options:
        raise ValueError(f'Unknown approved garden viewpoint {preferred}')
    set_view(scene, options[preferred])
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type != 'VIEW_3D':
                    continue
                space.region_3d.view_perspective = 'CAMERA'
                space.clip_end = 2900.0
                space.shading.color_type = 'MATERIAL'
    return list(options)


def pack_textures():
    answer = []
    for image in bpy.data.images:
        if image.source not in ('FILE', 'GENERATED') or not image.users:
            continue
        if not image.packed_file:
            image.pack()
        if not image.packed_file:
            raise ValueError(f'Rendering texture is not portable: {image.name}')
        answer.append(image.name)
    return answer


def geometry_budget(scene):
    group = scene.collection.children.get('R17 · 全校园林')
    by_role = Counter()
    for obj in group.all_objects:
        role = str(obj.get('r17_garden_role', ''))
        if obj.type == 'MESH' and role:
            by_role[role] += len(obj.data.vertices)
    prototypes = [mesh for mesh in bpy.data.meshes if mesh.users and mesh.name.startswith(('R17', '草叶'))]
    return {'point_or_root_vertices_by_role': dict(by_role), 'unique_garden_meshes': len(prototypes),
            'unique_garden_mesh_vertices': sum(len(mesh.vertices) for mesh in prototypes),
            'unique_garden_mesh_faces': sum(len(mesh.polygons) for mesh in prototypes),
            'native_camera_groups': sum(g.get('r17_lod_source') == 'native_active_camera' for g in bpy.data.node_groups)}


def main(preferred, active_regions):
    loaded = Path(bpy.data.filepath).resolve()
    if loaded != SOURCE.resolve() or not SOURCE.is_file():
        raise ValueError('Open the agreed 道路/接合路网材质.blend from the Blender command line.')
    start = perf_counter()
    def phase(name):
        print(f'R17 assembly {name}: {round(perf_counter() - start, 1)} s, {memory()}', flush=True)

    input_signature = digest(SOURCE)
    if input_signature != SOURCE_SHA:
        raise ValueError('The road material base differs from the approved SHA-256.')
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    scene.name = '中山大学广州校区南校园 · R17 园林与道路环境'
    if active_regions:
        scene['r17_active_regions'] = active_regions
    initial = memory()
    phase('source_open')
    view_ids = cameras(scene, preferred)
    phase('eye_cameras_installed')
    bpy.context.view_layer.update()
    phase('before_garden')
    planted = apply(scene, progress=phase)
    if not planted.get('applied') or not planted.get('passed'):
        raise ValueError(f'Garden staging refused: {planted}')
    textures = pack_textures()
    phase('textures_packed')
    scene['r17_road_environment_source_sha256'] = input_signature
    scene['r17_garden_preview_ids_json'] = json.dumps(view_ids, ensure_ascii=False)
    bpy.context.view_layer.update()
    phase('dependency_graph_evaluated')
    mesh_budget = geometry_budget(scene)
    active = memory()
    staged = OUTPUT.with_name('全校园林环境_暂存.blend')
    bpy.context.preferences.filepaths.save_version = 0
    phase('before_save')
    bpy.ops.wm.save_as_mainfile(filepath=str(staged), compress=True, relative_remap=True)
    phase('saved')
    bpy.ops.wm.open_mainfile(filepath=str(staged), load_ui=False, use_scripts=False)
    phase('reopened')
    reopened_scene = bpy.context.scene
    reread = review(reopened_scene)
    if not reread.get('passed'):
        file = WORK / '全校园林环境保存回读.json'
        file.write_text(json.dumps(reread, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        raise ValueError('The staged garden has an unresolved saved-mesh reading. Original road file is intact.')
    for image in bpy.data.images:
        if image.source in ('FILE', 'GENERATED') and image.users and not image.packed_file:
            raise ValueError(f'Saved file has an unpacked image {image.name}')
    if bpy.data.libraries:
        raise ValueError('Portable environment unexpectedly contains external Blender libraries.')
    if input_signature != digest(SOURCE):
        raise ValueError('The source road file changed during staging.')
    after = memory()
    final_sha = digest(staged)
    os.replace(staged, OUTPUT)
    result = dict(passed=True, size_bytes=OUTPUT.stat().st_size, environment=OUTPUT.name, sha256=final_sha,
                  road_source_sha256=input_signature, planted=planted, saved_review=reread, textures_packed=len(textures),
                  current_eye_view=reopened_scene.camera.name, selectable_eye_views=view_ids,
                  unique_geometry=mesh_budget, process_memory={'start': initial, 'assembled': active, 'reopened': after},
                  duration_s=round(perf_counter() - start, 1), external_libraries=0, reopened_with_use_scripts_false=True)
    (WORK / '全校园林环境保存回读.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('R17 garden stage installed and reopened:', result['sha256'], result['size_bytes'], mesh_budget, result['process_memory'], flush=True)


if __name__ == '__main__':
    faulthandler.enable()
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--view', default='L05')
    cli.add_argument('--active-region', action='append', default=[])
    args = cli.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    main(args.view, args.active_region)

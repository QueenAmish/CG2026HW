"""Small CPU-only same-view geometry checks from the recorded local world meshes."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_song_doors17 import RECTANGLES, ROOT, overlap
sys.path.insert(0, str(ROOT / '道路/松园湖接回'))
from songyuan17 import canonical


VIEWS = {
    '278_south': ((391.5, 297.9, 15.19), (384.5, 302.3, 13.78), 31.),
    '277_east': ((476.30, 444.62, 10.43), (470.60, 447.02, 8.94), 32.),
    '277_west': ((372.2, 457.30, 10.55), (376.2, 455.40, 8.77), 34.),
    '274_south': ((355.62, 366.48, 11.09), (353.80, 369.84, 9.75), 37.),
}


def make_palette():
    values = {'gray_ground': (.46, .457, .443), 'soil_fade': (.31, .322, .303),
              'wall': (.59, .58, .557), 'stone': (.69, .67, .63), 'glazing': (.249, .274, .279)}
    result = {}
    for name, rgb in values.items():
        material = bpy.data.materials.new(name)
        tree = material.node_tree
        if tree is None:
            material.use_nodes = True
            tree = material.node_tree
        glass = tree.nodes.get('Principled BSDF')
        glass.inputs['Base Color'].default_value = (*rgb, 1.)
        glass.inputs['Roughness'].default_value = .84
        result[name] = material
    return result


def classification(name, site):
    label = (name or '').lower()
    if site:
        if any(x in label for x in ('步行硬地', '铺面', '沥青', 'pav', 'road', 'stone', '混凝土', '石板')):
            return 'gray_ground'
        return 'soil_fade'
    if 'glass' in label or 'glazed' in label or '玻璃' in label:
        return 'glazing'
    if any(x in label for x in ('石', 'granite', 'stone', 'tread', 'step', 'plinth')):
        return 'stone'
    return 'wall'


def make_shape(scene, name, cells, materials, palette, smooth=False):
    xyz, ids = np.unique(np.round(cells.reshape(-1, 3), 5), axis=0, return_inverse=True)
    data = bpy.data.meshes.new(name)
    data.from_pydata(xyz.tolist(), [], ids.reshape(-1, 3).tolist())
    order = sorted(set(materials))
    for n in order:
        data.materials.append(palette[n])
    indexes = {label: i for i, label in enumerate(order)}
    data.polygons.foreach_set('material_index', np.asarray([indexes[n] for n in materials], dtype=np.int32))
    if smooth:
        data.polygons.foreach_set('use_smooth', np.ones(len(cells), dtype=bool))
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


def setup(scene):
    sky = bpy.data.worlds.new('门阶中性白模日光')
    sky.use_nodes = True
    sky.node_tree.nodes.get('Background').inputs['Color'].default_value = (.68, .74, .79, 1.)
    sky.node_tree.nodes.get('Background').inputs['Strength'].default_value = .62
    scene.world = sky
    light = bpy.data.lights.new('斜照几何坡段', 'SUN')
    light.energy = 2.07
    light.angle = .12
    lamp = bpy.data.objects.new(light.name, light)
    lamp.rotation_euler = Vector((.545, .57, -.62)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(lamp)
    lens = bpy.data.cameras.new('同位门阶')
    camera = bpy.data.objects.new(lens.name, lens)
    lens.clip_start, lens.clip_end = .05, 66.
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 9
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    scene.render.resolution_x, scene.render.resolution_y = (700, 448)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.view_settings.view_transform = 'AgX'
    return camera


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    camera = setup(scene)
    palette = make_palette()
    catalogue = json.loads((HERE / '实际接地及门阶抽取.json').read_text(encoding='utf-8'))['objects']
    output = HERE / '同机位白模'
    output.mkdir(exist_ok=True)
    receipt = output / '机位与来源.json'
    journal = json.loads(receipt.read_text(encoding='utf-8')) if receipt.is_file() else {}
    selected_views = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(VIEWS)
    with (np.load(HERE / '实际接地及门阶抽取.npz') as saved,
          np.load(HERE / '门阶接合候选.npz') as candidate):
        public = []
        for token,prefix,details in (('m000', 'entrances', catalogue[0]), ('m001', 'west_road_edge', catalogue[1])):
            base = saved[token]
            indexes = {q.tobytes(): i for i,q in enumerate(canonical(base))}
            parent_face = [indexes[q.tobytes()] for q in candidate[prefix + '_keys']]
            new_mats = saved[token + '_material'][parent_face][candidate[prefix + '_parent']]
            keep = np.ones(len(base), dtype=bool)
            keep[parent_face] = False
            public.append(([(base, saved[token + '_material']),
                           (np.concatenate((base[keep], candidate[prefix + '_faces'])),
                            np.concatenate((saved[token + '_material'][keep], new_mats)))], details['materials']))
        for key in selected_views:
            eye, aim, lens = VIEWS[key]
            camera.location = eye
            camera.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
            camera.data.lens = lens
            scope = RECTANGLES[key]
            building = []
            for row in catalogue:
                if row['group'] == 'public' or row['hide_render'] or key not in row['windows']:
                    continue
                arr = saved[row['token']]
                keep_building = overlap(arr.min(axis=1), arr.max(axis=1), scope)
                if not keep_building.any():
                    continue
                modes = saved[row['token'] + '_material'][keep_building]
                applied = [classification(row['materials'][i], False) for i in modes]
                building.append(make_shape(scene, row['object'], arr[keep_building], applied, palette))
            for number, label in enumerate(('原地表', '局部接合完成')):
                surfaces = []
                for options, materials in public:
                    locations, face_slots = options[number]
                    selected = overlap(locations.min(1), locations.max(1), scope)
                    if selected.any():
                        choices = [classification(materials[i], True) for i in face_slots[selected]]
                        surfaces.append(make_shape(scene, label + ' · ' + key, locations[selected], choices, palette, smooth=True))
                leaf = f'{key}_{label}.png'
                scene.render.filepath = str(output / leaf)
                bpy.ops.render.render(write_still=True)
                journal[leaf] = dict(eye=list(eye), facing=list(aim), focal_mm=lens, ground_revision=number)
                for surface in surfaces:
                    data = surface.data
                    bpy.data.objects.remove(surface, do_unlink=True)
                    bpy.data.meshes.remove(data)
            for obj in building:
                data = obj.data
                bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.meshes.remove(data)
    receipt.write_text(json.dumps(journal, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()

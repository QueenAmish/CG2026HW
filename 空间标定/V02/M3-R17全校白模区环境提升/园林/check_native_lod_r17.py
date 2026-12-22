"""Save an isolated tree batch and verify native camera switching after reopening."""

import json
from pathlib import Path
import sys
import tempfile

import bpy


HERE = Path(__file__).resolve().parent
OUT = HERE / '接地复筛'
sys.path.insert(0, str(HERE))
from garden_instances_r17 import tree_batch


def camera(scene, x, name):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    obj.location = (x, 0., 1.65)
    scene.collection.objects.link(obj)
    return obj


def readback():
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    layers = []
    for entry in deps.object_instances:
        obj = entry.instance_object
        if not entry.is_instance or not obj or not obj.name.endswith('干枝木质'):
            continue
        if not obj.name.startswith('R17 · open_canopy · '):
            continue
        layers.append((round(entry.matrix_world.translation.x), obj.name.split(' · ')[2]))
    return sorted(layers)


def main():
    scene = bpy.context.scene
    scene['scope'] = '独立的原生相机层次复核'
    home = camera(scene, 0., '东侧入口测试相机')
    camera(scene, 120., '西侧入口测试相机')
    scene.camera = home
    group = bpy.data.collections.new('相机切换与树型层次')
    scene.collection.children.link(group)
    rows = [dict(id=f'lod-native-{i}', xy_z_m=(x, 0., 0.), height_m=10., crown_radius_m=3.8,
                 crown_offset_xy_m=(.08, .08), crown_sector_scales=[1.] * 12, original_rotation_rad=0.)
            for i, x in enumerate((13., 62., 116.))]
    batch = tree_batch(group, '独立复核', 'open_canopy', rows, home, 'adaptive')
    assert batch.modifiers[0].node_group['r17_lod_source'] == 'native_active_camera'
    OUT.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix='.blend', prefix='原生相机临时_', dir=OUT, delete=False) as f:
        file = Path(f.name)
    try:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(file), compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        a = readback()
        scene.camera = scene.objects['西侧入口测试相机']
        b = readback()
        assert a == [(13, 'near'), (62, 'middle'), (116, 'context')], a
        assert b == [(13, 'context'), (62, 'middle'), (116, 'near')], b
        result = {'passed': True, 'opened_with_use_scripts_false': True, 'geometry_nodes_camera': 'Active Camera',
                  'default_camera': a, 'switched_camera': b, 'external_libraries': len(bpy.data.libraries)}
        (OUT / '原生相机LOD回读.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(result, flush=True)
    finally:
        if file.resolve().parent == OUT.resolve():
            file.unlink()


if __name__ == '__main__':
    main()

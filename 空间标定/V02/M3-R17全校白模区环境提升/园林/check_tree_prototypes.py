"""Evaluate the prototype library in a small empty Blender scene."""

from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tree_forms_r17 import BARK_UV, HABITS, prototype
from garden_instances_r17 import activate_tree_view, tree_batch
from garden_ground_r17 import PALETTES, continuous_ground_material, ground_batch, ground_plant, packed_ground_fields
from garden17 import apply, active_scope
from ecology_r17 import habitat


def check_adaptive(scene):
    district = bpy.data.collections.new('R17 · 视点校样')
    scene.collection.children.link(district)
    watch = bpy.data.objects.new('R17 · 视点试验', None)
    watch.location = (200.0, 0.0, 1.65)
    district.objects.link(watch)
    records = [dict(id=f'Adaptive-{i:02d}', xy_z_m=[x, 0., 0.], height_m=10., crown_radius_m=4.,
                    crown_offset_xy_m=[.13, -.12], crown_sector_scales=[1.] * 12, original_rotation_rad=0.)
               for i, x in enumerate((213., 252., 323.))]
    tree_batch(district, '样板', 'open_canopy', records, watch, 'adaptive')

    def tiers():
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        readback = []
        for instance in graph.object_instances:
            if not instance.is_instance or not instance.instance_object:
                continue
            obj = instance.instance_object
            if not obj.name.startswith('R17 · open_canopy · ') or not obj.name.endswith('干枝木质'):
                continue
            x = instance.matrix_world.translation.x
            if x > 199.:
                readback.append((round(x), obj.name.split(' · ')[2]))
        return sorted(readback)

    first = tiers()
    assert first == [(213, 'near'), (252, 'middle'), (323, 'context')], first
    watch.location.x = 316.0
    activate_tree_view(watch)
    second = tiers()
    assert second == [(213, 'context'), (252, 'middle'), (323, 'near')], second
    return dict(view_x_200=first, view_x_316=second)


def check_ground(scene):
    for kind in PALETTES:
        for j in range(4):
            mesh = ground_plant(kind, j)
            assert len(mesh.polygons) >= 72 and len(mesh.materials) == 2 and mesh.attributes.get('leaf_tone'), kind
    box = bpy.data.collections.new('R17 · 近地校样')
    scene.collection.children.link(box)
    eye = bpy.data.objects.new('R17 · 近地回读视点', None)
    eye.location = (170., 16., 1.7)
    box.objects.link(eye)
    xyz = np.array(((172., 16., .0), (174., 16., .0), (225., 16., .0)), dtype=np.float32)
    data = dict(xyz=xyz, scale=np.array([[1., 1.]] * 3, dtype=np.float32), asset=np.array([0, 8, 20]),
                rotation_z=np.array([0.0, 0.6, 1.0], dtype=np.float32))
    batch = ground_batch(box, '近地试验', data, np.array([0, 1, 2]), eye)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    traces = []
    for entry in graph.object_instances:
        if entry.is_instance and entry.parent and entry.parent.name == batch.name:
            traces.append(round(entry.matrix_world.translation.x))
    assert sorted(traces) == [172, 174], traces
    img = packed_ground_fields(label='R17 · 独立土草原型字段')
    source = bpy.data.materials.new('R17 · 独立原型地面基色')
    material = continuous_ground_material(source, img, (0, 0), (1700, 1300), label='R17 · 独立原型')
    nested = next(n.node_tree for n in material.node_tree.nodes if n.type == 'GROUP')
    assert img.packed_file and len(nested.nodes) >= 42
    field = habitat(img, (0., 0.), (1700., 1300.), '独立核验')
    data['normal'] = np.array([[.17, .0, .9854]] * 3, dtype=np.float32)
    layered = ground_batch(box, '密茬试验', data, np.array([0, 1, 2]), eye, field=field)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    layered_points = [round(entry.matrix_world.translation.x) for entry in graph.object_instances
                      if entry.is_instance and entry.parent and entry.parent.name == layered.name]
    assert sorted(layered_points) == [172, 172, 174, 174], layered_points
    return dict(lod_active_points=len(traces), asset_forms=list(PALETTES), texture_shape=list(img.size),
                packed_ground_texture=bool(img.packed_file), material_nodes=len(nested.nodes),
                dense_and_base_instances=len(layered_points), installed_soil_cc0_maps=True)


def main():
    scene = bpy.context.scene
    outputs = []
    root = bpy.data.collections.new('R17 · 原型校样')
    scene.collection.children.link(root)
    tiers = ('near', 'middle', 'context')
    for n, form in enumerate(HABITS):
        for j, tier in enumerate(tiers):
            collection = prototype(form, tier, 0)
            sample = bpy.data.objects.new(collection.name + ' · 实例', None)
            sample.instance_type = 'COLLECTION'
            sample.instance_collection = collection
            sample.location = (j * 17.5, n * 18.5, 0)
            sample.empty_display_size = .2
            root.objects.link(sample)
            wood = next(obj.data for obj in collection.objects if obj.name.endswith('干枝木质'))
            face_count = len(wood.polygons)
            assert face_count > 200, (form, tier, face_count)
            assert wood.uv_layers.get(BARK_UV), (form, tier, 'missing bark UV')
            assert min(v.co.z for v in wood.vertices) < 0, (form, tier, 'unsupported stem origin')
            outputs.append(dict(form=form, tier=tier, children=len(collection.objects), body_faces=face_count,
                                materials=[m.name for m in wood.materials]))
    if not active_scope():
        check = apply(scene)
        assert check.get('state') == 'white_model_review_pending' and check['applied'] is False
    lod = check_adaptive(scene)
    ground = check_ground(scene)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    counts = Counter()
    for instance in graph.object_instances:
        if instance.is_instance and instance.instance_object:
            obj = instance.instance_object
            if obj.type == 'MESH' and obj.name.startswith('R17'):
                counts['evaluated_mesh_instances'] += 1
                if '叶枝 ' in obj.name or '冠簇 ' in obj.name:
                    counts['evaluated_leaf_shoot_instances'] += 1
                elif any(s in obj.name for s in ('干枝木质', '羽片', '低面实体叶枝')):
                    counts['evaluated_tree_components'] += 1
                else:
                    counts['evaluated_ground_instances'] += 1
    assert len(outputs) == 27 and counts['evaluated_mesh_instances'] >= 27, counts
    out_dir = HERE / '原型'
    out_dir.mkdir(exist_ok=True)
    output = dict(passed=True, temporary_scene=True, prototype_count=len(outputs), counts=dict(counts), lod=lod,
                  ground=ground, variants=outputs,
                  version=bpy.app.version_string)
    (out_dir / '样树原型复核.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if '--save-prototypes' in sys.argv:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / '样树原型.blend'), compress=True)
    print('R17 TREE PROTOTYPES', outputs[0], dict(counts), flush=True)


if __name__ == '__main__':
    main()

"""Count the actual editable mesh budget without loading either campus scene."""

from collections import Counter
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
OUT = HERE / '北湖标志群落'
sys.path.insert(0, str(HERE))
from north_landmarks_r17 import MODEL_LIMIT, low_beds, palm_batches


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    camera_data = bpy.data.cameras.new('北湖孤立原型检查机位')
    camera = bpy.data.objects.new(camera_data.name, camera_data)
    camera.location = (0., -8., 1.65)
    scene.collection.objects.link(camera)
    scene.camera = camera
    root = bpy.data.collections.new('北湖原型预算检查')
    scene.collection.children.link(root)
    at = [('tall_palm', 16., 4.72), ('low_palm', 2.48, 1.72), ('fan_palm', 3.44, 1.76)]
    trees = [dict(role=kind, id=kind, height_m=h, radii_m=(rad, rad), yaw_rad=0., xyz_m=(i*4.5, 0., 0.))
             for i, (kind, h, rad) in enumerate(at)]
    palette = [dict(kind=kind, source_id=kind, xyz_m=(i * 1.5, -2., 0.), scale=1., bearing=.4, variant=i % 2,
                    normal_xyz=(0., 0., 1.)) for i, kind in enumerate(('runners', 'forb', 'shrub'))]
    palms = palm_batches(root, trees, camera)
    understory = low_beds(root, palette, camera)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    instances = Counter()
    for record in graph.object_instances:
        if record.is_instance and record.instance_object:
            name = record.instance_object.name
            if name.startswith('R17'):
                instances[name] += 1
    probes = {o.data for o in [*palms, *understory]}
    meshes = [m for m in bpy.data.meshes if m.users and m not in probes and
              m.name.startswith(('R17 北湖', 'R17 · tall_palm', 'R17 · low_palm', 'R17 · fan_palm'))]
    totals = {role: sum(len(m.vertices) for m in meshes if role in m.name)
              for role in ('tall_palm', 'low_palm', 'fan_palm', 'forb', 'shrub', 'runners')}
    all_vertices = sum(len(m.vertices) for m in meshes)
    assert all_vertices <= MODEL_LIMIT and len(palms) == len(understory) == 3 and instances
    assert all(o.modifiers[0].node_group.get('r17_lod_source') == 'native_active_camera'
               for o in [*palms, *understory])
    result = dict(passed=True, native_camera=True, readonly_campus_sources=True,
                  vertices=all_vertices, faces=sum(len(m.polygons) for m in meshes), by_kind=totals,
                  meshes=len(meshes), verified_instances=sum(instances.values()), deployment_limit=MODEL_LIMIT)
    (OUT / '北湖共享原型预算与层次回读.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(result, flush=True)


if __name__ == '__main__':
    main()

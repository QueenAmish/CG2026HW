"""Test patch material ownership on isolated meshes, with no changes to the joined scene."""

from pathlib import Path
import json
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from garden17 import CONTACT, ground_field, ground_material_apply, load


def patch(scene, key, role, material):
    mesh = bpy.data.meshes.new(key)
    mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    mesh.materials.append(material)
    o = bpy.data.objects.new(key, mesh)
    scene.collection.objects.link(o)
    o['environment_role'] = 'r17_extra_road_geometry'
    o['r17_extra_surface_kind'] = role
    o['component_id'] = key
    return o


def main():
    scene = bpy.context.scene
    plan = load(CONTACT / '接地材料及脚点计划.json')
    config = load(HERE / 'layout_controls.json')
    parts = set(plan['contact_owners'].values())
    clay = bpy.data.materials.new('全校 · R05 · 湖前草坡')
    soft = [patch(scene, key, plan['ground_patches'][key]['role'], clay)
            for key in plan['expected_green_components']]
    forbidden = [patch(scene, key, plan['ground_patches'][key]['role'], clay)
                 for key in plan['extra_components'] if key not in plan['expected_green_components']]
    field = ground_field(parts, '小样产权核验')
    count, typed = ground_material_apply(scene, field, '小样产权核验', config, parts, plan['contact_owners'])
    assert count == 4 and set(typed) == set(plan['expected_green_components'])
    assert all(obj.data.materials[0] == clay and obj.material_slots[0].link == 'OBJECT'
               and obj.material_slots[0].material != clay for obj in soft)
    assert all(obj.material_slots[0].material == clay for obj in forbidden)
    result = {'passed': True, 'temporary_scene': True, 'object_only_planting_slots': count,
              'around_approaches_and_banks': typed, 'hard_owned_by_road': [obj['component_id'] for obj in forbidden]}
    (CONTACT / '软面材质分工测试.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(result, flush=True)


if __name__ == '__main__':
    main()

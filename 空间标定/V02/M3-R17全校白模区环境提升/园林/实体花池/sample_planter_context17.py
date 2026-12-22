"""Read local public triangles and stored ground/wood point meshes beside the selected beds."""

import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / '装配/校园连续地表.blend'
sys.path.insert(0, str(HERE))
from identify_planters17 import read, sha
from scan_planter_meshes17 import binary, geometry, overlapping


XY = ((174., 446.5, 192.4, 472.5), (136.6, 298.8, 141.9, 313.2), (206.5, 373.6, 233., 386.4),
      (20.9, -319.4, 46.8, -312.7))
REGIONS = [(np.array([x0, y0, 0.]), np.array([x1, y1, 24.])) for x0, y0, x1, y1 in XY]
NORTH_APPROACH = ('北湖 · 随坡葱茏草地 P11', '北湖 · 铺面基层 P12', '第二教学楼西阶与校道接砖')


def parts_nearby():
    all_env = read(ROOT / '工作/环境构件索引.json.gz')
    return [item for item in all_env if item['kind'] == 'MESH' and item['visible']
            and item['id'].startswith(('CAMPUS/TERRAIN/', 'CAMPUS/PAVE/', 'CAMPUS/R05/PAVING/'))
            and overlapping(*np.asarray(item['bounds']), REGIONS)]


def visible_point_data(data):
    points = binary(data.vertices, 'co', 'f4', 3)
    keep = overlapping(points, points, REGIONS)
    for name in ('r17_landmark_omit', 'r17_song_vegetation_omit'):
        if attr := data.attributes.get(name):
            hidden = binary(attr.data, 'value', '?')
            keep &= ~hidden
    return points[keep]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    witnesses = parts_nearby()
    by_name = {r['name']: r['id'] for r in witnesses}
    by_name.update({name: name for name in NORTH_APPROACH})
    with bpy.data.libraries.load(str(BASE), link=False) as (available, pending):
        pending.objects = [name for name in sorted(by_name) if name in available.objects]
        pending.meshes = [n for n in available.meshes if ('草叶和林下地被' in n or '与地形相接的根' in n
                                                          or n.startswith('R17 · ') and n.endswith(' 株'))]
    for obj in pending.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    chosen = []
    detail = []
    for obj in pending.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        tri, _, _ = geometry(obj)
        local = tri[overlapping(tri.min(1), tri.max(1), REGIONS)]
        if len(local):
            chosen.append(local)
            detail.append({'id': by_name.get(obj.name, obj.name), 'triangles': len(local)})
    before = len(pending.meshes)
    points = [np.asarray(visible_point_data(data), dtype=np.float64) for data in pending.meshes if data is not None]
    old = [a for a in points if len(a)]
    body = HERE / '入口地表与既有树草点.npz'
    np.savez_compressed(body, surface=np.concatenate(chosen), occupied=np.concatenate(old) if old else np.empty((0,3)))
    summary = dict(environment_source_sha256=sha(BASE), archive_sha256=sha(body), surface_objects=detail,
                   point_meshes_read=before, nearby_point_count=sum(len(x) for x in old), windows=XY)
    (HERE / '入口地表与既有树草点.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Saved public surfaces', len(detail), 'stored planting meshes', before, 'nearby points', summary['nearby_point_count'], flush=True)


if __name__ == '__main__':
    main()

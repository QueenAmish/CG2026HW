"""Inspect the two photographed structures from inside their measured model gap."""
from __future__ import annotations
from pathlib import Path
import json,sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DIR=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(DIR))
from build_hdq478 import tree,local,gz_read,json_read

p=json_read('两栋同坐标地面实读.json')
old=gz_read('475邻界三维碰撞参考.json.gz')
bpy.ops.wm.open_mainfile(filepath=str(DIR/'model.blend'),load_ui=False)
a=tree(o for o in bpy.data.collections['Campus_Model'].all_objects if o is not None and o.get('component_group') in ('立面围护','圆角连续幕墙','实开窗与框'))
vert=[];faces=[]
for comp in old['components'].values():
    if comp['role'] not in ('wall','wall_base','window'):
        continue
    n=len(vert)
    vert.extend(comp['world_xyz'])
    faces.extend(tuple(n+j for j in q) for q in comp['faces'])
b=BVHTree.FromPolygons(vert,faces,all_triangles=True)
clear=[]
for pair in p['saved_outline_gap_samples']:
    for z in (16.78,17.52,19.87,21.39):
        q=Vector((*pair['new_outline_xy'],z))
        r=Vector((*pair['old_outline_xy'],z))
        mid=(q+r)*.50
        force=(q-r).normalized()
        first=a.ray_cast(mid,force,pair['gap_m']*.5+.285)[0]
        second=b.ray_cast(mid,-force,pair['gap_m']*.5+.285)[0]
        clear.append({'z_display_m':z,'mid_v01':list(mid),'new_found':first is not None,'old_found':second is not None,
                      'new_hit_v01':list(first) if first is not None else None,'old_hit_v01':list(second) if second is not None else None,
                      'skin_width_m':None if first is None or second is None else (first-second).length})
measured=[q for q in clear if q['skin_width_m'] is not None]
record={'two_readback_files':p['exact_scene_sha256'],'frozen_475_sha256':old['source_scene_sha256'],
        'planar_floor_edge_gap_m':p['old_new_planar_min_gap_m'],'visibility_probes':clear,
        'smallest_cross_skin_measurement':min(measured,key=lambda q:q['skin_width_m'],default=None),
        'time_scope':'scene only; two exterior meshes, nearest-point normals and explicit heights'}
(DIR/'邻缝保存面侧向测距.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'valid_lateral_probes':len(measured),'smallest_cross_skin_measurement':record['smallest_cross_skin_measurement']},ensure_ascii=False))
if not measured: raise RuntimeError('No complete paired panel probe')

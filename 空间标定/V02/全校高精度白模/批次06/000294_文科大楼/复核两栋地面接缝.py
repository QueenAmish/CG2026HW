"""Compare the reopened 275 terrain and slab with the archived 274 reference mesh."""

from hashlib import file_digest
import gzip
import json
from pathlib import Path

import numpy as np
from shapely import union_all
from shapely.geometry import Point, Polygon, shape

from 文科大楼图纸与接地策划 import elevation_sampler, read, read_gzip, saved_parts, saved_sampler


HERE=Path(__file__).resolve().parent


def opens_projection(source):
    vertices=np.asarray(source['vertices'])
    triangles=vertices[np.asarray(source['triangles'],dtype=int)]
    p=[Polygon(v[:, :2]) for v in triangles]
    selected=[i for i,v in enumerate(p) if v.area>1e-8]
    return [p[i] for i in selected],triangles[selected]


def sha(p):
    with p.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def main():
    prior=read_gzip('274保存场地只读参考.json.gz')
    saved=read_gzip('275保存后现场网格.json.gz')
    readback=read('文科大楼保存实读.json')
    plan=read('文科大楼图纸与接地量读.json')
    old_ground,old_xyz=saved_parts(prior,'ground')
    old_floor,_=saved_parts(prior,'level_1')
    terrain,xyz=opens_projection(saved['objects']['WK-GRADED-SITE'])
    foundation,fo=opens_projection(saved['objects']['WK-FLOOR-L1'])
    old_union=union_all(old_ground)
    grade_union=union_all(terrain)
    own_floor=union_all(foundation)
    other_floor=union_all(old_floor)
    expected=shape(plan['layers_xy_m']['candidate_ground'])
    existing_z=saved_sampler(old_ground,old_xyz)
    new_z=saved_sampler(terrain,xyz)
    old_vs_new=[]
    absent=[]
    for station in plan['seam_samples']:
        x,y=station['xy']
        s0,s1=existing_z(x,y),new_z(x,y)
        if s0 is None or s1 is None:
            absent.append({'xy':(x,y),'274_ground_z':s0,'275_ground_z':s1})
            continue
        old_vs_new.append({'xy':(x,y),'274_ground_z':s0,'275_ground_z':s1,'dz_m':s1-s0})
    raw=elevation_sampler(read_gzip('terrain_input.json.gz'))
    difference=[z-raw(x,y) for x,y,z in saved['objects']['WK-GRADED-SITE']['vertices']]
    overlap=old_union.intersection(grade_union).area
    previous_unchanged=sha(HERE/'campus_input.json')==plan['input_sha256']['campus_input.json'] and sha(HERE/'terrain_input.json.gz')==plan['input_sha256']['terrain_input.json.gz']
    seam_max=max((abs(a['dz_m']) for a in old_vs_new),default=None)
    data={'source_model_sha256':saved['source_sha256'],'source_274_model_sha256':prior['source_sha256'],
          'current_model_hash_matches_readback':sha(HERE/'model.blend')==saved['source_sha256']==readback['sha256_model'],
          'inputs_unchanged_from_evidence_gate':previous_unchanged,
          'candidate_area_m2':expected.area,'saved_structural_L1_area_m2':own_floor.area,
          'candidate_vs_saved_iou':own_floor.intersection(expected).area/own_floor.union(expected).area,
          'actual_275_to_274_slabs_min_m':own_floor.distance(other_floor),
          'actual_275_274_ground_overlap_m2':overlap,'saved_graded_face_count':len(terrain),
          'saved_inner_rings_L1':len(own_floor.interiors) if own_floor.geom_type=='Polygon' else None,
          'seam_checked_samples':len(old_vs_new),'seam_absent_samples':absent,'seam_max_difference_m':seam_max,
          'saved_max_cut_m':-min(difference),'saved_max_fill_m':max(difference),'seam_points':old_vs_new}
    data['passed']=data['current_model_hash_matches_readback'] and previous_unchanged and data['candidate_vs_saved_iou']>.99999 and overlap<.002 and len(old_vs_new)>=39 and seam_max is not None and seam_max<.006
    output=HERE/'两栋显示地面保存回读.json'
    output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in data.items() if k!='seam_points'})
    if not data['passed']:
        raise ValueError('跨楼场地接地未通过')


if __name__=='__main__':
    main()

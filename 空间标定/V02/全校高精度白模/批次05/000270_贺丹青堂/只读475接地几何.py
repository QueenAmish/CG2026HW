"""Record only the previously delivered 475 perimeter and shared terrain in V01 metres."""
from __future__ import annotations

from hashlib import file_digest
from pathlib import Path
import gzip
import json
import bpy

DIR=Path(__file__).resolve().parent
FOLDER=DIR.parents[1]/'批次03雕塑修订'/'000271_马文辉堂（生物博物馆）'
SEALED='9516ac827ed11db2db95a77acfe82bb1ba950a59dbbe866db07bbf61a36fb83d'


def main():
    target=FOLDER/'model.blend'
    with target.open('rb') as source:
        fingerprint=file_digest(source,'sha256').hexdigest()
    if fingerprint!=SEALED:
        raise ValueError('475 is a different input revision')
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    objs={o.get('component_id'):o for o in bpy.data.collections['Campus_Model'].all_objects if o is not None and o.type=='MESH'}
    selected={}
    for code in ('COURTYARD-DISPLAY','PLATE-L1','ENTRY-RAMP'):
        ob=objs[code]
        ob.data.calc_loop_triangles()
        selected[code]={'vertices_xyz_v01':[(list(ob.matrix_world@v.co)) for v in ob.data.vertices],
                        'triangles':[list(p.vertices) for p in ob.data.loop_triangles],
                        'role':ob.get('role'),'geometry_source_name':ob.name}
    record={'adjacent_part_id':'SYSU-SC-DRAFT-PART-000271','geometry_revision':objs['PLATE-L1']['part_id'].replace('PART','GEOM')+'-R001',
            'source_scene_sha256':fingerprint,'source_file_relative_to_campus_collection':str(target.relative_to(DIR.parents[1])).replace('\\','/'),
            'world_origin':'V01 EPSG:32649 relative XY with approved existing display Z convention','components':selected}
    out=DIR/'邻475保存场地与底板读回.json.gz'
    payload=json.dumps(record,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    out.write_bytes(gzip.compress(payload,compresslevel=6,mtime=0))
    print(json.dumps({'scene':fingerprint,'readback_triangle_counts':{k:len(v['triangles']) for k,v in selected.items()}},ensure_ascii=False))


if __name__=='__main__':
    main()

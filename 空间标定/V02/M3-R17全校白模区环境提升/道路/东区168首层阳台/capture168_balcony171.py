"""Extract only exact L1 balcony, guard, threshold and footing triangles for 000130."""

from pathlib import Path
import gzip
import hashlib
import json
import sys

sys.dont_write_bytecode=True

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LIB=ROOT/'实景精修/装配/实网格/000130.blend'
IDX=ROOT/'实景精修/装配/构件定位/000130.json.gz'
SIG=ROOT/'实景精修/复核/实网格分库/000130.json'
ARCHIVE=HERE/'168首层阳台与接地实网格.npz'
RECORD=HERE/'168首层阳台与接地实网格.json'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def picked(row):
    key=row[0]
    if key.startswith('L1_') and (any(s in key for s in ('_projecting_rounded_slab','_slab_bearing_and_rounded_guard','balcony_leaf',
                                                        'balcony_threshold','balcony_door','_actual_plate_1','_envelope_'))):
        return True
    return any(s in key.lower() for s in ('view_grade_local_closed_transition','entrance_stone_forecourt',
                                         'entrance_actual_stairs','sectional_foundation','visible_return',
                                         'near_ground_footing','plinth','footing','proper_door_rain_cap'))


def world(obj):
    mesh=obj.data
    base=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',base.ravel())
    matrix=np.asarray(obj.matrix_world,dtype=float)
    return base@matrix[:3,:3].T+matrix[:3,3]


def triangles(data):
    data.calc_loop_triangles()
    t=np.empty((len(data.loop_triangles),3),np.int32)
    f=np.empty(len(data.loop_triangles),np.int32)
    data.loop_triangles.foreach_get('vertices',t.ravel())
    data.loop_triangles.foreach_get('polygon_index',f)
    return t,f


def main():
    signature=json.loads(SIG.read_text(encoding='utf8'))['sha256']
    assert digest(LIB)==signature
    with gzip.open(IDX,'rt',encoding='utf-8') as src:
        selection=json.load(src)['parts']
    rows=[(layer,r) for layer,items in selection.items() for r in items if picked(r)]
    names=sorted({r[2] for _,r in rows})
    with bpy.data.libraries.load(str(LIB),link=False) as (catalog,chosen):
        assert set(names)<=set(catalog.objects)
        chosen.objects=names
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    for obj in chosen.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    ready={obj.name:(world(obj),*triangles(obj.data)) for obj in chosen.objects}
    package={}
    accepted=[]
    for serial,(layer,row) in enumerate(rows):
        ident,role,obj,a,b,c,d,room=row
        points,t,f=ready[obj]
        label=f'tri_{serial:03d}'
        subset=points[t[(f>=c)&(f<c+d)]]
        package[label]=subset
        accepted.append({'layer':layer,'id':ident,'role':role,'room':room,'mesh_key':label,
                         'count':len(subset),'lo':points[a:a+b].min(0).tolist(),'hi':points[a:a+b].max(0).tolist()})
    assert sum(r['role']=='balcony_floor' for r in accepted)==10
    np.savez_compressed(ARCHIVE,**package)
    data={'000130_final_asset_sha256':signature,'mesh_extract_sha256':digest(ARCHIVE),'components':accepted}
    RECORD.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(accepted),ARCHIVE.stat().st_size,flush=True)


if __name__=='__main__':
    main()

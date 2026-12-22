"""Read only the current 162 editable ground fragments and neighboring terrain."""

import json
import hashlib
from pathlib import Path
import sys

sys.dont_write_bytecode=True

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]/'实景精修/装配/南校园地表与景观.blend'
DATA=HERE/'162当前三角面选读.npz'
RECORD=HERE/'162当前三角面选读.json'
SOURCE='R171/162/SITE/SOIL-REJOIN'
IDS={
    '162 · 留土裁边与车槽短接':SOURCE,
    'E+02 N+01 · 接地与绿地':'CAMPUS/TERRAIN/2/1/0',
    'E+02 N+01 · 地面道路与广场':'CAMPUS/TERRAIN/2/1/1'
}


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def shape(obj):
    mesh=obj.data
    points=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',points.ravel())
    frame=np.asarray(obj.matrix_world,dtype=float)
    xyz=points@frame[:3,:3].T+frame[:3,3]
    mesh.calc_loop_triangles()
    face=np.empty((len(mesh.loop_triangles),3),np.int32)
    owners=np.empty(len(face),np.int32)
    mesh.loop_triangles.foreach_get('vertices',face.ravel())
    mesh.loop_triangles.foreach_get('polygon_index',owners)
    return xyz[face],owners


def main():
    version=sha(BASE)
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED'
    scene.render.threads=2
    with bpy.data.libraries.load(str(BASE),link=False) as (avail,pick):
        assert set(IDS)<=set(avail.objects)
        pick.objects=sorted(IDS)
    for obj in pick.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    chunks={}
    rows=[]
    bounds=(586.,322.,707.,407.)
    for i,obj in enumerate(pick.objects):
        host=IDS[obj.name]
        actual=obj.evaluated_get(scene.view_layers[0].depsgraph)
        faces,own=shape(actual)
        if host!=SOURCE:
            a,b,c,d=bounds
            keep=(faces[:,:,0].max(1)>=a)&(faces[:,:,0].min(1)<=c)&(faces[:,:,1].max(1)>=b)&(faces[:,:,1].min(1)<=d)
            faces,own=faces[keep],own[keep]
        short=f'm{i}'
        chunks[short]=faces
        chunks[short+'_ordinal']=own
        rows.append({'component':host,'source_object':obj.name,'key':short,'read_triangle_count':len(faces)})
    assert sha(BASE)==version
    np.savez_compressed(DATA,**chunks)
    RECORD.write_text(json.dumps({'environment_sha256':version,'extract_sha256':sha(DATA),'world_units':'V01 EPSG:32649 metres',
                                  'native_face_packets':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('162 selective native triangle capture',version,rows,DATA.stat().st_size,flush=True)


if __name__=='__main__':
    main()

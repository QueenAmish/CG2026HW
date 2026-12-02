"""Read the saved reference-image Tripo GLB into a detached, reversible mesh payload."""

import gzip
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
SOURCE=HERE/"Tripo原始/鲁迅像_校方实拍.glb"
OUTPUT=HERE/"Tripo原始/鲁迅像_按原朝向网格.json.gz"
EXPECTED="421857b7fc501a1abcee532a25d10d8e0c34f5f46e82df1a796b723ec8225ef0"


def run():
    digest=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if digest!=EXPECTED:
        raise ValueError("GLB 和通过外观复核的鲁迅像文件不一致")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    mesh=[item for item in bpy.context.scene.objects if item.type=="MESH"]
    if len(mesh)!=1:
        raise ValueError("雕像加回前应为单个 GLB 网格")
    obj=mesh[0]
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    # The original GLB looks along +X. Rotate into the campus display arrangement, looking along +local Y.
    aligned=[Vector((-v.y,v.x,v.z)) for v in points]
    lo=[min(v[k] for v in aligned) for k in range(3)]
    hi=[max(v[k] for v in aligned) for k in range(3)]
    origin=((lo[0]+hi[0])*.5,(lo[1]+hi[1])*.5,lo[2])
    payload={"vertices":[[round(v[k]-origin[k],7) for k in range(3)] for v in aligned],
             "faces":[list(p.vertices) for p in obj.data.polygons],
             "dimensions_source_units":[hi[k]-lo[k] for k in range(3)],
             "glb_sha256":digest,"job_id":"09f5bc2c-4af6-4ab6-a46c-a28259e5270a","local_front":"+Y"}
    with gzip.open(OUTPUT,"wt",encoding="utf-8",compresslevel=5) as file:
        json.dump(payload,file,ensure_ascii=False,separators=(",",":"))


if __name__=="__main__":
    run()

"""Prepare the source-conditioned Yang bust for its separate stone base."""

import gzip
import hashlib
import json
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent/"Tripo原始"
SOURCE=HERE/"冼为坚堂_杨振宁铜像.glb"
EXPECTED="77c6407cbbfbc5354f343d8415bfe19baa9d278aff6a5cdb75cd38beb6364e78"
JOB="e9bfe9c8-3a80-43b6-98f2-8360d2828fc7"


def run():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError("adopted source GLB changed")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    assets=[obj for obj in bpy.context.scene.objects if obj.type=="MESH"]
    if len(assets)!=1:
        raise ValueError("expected a single original object")
    ob=assets[0]
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    source_faces=len(bm.faces)
    for vertex in bm.verts:
        p=ob.matrix_world@vertex.co
        vertex.co=(p.y,-p.x,p.z)
    lo=min(v.co.z for v in bm.verts)
    cut=lo+.0143
    geom=[*bm.verts,*bm.edges,*bm.faces]
    bmesh.ops.bisect_plane(bm,geom=geom,plane_co=(0,0,cut),plane_no=(0,0,1),
                          dist=1.e-6,clear_inner=True,clear_outer=False)
    broken=[e for e in bm.edges if e.is_boundary]
    if broken:
        bmesh.ops.holes_fill(bm,edges=broken,sides=0)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    nonmanifold=sum(not e.is_manifold for e in bm.edges)
    if nonmanifold:
        raise ValueError(f"closing the precise contact plane left {nonmanifold} nonmanifold edges")
    cap=[v.co for v in bm.verts if abs(v.co.z-cut)<.0008]
    center=[(max(p[i] for p in cap)+min(p[i] for p in cap))*.5 for i in (0,1)]
    bm.verts.index_update()
    points=[(v.co.x-center[0],v.co.y-center[1],v.co.z-cut) for v in bm.verts]
    dims=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
    result={"sha256":EXPECTED,"job":JOB,"size_m":dims,"facing_local":"-Y",
            "source_faces":source_faces,"draft_asset_trim_in_original_units":cut-lo,"mount_source_point_count":len(cap),
            "vertices":[[round(c,7) for c in p] for p in points],
            "faces":[[v.index for v in f.verts] for f in bm.faces]}
    bm.free()
    with gzip.open(HERE/"杨振宁_校正后面片.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump(result,stream,ensure_ascii=False,separators=(",",":"))
    print({"original_faces":source_faces,"fitted_faces":len(result["faces"]),"fitted_source_dims":dims,
           "caps":len(cap),"sha256":EXPECTED})


if __name__=="__main__":
    run()

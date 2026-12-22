"""Read actual ground triangle geometry from the signed building archives and scene layers."""

import gzip
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
MODEL=V02/"全校高精度白模"
WHITE=HERE.parent/"园北路与北门滨江_连续白模R15.blend"
R14=V02/"M3-松园湖样板R14/松园湖_道路与植被样板R14.blend"
R14_SHA="c439cf36bfda48da5f68baac1b4799f7df0e447c0f82a79e9a021a6ac182ed83"
HOTEL="local-frozen-land-display-contact-and-entry-transition"
TEACH="SITE-graded-surface"
CONTEXT="R15/CONTEXT/GROUND"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def key(o):
    return o.get("component_id",o.name)


def activate(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def triangle_data(obj):
    matrix=obj.matrix_world
    pts=np.asarray([tuple(matrix@v.co) for v in obj.data.vertices],dtype=np.float64)
    obj.data.calc_loop_triangles()
    ids=np.asarray([p.vertices[:] for p in obj.data.loop_triangles],dtype=np.int32)
    polygon_index=np.asarray([p.polygon_index for p in obj.data.loop_triangles],dtype=np.int32)
    a,b,c=pts[ids,:2].transpose(1,0,2)
    area=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
    active=np.abs(area)>1.e-10
    return pts,ids[active],polygon_index[active]


def saved_patch(source,component,expected,out):
    sig=digest(source)
    if sig!=expected:
        raise RuntimeError(f"Unexpected archived building source {source}: {sig}")
    scene=activate(source)
    target=next(o for o in scene.objects if key(o)==component and o.type=="MESH")
    pts,ids,poly=triangle_data(target)
    np.savez_compressed(out,vertices=pts,faces=ids,original_polygon_index=poly)
    referenced=pts[np.unique(ids)]
    state={"source_scene":source.relative_to(V02).as_posix(),"source_sha256":sig,
           "part_id":target.get("part_id"),"geometry_revision":target.get("geometry_revision"),
           "component_id":component,"vertices":len(pts),"nondegenerate_plan_triangles":len(ids),
           "world_xyz_bounds_m":[referenced.min(0).tolist(),referenced.max(0).tolist()],
           "world_matrix":[list(r) for r in target.matrix_world],"npz":out.relative_to(HERE).as_posix()}
    print("SAVED PATCH",component,len(pts),len(ids),state["world_xyz_bounds_m"],flush=True)
    return state


def within(xyz,limits):
    xmin,ymin,xmax,ymax=limits
    lo=xyz[:,:,:2].min(1)
    hi=xyz[:,:,:2].max(1)
    return (lo[:,0]<=xmax)&(lo[:,1]<=ymax)&(hi[:,0]>=xmin)&(hi[:,1]>=ymin)


def current_layers(path,limits,old):
    sig=digest(path)
    if old and sig!=R14_SHA:
        raise RuntimeError(f"R14 fingerprint drift: {sig}")
    scene=activate(path)
    output={}
    for obj in scene.objects:
        if obj.type!="MESH" or obj.hide_render:
            continue
        cid=key(obj)
        is_old_ground=(cid.startswith(("R11/SITE/GROUND/","R10/SITE/GROUND")) or
                       obj.data.attributes.get("source_surface_code") is not None)
        if (old and is_old_ground) or (not old and cid in {CONTEXT,TEACH,HOTEL}):
            v,t,_=triangle_data(obj)
            positions=v[t]
            output[cid]=positions[within(positions,limits)].tolist()
    if digest(path)!=sig:
        raise RuntimeError(f"Scene was replaced during independent read: {path}")
    return {"scene_sha256":sig,"site_layers":output}


def main():
    scratch=HERE/"取证暂存"
    scratch.mkdir(exist_ok=True)
    both={
        "049":saved_patch(MODEL/"批次18/000049_中大学人馆/model.blend",HOTEL,
                          "19218f609c5789dc769c8af8f380a41fd1b84d0b6d439b187b10c94b96a4445f",
                          HERE/"学人馆自带地表三角.npz"),
        "289":saved_patch(MODEL/"九栋本批收口-2026-12-03/白模/389/000289_地环大楼/model.blend",TEACH,
                          "0fb8844741cbf13d3e7b9a2b0d7e1983e7eccd440dc53ac3dac6dc955a69a1bf",
                          HERE/"地环大楼自带地表三角.npz"),
    }
    (scratch/"自带地表来源索引.json").write_text(json.dumps(both,ensure_ascii=False,indent=2),encoding="utf8")
    if "--context" in sys.argv:
        a,b=both["289"]["world_xyz_bounds_m"]
        crop=(a[0]-.2,a[1]-.2,b[0]+.2,b[1]+.2)
        evaluations={"R15":current_layers(WHITE,crop,False),"R14":current_layers(R14,crop,True)}
        out=scratch/"二教周围保存地表三角.json.gz"
        with gzip.open(out,"wt",encoding="utf8") as f:
            json.dump(evaluations,f,ensure_ascii=False,separators=(",",":"))
        print({k:{key:len(cells) for key,cells in v["site_layers"].items()} for k,v in evaluations.items()},flush=True)


if __name__=="__main__":
    main()

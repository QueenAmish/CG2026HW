"""Export physical slab triangles and separately tagged exterior floorwork, read only."""

import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
ACADEMIC=V02/"全校高精度白模"
PROFILES={
    "000049":{
        "source":ACADEMIC/"批次18/000049_中大学人馆/model.blend",
        "sha256":"19218f609c5789dc769c8af8f380a41fd1b84d0b6d439b187b10c94b96a4445f",
        "floors":{"L1":["L1-structural-floor",4.14],"B1":["B1-structural-floor",.62]},
        "exterior":["entry-gridded-stone-paving","east-door-granite-steps-and-lintel-platform",
                    "entrance-planter-plinths-and-wall-footing"],
        "overhead":["east-entrance-grid-canopy"],
    },
    "000289":{
        "source":ACADEMIC/"九栋本批收口-2026-12-03/白模/389/000289_地环大楼/model.blend",
        "sha256":"0fb8844741cbf13d3e7b9a2b0d7e1983e7eccd440dc53ac3dac6dc955a69a1bf",
        "floors":{"L1":["L1-slab",8.30]},
        "exterior":["SITE-west-approach-decks","SITE-west-approach-nosings","SITE-west-planters"],
        "overhead":["SITE-west-canopy"],
    },
}


def source_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def triangles(obj):
    mesh=obj.data
    mesh.calc_loop_triangles()
    verts=np.asarray([tuple(obj.matrix_world@v.co) for v in mesh.vertices],np.float64)
    topology=np.asarray([f.vertices[:] for f in mesh.loop_triangles],np.int32)
    return verts[topology],np.asarray([f.polygon_index for f in mesh.loop_triangles],np.int32)


def controls_on_source(tris,ids,z):
    select=np.max(np.abs(tris[:,:,2]-z),axis=1)<.004
    faces=tris[select]
    return {"triangles_xyz":np.round(faces,6).tolist(),"face_indices":sorted(set(ids[select].tolist())),
            "saved_slab_z_bounds":[float(faces[:,:,2].min()),float(faces[:,:,2].max())]}


def read(part,spec):
    p=spec["source"]
    assert source_sha(p)==spec["sha256"],p
    manifest=json.loads(p.with_name("model.json").read_text(encoding="utf8"))
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    objs={o.get("component_id"):o for o in scene.objects if o.type=="MESH" and o.get("part_id")==manifest["part_id"]}
    result={"part_id":manifest["part_id"],"source_file":p.relative_to(V02).as_posix(),"source_sha256":spec["sha256"],
            "geometry_revision":manifest["geometry_revision"],"floors":{},"outside_ground_works":{},"overhead_works":{},
            "room_ids_by_level":{level:[r["id"] for r in manifest["rooms"] if r["level"]==level]
                                 for level in spec["floors"]}}
    for level,(key,z) in spec["floors"].items():
        obj=objs[key]
        t,faces=triangles(obj)
        result["floors"][level]={"source_component":key,"nominal_level_z":z,"source_polygons":len(obj.data.polygons),
                                **controls_on_source(t,faces,z)}
    for label,names in (("outside_ground_works",spec["exterior"]),("overhead_works",spec["overhead"])):
        for key in names:
            if key not in objs:
                continue
            t,_=triangles(objs[key])
            result[label][key]=np.round(t,6).tolist()
    assert source_sha(p)==spec["sha256"]
    print("GUARD SOURCE",part,{k:len(q["triangles_xyz"]) for k,q in result["floors"].items()},
          "outside pieces",list(result["outside_ground_works"]),flush=True)
    return result


if __name__=="__main__":
    out=HERE/"取证暂存/保护域保存网格源.json"
    parts={k:read(k,v) for k,v in PROFILES.items()}
    out.write_text(json.dumps(parts,ensure_ascii=False,separators=(",",":")),encoding="utf8")

"""Extract neighboring solids and the lowest visible ground surfaces from saved Blender meshes."""
import gzip
import json
from pathlib import Path

import bpy

HERE=Path(__file__).resolve().parent
ACCEPTED=HERE.parents[2]/"全校高精度白模/批次17"
NEIGHBORS=[HERE,ACCEPTED/"000071_哲学楼",ACCEPTED/"000273_紫荆园"]


def analyze(building):
    manifest=json.loads((building/"model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(building/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    solid=[]
    sites={}
    floor_roles={"wall","foundation","floor","roof","parapet","trim","canopy","plinth"}
    for obj in bpy.data.collections[manifest["collection"]].all_objects:
        if obj.type!="MESH":
            continue
        role=obj.get("role")
        if role not in floor_roles and role not in ("site","terrain"):
            continue
        face_coords=[tuple(round(a,5) for a in (obj.matrix_world @ v.co)) for v in obj.data.vertices]
        if role not in ("site","terrain") and max(z for x,y,z in face_coords)<16.20:
            continue
        obj.data.calc_loop_triangles()
        for tri in obj.data.loop_triangles:
            points=[face_coords[i] for i in tri.vertices]
            (a,b,_),(c,d,_),(e,f,_)=points
            if abs((c-a)*(f-b)-(e-a)*(d-b))<1e-4:
                continue
            if role in ("site","terrain"):
                if max(p[2] for p in points)<18.25:
                    sites.setdefault(obj["component_id"],[]).append(points)
            elif role in floor_roles and max(p[2] for p in points)>16.2:
                solid.append([p[:2] for p in points])
    return {"part_id":manifest["part_id"],"scene":manifest["scene"],
            "display_revision":manifest["display_revision"],"solid_triangles_xy":solid,
            "site_triangles_xyz":sites}


if __name__=="__main__":
    records=[analyze(d) for d in NEIGHBORS]
    with gzip.open(HERE/"邻栋保存面复核输入.json.gz","wt",encoding="utf-8") as handle:
        json.dump(records, handle, ensure_ascii=False, separators=(",",":"))
    print(json.dumps([{"part_id":r["part_id"],"solid_triangles_count":len(r["solid_triangles_xy"]),
                       "ground_mesh_ids":list(r["site_triangles_xyz"])} for r in records],ensure_ascii=False))

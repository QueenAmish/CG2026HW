"""Collect all path hits against the saved campus meshes before the shared audit."""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def make_tree(parts):
    coord, faces, ownership=[],[],[]
    for part in parts:
        gap=len(coord)
        coord.extend(part.matrix_world@v.co for v in part.data.vertices)
        faces.extend([gap+i for i in p.vertices] for p in part.data.polygons)
        ownership.extend([part.get("component_id")]*len(part.data.polygons))
    return BVHTree.FromPolygons(coord,faces),ownership


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.ops.wm.open_mainfile(filepath=str(args.directory/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    group=bpy.data.collections["Campus_Model"]
    manifest=json.loads((args.directory/"model.json").read_text(encoding="utf-8"))
    objects=[o for o in group.all_objects if o.type=="MESH"]
    support,s_ids=make_tree([o for o in objects if o.get("walk_role") in {"support","both"}])
    obstacles,o_ids=make_tree([o for o in objects if o.get("walk_role") in {"obstacle","both"}])
    out={"failures":[],"contact_samples":[],"routes":{}}
    for contact in manifest["site_contacts"]:
        pt=Vector(contact["xyz"])
        hit,_,idx,_=support.ray_cast(pt+Vector((0,0,.08)),Vector((0,0,-1)),.25)
        delta=None if hit is None else round(float(hit.z-pt.z),6)
        item={"id":contact["id"],"delta_z_m":delta,"support":None if hit is None else s_ids[idx]}
        out["contact_samples"].append(item)
        if delta is None or abs(delta)>.030:
            out["failures"].append(item)
    for row in manifest["paths"]:
        key=row["id"]
        points=[Vector(p) for p in row["points"]]
        max_delta=0.
        for i,pt in enumerate(points,1):
            hit,_,idx,_=support.ray_cast(pt+Vector((0,0,.08)),Vector((0,0,-1)),.25)
            delta=None if hit is None else round(float(hit.z-pt.z),6)
            if delta is None or abs(delta)>.030:
                out["failures"].append({"path":key,"point":i,"delta_z_m":delta,"xyz":list(pt)})
            elif delta is not None:
                max_delta=max(max_delta,abs(delta))
        hits=[]
        for i,(a,b) in enumerate(zip(points,points[1:]),1):
            d=b-a
            if d.length<=1e-5:
                continue
            sideways=Vector((-d.y,d.x,0.))
            if sideways.length:
                sideways.normalize()
            for m in (0.,row["clearance_m"],-row["clearance_m"]):
                for h in (.64,1.48):
                    loc,_,idx,_=obstacles.ray_cast(a+sideways*m+Vector((0,0,h)),d.normalized(),d.length)
                    if loc is not None:
                        hits.append(o_ids[idx])
        if hits:
            out["failures"].append({"path":key,"obstacles":sorted(set(hits)),"hit_count":len(hits)})
        out["routes"][key]={"stations":len(points),"max_z_delta_m":max_delta,"any_obstacles":bool(hits)}
    out["passed"]=not out["failures"]
    args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(out["failures"],ensure_ascii=False))


if __name__=="__main__":
    main()


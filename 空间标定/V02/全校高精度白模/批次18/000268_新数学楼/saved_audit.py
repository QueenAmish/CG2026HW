"""Independent 266 saved-file audit of occupancy, entries, routes, and link clearances."""
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d

HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
SHARED=V02/"全校高精度白模/共享"
sys.path.insert(0,str(SHARED))
from check_model import validate


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def tagged_tree(objects, depsgraph):
    vertices,faces,tags=[],[],[]
    for obj in objects:
        evaluated=obj.evaluated_get(depsgraph)
        mesh=evaluated.to_mesh()
        try:
            start=len(vertices)
            vertices.extend(evaluated.matrix_world@v.co for v in mesh.vertices)
            for p in mesh.polygons:
                faces.append(tuple(start+i for i in p.vertices))
                tags.append(obj["component_id"])
        finally:
            evaluated.to_mesh_clear()
    return BVHTree.FromPolygons(vertices,faces),tags


def geometry_audit():
    manifest=read(HERE/"model.json")
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    objects=[o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"]
    depsgraph=bpy.context.evaluated_depsgraph_get()
    support,below=tagged_tree([o for o in objects if o.get("walk_role") in ("support","both")],depsgraph)
    obstacles,inside=tagged_tree([o for o in objects if o.get("walk_role") in ("obstacle","both")],depsgraph)
    faults=[]
    maximum=0.
    for route in manifest["paths"]:
        coords=list(map(Vector,route["points"]))
        clearance=route.get("clearance_m",.24)
        for i,p in enumerate(coords):
            rec=support.ray_cast(p+Vector((0,0,.08)),Vector((0,0,-1)),.25)
            err=None if rec[0] is None else abs(p.z-rec[0].z)
            if err is not None:
                maximum=max(maximum,err)
            if err is None or err>.03:
                faults.append({"route":route["id"],"point":i+1,"xyz":list(p),"support":None if err is None else below[rec[2]],"error_m":err})
        for i,(a,b) in enumerate(zip(coords,coords[1:])):
            delta=b-a
            if delta.length<1e-5:
                continue
            side=Vector((-delta.y,delta.x,0.))
            if side.length>1e-5:
                side.normalize()
            first=None
            for s in (0.,clearance,-clearance):
                for origin_z in (.64,1.48):
                    impact=obstacles.ray_cast(a+s*side+Vector((0,0,origin_z)),delta.normalized(),delta.length)
                    if impact[0] is not None:
                        first={"route":route["id"],"segment":i+1,"component":inside[impact[2]],"offset":s,"height":origin_z,
                               "hit_world_xyz":list(impact[0]),"from":list(a),"to":list(b)}
                        break
                if first:
                    break
            if first:
                faults.append(first)
    contacts=[]
    for station in manifest["site_contacts"]:
        point=Vector(station["xyz"])
        hit=support.ray_cast(point+Vector((0,0,.08)),Vector((0,0,-1)),.25)
        delta=None if hit[0] is None else abs(point.z-hit[0].z)
        contacts.append({"id":station["id"],"expected_xyz":list(point),
                         "reported_support":None if hit[0] is None else below[hit[2]],
                         "measured_delta_m":delta,"passed":delta is not None and delta<=.030})
    counts=Counter(o["room_id"] for o in objects if o.get("role")=="seat" and o.get("seat_class")
                   and len(o.data.vertices)>30 and len(o.data.polygons)>20)
    openings=[]
    for opening in manifest["openings"]:
        direction=Vector(opening["outward"])
        base=Vector(opening["point"])
        ray={}
        for ht in (.695,1.45,2.05):
            location,_,idx,_=obstacles.ray_cast(base+direction*.62+Vector((0,0,ht)),-direction,1.24)
            ray[str(ht)]=None if location is None else inside[idx]
        openings.append({"id":opening["id"],"center_ray_clear":all(hit is None for hit in ray.values()),"hit_components":ray})
    special={}
    rooms={r["id"]:r for r in manifest["rooms"]}
    for room in ("209","415","416"):
        ids=rooms[room]["fixture_ids"]
        seats=[o for o in objects if o["component_id"] in ids and o.get("role")=="seat"]
        target=manifest["counted_seats"][room]
        locations=set()
        touch=[]
        for obj in seats:
            vertex=min((obj.matrix_world@v.co for v in obj.data.vertices),key=lambda p:p.z)
            locations.add(tuple(round(a,3) for a in vertex))
            hit=support.ray_cast(vertex+Vector((0,0,.061)),Vector((0,0,-1)),.127)[0]
            touch.append(None if hit is None else abs(hit.z-vertex.z))
        special[room]={"expected":target,"observed":counts[room],"unique_footpoints":len(locations),
                       "maximum_support_error_m":max((v for v in touch if v is not None),default=None),
                       "unsupported_seats":touch.count(None)}
    statue_mesh=next(o for o in bpy.data.objects if o.get("component_id")=="266-L1-1A-portrait-candidate")
    pedestal=next(o for o in objects if o["component_id"]=="266-L1-1A-portrait-plinth")
    statue_z=min((statue_mesh.matrix_world@v.co).z for v in statue_mesh.data.vertices)
    top=max((pedestal.matrix_world@v.co).z for v in pedestal.data.vertices)
    report={"passed":not faults and all(row["passed"] for row in contacts) and all(item["center_ray_clear"] for item in openings)
                     and all(row["expected"]==row["observed"]==row["unique_footpoints"] and
                             row["unsupported_seats"]==0 and row["maximum_support_error_m"]<=.015
                             for row in special.values()),
            "path_faults":faults,"support_maximum_observed_m":maximum,"door_centers":openings,"site_contacts":contacts,
            "seat_inventory":special,"bust_pedestal_z_gap_m":abs(top-statue_z),
            "artifact_in_campus_collection":statue_mesh in objects,
            "artifact_status":statue_mesh["artifact_approval"]}
    (HERE/"专项保存网格自检.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"fault_counts":dict(Counter(fault["route"] for fault in faults)),
                      "first_faults":faults[:30],"doors_with_collision":[x for x in openings if not x["center_ray_clear"]][:25],
                      "seat_inventory":special,"site_contacts":contacts,"passed":report["passed"]},ensure_ascii=False))
    return report


if __name__=="__main__":
    result=geometry_audit()
    if "--official" in sys.argv:
        result["shared"]=validate(HERE,skip_images=False)
        (HERE/"自检回读.json").write_text(json.dumps(result["shared"],ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        if not result["passed"]:
            raise RuntimeError("A project-specific saved-mesh check is still pending")

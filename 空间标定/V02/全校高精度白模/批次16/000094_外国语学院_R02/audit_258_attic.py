"""Verify the saved 258 west attic against physical mesh axes, contacts and the previous save."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def read_building(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False,use_scripts=False)
    return {ob["component_id"]:ob for ob in bpy.data.collections["Campus_Model"].all_objects
            if ob.type=="MESH"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def point_list(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def mesh_fingerprint(obj):
    h=hashlib.sha256()
    for v in point_list(obj):
        h.update(struct.pack("<fff",*v))
    for poly in obj.data.polygons:
        h.update(struct.pack("<III",len(poly.vertices),poly.material_index,poly.use_smooth))
        h.update(struct.pack(f"<{len(poly.vertices)}I",*poly.vertices))
    for slot in obj.material_slots:
        h.update(slot.name.encode("utf8"))
    return h.hexdigest()


def need(predicate,message):
    if not predicate:
        raise ValueError(message)


class WestPlane:
    def __init__(self,outline):
        self.start=Vector((*outline[0],0.))
        self.along=(Vector((*outline[3],0.))-self.start).normalized()
        self.normal=Vector((-self.along.y,self.along.x,0.))

    def project(self,point):
        v=point-self.start
        return v.dot(self.along),v.dot(self.normal),v.z

    def point(self,s,d,z):
        return self.start+self.along*s+self.normal*d+Vector((0,0,z))


def bounds(points):
    return [(min(p[i] for p in points),max(p[i] for p in points)) for i in range(3)]


def middle(pair):
    return sum(pair)*.5


def old_pairs(mesh,plane,z):
    selected=sorted(plane.project(v)[0] for v in point_list(mesh["west-attic-balustrade"])
                    if abs(v.z-z-.92)<.002)
    runs=[]
    for x in selected:
        if not runs or x-runs[-1][-1]>.075:
            runs.append([])
        runs[-1].append(x)
    need(len(runs)==20,"Expected twenty separate shaft rings in the R01 snapshot")
    centers=[middle((run[0],run[-1])) for run in runs]
    return [middle(two) for two in zip(centers[::2],centers[1::2])]


def audit(root,baseline):
    m=load(root/"model.json")
    old=load(baseline/"model.json")
    outline=load(root/"campus_input.json")["frozen_plan"]["coordinates"][0]
    plane=WestPlane(outline)
    z=m["levels"][-1]["floor_z_m"]
    roof=m["heights_display_m"]["roof_deck"]
    original=read_building(baseline)
    prev_pairs=old_pairs(original,plane,z)
    old_mesh={key:mesh_fingerprint(obj) for key,obj in original.items()}

    mesh=read_building(root)
    need(set(old_mesh)<=set(mesh),"A prior mesh component was removed")
    approved_changes={"L6-west-wall","L6-west-glass","L6-west-sashes","L6-west-sills",
                     "L6-west-finish","west-attic-balustrade","west-long-cornice",
                     "west-attic-pediment","west-attic-crest"}
    changed={key for key in old_mesh if mesh_fingerprint(mesh[key])!=old_mesh[key]}
    need(changed<=approved_changes,f"Changes exceed the west L6 geometry: {sorted(changed-approved_changes)}")
    for key in ("part_id","entity_id","geometry_revision","coordinates","levels","rooms","paths",
                "transform_local_to_world","site_contacts","roof_glazing_local_rect"):
        need(m[key]==old[key],f"Out-of-scope model metadata changed: {key}")
    added=set(mesh)-set(old_mesh)
    need(len(added)==51 and all(name.startswith("west-attic-") for name in added),
         "Unexpected additional components")

    bvhs={}
    boxes={}
    up=Vector((0,0,1))

    def geom(key):
        if key not in bvhs:
            obj=mesh[key]
            points=point_list(obj)
            bvhs[key]=BVHTree.FromPolygons(points,[tuple(f.vertices) for f in obj.data.polygons])
            boxes[key]=bounds([plane.project(p) for p in points])
        return bvhs[key],boxes[key]

    def vertical(key,s,d,height,dist,direction):
        obj,_=geom(key)
        result=obj.ray_cast(plane.point(s,d,height),direction,dist)[0]
        need(result is not None,f"Missing contact-face ray at {key} {s:.3f} {d:.3f}")
        return result.z

    def proof_join(lower,upper,s,d,label):
        lower_z=geom(lower)[1][2]
        upper_z=geom(upper)[1][2]
        a=vertical(lower,s,d,lower_z[1]+.036,.18,-up)
        b=vertical(upper,s,d,upper_z[0]-.036,.18,up)
        lap=a-b
        need(.004<lap<.100,f"Discontinuous contact {label}: {a:.5f} -> {b:.5f}")
        return {"lower_bearing_z_m":a,"upper_contact_z_m":b,"overlap_m":lap}

    rows=m["west_attic_axes"]
    need(len(rows)==6 and sum(row["central_gable_end"] for row in rows)==2,
         "The real facade is a sequence of six pairs with two central ones")
    results=[]
    for r in rows:
        align=middle(geom(r["wall_pier"])[1][0])
        backing_center=middle(geom(r["wall_backing"])[1][0])
        seat_center=middle(geom(r["tier_seat"])[1][0])
        lower_lap=[proof_join("west-long-cornice",r["tier_seat"],r["axis_along_west_m"],d,
                              "waist and terrace landing") for d in (-.260,-.115,.028)]
        columns=[]
        for column in r["columns"]:
            foot,shaft,capital=(column[name] for name in ("base","shaft","capital"))
            shaft_box=geom(shaft)[1]
            a,d=middle(shaft_box[0]),middle(shaft_box[1])
            foot_x=middle(geom(foot)[1][0])
            capital_x=middle(geom(capital)[1][0])
            need(max(abs(foot_x-a),abs(capital_x-a),abs(a-column["axis_along_west_m"]))<.001,
                 f"Column, base or head off axis for {shaft}")
            shell_front=geom(r["wall_backing"])[0].ray_cast(plane.point(a,-.80,z+1.2),
                                                              plane.normal,1.)[0]
            need(shell_front is not None and plane.project(shell_front)[1]<shaft_box[1][1]-.025,
                 f"Exposed layer behind column {shaft} is detached")
            per={"shaft":shaft,"axis_m":a,"foot_axis_m":foot_x,"capital_axis_m":capital_x,
                 "depth_inside_wall_m":d,"z_range_m":shaft_box[2],
                 "seat_to_foot":proof_join(r["tier_seat"],foot,a,d,"paired seat and foot"),
                 "foot_to_shaft":proof_join(foot,shaft,a,d,"foot and shaft"),
                 "shaft_to_capital":proof_join(shaft,capital,a,d,"shaft and capital")}
            top_of_head=shaft_box[2][1]+.195
            top=vertical(capital,a,d,top_of_head,.18,-up)
            underside=vertical(r["soffit"],a,d,roof-.219,.15,up)
            need(.004<top-underside<.100,f"Floating column head {capital}")
            per["capital_to_soffit"]={"capital_top_z_m":top,"soffit_z_m":underside,
                                     "overlap_m":top-underside}
            columns.append(per)
        pair_center=middle([row["axis_m"] for row in columns])
        offset=pair_center-align
        need(max(abs(offset),abs(backing_center-align),abs(seat_center-align))<.001,
             f"Upper pair and supporting long pier disagree: {r['wall_pier']}")
        head_junction=None
        if r["central_gable_end"]:
            sign=-1 if align<26. else 1
            station=align+sign*.52
            eave=vertical("west-attic-pediment",station,-.504,roof-.34,.47,up)
            beam=vertical(r["soffit"],station,-.504,roof+.20,.24,-up)
            need(beam-eave>.007,f"Central gable ledge floats above the paired beam {r['soffit']}")
            head_junction={"pediment_underside_z_m":eave,"beam_top_z_m":beam,"overlap_m":beam-eave}
        results.append({"brick_pier_id":r["wall_pier"],"common_seat_id":r["tier_seat"],
                        "backing_id":r["wall_backing"],"soffit_id":r["soffit"],
                        "central_gable_end":r["central_gable_end"],
                        "lower_pier_axis_m":align,"upper_axis_m":pair_center,"backing_axis_m":backing_center,
                        "seat_axis_m":seat_center,"offset_m":offset,
                        "waist_to_seat_stations":lower_lap,"beam_to_pediment":head_junction,"columns":columns})
    entry=[]
    for shaft in m["west_columns"]:
        cap=shaft+"-capital"
        a,d=(middle(q) for q in geom(shaft)[1][:2])
        top=vertical(cap,a,d,geom(cap)[1][2][1]+.026,.115,-up)
        underside=vertical("west-portal-pediment",a,d,top-.25,.39,up)
        need(.004<top-underside<.13,f"Entry capital to entablature does not touch at {cap}")
        entry.append({"shaft_id":shaft,"capital_id":cap,"cap_top_z_m":top,
                      "beam_soffit_z_m":underside,"overlap_m":top-underside})
    return {"passed":True,"part_id":m["part_id"],"display_geometry_revision":m["display_geometry_revision"],
            "saved_sha256":digest(root/"model.blend"),"baseline_sha256":digest(baseline/"model.blend"),
            "west_axis_orientation":"s measured along the west masonry face north to south",
            "R01_upper_pair_axes_m":prev_pairs,
            "R01_nearest_pair_offsets_to_photographic_pier_centers_m":[
                min((v-r["lower_pier_axis_m"] for v in prev_pairs),key=abs) for r in results],
            "pair_and_contact_checks":results,"max_pair_axis_delta_m":max(abs(row["offset_m"]) for row in results),
            "entrance_capital_to_beam_checks":entry,
            "unaffected_mesh_fingerprints":len(old_mesh)-len(changed),"changed_west_attic_meshes":sorted(changed),
            "new_west_attic_components":sorted(added)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("baseline",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    report=audit(args.building,args.baseline)
    if args.output:
        args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({"passed":report["passed"],"axes":report["max_pair_axis_delta_m"],
                      "old_nearest_pair_offsets_m":report["R01_nearest_pair_offsets_to_photographic_pier_centers_m"],
                      "unchanged":report["unaffected_mesh_fingerprints"],
                      "entry_joins":report["entrance_capital_to_beam_checks"]},ensure_ascii=False))


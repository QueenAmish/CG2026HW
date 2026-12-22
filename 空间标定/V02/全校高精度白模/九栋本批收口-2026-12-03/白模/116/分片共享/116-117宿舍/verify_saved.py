"""Check room assignments, supports, envelope openings and roof construction from saved meshes."""

from collections import Counter
from hashlib import file_digest
import json
from math import hypot
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame116 import Dorm116Plan
from yard_layout import YardPlan


def need(value,message):
    if not value:
        raise ValueError(message)


def world_points(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices]


def tree(objects):
    points,faces=[],[]
    for obj in objects:
        start=len(points)
        points.extend(world_points(obj))
        faces.extend(tuple(start+i for i in poly.vertices) for poly in obj.data.polygons)
    need(faces,"empty BVH source")
    return BVHTree.FromPolygons(points,faces)


def support(points,bvh,level,component):
    raw=[p for p in points if abs(p.z-level)<.0022]
    need(raw,"floor attachment missing for "+component)
    distinct=set((round(p.x,4),round(p.y,4)) for p in raw)
    worst=0.
    for x,y in distinct:
        hit=bvh.ray_cast(Vector((x,y,level+.077)),Vector((0,0,-1)),.17)[0]
        need(hit is not None and abs(hit.z-level)<.012,f"floor support missing: {component} at {(x,y,level)}")
        worst=max(worst,abs(hit.z-level))
    return len(distinct),worst


def apertures(rows,frame,objects):
    counts=Counter()
    repr={}
    for key,axis,u,line,inward,z in rows:
        if key not in repr:
            repr[key]=tree([objects[key]])
        geo=repr[key]
        stations=(line-inward*.15,line+inward*.40)
        a,b=[Vector(frame.xyz((u,s,z) if axis=="x" else (s,u,z))) for s in stations]
        axis_dir=b-a
        hit=geo.ray_cast(a,axis_dir.normalized(),axis_dir.length)[0]
        need(hit is None,"window does not cut the saved wall "+key)
        counts[key.split("-L")[0]]+=1
    return dict(counts)


def verify(folder):
    model=json.loads((folder/"model.json").read_text(encoding="utf-8"))
    source=json.loads((folder/"campus_input.json").read_text(encoding="utf-8"))
    blend=folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    collection=bpy.data.collections["Campus_Model"]
    objects={o["component_id"]:o for o in collection.all_objects if o.type=="MESH"}
    variant=model["geometry_design_variant"]
    tag=variant["tag"]
    frame_cls=YardPlan if tag=="D117" else Dorm116Plan
    frame=frame_cls(source["frozen_plan"])
    levels={s["id"]:s["floor_z_m"] for s in model["levels"]}
    solid=tree(o for o in objects.values() if o.get("role")=="floor" and o.get("walk_role")=="both")
    suites=Counter()
    beds=Counter()
    contacts=Counter()
    routes={row["id"] for row in model["paths"]}
    lowest=0.
    for row in model["rooms"]:
        use=row["use"]
        key=row["id"]
        fixtures=[objects[n] for n in row["fixture_ids"]]
        need(all(o.get("room_id")==key for o in fixtures),"room fixture assignment "+key)
        physical=Counter(o.get("fixture_kind") for o in fixtures)
        z=levels[row["level"]]
        if use=="dormitory":
            count=row["design_beds"]
            for kind in ("bed","chair","wardrobe","desk"):
                need(count==physical[kind],f"{key} needs one {kind} per person")
            need({slot["bed_slot"] for slot in fixtures if slot.get("fixture_kind")=="bed"}==set(range(1,count+1)),
                 "duplicate bed slot "+key)
            need(key+"-enter" in routes,"missing room route "+key)
            if tag=="D116":
                need(physical["bookshelf"]==1,"missing single-room bookshelf "+key)
            suites[str(count)]+=1
            beds[row["level"]]+=count
            for item in fixtures:
                if item.get("fixture_kind")!="bed":
                    continue
                pts=world_points(item)
                if tag=="D117" and count==4:
                    need(len(pts)>500 and max(p.z for p in pts)-z>2.25,"left out loft or ladder: "+item.name)
                samples,error=support(pts,solid,z,item.name)
                contacts["bed"]+=samples
                lowest=max(lowest,error)
        if use=="private_bath":
            required={"wash-basin-and-mirror","toilet-and-cistern","shower-and-drain","bathroom-exhaust"}
            need(required.issubset(physical),f"missing suite bathroom fixture {key}")
            need(key+"-enter" in routes,"missing access to bathroom "+key)
            for item in fixtures:
                if item.get("fixture_kind") in ("wash-basin-and-mirror","toilet-and-cistern"):
                    samples,error=support(world_points(item),solid,z,item.name)
                    contacts["sanitary"]+=samples
                    lowest=max(lowest,error)
            suites["private_bath"]+=1
        if use=="public_bath":
            need({"wash-basins","toilets","showers","water-heater","bath-partitions"}.issubset(physical),
                 "common sanitary facilities incomplete "+key)
            need({f"{key}-{label}-{n}" for label in ("toilet","shower") for n in (1,2)}<=routes,
                 "public stall is missing physical access "+key)
            suites["public_bath"]+=1
            for item in fixtures:
                if item.get("fixture_kind") in ("wash-basins","toilets"):
                    samples,error=support(world_points(item),solid,z,item.name)
                    contacts["sanitary"]+=samples
                    lowest=max(lowest,error)
    need(set(beds)==set(levels),"not every floor has assigned dorm rooms")
    roof_metrics=None
    if tag=="D117":
        need(suites["private_bath"]==suites["2"]+suites["4"] and len(levels)==6,
             "117 missing proper private suites or observed floor count")
        landings=model["elevator_display"]["landings"]
        need(len(landings)==6 and all(r["route_id"] in routes and r["door_component_id"] in objects
                                     for r in landings),"missing lift landings")
    else:
        need(len(levels)==4 and suites["public_bath"]==4,"missing modeled floors or toilets")
        o=objects["D116-hip-shell"]
        g=world_points(o)
        highest=max(p.z for p in g)
        edges=Counter()
        slopes=[]
        for polygon in o.data.polygons:
            for a,b in zip(polygon.vertices,tuple(polygon.vertices[1:])+tuple(polygon.vertices[:1])):
                edges[tuple(sorted((a,b)))]+=1
            n=(o.matrix_world.to_3x3()@polygon.normal).normalized()
            if .6<n.z<.994:
                slopes.append(tuple(round(v,4) for v in n))
        ridge=[p for p in g if abs(p.z-highest)<.002]
        need(len(slopes)==4 and len(set(slopes))==4 and all(count==2 for count in edges.values())
             and len(ridge)==2 and highest-min(p.z for p in g)>1.61,
             "missing closed four-sided hip with distinct slopes and a ridge")
        roof_metrics={"roof_slopes":slopes,"closed_edges":len(edges),
                      "ridge_length_m":round((ridge[1]-ridge[0]).length,5),
                      "highest_shell_z_m":highest}
    with blend.open("rb") as f:
        checksum=file_digest(f,"sha256").hexdigest()
    out={"passed":True,"design":model["display_design_id"],"blend_sha256":checksum,"room_counts":dict(suites),
         "beds_by_level":dict(beds),"tested_footprints":dict(contacts),"largest_foot_error_m":lowest,
         "actual_window_voids":apertures(model["window_shell_probes"],frame,objects)}
    if roof_metrics:
        out["roof_mesh"]=roof_metrics
    (folder/"寝具卫浴专项自检.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(out,ensure_ascii=False))
    return out


if __name__=="__main__":
    verify(Path(sys.argv[sys.argv.index("--")+1]).resolve())


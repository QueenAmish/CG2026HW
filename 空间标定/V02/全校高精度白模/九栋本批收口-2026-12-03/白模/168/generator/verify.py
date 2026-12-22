"""Read actual saved apertures, beds, roofs, connected routes and support meshes."""
import argparse
from collections import Counter
import json
from itertools import combinations
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import Frame,PROFILES


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def make_bvh(objects):
    vertices,faces=[],[]
    for ob in objects:
        start=len(vertices)
        vertices.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        faces.extend([start+i for i in f.vertices] for f in ob.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def point_line(a,b,p):
    v=b-a
    l=v.length_squared
    if l<1e-10:
        return (p-a).length
    t=max(0.,min(1.,v.dot(p-a)/l))
    return (p-(a+v*t)).length


def connected(routes):
    lines=[[Vector(p) for p in row["points"]] for row in routes]
    ends=[[(min(p[j] for p in q),max(p[j] for p in q)) for j in range(3)] for q in lines]
    graph=[set() for _ in lines]
    for i,j in combinations(range(len(lines)),2):
        if any(a[1]+.07<b[0] or b[1]+.07<a[0] for a,b in zip(ends[i],ends[j])):
            continue
        l,r=lines[i],lines[j]
        linked=any(point_line(a,b,p)<.059 for a,b in zip(l,l[1:]) for p in r)
        if not linked:
            linked=any(point_line(a,b,p)<.059 for a,b in zip(r,r[1:]) for p in l)
        if linked:
            graph[i].add(j)
            graph[j].add(i)
    index=next(i for i,r in enumerate(routes) if r["kind"]=="entry")
    seen={index}
    front=[index]
    while front:
        u=front.pop()
        for n in graph[u]-seen:
            seen.add(n)
            front.append(n)
    absent=[r["id"] for n,r in enumerate(routes) if n not in seen]
    level_counts=Counter(routes[n]["level"] for n in seen)
    return {"passed":not absent,"reachable_routes":len(seen),
            "total_routes":len(routes),"connected_level_route_count":dict(level_counts),"missing":absent}


def clear_apertures(frame,model,index):
    errors=[]
    totals=Counter()
    for opening in model["openings"]:
        totals[opening["kind"]]+=1
        a,b=(Vector(opening[k]) for k in ("a","b"))
        n=Vector(opening["inward"])
        direction=Vector((n.x*frame.u[0]+n.y*frame.v[0],n.x*frame.u[1]+n.y*frame.v[1],0))
        wall=index[opening["wall"]]
        inv=wall.matrix_world.inverted()
        for frac in (.24,.50,.76):
            p=a.lerp(b,frac)
            w=Vector(frame.world(p.x,p.y,(a.z+b.z)*.5))-.079*direction
            hit,location,_,_=wall.ray_cast(inv@w,inv.to_3x3()@direction,
                                    distance=opening["depth"]+.16)
            if hit:
                errors.append({"wall":opening["wall"],"kind":opening["kind"],
                               "opening":opening["open_id"],"ratio":frac})
    return {"passed":not errors,"actual_clear_apertures":dict(totals),"solid_in_opening":errors}


def beds(model,index):
    failures=[]
    actual=0
    max_diff=0.
    sizes=Counter()
    for floor in model["suite_configuration"]:
        sizes[floor["capacity"]]+=1
    for r in model["rooms"]:
        if r["use"]!="bedroom":
            continue
        mesh=[index[k] for k in r["fixture_ids"] if k.endswith("_actual_beds_and_mattresses")]
        box=make_bvh(mesh)
        for at in r["saved_mattress_probe_world"]:
            start=Vector(at)+Vector((0,0,.032))
            q=box.ray_cast(start,(0,0,-1),.058)[0]
            if q is None:
                failures.append(r["id"])
            else:
                actual+=1
                max_diff=max(max_diff,abs(q.z-at[2]))
    wanted=sum(s["capacity"] for s in model["suite_configuration"])
    return {"passed":not failures and actual==wanted and max_diff<.012,"fixture_mesh_beds":actual,
            "suite_expected_bed_count":wanted,"sizes_and_suite_allocations":dict(sizes),"max_difference_m":max_diff,
            "failed_bed_room_ids":failures}


def shape_control(frame,s,index):
    top=make_bvh([o for o in index.values() if o.get("role") in {"roof","roof_deck"}])
    floor=make_bvh([o for o in index.values() if o.get("walk_role") in {"support","both"}])
    def get(tree,x,y,z):
        p=tree.ray_cast(Vector(frame.world(x,y,z)),(0,0,-1),100)[0]
        return None if p is None else p.z
    if s.number=="168":
        samples={"west_main":(18.,22.3,s.main_roof),"east_main":(52.21,21.2,s.main_roof),
                 "lower_bridge":(34.5,10.57,s.z(s.center_end+1)),"north_open_notch":(34.2,24.9,None)}
    else:
        samples={"north_spine":(24.3,24.3,s.main_roof),"southeast_wing":(44.21,6.22,s.main_roof),
                 "southwest_wing":(7.58,5.08,s.main_roof),"south_open_notch":(22.3,9.83,None)}
    roof={}
    for name,(x,y,z) in samples.items():
        find=get(top,x,y,75)
        roof[name]={"actual_m":find,"target_m":z,"pass":find is None if z is None else find is not None and abs(z-find)<.024}
    x,y=s.entry
    feet=[get(floor,x+dx,y-.82,s.floor+.064) for dx in (-2.42,2.42)]
    dec=[abs(s.floor-z) if z is not None else None for z in feet]
    foot_rx=all(q is not None and q<.03 for q in dec)
    return {"passed":all(d["pass"] for d in roof.values()) and foot_rx,
            "roof_height_breaks_m":roof,"entrance_column_feet_differences_m":dec}


def verify(root):
    data=read(root/"model.json")
    campus=read(root/"campus_input.json")
    s=PROFILES[data["building_number"]]
    frame=Frame(campus["frozen_plan"])
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
    pool={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    output={"connected":connected(data["paths"]),"openings":clear_apertures(frame,data,pool),
            "physical_fixture_count":beds(data,pool),"roof_and_column_station_check":shape_control(frame,s,pool),
            "site_display":data["site_display"]}
    result={"passed":all(output[k]["passed"] for k in output if k!="site_display"),**output}
    return result


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("root",type=Path)
    a.add_argument("out",type=Path)
    opts=a.parse_args(sys.argv[sys.argv.index("--")+1:])
    report=verify(opts.root.resolve())
    opts.out.resolve().write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in report.items() if k!="site_display"},ensure_ascii=False))
    if not report["passed"]:
        raise SystemExit(2)


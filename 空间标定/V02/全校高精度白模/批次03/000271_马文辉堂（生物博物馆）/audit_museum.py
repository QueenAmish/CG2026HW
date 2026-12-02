"""Re-open the saved Blender room, exhibit, stair and site geometry."""

import argparse
from collections import deque
from functools import lru_cache
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DIR=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(DIR))
from museum_dimensions import L1,LEVELS,PRIMARY,RADIUS,ROOF,THETA,front,to_local,to_world


def map_point(p):
    return Vector((*to_world(*p[:2]),p[2]))


def local_point(p):
    return [*to_local(p.x,p.y),p.z]


def tree(objects):
    vs=[]
    faces=[]
    for obj in objects:
        increase=len(vs)
        vs.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(increase+i for i in f.vertices) for f in obj.data.polygons)
    return BVHTree.FromPolygons(vs,faces)


def ground_error(support,point):
    surface=support.ray_cast(point+Vector((0,0,.077)),Vector((0,0,-1)),.247)[0]
    return None if surface is None else abs(surface.z-point.z)


def collision(geometry,a,b,r):
    ray=b-a
    d=ray.length
    if d<1e-8:
        return False
    v=ray/d
    tangent=Vector((-v.y,v.x,0)).normalized()
    for h in (.64,1.48):
        point=a+Vector((0,0,h))
        for t in (-r,0,r):
            if geometry.ray_cast(point+t*tangent,v,d)[0] is not None:
                return True
    return False


def planned_route_checks(model,support,obstacles):
    result=[]
    for row in model["paths"]:
        xy=[Vector(p) for p in row["points"]]
        record={"id":row["id"],"stations":len(xy),"unsupported":[],"blocked_sections":[],"max_support_error_m":0.}
        for i,p in enumerate(xy):
            normal=ground_error(support,p)
            if normal is None or normal>.030:
                record["unsupported"].append({"i":i,"at":local_point(p),"error":normal})
            else:
                record["max_support_error_m"]=max(normal,record["max_support_error_m"])
        for i,(a,b) in enumerate(zip(xy,xy[1:])):
            if collision(obstacles,a,b,row["clearance_m"]):
                record["blocked_sections"].append({"i":i,"start":local_point(a),"end":local_point(b)})
        result.append(record)
    return result


def accessible_rooms(model,support,obstacles):
    step=.218
    pad=.185
    rx=[Vector(q) for q in ((0,0,0),(.161,0,0),(-.161,0,0),(0,-.161,0),(0,.161,0))]
    result={}
    paths=[]
    stair_links={}
    roots={}
    for lev,base in LEVELS.items():
        roots[lev]=front(RADIUS-1.02) if lev=="L1" else (
            PRIMARY[0]+(PRIMARY[2]-PRIMARY[0])*.742,PRIMARY[1]-.49)
    for lev,z in LEVELS.items():
        @lru_cache(maxsize=None)
        def wp(i,j):
            return map_point((i*step,j*step,z))

        @lru_cache(maxsize=None)
        def foot(i,j):
            p=wp(i,j)
            g=ground_error(support,p)
            if g is None or g>.028:
                return False
            return not any(obstacles.ray_cast(p+q+Vector((0,0,.069)),Vector((0,0,1)),1.61)[0] for q in rx)

        x,y=roots[lev]
        a,b=round(x/step),round(y/step)
        candidates=sorted((i*i+j*j,a+i,b+j) for i in range(-4,5) for j in range(-4,5))
        start=next((tuple([i,j]) for _,i,j in candidates if foot(i,j)),None)
        if start is None:
            raise RuntimeError((lev,"missing floor entrance",roots[lev]))
        known={start:None}
        task=deque([start])
        while task:
            x,y=task.popleft()
            for i,j in ((1,0),(-1,0),(0,1),(0,-1)):
                q=(x+i,y+j)
                if not -119<q[0]<72 or not -75<q[1]<117 or q in known or not foot(*q):
                    continue
                if collision(obstacles,wp(x,y),wp(*q),pad):
                    continue
                known[q]=(x,y)
                task.append(q)

        def get_trace(target):
            sequence=[target]
            while known[sequence[-1]] is not None:
                sequence.append(known[sequence[-1]])
            sequence.reverse()
            return sequence

        upper=next((f for f in model["paths"] if f["id"].startswith(f"public-{lev}-to-")),None)
        if upper:
            target=Vector(upper["points"][0])
            x,y=to_local(*target.xy)
            i,j=round(x/step),round(y/step)
            proposals=[q for q in known if abs(q[0]-i)<3 and abs(q[1]-j)<3]
            proposals.sort(key=lambda q:(wp(*q)-target).length)

            def last_step(q):
                p=wp(*q)
                samples=[ground_error(support,p.lerp(target,f)) for f in (0.,.25,.50,.75,1.)]
                return all(g is not None and g<.027 for g in samples) and not collision(obstacles,p,target,pad)

            finish=next((q for q in proposals if last_step(q)),None)
            start_xyz=map_point((*roots[lev],z))
            start_checks=[ground_error(support,start_xyz.lerp(wp(*start),f)) for f in (0.,.33,.67,1.)]
            start_join=all(g is not None and g<.027 for g in start_checks) and not collision(obstacles,start_xyz,wp(*start),pad)
            stair_links[lev]={"connected":bool(finish and start_join),"stair_route_id":upper["id"],
                              "from_previous_top":list(start_xyz),"to_next_flight":list(target)}
            if finish and start_join:
                joined=[list(start_xyz),*(list(wp(*q)) for q in get_trace(finish)),list(target)]
                paths.append({"id":"museum-room-main-link-"+lev,"level":lev,"points":joined,"clearance_m":pad})
        for room in [r for r in model["rooms"] if r["level"]==lev]:
            rid=room["id"]
            x0,y0,x1,y1=room["local_limits_xy_m"]
            i0,i1=math.ceil((x0+.25)/step),math.floor((x1-.25)/step)
            j0,j1=math.ceil((y0+.25)/step),math.floor((y1-.25)/step)
            choices=[(i,j) for i in range(i0,i1+1) for j in range(j0,j1+1) if (i,j) in known]
            if not choices:
                result[rid]={"connected":False,"reachable_foot_cells":0,"bounds":room["local_limits_xy_m"]}
                continue
            midx=(x0+x1)/2
            midy=(y0+y1)/2
            target=min(choices,key=lambda q:math.hypot(q[0]*step-midx,q[1]*step-midy))
            sequence=get_trace(target)
            if len(sequence)==1:
                sequence.append(next(n for n,last in known.items() if last==start))
            pts=[wp(*q) for q in sequence]
            assert all(not collision(obstacles,a,b,pad) for a,b in zip(pts,pts[1:]))
            result[rid]={"connected":True,"reachable_foot_cells":len(choices),"stations":len(pts),
                         "polyline_length_m":(len(pts)-1)*step}
            paths.append({"id":"museum-room-"+rid,"level":lev,"points":[list(v) for v in pts],"clearance_m":pad})
    return result,paths,stair_links


def artefact_checks(model,objects):
    index={}
    records=[]
    for row in model["asset_contacts"]:
        a,b=row["subject"],row["support"]
        for k in (a,b):
            if k not in index:
                index[k]=tree([objects[k]])
        p=Vector(row["expected"]["world_xyz"])
        possible=[]
        for dx,dy in ((0,0),(.011,0),(-.011,0),(0,.011),(0,-.011)):
            v=p+Vector((dx,dy,0))
            model_up=index[a].ray_cast(v-Vector((0,0,.124)),Vector((0,0,1)),.251)[0]
            base_down=index[b].ray_cast(v+Vector((0,0,.137)),Vector((0,0,-1)),.264)[0]
            if model_up is not None and base_down is not None:
                possible.append(model_up.z-base_down.z)
        closest=min(possible,key=abs) if possible else None
        records.append({"name":row["name"],"subject":a,"support":b,"closest_gap_m":closest,
                        "sample_count":len(possible),"target_xyz":list(p),"limit_m":row["expected"]["limit_m"],
                        "passed":closest is not None and abs(closest)<=row["expected"]["limit_m"]})
    return records


def entrance_check(obstacles):
    aim=map_point((*front(0.),0))-map_point((*front(1.),0))
    aim.normalize()
    results=[]
    for t in (-.61,-.38,0.,.38,.61):
        for h in (.57,.94,1.48,1.96):
            p=map_point((*front(RADIUS+.41,t),L1+h))
            first=obstacles.ray_cast(p,aim,1.92)[0]
            results.append({"cross_offset_m":t,"relative_height_m":h,"clear":first is None,
                            "hit_local":local_point(first) if first is not None else None})
    return results


def dimensions(objects):
    out={}
    for lev,z in LEVELS.items():
        o=objects["PLATE-"+lev]
        coords=[o.matrix_world@v.co for v in o.data.vertices]
        out[lev]={"panels_xy": [[[coords[i].x,coords[i].y] for i in p.vertices] for p in o.data.polygons
                                if all(abs(coords[i].z-z)<.00009 for i in p.vertices)],"floor_z_expected":z}
    high=max((ob.matrix_world@v.co).z for k,ob in objects.items() if k.startswith("ROOF-POD-") for v in ob.data.vertices)
    out["highest_visible_Z_m"]=high
    out["relative_above_entry_m"]=high-L1
    return out


def exhibit_sizes(model,objects):
    categories=[
        ("亚洲象 1",("ELEPHANT-1","ELEPHANT-DETAIL-1")),
        ("亚洲象 2",("ELEPHANT-2","ELEPHANT-DETAIL-2")),
        ("北极熊",("POLAR-BEAR","POLAR-BEAR-DETAIL")),
        ("鱼龙浮雕板",("FOSSIL-RECONSTRUCTION",)),
        ("圆盘鱼形一",("MARINE-FISH-1",)),
        ("圆盘鱼形二",("MARINE-FISH-2",)),
        ("海龟",("MARINE-TURTLE",)),
        ("开屏孔雀",("PEACOCK",)),
        ("马文辉像",("PORTRAIT-MA",)),
        ("蒲蛰龙像",("PORTRAIT-PU",)),
    ]
    result={}
    rooms={r["id"]:r for r in model["rooms"]}
    for name,keys in categories:
        actual=[[*(objects[k].matrix_world@v.co)] for k in keys for v in objects[k].data.vertices]
        extents=[max(p[j] for p in actual)-min(p[j] for p in actual) for j in range(3)]
        x,y=to_local(*[(max(p[j] for p in actual)+min(p[j] for p in actual))*.5 for j in range(2)])
        rid=objects[keys[0]]["room_id"]
        minx,miny,maxx,maxy=rooms[rid]["local_limits_xy_m"]
        result[name]={"component_ids":keys,"world_extent_xyz_m":extents,"vertices":len(actual),
                      "faces":sum(len(objects[k].data.polygons) for k in keys),
                      "room_id":rid,"local_xy_center_m":[x,y],
                      "in_registered_room":minx<=x<=maxx and miny<=y<=maxy,
                      "state":"visible_mesh_size_not_physical_collection_measurement"}
    return result


def marine_fit(objects):
    species=("MARINE-FISH-1","MARINE-FISH-2","MARINE-TURTLE")
    bounds={}
    specs=[]
    reference=(-13.69,-11.465,-7.65,-8.995)
    for key in species:
        ob=objects[key]
        world=(ob.matrix_world@v.co for v in ob.data.vertices)
        xy=[to_local(v.x,v.y) for v in world]
        a,b=min(v[0] for v in xy),min(v[1] for v in xy)
        c,d=max(v[0] for v in xy),max(v[1] for v in xy)
        supports=min(a-reference[0],b-reference[1],reference[2]-c,reference[3]-d)
        bounds[key]={"local_xy_envelope":[a,b,c,d],"min_clearance_to_case_inside_m":supports}
        specs.append((key,tree([ob])))
    intersections=[]
    for i,(key,a) in enumerate(specs):
        for second,b in specs[i+1:]:
            hits=a.overlap(b)
            if hits:
                intersections.append({"assets":[key,second],"intersecting_face_pairs":len(hits)})
    return {"case_inside_limits":reference,"mesh_bounds":bounds,"body_intersections":intersections,
            "passed":not intersections and all(r["min_clearance_to_case_inside_m"]>=-.016 for r in bounds.values())}


def run():
    p=argparse.ArgumentParser()
    p.add_argument("--rooms",action="store_true")
    p.add_argument("--attach",action="store_true")
    p.add_argument("--strict",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.ops.wm.open_mainfile(filepath=str(DIR/"model.blend"),load_ui=False)
    objects={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    model_path=DIR/"model.json"
    model=json.loads(model_path.read_text(encoding="utf-8"))
    support=tree(o for o in objects.values() if o.get("walk_role") in {"support","both"})
    obstacle=tree(o for o in objects.values() if o.get("walk_role") in {"obstacle","both"})
    routes=planned_route_checks(model,support,obstacle)
    access=entrance_check(obstacle)
    contacts=artefact_checks(model,objects)
    sites=[{"id":r["id"],"error_m":ground_error(support,Vector(r["xyz"]))} for r in model["site_contacts"]]
    ties=[]
    for r in model["road_ties"]:
        point=map_point(r["xyz"])
        ties.append({"source":r["id"],"world_xyz":list(point),"error_m":ground_error(support,point)})
    rooms={}
    stair_links={}
    if args.rooms or args.attach:
        rooms,paths,stair_links=accessible_rooms(model,support,obstacle)
        if args.attach:
            model["paths"]=[r for r in model["paths"] if not r["id"].startswith("museum-room-")]+paths
            model_path.write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    fails=[r for r in routes if r["unsupported"] or r["blocked_sections"]]
    grade_errors=[r for r in sites+ties if r["error_m"] is None or r["error_m"]>.03]
    asset_sizes=exhibit_sizes(model,objects)
    aquatic=marine_fit(objects)
    passed=not fails and not grade_errors and all(p["passed"] for p in contacts) and all(
        r["clear"] for r in access) and all(r["connected"] for r in rooms.values()) and all(r["connected"] for r in stair_links.values()
        ) and all(r["in_registered_room"] for r in asset_sizes.values()) and aquatic["passed"]
    record={"passed":passed,"part_id":model["part_id"],"routes":routes,
             "room_routes":rooms,"contacts_exhibits":contacts,"site_points":sites,"road_ties":ties,
             "south_east_entry_rays":access,"saved_floor_geometry":dimensions(objects),"main_stair_links":stair_links,
             "exhibit_mesh_sizes":asset_sizes,"marine_case_artifacts":aquatic}
    (DIR/"保存实读与空间检验.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"passed":passed,"routes":fails,"site_errors":grade_errors,"blocked_entrance":[r for r in access if not r["clear"]],
                      "asset_errors":[r for r in contacts if not r["passed"]],"assets_checked":len(contacts),
                      "rooms_reached":len([r for r in rooms.values() if r["connected"]]),
                      "missing_rooms":[key for key,r in rooms.items() if not r["connected"]],
                      "broken_stair_links":[k for k,r in stair_links.items() if not r["connected"]],
                      "misplaced_assets":[k for k,r in asset_sizes.items() if not r["in_registered_room"]],
                      "marine_fit":aquatic},ensure_ascii=False))
    if args.strict and not passed:
        raise RuntimeError("475 saved mesh inspection failed")


if __name__=="__main__":
    run()

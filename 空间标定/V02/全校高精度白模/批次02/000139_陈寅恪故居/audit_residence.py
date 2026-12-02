"""Re-open the delivered Blend and audit the physically modelled navigation and contacts."""

from __future__ import annotations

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

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True

from residence_dimensions import (CELLAR, DOOR_X, L0, L1, L2, NORTH, SPIRAL, STATUE, STATUE_FACING,
                                  local, world)


def coord(x,y,z):
    return Vector((*world(x,y),z))


def index(objects):
    vs=[]
    faces=[]
    for obj in objects:
        start=len(vs)
        vs.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(i+start for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(vs,faces)


def support_error(tree,p):
    q=tree.ray_cast(p+Vector((0,0,.078)),Vector((0,0,-1)),.245)[0]
    return abs(q.z-p.z) if q is not None else None


def blocked(obstacles,a,b,radius):
    v=b-a
    d=v.length
    if d<1e-7:
        return False
    lateral=Vector((-v.y,v.x,0))
    lateral.normalize()
    for h in (.64,1.48):
        for shift in (-radius,0.,radius):
            ray=obstacles.ray_cast(a+Vector((0,0,h))+lateral*shift,v/d,d)[0]
            if ray is not None:
                return True
    return False


def explicit_routes(model,surface,obstacles):
    failed=[]
    paths=[]
    for path in model["paths"]:
        sequence=[Vector(p) for p in path["points"]]
        missing=[]
        errors=[]
        for i,p in enumerate(sequence):
            g=support_error(surface,p)
            if g is None or g>.03:
                missing.append({"index":i,"local_xyz":[*local(*p.xy),p.z],"error":g})
            elif g is not None:
                errors.append(g)
        collisions=[]
        for j,(a,b) in enumerate(zip(sequence,sequence[1:])):
            if blocked(obstacles,a,b,path.get("clearance_m",.2)):
                collisions.append({"segment":j,"from":[*local(*a.xy),a.z],"to":[*local(*b.xy),b.z]})
        row={"id":path["id"],"stations":len(sequence),"max_support_distance_m":max(errors,default=0.),
             "unsupported":missing,"collisions":collisions}
        if collisions or missing:
            failed.append(row)
        paths.append(row)
    return {"failures":len(failed),"paths":paths,"failed":failed}


def trace_rooms(model,support,obstacles):
    # At each floor sample physical walkable area. Graph edges also use shoulder and head rays.
    interval=.174
    offsets=(Vector((0.,0.,0.)),Vector((.161,0,0)),Vector((0,.161,0)),Vector((-.161,0,0)),Vector((0,-.161,0)))
    result={}
    paths=[]
    for lev,at,root in (("B1",L0,(-7.49,-3.4)),("L1",L1,(DOOR_X,NORTH-.75)),("L2",L2,(2.68,5.005))):
        def ikey(x,y):
            return round(x/interval),round(y/interval)

        @lru_cache(None)
        def gp(i,j):
            return coord(i*interval,j*interval,at)

        @lru_cache(None)
        def open_grid(i,j):
            p=gp(i,j)
            error=support_error(support,p)
            if error is None or error>.028:
                return False
            for shift in offsets:
                q=obstacles.ray_cast(p+shift+Vector((0,0,.050)),Vector((0,0,1)),1.636)[0]
                if q is not None:
                    return False
            return True

        def target(k):
            a,b=k
            probes=sorted((math.hypot(i,j),a+i,b+j) for i in range(-7,8) for j in range(-7,8))
            return next(((p,q) for _,p,q in probes if open_grid(p,q)),None)

        start=target(ikey(*root))
        assert start is not None,(lev,root)
        queue=deque([start])
        prev={start:None}
        while queue:
            current=queue.popleft()
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                n=(current[0]+dx,current[1]+dy)
                if n in prev or not (-76<n[0]<71 and -40<n[1]<53):
                    continue
                if not open_grid(*n):
                    continue
                if blocked(obstacles,gp(*current),gp(*n),.174):
                    continue
                prev[n]=current
                queue.append(n)
        for room in (r for r in model["rooms"] if r["level"]==lev):
            rid=room["id"]
            if rid.startswith("L1-LOOSE"):
                k=1 if rid.endswith("STORE") else 2
                avenue=next(p for p in model["paths"] if p["id"] == f"detached-annex-{k}")
                sequence=[Vector(p) for p in avenue["points"]]
                distance=[support_error(support,p) for p in sequence]
                good=all(v is not None and 0<=v<=.03 for v in distance) and all(
                    not blocked(obstacles,a,b,.145) for a,b in zip(sequence,sequence[1:]))
                result[rid]={"connected":good,"scope":"tested from respective stair and door","stations":len(sequence)}
                continue
            x0,y0,x1,y1=room["local_limits_xy_m"]
            if rid=="L2-CLASS":
                y0=max(y0,-4.04)
            targets=[node for node in prev if x0+.18<node[0]*interval<x1-.18 and y0+.18<node[1]*interval<y1-.18]
            if not targets:
                result[rid]={"connected":False,"bounds":room["local_limits_xy_m"],"reachable_floor_cells":0}
                continue
            selected=min(targets,key=lambda o:math.hypot(o[0]*interval-(x0+x1)/2,o[1]*interval-(y0+y1)/2))
            track=[selected]
            while prev[track[-1]] is not None:
                track.append(prev[track[-1]])
            track.reverse()
            points=[tuple(gp(*key)) for key in track]
            if len(points)<2:
                # Include a second tested adjacent point for a room containing the route root.
                next_place=next(k for k,p in prev.items() if p==selected)
                points.append(tuple(gp(*next_place)))
            used=[Vector(p) for p in points]
            assert all(not blocked(obstacles,a,b,.174) for a,b in zip(used,used[1:]))
            result[rid]={"connected":True,"reachable_floor_cells":len(targets),"stations":len(points),
                         "distance_m":interval*(len(points)-1)}
            paths.append({"id":"door-and-room-"+rid,"level":lev,"points":points,"clearance_m":.174})
    return result,paths


def raw_plan(objects):
    out={}
    for key, z in (("FLOOR-L1",L1),("NORTH-PORCH-DECK",L2)):
        obj=objects[key]
        xyz=[obj.matrix_world@v.co for v in obj.data.vertices]
        out[key]=[[[v.x,v.y] for v in (xyz[i] for i in face.vertices)] for face in obj.data.polygons
                  if all(abs(xyz[i].z-z)<1e-4 for i in face.vertices)]
    return out


def exterior_openings(objects, obstacles):
    apertures=[]
    check_specs={"NORTH-1": (L1, (9.77,7.09,-3.38,-6.10,-.29)),
                 "NORTH-2": (L2, (9.76,7.08,5.015,-.35,-3.38,-6.10))}
    toward_inside=(coord(0.,NORTH-1,0)-coord(0.,NORTH,0)).normalized()
    for key,(level,windows) in check_specs.items():
        shell=index([objects[key]])
        wood=index([objects[key+"-OPENINGS"]])
        for x in windows:
            z=level+1.25
            hit_shell=shell.ray_cast(coord(x,NORTH+.157,z),toward_inside,.714)[0]
            hit_wood=wood.ray_cast(coord(x,NORTH+.157,z),toward_inside,.714)[0]
            apertures.append({"wall":key,"local_center_x_m":x,"z_m":z,"solid_shell_blocks_center":hit_shell is not None,
                              "has_window_frame":hit_wood is not None})
    portal=[]
    for dx in (-.47,0.,.47):
        for dz in (.64,1.48,1.91):
            p=coord(DOOR_X+dx,NORTH+.24,L1+dz)
            ray=obstacles.ray_cast(p,toward_inside,1.02)[0]
            portal.append({"relative_x_m":dx,"relative_z_m":dz,"clear":ray is None})
    edges=[]
    for key,obj in objects.items():
        if obj.get("role")!="wall" or obj.get("component_group") != "外壳":
            continue
        pts=[local(*(obj.matrix_world@v.co).xy) for v in obj.data.vertices]
        mins=[min(p[i] for p in pts) for i in range(2)]
        maxs=[max(p[i] for p in pts) for i in range(2)]
        flat=0 if maxs[0]-mins[0]<maxs[1]-mins[1] else 1
        axis=1-flat
        edges.append({"key":key,"level":obj.get("model_level"),"axis":axis,
                      "plane_center_m":(mins[flat]+maxs[flat])/2,"edge_interval_m":[mins[axis],maxs[axis]]})
    duplicates=[]
    for i,a in enumerate(edges):
        for b in edges[i+1:]:
            long=min(a["edge_interval_m"][1],b["edge_interval_m"][1])-max(a["edge_interval_m"][0],b["edge_interval_m"][0])
            if a["axis"]==b["axis"] and a["level"]==b["level"] and long>.18 and abs(a["plane_center_m"]-b["plane_center_m"])<.1:
                duplicates.append([a["key"],b["key"],long])
    return {"north_window_openings":apertures,"north_main_door_rays":portal,"exterior_wall_segments":edges,
            "overlapping_wall_segments":duplicates}


def physical_contacts(objects):
    site_surface=index([objects["SITE-SURFACE"],objects["NORTH-COURT-PAVERS"]])
    base=index([objects["OUTDOOR-STATUE-BASE"]])
    figure=index([objects["OUTDOOR-STATUE-FIGURE"],objects["OUTDOOR-STATUE-FURNITURE"],objects["OUTDOOR-STATUE-CANE"]])
    step_surface=index([objects["ENTRY-STAIRS"],objects["FLOOR-L1"],objects["SITE-SURFACE"]])
    a,b=math.cos(STATUE_FACING),math.sin(STATUE_FACING)
    bronze=max(v.co.z for v in objects["OUTDOOR-STATUE-BASE"].data.vertices)
    have=[]
    for name,x,y in [("seat_front_r",.355,.248),("seat_front_l",-.355,.248),("seat_rear_r",.355*1.02,-.31),
                     ("seat_rear_l",-.355*1.02,-.31),("right_shoe_heel",.223,.163),("left_shoe_heel",-.223,.163),
                     ("right_shoe_forefoot",.223,.329),("left_shoe_forefoot",-.223,.329),
                     ("cane",.360,.303)]:
        at=coord(STATUE[0]+a*x-b*y,STATUE[1]+b*x+a*y,bronze)
        floor=base.ray_cast(at+Vector((0,0,.071)),Vector((0,0,-1)),.135)[0]
        first=figure.ray_cast(at-Vector((0,0,.017)),Vector((0,0,1)),.11)[0]
        error=None if floor is None or first is None else first.z-floor.z
        have.append({"id":name,"gap_m":error})
    for name,x,y in [("plate_center",0,0),("plate_ne",.47,.43),("plate_nw",-.47,.43),
                     ("plate_se",.47,-.43),("plate_sw",-.47,-.43)]:
        at=coord(STATUE[0]+a*x-b*y,STATUE[1]+b*x+a*y,bronze)
        floor=site_surface.ray_cast(at+Vector((0,0,.075)),Vector((0,0,-1)),.31)[0]
        underside=base.ray_cast(at-Vector((0,0,.144)),Vector((0,0,1)),.184)[0]
        have.append({"id":name,"gap_m":None if floor is None or underside is None else underside.z-floor.z})
    for k,y in enumerate((NORTH+.02,NORTH-.075,NORTH-.155,NORTH-.28)):
        d=support_error(step_surface,coord(DOOR_X,y,L1))
        have.append({"id":f"portal_threshold_{k+1}","gap_m":d})
    statue_in=index([objects["INDOOR-BUST-BASE"]])
    bust=index([objects["INDOOR-BUST-FIGURE"]])
    p=coord(3.82,-1.566,L1+.98)
    board=statue_in.ray_cast(p+Vector((0,0,.070)),Vector((0,0,-1)),.15)[0]
    below=bust.ray_cast(p-Vector((0,0,.025)),Vector((0,0,1)),.15)[0]
    have.append({"id":"indoor_figure_support","gap_m":None if board is None or below is None else below.z-board.z})
    return have


def sculpture_joins(objects):
    a,b=math.cos(STATUE_FACING),math.sin(STATUE_FACING)
    main=objects["OUTDOOR-STATUE-FIGURE"]
    skin=index([main])
    base=max(v.co.z for v in objects["OUTDOOR-STATUE-BASE"].data.vertices)
    joins=[]
    for key,label,limits in (("OUTDOOR-STATUE-CANE","right_hand_to_cane",(.268,.441,.231,.378,.824,.977)),
                             ("OUTDOOR-STATUE-FURNITURE","left_hand_to_chair_armrest",(-.441,-.27,.066,.29,.603,.746))):
        source=objects[key]
        selection=[]
        x0,x1,y0,y1,z0,z1=limits
        for v in source.data.vertices:
            point=source.matrix_world@v.co
            x,y=local(*point.xy)
            x,y=x-STATUE[0],y-STATUE[1]
            x,y=a*x+b*y,-b*x+a*y
            if x0<x<x1 and y0<y<y1 and z0<point.z-base<z1:
                f=skin.find_nearest(point)[3]
                if f is not None:
                    selection.append(f)
        joins.append({"id":label,"examined_vertices":len(selection),"minimum_nearest_surface_m":min(selection,default=None),
                      "vertices_within_4_mm":sum(v<=.004 for v in selection)})
    return joins


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--attach-room-paths",action="store_true")
    parser.add_argument("--skip-rooms",action="store_true")
    parser.add_argument("--strict",action="store_true")
    cli=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    objects={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    support=index(o for o in objects.values() if o.get("walk_role") in ("support","both"))
    obstacles=index(o for o in objects.values() if o.get("walk_role") in ("obstacle","both"))
    filename=HERE/"model.json"
    model=json.loads(filename.read_text(encoding="utf-8"))
    summaries=explicit_routes(model,support,obstacles)
    foot=physical_contacts(objects)
    apertures=exterior_openings(objects,obstacles)
    joins=sculpture_joins(objects)
    ground=[{**r,"support_error_m":support_error(support,Vector(r["xyz"]))} for r in model["site_contacts"]]
    if cli.skip_rooms:
        reservations={}
        paths=[]
    else:
        reservations,paths=trace_rooms(model,support,obstacles)
    end_connections=[]
    true_ground=index([objects["SITE-SURFACE"]])
    for row in model["road_connections"]:
        p=coord(*row["local_xyz_m"])
        x,y,z=row["local_xyz_m"]
        strips=[]
        for dy in (-.66,-.33,0.,.33,.66):
            zline=[]
            for dx in (-.28,-.14,0.,.14,.28):
                v=true_ground.ray_cast(coord(x+dx,y+dy,z+.26),Vector((0,0,-1)),.63)[0]
                zline.append(None if v is None else v.z)
            max_step=max((abs(a-b) for a,b in zip(zline,zline[1:]) if a is not None and b is not None),default=None)
            strips.append({"cross_offset_m":dy,"z_samples_m":zline,"max_height_change_over_0_14m_m":max_step})
        end_connections.append({"road_id":row["road_id"],"design_entry_z_m":p.z,"world_xyz":list(p),
                                "support_difference_m":support_error(support,p),"cross_path_sections":strips})
    passed=(not summaries["failed"] and all(r["connected"] for r in reservations.values()) and
            all(p["gap_m"] is not None and abs(p["gap_m"])<=.015 for p in foot) and
            all(p["minimum_nearest_surface_m"] is not None and p["minimum_nearest_surface_m"]<=.004 for p in joins) and
            all(p["support_error_m"] is not None and p["support_error_m"] <= .03 for p in ground) and
            all(p["support_difference_m"] is not None and p["support_difference_m"] <= .03 for p in end_connections) and
            all(all(z is not None for z in line["z_samples_m"]) and line["max_height_change_over_0_14m_m"] <= .03
                for edge in end_connections for line in edge["cross_path_sections"]) and
            all(not p["solid_shell_blocks_center"] and p["has_window_frame"] for p in apertures["north_window_openings"]) and
            all(p["clear"] for p in apertures["north_main_door_rays"]) and not apertures["overlapping_wall_segments"])
    data={"part_id":model["part_id"],"route_geometry":summaries,"walkable_rooms":reservations,"physical_contacts":foot,
          "sculpture_contacts":joins,"facade_geometry":apertures,"grade_contacts":ground,
          "saved_mesh_floor_footprints":raw_plan(objects),"road_endpoint_readback":end_connections,"passed":passed}
    (HERE/"展室通行与接地实读.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if cli.attach_room_paths:
        model["paths"]=[p for p in model["paths"] if not p["id"].startswith("door-and-room-")]+paths
        filename.write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"explicit_route_issues":summaries["failed"],"floor_calibration_issues":
                      [g for g in ground if g["support_error_m"] is None or g["support_error_m"]>.03],
                      "rooms":[(k,m["connected"]) for k,m in reservations.items()],"support":foot,
                      "grips":joins,"north_openings":apertures["north_window_openings"],
                      "obstructed_door_rays":[p for p in apertures["north_main_door_rays"] if not p["clear"]],
                      "exterior_duplicates":apertures["overlapping_wall_segments"],"road_endpoints":end_connections,
                      "passed":passed},ensure_ascii=False))
    if cli.strict and not passed:
        raise RuntimeError("实际保存网格未通过门窗、室内通行或场地接地复核。")


if __name__=="__main__":
    main()

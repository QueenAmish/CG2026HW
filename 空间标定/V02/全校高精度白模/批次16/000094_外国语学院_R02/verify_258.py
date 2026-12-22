"""Independent saved mesh checks for 258's real holes, seats and evidence-led components."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def vertices(obj):
    return [obj.matrix_world @ vert.co for vert in obj.data.vertices]


def tree(obj):
    return BVHTree.FromPolygons(vertices(obj),[tuple(face.vertices) for face in obj.data.polygons])


def require(test,message):
    if not test:
        raise RuntimeError(message)


def query_down(bvh,xyz,up=.065,depth=.165):
    p=Vector(xyz); p.z+=up
    return bvh.ray_cast(p,Vector((0,0,-1)),depth)[0]


def world(frame,x,y,z):
    t=frame["translation"]
    u=frame["u"]
    v=frame["v"]
    return (t[0]+x*u[0]+y*v[0],t[1]+x*u[1]+y*v[1],z)


def depth_axis(frame,coord):
    t=frame["translation"];u=frame["u"];v=frame["v"]
    dx,dy=coord[0]-t[0],coord[1]-t[1]
    return (dx*u[0]+dy*u[1],dx*v[0]+dy*v[1])


def verify(root):
    model=read(root/"model.json")
    site=read(root/"场地剖面与挖填.json")
    frame=model["transform_local_to_world"]
    from_local=lambda *q:world(frame,*q)
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False,use_scripts=False)
    objects=bpy.data.collections["Campus_Model"].all_objects
    mesh={o["component_id"]:o for o in objects if o.type=="MESH"}

    tested=Counter()
    walls={}
    arch_fails=[]
    for row in model["opening_checks"]:
        key=row["wall"]
        if key not in walls:
            walls[key]=tree(mesh[key])
        a,b=map(Vector,row["points"])
        d=b-a
        if walls[key].ray_cast(a,d.normalized(),d.length)[0] is not None:
            arch_fails.append(row["id"])
        tested[key]+=1
    require(not arch_fails,f"blocked actual wall meshes: {arch_fails}")

    expected={
        "L1-101":268,"L3-315":138,"L2-210":50,"L1-Alumni":36,
        **{f"L3-{room}":35 for room in (311,312,313)},
        **{f"L4-{room}":35 for room in (403,411,412,413)},
        **{f"L4-{room}":60 for room in (406,408,409)}
    }
    seat_count=Counter()
    seat_details={}
    for key,obj in mesh.items():
        room=obj.get("room_id")
        if room not in expected or "seat_centers_json" not in obj:
            continue
        bvh=tree(obj)
        stations=json.loads(obj["seat_centers_json"])
        errors=[]
        for q in stations:
            point=from_local(*q)
            ret=query_down(bvh,point,.076,.118)
            require(ret is not None and abs(point[2]-ret.z)<.023,f"missing seat surface {key} {q}")
            errors.append(abs(point[2]-ret.z))
        seat_count[room]+=len(stations)
        seat_details[key]={"room":room,"seat_count":len(stations),"max_deviation_m":max(errors)}
    require(seat_count==Counter(expected),f"auditorium or assigned classroom seat error {seat_count}")

    roofs={}
    a,b,c,d=model["roof_glazing_local_rect"]
    cx=(a+b)/2.; cy=(c+d)/2.
    for level in model["levels"][1:]:
        o=mesh[level["id"]+"-slab"]
        t=tree(o)
        z=level["floor_z_m"]
        hole=query_down(t,from_local(cx,cy,z),.09,.30)
        floor=query_down(t,from_local(a-1.11,cy,z),.09,.30)
        require(hole is None and floor is not None and abs(floor.z-z)<.004,
                f"atrium and rim not independently clear at {level['id']}")
        roofs[level["id"]]=float(floor.z)
    glass=tree(mesh["roof-258-skylight-glass"])
    planned=model["heights_display_m"]["roof_deck"]
    samples=[]
    for f,g in ((.12,.18),(.31,.45),(.49,.68),(.66,.23),(.87,.83)):
        p=from_local(a+(b-a)*f,c+(d-c)*g,planned+.95)
        item=query_down(glass,p,.028,1.32)
        require(item is not None and item.z>planned+.22,"missing glazed grid in roof")
        samples.append(item.z)

    pier={}
    for key in model["west_columns"]:
        shaft=mesh[key]
        cap=mesh[key+"-capital"]
        podium=mesh[key.rsplit("-shaft",1)[0]+"-shared-podium"]
        pts=vertices(shaft)
        center=[(min(p[i] for p in pts)+max(p[i] for p in pts))*.5 for i in range(2)]
        bottom=min(p.z for p in pts)
        high=max(p.z for p in pts)
        pad=query_down(tree(podium),[*center,bottom],.071,.152)
        cap_bottom=min(p.z for p in vertices(cap))
        require(pad is not None and abs(pad.z-bottom)<.017 and high-cap_bottom>.007,
                f"unconnected stone column {key}")
        shaft_x,shaft_y=map(lambda p:statistics.mean(p),zip(*(depth_axis(frame,v) for v in pts)))
        pier[key]={"shaft_low_z_m":bottom,"shaft_top_z_m":high,"podium_top_z_m":pad.z,
                   "capital_support_overlap_height_m":high-cap_bottom,"axis_local_xy_m":[shaft_x,shaft_y]}
    require(len(pier)==4,"ground portal's pair of columns on each side")

    group=tree(mesh["258-display-ground"])
    foot=tree(mesh["258-wall-footings"])
    embedded=[]
    for row in site["footing_stations"]:
        p=row["xyz"]
        display=query_down(group,p,.091,.283)
        low=query_down(foot,p,.018,.206)
        require(display is not None and low is not None,f"footing lacks contact {row['id']}")
        embedded.append(display.z-low.z)
    require(min(embedded)>=0. and max(embedded)<.16,"footings not contiguous to visible ground")

    treads=Counter()
    for route in model["paths"]:
        label=route["id"]
        if "-to-L" not in label:
            continue
        key=label.split("-to-L")[0]+"-treads"
        obj=mesh[key]
        t=tree(obj)
        per=obj["rise_count"]//2
        stations=route["points"][3:3+per]+route["points"][5+per:5+2*per]
        for q in stations:
            ret=query_down(t,q,.041,.099)
            require(ret is not None and abs(ret.z-q[2])<.008,f"flight support missing {key}")
        treads[label]=len(stations)

    history=[o for o in mesh.values() if "case_number" in o]
    require(len(history)==15 and {obj["case_number"] for obj in history}==set(range(1,16)),
            "Museum fixture request incomplete")
    desk=mesh["atrium-dai-carved-bust"]
    plinth=mesh["atrium-dai-granite-base"]
    pz=max(p.z for p in vertices(plinth))
    dz=min(p.z for p in vertices(desk))-pz
    require(abs(dz)<.018,"statue base disconnected from its podium")
    shape=vertices(desk)
    spans=[max(item[i] for item in shape)-min(item[i] for item in shape) for i in range(3)]
    face_index=Counter(tuple(sorted(edge)) for polygon in desk.data.polygons for edge in polygon.edge_keys)
    boundary=sum(count==1 for count in face_index.values())
    nonmanifold=sum(count!=2 for count in face_index.values())
    require("tripo_input_sha256" in desk and boundary==0 and nonmanifold==0,
            "Sculpture must be the closed same-object mesh")
    graph=[[] for v in desk.data.vertices]
    for a,b in face_index:
        graph[a].append(b)
        graph[b].append(a)
    visit={0}
    pending=[0]
    for i in pending:
        for j in graph[i]:
            if j not in visit:
                visit.add(j)
                pending.append(j)
    require(len(visit)==len(graph),"Retained sculpture surfaces are separate shells")
    bust_surface,plinth_surface=tree(desk),tree(plinth)
    proposed=[]
    recesses=[]
    for y in (-.58,-.40,-.20,0,.20,.40,.58):
        for u in (-.22,-.17,-.11,0.,.11,.17,.22):
            station=from_local(23.12+u,25.96+y,pz)
            under=bust_surface.ray_cast(Vector((station[0],station[1],pz-.026)),
                                         Vector((0,0,1)),.053)[0]
            if under is None:
                continue
            stone=query_down(plinth_surface,station,.026,.057)
            require(stone is not None and under.z-stone.z>=-.0001,
                    f"Bust penetrates or misses the stone seat at {station}")
            sample=(u,y,under.z-stone.z)
            (proposed if sample[-1]<.002 else recesses).append(sample)
    floor_area=sum(poly.area for poly in desk.data.polygons if
                   all(abs(shape[i].z-pz)<.000034 for i in poly.vertices))
    print("Bust underside",len(proposed),"contact probes",len(recesses),"recessed probes",
          "area",round(floor_area,5),"m2",flush=True)
    require(len(proposed)>=18 and len({r[1] for r in proposed})==7 and floor_area>.25,
            f"Too little distributed support under the bust: {proposed}")
    glasses=mesh["atrium-dai-spectacles"]
    glass_mesh=vertices(glasses)
    spectacle_close=0
    for i in range(0,len(glass_mesh),8):
        distance=bust_surface.find_nearest(glass_mesh[i])[3]
        if distance is not None and distance<.018:
            spectacle_close+=1
    require(spectacle_close>70,"Front spectacle rims do not follow the sculpted face")

    glazing=tree(mesh["west-continuous-curtain-glass"])
    mullion=tree(mesh["west-continuous-curtain-frame"])
    outline=read(root/"campus_input.json")["frozen_plan"]["coordinates"][0]
    _,end_y=depth_axis(frame,outline[0])
    center=end_y*.5
    start_y=center-3.042
    zlow=model["levels"][1]["floor_z_m"]+.014
    zhigh=model["levels"][5]["floor_z_m"]-.014
    run=6.084/6.
    tall=(zhigh-zlow)/15.
    east_dir=Vector((frame["u"][0],frame["u"][1],0.))
    panes=[]
    for row in range(15):
        for col in range(6):
            y=start_y+(col+.5)*run
            z=zlow+(row+.51)*tall
            hit=glazing.ray_cast(Vector(from_local(-.77,y,z)),east_dir,1.5)[0]
            require(hit is not None,f"Missing physical curtain pane {col+1}/{row+1}")
            panes.append(depth_axis(frame,hit)[0])
    mullion_tests=0
    for i in range(7):
        for fraction in (.11,.29,.49,.76,.94):
            p=from_local(-.36,start_y+i*run, zlow+(zhigh-zlow)*fraction)
            hit=mullion.ray_cast(Vector(p),east_dir,1.5)[0]
            require(hit is not None,"Curtain mullion discontinuity")
            mullion_tests+=1

    return {"passed":True,"building":model["part_id"],"saved_sha256":hashlib.sha256((root/"model.blend").read_bytes()).hexdigest(),
            "outer_arch_and_window_checks":sum(tested.values()),"seat_totals":dict(seat_count),
            "seat_row_physical_readback":seat_details,"all_verified_seats":sum(seat_count.values()),
            "roof_ring_floor_z_m":roofs,"skylight_five_surface_samples_m":samples,
            "west_column_joins":pier,"footing_sample_count":len(embedded),
            "footing_embed_m":[min(embedded),max(embedded)],"verified_stair_treads":sum(treads.values()),
            "hall_gallery_fixture_case_count":len(history),
            "curtain_wall":{"pane_hits":len(panes),"continuous_mullion_hits":mullion_tests,
                            "glass_x_hit_range_m":[min(panes),max(panes)]},
            "statue":{"state":"same-object reconstruction; sides and rear inferred",
                      "base_delta_m":dz,"mesh_faces":len(desk.data.polygons),"mesh_vertices":len(shape),
                      "connected_shells":1,"boundary_edge_count":boundary,
                      "nonmanifold_edge_count":nonmanifold,"world_axis_size_m":spans,
                      "eyewear_surface_sample_count":spectacle_close,
                      "planar_underside_contact_area_m2":floor_area,
                      "underside_local_recess_samples":len(recesses),
                      "plinth_contact_probes":[{"local_dx_m":x,"local_dy_m":y,"gap_m":g} for x,y,g in proposed]}}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("building",type=Path)
    cli.add_argument("--output",type=Path)
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    result=verify(args.building)
    if args.output:
        args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in result.items() if k!="seat_row_physical_readback"},
                     ensure_ascii=False))

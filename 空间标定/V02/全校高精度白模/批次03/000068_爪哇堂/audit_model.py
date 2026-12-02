"""Check actual openings, carving, supporting slab, contours and framing after re-opening."""

import gzip
import hashlib
import json
from collections import Counter
from itertools import product
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
M=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
D=M["design_representation"]
F=D["basis"]
ORIGIN=Vector((*F["origin"],0))
X=Vector((*F["x_hat"],0))
Y=Vector((*F["y_hat"],0))
Z=Vector((0.,0.,1.))
FLOOR={p["id"]:p["floor_z_m"] for p in M["levels"]}


def require(x,note):
    if not x:
        raise ValueError(note)


def world(x,y,z):
    return ORIGIN+x*X+y*Y+z*Z


def local(p):
    q=p-ORIGIN
    return (q.dot(X),q.dot(Y),p.z)


def geometry(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices],[tuple(f.vertices) for f in obj.data.polygons]


def tree(o):
    return BVHTree.FromPolygons(*geometry(o))


def edge_counts(faces):
    return Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))


def ray(t,x,y,z,d,l):
    return t.ray_cast(world(x,y,z),d,l)[0]


def thresholds(mesh):
    L1=FLOOR["L1"]
    face=tree(mesh["north-bearing-wall"])
    slab=mesh["floor-L1"]
    require(set(edge_counts(geometry(slab)[1]).values())=={2},"L1 slab is not one closing shell")
    floor=tree(slab)
    pillars=[]
    tests,step_hits,podium_hits=[],[],0
    for k in D["portal_approach_display"]:
        x,name=k["x"],k["name"]
        struct=mesh["north-"+name+"-closed-steps"]
        steps=tree(struct)
        require(set(edge_counts(geometry(struct)[1]).values())=={2},f"Step shell is open on {name}")
        pod=tree(mesh["north-"+name+"-stone-podium"])
        for i in range(k["treads"]):
            y=k["landing"]+(k["treads"]-i-.5)*k["run_m"]
            z=k["toe_z"]+(i+1)*k["rise"]
            for t in (-.87,-.39,0,.38,.86):
                q=ray(steps,x+t,y,z+.075,-Z,.12)
                require(q is not None and abs(q.z-z)<.0001,f"Missing {name} tread {i}")
                step_hits.append({"side":name,"step":i+1,"xyz":list(q)})
        for v in (6.95,7.27,7.59,7.635,7.656,7.75,8.08,(7.645+k["landing"])*.5,k["landing"]-.041):
            for t in (-.517,-.33,-.17,0.,.196,.365,.519):
                q=ray(floor,x+t,v,L1+.08,-Z,.10)
                require(q is not None and abs(q.z-L1)<.00006,f"{name} threshold is unlevel or has a hole")
                other=ray(steps,x+t,v,L1+.08,-Z,.087)
                require(other is None,f"Coplanar step at {name}, {v}")
                tests.append({"side":name,"local_xyz_m":[x+t,v,L1],"world_xyz_m":list(q)})
        a=ray(steps,x,k["landing"]+.003,L1+.067,-Z,.13)
        b=ray(floor,x,k["landing"]-.003,L1+.067,-Z,.13)
        require(a and b and abs(a.z-b.z)<.00006,f"{name} deck and last step do not meet")
        for u in (-1,1):
            for v in (7.81,8.12,8.40):
                for h in (15.69,15.93,16.13):
                    q=ray(pod,x+u*1.60,v,h,-u*X,.64)
                    require(q is not None,f"Suspended platform side at {name}, {v}")
                    podium_hits+=1
        opened=tree(mesh["north-"+name+"-arched-door"])
        for h in (.41,1.11,1.60,2.04,2.38):
            q=ray(face,x,8.42,L1+h,-Y,1.36)
            r=ray(opened,x,8.42,L1+h,-Y,1.49)
            require(q is None and r is None,f"A visible portal is blocked: {name}, {h}")
        require(ray(face,x,8.42,L1+2.67,-Y,1.18),"The voussoir wall has no head")
        pillars.append({"side":name,"count":k["treads"],"nominal_rise_m":k["rise"],
                        "deck_readback_m":b.z,"step_to_deck_difference_m":abs(a.z-b.z)})
    require(ray(face,0.,8.46,L1+1.53,-Y,1.20) is not None,
            "The middle plaque wall has an unintended door")
    return {"entrances":pillars,"threshold_samples":tests,"tread_samples":step_hits,
            "podium_test_count":podium_hits,"centre_wall_is_solid":True}


def carving_and_openwork(scene,mesh):
    slate=mesh["java-plaque-stone"]
    board=tree(slate)
    depsgraph=bpy.context.evaluated_depsgraph_get()
    face=D["plaque_engraving_setup"]["face_v_m"]
    carves=[]
    facade=tree(mesh["north-bearing-wall"])
    backing=[]
    for level in ("L1","L2","L3"):
        l=FLOOR[level]
        storey=tree(mesh["floor-"+level])
        for u in (-.315,.315):
            for z in (l-.198,l-.124,l-.049):
                a=ray(facade,u,7.94,z,-Y,.8)
                b=ray(storey,u,7.94,z,-Y,.8)
                require(a is not None and b is not None,"Missing backing connection at the slab")
                gap=local(a)[1]-local(b)[1]
                require(.010<gap<.030,f"A slab edge is coplanar with the plaque backing: {level}")
                backing.append(gap)
    for character,x0,z0,w,h in (("爪",-.023,22.604,.344,.352),("哇",-.011,22.166,.375,.319),("堂",-.024,21.729,.363,.363),
                                 ("容",.181,21.634,.115,.118),("庚",.181,21.478,.116,.119)):
        ds=[]
        for i in range(29):
            for j in range(29):
                x=x0+w*((i+.34)/29-.5)
                z=z0+h*((j+.61)/29-.5)
                q=ray(board,x,face+.11,z,-Y,.15)
                require(q is not None,"The slate was perforated by the engraving")
                depth=face-local(q)[1]
                if depth>.009:
                    full,visible,_,_,obj,_=scene.ray_cast(depsgraph,world(x,face+.08,z),-Y,distance=.12)
                    require(full and obj.get("component_id")==slate.get("component_id") and (q-visible).length<.0025,
                            f"Letter {character} catches another object before entering the carved stone")
                    ds.append(depth)
        require(len(ds)>45 and .016<max(ds)<.023,f"No actual 3D engraving for {character}")
        carves.append({"character":character,"recessed_probe_count":len(ds),"actual_max_recess_m":max(ds)})
    W=tree(mesh["north-bearing-wall"])
    G=tree(mesh["north-live-vents"])
    h=FLOOR["L1"]
    vent=[]
    for centre in (-.554,.554):
        behind=ray(W,centre,8.4,h+1.093,-Y,1.28)
        require(behind is None,"A hidden solid brick backing blocks a photographed ventilation aperture")
        n,blocked,free=0,0,0
        for i in range(27):
            for j in range(27):
                x=centre-.278+i*.556/26
                z=h+.864+j*.489/26
                p=ray(G,x,7.89,z,-Y,.56)
                n+=1
                if p is None:
                    free+=1
                else:
                    blocked+=1
        require(min(free,blocked)>n*.13,"Vent has no geometric openwork")
        vent.append(dict(centre_x=centre,open_rays=free,grille_rays=blocked))
    return carves,vent,{"stations":len(backing),"minimum_cover_m":min(backing),"maximum_cover_m":max(backing)}


def roof(mesh):
    o=mesh["hipped-roof-surface"]
    V,P=geometry(o)
    counts=edge_counts(P)
    require(set(counts.values())=={2},"Hipped roof is not closed at the valleys")
    vals=[local(p) for p in V]
    bounds=[[fun(v[k] for v in vals) for k in (0,1)] for fun in (min,max)]
    projected=0.
    for f in P:
        p=[vals[i] for i in f]
        A=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))*.5
        projected+=max(0.,A)
    require(abs(projected-(bounds[1][0]-bounds[0][0])*(bounds[1][1]-bounds[0][1]))<.005,
            "The union of the hips leaves an opening or covers land twice")
    T=tree(o)
    C=tree(mesh["l4-retreated-north"])
    closings=[]
    for x in (-17.6,-13.1,-9.22,-6.38,-4.0,-.78,2.35,5.94,8.86,12.56,17.63):
        q=ray(T,x,6.76,34.,-Z,12.)
        require(q is not None,"No real roof on an architectural support")
        R=ray(C,x,7.16,q.z-.24,-Y,.62)
        require(R is not None,f"No connection of roof to the L4 wall at {x}")
        closings.append(list(R))
    peaks=[]
    for x in (-13.18,0.,13.18):
        q=ray(T,x,.11,34.,-Z,10.)
        require(q is not None,"A crest is absent")
        peaks.append({"local_x":x,"actual_z_m":q.z})
    return {"plan_limits_local_m":bounds,"top_projection_m2":projected,
            "single_closed_shell":True,"tested_wall_to_eave_join_count":len(closings),"crest_rays":peaks,
            "component_edges":len(counts)}


def grade_and_views(scene,mesh):
    obj=mesh["site-ground"]
    V,F=geometry(obj)
    w=[local(p) for p in V]
    site=tree(obj)
    enclosure=edge_counts(F)
    results=[]
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as handle:
        frozen=json.load(handle)
    T=BVHTree.FromPolygons(frozen["vertices"],frozen["faces"],all_triangles=True)
    for g in D["portal_approach_display"]:
        x=g["x"]
        road=g["road_y"]
        id=g["name"]
        sides=[]
        vals=[]
        for d in (.079,.32,.62,.91,1.109):
            for u in (-.96,-.41,.06,.57,.94):
                q=ray(site,x+u,road+d,23.,-Z,12.)
                a=ray(T,x+u,road+d,23.,-Z,12.)
                require(q is not None and a is not None and abs(q.z-a.z)<.0025,
                        f"Frozen street level changed at {id} {d} {u}")
                vals.append(abs(q.z-a.z))
        n=max(4,round((road-9.849)/.14))
        levels=[]
        for v in [9.849+(road-9.849)*i/n for i in range(n+1)]:
            p=ray(site,x,v,23.,-Z,12.)
            require(p is not None,f"Approach {id} loses surface continuity")
            levels.append([v,p.z])
        worst=max(abs((a[1]-b[1])/(a[0]-b[0])) for a,b in zip(levels,levels[1:]))
        require(worst<.197,f"Excess grade at the approach {id} {worst}")
        for (a,b),count in enclosure.items():
            if all(abs(w[q][0]-x)<1.36 and 9.879<w[q][1]<road-.31 for q in (a,b)):
                sides.append(count)
        require(sides and set(sides)=={2},f"Distributed paving seam is inconsistent in {id}")
        results.append({"side":id,"matched_inner_paving_edges":len(sides),"road_stations":len(vals),
                        "max_road_height_difference_m":max(vals),"peak_sampled_absolute_running_grade":worst,
                        "approach_profile":levels})
    pts=[]
    for q in mesh.values():
        if q.get("review_collection") not in ("Exterior","Roof"):
            continue
        p=[local(v) for v in geometry(q)[0]]
        outer=[(min(v[i] for v in p),max(v[i] for v in p)) for i in range(3)]
        pts.extend(world(*x) for x in product(*outer))
    scene.render.resolution_x=1450
    scene.render.resolution_y=970
    photos={}
    for name in ("east","west","north","south"):
        s=scene.objects[name]
        p=[world_to_camera_view(scene,s,v) for v in pts]
        lo,hi=[[fn(v[i] for v in p) for i in (0,1)] for fn in (min,max)]
        require(min(lo)>.035 and max(hi)<.965,f"Building clips in {name}: {lo}, {hi}")
        photos[name]={"bounds":[lo,hi]}
    deps=bpy.context.evaluated_depsgraph_get()
    for name in ("wall_site","west_threshold","east_threshold"):
        cam=scene.objects[name]
        P=cam.data.view_frame(scene=scene)
        x0,x1=min(v.x for v in P),max(v.x for v in P)
        y0,y1=min(v.y for v in P),max(v.y for v in P)
        vector=cam.matrix_world.to_quaternion()@(-Z)
        first=[]
        for u,v in product((.09,.259,.5,.743,.91),(.819,.882,.937,.968)):
            p=Vector((x0+u*(x1-x0),y1-v*(y1-y0),P[0].z))
            hit,_,_,_,obj,_=scene.ray_cast(deps,cam.matrix_world@p,vector,distance=140.)
            require(hit and obj.get("component_id")!="site-trim",f"Crop front intersects a contact camera {name}")
            first.append(obj.get("component_id"))
        photos[name]={"actual_foreground_geometry":dict(Counter(first))}
    return results,photos


def headroom(scene):
    depsgraph=bpy.context.evaluated_depsgraph_get()
    hits=[]
    n=0
    for e in M["paths"]:
        for i,p in enumerate(e["points"]):
            a=Vector(p)
            hit,q,_,_,o,_=scene.ray_cast(depsgraph,a+Z*.024,Z,distance=2.64)
            n+=1
            if hit:
                hits.append((q.z-a.z,e["id"],i,o.get("component_id")))
    worst=min(hits)
    require(worst[0]>1.98,f"Standing height does not clear the tested route {worst}")
    return {"rays":n,"hit_count":len(hits),"minimum_m":worst[0],"minimum_route":worst[1],
            "station":worst[2],"component":worst[3]}


def workspaces(mesh):
    boards,monitors=[],0
    for level,rooms in D["actual_room_bounds_local_preview"].items():
        partitions=tree(mesh[level.lower()+"-partition-shell"])
        for room in rooms:
            if room["kind"] not in {"graduate","meeting"}:
                continue
            a,b,c,d=room["bounds"]
            side=room["side"]
            v=(b+d)*.5+.29*side
            lamp_level=FLOOR[level]+1.55
            unit=mesh[room["id"]+"-fixture"]
            object_tree=tree(unit)
            edge,direction=(a+.245,-1) if c>18.3 else (c-.245,1)
            face=ray(object_tree,edge,v,lamp_level,direction*X,.225)
            wall=ray(partitions,edge,v,lamp_level,direction*X,.28)
            require(face is not None and wall is not None,f"No backing wall for a writing board {room['id']}")
            behind=(local(wall)[0]-local(face)[0])*direction
            require(.008<behind<.089,f"Writing board is detached or buried {room['id']}")
            boards.append({"room_id":room["id"],"face_to_wall_m":behind})
            if room["kind"]!="graduate":
                continue
            xs=2 if c-a<4.6 else 3
            nodes={i for f in unit.data.polygons if unit.data.materials[f.material_index].name=="glass_matte"
                   for i in f.vertices}
            panels=[local(unit.matrix_world@unit.data.vertices[i].co) for i in nodes]
            for j in range(xs):
                x=a+(j+.5)*(c-a)/xs
                for y in (side*3.22,side*5.18):
                    front=[(P[1]-y)*side for P in panels if abs(P[0]-x)<.285 and abs(P[1]-y)<.13]
                    require(front and -.059<min(front)<=max(front)<-.037,
                            f"Monitor does not face the seated side in {room['id']}")
                    monitors+=1
    beams=[-17.86+i*2.54 for i in range(15)]
    ceilings=["l4-corridor-fluorescents",*[r["id"]+"-fixture" for r in D["actual_room_bounds_local_preview"]["L4"]]]
    lights=[]
    for key in ceilings:
        o=mesh[key]
        nodes={i for f in o.data.polygons if o.data.materials[f.material_index].name=="fixture_light" for i in f.vertices}
        for i in nodes:
            x=local(o.matrix_world@o.data.vertices[i].co)[0]
            lights.append(min(abs(x-a)-.062 for a in beams))
    require(lights and min(lights)>.075,"A fourth-floor light intersects an exposed beam")
    return {"mounted_writing_boards":boards,"screen_orientation_checks":monitors,
            "l4_light_diffuser_vertex_count":len(lights),"minimum_l4_diffuser_clearance_to_beam_m":min(lights)}


def final():
    p=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
    S=bpy.context.scene
    mesh={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    gates=thresholds(mesh)
    carving,vent,backing=carving_and_openwork(S,mesh)
    cap=roof(mesh)
    site,cameras=grade_and_views(S,mesh)
    height=headroom(S)
    stations=workspaces(mesh)
    require(not any(o.type=="FONT" for o in S.objects),"The model requires an external font")
    lower=[]
    for k in ("north-bearing-wall","lower-wall-east","lower-wall-west","lower-wall-south"):
        o=mesh[k]
        m={i for f in o.data.polygons if o.data.materials[f.material_index].name=="mortar" for i in f.vertices}
        lower.extend(local(o.matrix_world@o.data.vertices[i].co) for i in m)
    data={"passed":True,"part_id":M["part_id"],"model_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),
          "mesh_objects":len(mesh),"mesh_faces":sum(len(o.data.polygons) for o in mesh.values()),
          "wall_envelope_readback_m":[[fn(v[i] for v in lower) for i in (0,1)] for fn in (min,max)],
          "engraving":carving,"slab_behind_face":backing,"ventilator_tests":vent,"roof":cap,"thresholds":gates,"ground":site,
          "four_full_elevations":cameras,"standing_clearance":height,"workspace_geometry":stations}
    (ROOT/"专项回读.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Actual stone engraving on all five glyphs, two open ceramic vents, "
          f"{len(gates['threshold_samples'])} actual threshold supports and closed roof.")


if __name__=="__main__":
    final()

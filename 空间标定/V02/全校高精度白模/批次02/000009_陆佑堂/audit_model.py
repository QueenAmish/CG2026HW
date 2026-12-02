"""Independent geometric checks on the saved Blender model, openings, roof and photo frusta."""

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
REF=D["basis"]
ORIGIN=Vector((*REF["origin"],0))
X=Vector((*REF["x_hat"],0))
Y=Vector((*REF["y_hat"],0))
Z=Vector((0.,0.,1.))
HEIGHTS={r["id"]:r["floor_z_m"] for r in M["levels"]}


def require(test,message):
    if not test:
        raise ValueError(message)


def world(x,y,z):
    return ORIGIN+x*X+y*Y+z*Z


def local(p):
    q=p-ORIGIN
    return (q.dot(X),q.dot(Y),p.z)


def points(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices]


def faces(obj):
    return [tuple(p.vertices) for p in obj.data.polygons]


def tree(obj):
    return BVHTree.FromPolygons(points(obj),faces(obj))


def manifold(obj):
    k=Counter(tuple(sorted((a,b))) for f in faces(obj) for a,b in zip(f,f[1:]+f[:1]))
    return bool(k) and set(k.values())=={2}


def horizontal_ray(target,start,vector,length):
    return target.ray_cast(world(*start),vector,length)


def support_check(mesh,sections):
    rs=[]
    for level,component,axis,starts,sides in sections:
        obj=mesh[component]
        z=HEIGHTS[level]
        surface=tree(obj)
        candidates={}
        for k,o in mesh.items():
            if o.get("walk_role") not in ("support","both"):
                continue
            B=[(o.matrix_world@Vector(v)).z for v in o.bound_box]
            if min(B)<=z+.06 and max(B)>=z-.002:
                candidates[k]=tree(o)
        for u in starts:
            for v in sides:
                x,y=(u,v) if axis=="X" else (v,u)
                W=world(x,y,z+.048)
                hit=surface.ray_cast(W,-Z,.12)[0]
                require(hit is not None and abs(hit.z-z)<.0001, f"No support at {level}, {(x,y)}")
                occurrences=[k for k,t in candidates.items() if t.ray_cast(W,-Z,.051)[0] is not None]
                require(occurrences==[component],f"Coplanar layers at {level}, {(x,y)}: {occurrences}")
                rs.append({"level":level,"floor":component,"crossing_axis":axis,"local_xyz_m":[x,y,z],
                           "actual_world_xyz_m":list(hit),"top_difference_m":abs(hit.z-z)})
    return rs


def facade_checks(mesh):
    W=tree(mesh["lower-wall-east"])
    shade=tree(mesh["openings-east"])
    z=HEIGHTS["L1"]
    centres=[-6.17,-3.085,0.,3.085,6.17]
    for v in centres:
        hole=horizontal_ray(W,(20.1,v,z+1.66),-X,1.0)
        require(hole[0] is None,f"An east arch was filled: {v}")
        panel=horizontal_ray(shade,(20.1,v,z+1.66),-X,1.0)[0]
        require((v==0 and panel is None) or (v!=0 and panel is not None),f"An opening window treatment broke: {v}")
    below=[horizontal_ray(W,(20.20,0.,z+h),-X,1.3)[0] is None for h in (.48,1.1,1.69,2.15,2.78)]
    require(all(below),"East public arch is obstructed")
    require(horizontal_ray(W,(20.20,0.,z+3.11),-X,1.3)[0] is not None,"East arch head is unsupported")
    for fac,P in (("east",(18.65,0)),("south",(0,-6.82))):
        b=tree(mesh["upper-room-wall-"+fac])
        direction=-X if fac=="east" else Y
        for level in ("L3","L4"):
            T=horizontal_ray(b,(*P,HEIGHTS[level]+1.31),direction,1.35)[0]
            require(T is None,f"Gallery threshold has a filled door: {fac}/{level}")
    require(manifold(mesh["east-three-stone-treads"]) and manifold(mesh["floor-L1"]),
            "The main stair or threshold floor is not a closed mesh")
    # Actual line of travel across the final tread and landing slab, within both independent supports.
    P0=tree(mesh["east-three-stone-treads"]).ray_cast(world(21.604,0,z+.044),-Z,.20)[0]
    P1=tree(mesh["floor-L1"]).ray_cast(world(21.596,0,z+.044),-Z,.20)[0]
    require(P0 is not None and P1 is not None and abs(P0.z-P1.z)<.0001,"Stair top ledge is not flush")
    base=tree(mesh["east-entry-podium"])
    side_probes=[]
    for s in (-1,1):
        for x in (19.71,20.18,20.68,21.08,21.49):
            for h in (16.19,16.30,16.36):
                q=horizontal_ray(base,(x,2.31*s,h),-s*Y,.77)[0]
                require(q is not None,f"Entry slab has an unsupported side: {x,h,s}")
                side_probes.append(list(q))
    result=D["site_forming_display_only"]
    steps=tree(mesh["east-three-stone-treads"])
    detected=[]
    for k in range(3):
        x=22.62-(k+.5)*result["east_tread_run_m"]
        h=result["east_approach_orig_m"]+(k+1)*result["east_tread_rise_m"]
        for y in (-1.27,-.61,.018,.64,1.26):
            q=steps.ray_cast(world(x,y,h+.058),-Z,.095)[0]
            require(q is not None and abs(q.z-h)<.00005,f"Missing east tread at {k,x,y}")
            detected.append(list(q))
    return {"east_arches":len(centres),"east_counted_glazed_arches":len(centres)-1,
            "east_open_portal_height_rays":len(below),"maximum_landing_joint_gap_m":abs(P0.z-P1.z),
            "galleries_opened":4,"podium_side_rays":len(side_probes),
            "three_stair_support_rays":len(detected)}


def roof_checks(mesh):
    m=mesh["roof-closed-surfaces"]
    rt=tree(m)
    pitch=18.57
    eave_x=21.67
    hip_width=5.48
    eave_v=10.0275
    nearby=[]
    for side in (-1,1):
        for north in (-1,1):
            for i in range(1,10):
                t=i/11
                x=side*(pitch+(eave_x-pitch)*t)
                y=north*(hip_width+(eave_v-hip_width)*t)
                hits=[rt.ray_cast(world(x+q,y,42.),-Z,16.)[0] for q in (-.021,.021)]
                require(all(a is not None for a in hits),f"Roof seam gap at {x,y}")
                span=abs(hits[0].z-hits[1].z)
                require(span<.075,f"Roof lip mismatch at {x,y}: {span}")
                nearby.append({"xy":[x,y],"abs_difference_across_4cm_m":span})
    gt=tree(mesh["roof-gable-structure"])
    gables=0
    for sign in (-1,1):
        for y in (-4.59,-2.57,-.47,1.65,4.49):
            at=rt.ray_cast(world(sign*(pitch-.039),y,42),-Z,16)[0]
            require(at is not None,"No main roof just above the gable")
            q=horizontal_ray(gt,(sign*20.55,y,at.z-.26),-sign*X,2.51)[0]
            require(q is not None,f"Unsealed gable at ({sign},{y})")
            gables+=1
    P=[local(v) for v in points(m)]
    roof_projection=0.
    for f in faces(m):
        # Counter-clockwise upward face area after projection. Vertical fascia and undersides are excluded.
        Q=[P[q] for q in f]
        signed=.5*sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(Q,Q[1:]+Q[:1]))
        if signed>1e-8:
            roof_projection+=signed
    bounds=[[op(v[i] for v in P) for i in range(2)] for op in (min,max)]
    roof_area=(bounds[1][0]-bounds[0][0])*(bounds[1][1]-bounds[0][1])
    require(abs(roof_area-roof_projection)<.015,f"Roof coverage is incomplete: {roof_area}/{roof_projection}")
    top_z=max(p.z for o in mesh.values() if o.get("review_collection")=="Roof" for p in points(o))
    return {"toes_seam_probe_count":len(nearby),"max_height_difference_at_hip_probes_m":max(r["abs_difference_across_4cm_m"] for r in nearby),
            "gable_connection_rays":gables,"actual_plan_box_m":bounds,"actual_top_surface_projection_m2":roof_projection,
            "roof_top_decoration_level_m":top_z}


def presentation_checks(scene,mesh):
    c=[o for o in mesh.values() if o.get("review_collection") in ("Exterior","Roof")]
    pts=[]
    for o in c:
        p=[local(v) for v in points(o)]
        # Use the building axes of the elevation cameras. World-axis AABBs inflate
        # these orthographic margins for an oblique footprint.
        bound=[(min(v[i] for v in p),max(v[i] for v in p)) for i in range(3)]
        pts.extend(world(*v) for v in product(*bound))
    scene.render.resolution_x=1450
    scene.render.resolution_y=970
    result={}
    for name in ("east","west","north","south"):
        cam=scene.objects[name]
        p=[world_to_camera_view(scene,cam,v) for v in pts]
        extents=[list(op(v[i] for v in p) for i in (0,1)) for op in (min,max)]
        require(min(extents[0])>.04 and max(extents[1])<.96,f"Elevation clips at {name}: {extents}")
        result[name]={"min_fraction":extents[0],"max_fraction":extents[1]}
    checks={}
    dg=bpy.context.evaluated_depsgraph_get()
    for name in ("wall_site","west_contact"):
        cam=scene.objects[name]
        frame=cam.data.view_frame(scene=scene)
        a,b=min(v.x for v in frame),max(v.x for v in frame)
        top,bottom=max(v.y for v in frame),min(v.y for v in frame)
        view=cam.matrix_world.to_quaternion()@(-Z)
        parts=[]
        for v in (.805,.854,.903,.942):
            for u in (.09,.23,.50,.74,.92):
                p=cam.matrix_world@Vector((a+(b-a)*u,top-(top-bottom)*v,frame[0].z))
                hit,loc,_,_,obj,_=scene.ray_cast(dg,p,view,distance=130.)
                require(hit and obj.get("component_id")!="site-trim",f"Visible presentation crop in {name} at {u,v}")
                parts.append(obj.get("component_id"))
        checks[name]=dict(Counter(parts))
    return result,checks


def standing_clearance(scene):
    depsgraph=bpy.context.evaluated_depsgraph_get()
    slotted=[]
    rays=0
    for route in M["paths"]:
        for i,row in enumerate(route["points"]):
            foot=Vector(row)
            hit,at,_,_,ob,_=scene.ray_cast(depsgraph,foot+Z*.038,Z,distance=2.58)
            rays+=1
            if hit:
                slotted.append((at.z-foot.z,route["id"],i,ob.get("component_id")))
    require(slotted,"No overhead geometry was returned for the normal walking checks")
    low=min(slotted)
    require(low[0]>=1.98,f"Standing-height clearance failed: {low}")
    return {"vertical_rays":rays,"overhead_hits":len(slotted),"least_hit_clearance_m":low[0],
            "least_route":low[1],"least_station_index":low[2],"least_component":low[3]}


def main():
    filename=ROOT/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(filename),load_ui=False)
    scene=bpy.context.scene
    mesh={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    verify=facade_checks(mesh)
    rules=[("L1","floor-L1","X",(18.53,18.93,19.18,19.34,19.53,19.593,19.613,19.81,20.12,20.49,20.95,21.37),
            (-.91,-.76,-.48,-.16,.016,.31,.61,.83,.94))]
    for s in ("L3","L4"):
        rules.extend([(s,"floor-"+s,"X",(17.73,18.03,18.17,18.23,18.42,18.89),(-.47,-.17,0.,.16,.44)),
                      (s,"floor-"+s,"Y",(-6.12,-6.24,-6.41,-6.49,-6.58,-7.02),(-.47,-.17,0.,.15,.47))])
    contact=support_check(mesh,rules)
    crown=roof_checks(mesh)
    frusta,grade_frames=presentation_checks(scene,mesh)
    headroom=standing_clearance(scene)
    actual_wall=[]
    for key in ("lower-wall-east","lower-wall-west","lower-wall-north","lower-wall-south"):
        o=mesh[key]
        subset={i for p in o.data.polygons if o.data.materials[p.material_index].name=="mortar" for i in p.vertices}
        actual_wall.extend(local(o.matrix_world@o.data.vertices[i].co) for i in subset)
    ground=mesh["site-ground"]
    p=[local(v) for v in points(ground)]
    borders=Counter(tuple(sorted((a,b))) for f in faces(ground) for a,b in zip(f,f[1:]+f[:1]))
    i=[v for (a,b),v in borders.items() if 22.65<min(p[a][0],p[b][0]) and max(p[a][0],p[b][0])<28.24
       and max(abs(p[a][1]),abs(p[b][1]))<2.4]
    require(i and set(i)=={2},"East paving is not shared at clipped internal edges")
    require(not any(o.type=="FONT" for o in scene.objects),"An inscription needs an external font")
    r={"passed":True,"part_id":M["part_id"],"model_sha256":hashlib.sha256(filename.read_bytes()).hexdigest(),
       "actual_mesh_objects":len(mesh),"mesh_faces":sum(len(o.data.polygons) for o in mesh.values()),
       "actual_lower_mortar_box_m":[list(op(p[i] for p in actual_wall) for i in (0,1)) for op in (min,max)],
       "openings":verify,"threshold_probe_count":len(contact),"threshold_max_error_m":max(p["top_difference_m"] for p in contact),
       "matched_interior_apron_edges":len(i),"threshold_support_stations":contact,"roof":crown,
       "fully_framed_principal_elevations":frusta,"near_camera_first_hits":grade_frames,
       "standing_clearance":headroom}
    (ROOT/"专项回读.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Five east arches, {len(contact)} threshold supports, {len(i)} paired apron edges, all elevations framed.")


if __name__=="__main__":
    main()

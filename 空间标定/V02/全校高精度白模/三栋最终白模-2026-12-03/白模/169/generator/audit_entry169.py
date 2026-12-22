"""Independent entry and site checks from the 169 saved meshes in Blender."""
import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def require(condition, text):
    if not condition:
        raise ValueError(text)


def read(folder):
    return json.loads((folder / "model.json").read_text(encoding="utf8"))


def load(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False)
    bpy.context.view_layer.update()
    return {o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects
            if o.type == "MESH"}


def blend_hash(folder):
    with (folder / "model.blend").open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


class Grid:
    def __init__(self, record):
        self.origin = Vector(record["origin_xy"])
        self.u = Vector(record["u"])
        self.v = Vector(record["v"])

    def world(self, x, y, z):
        xy = self.origin + self.u*x + self.v*y
        return Vector((xy.x, xy.y, z))

    def local(self, point):
        offset = Vector(point[:2]) - self.origin
        return offset.dot(self.u), offset.dot(self.v), point[2]


class Rays:
    def __init__(self, objects):
        vertices, faces, ids = [], [], []
        for obj in objects:
            p = len(vertices)
            vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
            faces.extend([i+p for i in f.vertices] for f in obj.data.polygons)
            ids.extend([obj["component_id"]] * len(obj.data.polygons))
        self.bvh = BVHTree.FromPolygons(vertices, faces)
        self.face_ids = ids

    def cast(self, point, direction, length):
        loc, _, i, _ = self.bvh.ray_cast(Vector(point), Vector(direction), length)
        return (loc, self.face_ids[i]) if loc is not None else (None, None)

    def grade(self, frame, x, y, top=8.60):
        loc, key = self.cast(frame.world(x,y,top), (0,0,-1), 2)
        require(loc is not None, f"Missing floor at {x:.4f},{y:.4f}")
        return loc.z, key


def mesh_digest(obj):
    mesh = obj.data
    data = hashlib.sha256()
    data.update(bytes(memoryview(array("f", [value for row in obj.matrix_world for value in row]))))
    for items, field, code in ((mesh.vertices, "co", "f"),(mesh.loops, "vertex_index", "i"),
                               (mesh.polygons, "loop_total", "i"),(mesh.polygons,"material_index","i")):
        values = array(code, [0]) * (len(items) * (3 if field == "co" else 1))
        items.foreach_get(field, values)
        data.update(values)
    data.update(" ".join(m.name for m in mesh.materials if m).encode())
    return data.hexdigest()


def adjacent_support(walking, frame, seam, stations, before, after, max_m):
    results = []
    for station in stations:
        a, a_key = walking.grade(frame, *seam(station,-.004))
        b, b_key = walking.grade(frame, *seam(station,.004))
        require(a_key == before and b_key == after and abs(a-b) <= max_m,
                f"Incorrect seam at {station}: {(a,a_key,b,b_key)}")
        results.append({"station_m":station,"z_before_m":a,"z_after_m":b,"delta_m":b-a})
    return results


def path_clearance(route, walking, obstacles):
    points = [Vector(q) for q in route["points"]]
    support_rays = wall_rays = 0
    max_delta = 0.
    widths = (-.60,-.30,0.,.30,.60)
    heights = (.06,.35,.72,1.08,1.48,1.94,2.10)
    for a,b in zip(points,points[1:]):
        delta = b-a
        if delta.length < 1e-5:
            continue
        side = Vector((-delta.y,delta.x,0)).normalized()
        for offset in widths:
            da,db = a+side*offset,b+side*offset
            for q in (da,(da+db)/2,db):
                floor, key = walking.cast(q+Vector((0,0,.048)),(0,0,-1),.085)
                require(floor is not None,f"Unsupported route side {offset}: {tuple(q)}")
                max_delta=max(max_delta,abs(floor.z-q.z))
                support_rays += 1
            for h in heights:
                loc,key = obstacles.cast(da+Vector((0,0,h)),delta,delta.length)
                require(loc is None,f"{key} in {2*widths[-1]} m route, at {tuple(loc) if loc is not None else ()}")
                wall_rays += 1
    require(max_delta < .03, f"Lane foot support error {max_delta}")
    return {"total_stations":len(points),"length_m":sum(math.dist(a,b) for a,b in zip(points,points[1:])),
            "sampled_width_m":1.20,"tested_heights_m":heights,"support_rays":support_rays,
            "clearance_rays":wall_rays,"maximum_support_error_m":max_delta}


def tested_baseplates(rays, frame, rails):
    bm=bmesh.new()
    bm.from_mesh(rails.data)
    seen=set()
    result=[]
    for vertex in bm.verts:
        if vertex in seen:
            continue
        stack=[vertex]
        seen.add(vertex)
        coords=[]
        while stack:
            current=stack.pop()
            coords.append(frame.local(rails.matrix_world @ current.co))
            for edge in current.link_edges:
                neighbor=edge.other_vert(current)
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)
        bounds=[(min(values),max(values)) for values in zip(*coords)]
        dx,dy,dz=(b-a for a,b in bounds)
        if not (.077<dx<.093 and .077<dy<.093 and .010<dz<.012):
            continue
        x,y=(sum(a)/2 for a in bounds[:2])
        base_z=bounds[2][0]
        z,key=rays.grade(frame,x,y)
        require(abs(z-base_z)<.010,f"{rails.name}: disconnected baseplate at {x},{y}")
        result.append([x,y,z,base_z,key])
    bm.free()
    require(len(result)>=10, f"{rails.name}: too few baseplates")
    return result



def verify(building, base):
    model = read(building)
    reference_hash = None
    if base is not None:
        reference_hash = blend_hash(base)
        require(reference_hash == model["south_entry_review"]["source_model_sha256"], "Source hash mismatch")
        reference = {k:mesh_digest(o) for k,o in load(base).items()}
    meshes = load(building)
    frame = Grid(model["reconstruction_frame"])
    ramp = "south_court_step_free_approach_and_two_flight_ramp"
    stair = "street_stair_risers_and_front_stone_platform"
    paver = "entrance_stone_forecourt_plane"
    plate = "L1_actual_plate_1"
    canopy = "entry_recess_flat_canopy_with_concrete_edges"
    column = "both_entrance_portico_columns_fixed_on_landings"
    terrain = "view_grade_local_closed_transition"
    rail = "south_court_ramp_edge_guards_with_dual_handrails"
    wall = "L1_facade_1_05"
    sill = "L1_facade_1_05_sash_reveal_and_threshold"
    walking = Rays(o for o in meshes.values() if o.get("walk_role") in ("support","both"))
    vestibule = Rays([meshes[stair],meshes[plate],meshes[sill]])
    obstacles = Rays(o for o in meshes.values() if o.get("walk_role") in ("obstacle","both"))
    canopy_rays=Rays([meshes[canopy]])
    wall_rays=Rays([meshes[wall]])
    l2_rays=Rays([meshes["L2_actual_plate_1"]])
    ramp_rays=Rays([meshes[ramp]])
    terrain_rays=Rays([meshes[terrain]])
    rail_rays=Rays([meshes[rail]])

    bm=bmesh.new()
    bm.from_mesh(meshes[ramp].data)
    require(all(edge.is_manifold for edge in bm.edges), "Ramp retaining mesh has an open or branching edge")
    ramp_volume=bm.calc_volume()
    bm.free()

    low = adjacent_support(walking,frame,lambda t,d:(27.53+d,t),[9.60,9.9,10.28,10.62,10.95],paver,ramp,.009)
    top = adjacent_support(walking,frame,lambda t,d:(27.26+d,t),[13.85,14.0,14.60,15.05,15.32],stair,ramp,.002)
    threshold = adjacent_support(vestibule,frame,lambda t,d:(t,15.60952+d),
                                 [23.86,24.15,24.46,24.77,25.06],stair,plate,.002)
    sill_data=[]
    for y in (15.748,15.822,15.892,15.960):
        for x in (23.88,24.46,25.04):
            z,key=vestibule.grade(frame,x,y)
            sill_data.append((y,x,z,key))
    max_sill=max(z-8.24 for _,_,z,_ in sill_data)
    require(0 <= max_sill <= .005, f"Sill lip {max_sill} m")

    tread_samples = []
    for i in range(5):
        y = 11.609+.538*(i+.5)
        values=[walking.grade(frame,x,y) for x in (22.4,23.84,24.46,25.08,26.53)]
        require(all(k == stair for z,k in values), f"Wrong tread support at {i+1}")
        tread_samples.append({"tread":i+1,"station_local_y_m":y,"z_m":[z for z,k in values]})
    grade0=walking.grade(frame,24.46,11.58)[0]
    rises=[b-a for a,b in zip([grade0]+[row["z_m"][0] for row in tread_samples],
                              [row["z_m"][0] for row in tread_samples])]
    require(min(rises)>.129 and max(rises)<.144, f"Unexpected stair pitch {rises}")

    route=next(p for p in model["paths"] if p["id"]=="east_campus_road_to_L1_step_free")
    route_report=path_clearance(route,walking,obstacles)
    slopes=[]
    for x,y,a,b,axis in ((34.23,0,10.17,13.77,1),(0,14.61,28.17,33.38,0)):
        p=(x,a) if axis==1 else (a,y)
        q=(x,b) if axis==1 else (b,y)
        z0,k0=ramp_rays.grade(frame,*p)
        z1,k1=ramp_rays.grade(frame,*q)
        slope=abs(z0-z1)/(b-a)
        require(.072<slope<.079,f"Unexpected in-mesh slope {slope}")
        slopes.append({"run_axis":("x","y")[axis],"actual_slope":slope,"sample_z_m":[z0,z1],
                       "check_points_local_m":[p,q]})

    footprint=[]
    for x,y in ((34.22,9.44),(34.22,11.),(34.22,13.52),(34.22,14.61),(32.4,14.61),
                (30.6,14.61),(29.1,14.61),(27.6,14.61),(27.9,10.27),(31.4,9.70)):
        top_height,k=terrain_rays.grade(frame,x,y)
        low_point,_=ramp_rays.cast(frame.world(x,y,7.23),(0,0,1),.35)
        require(low_point is not None and .10 < top_height-low_point.z < .23,
                f"Ramp does not bear into the site at {(x,y)}")
        footprint.append([x,y,top_height,low_point.z])

    joints=[]
    for x in (22.04,26.88):
        verts = [frame.local(meshes[column].matrix_world @ v.co) for v in meshes[column].data.vertices]
        selected=[p for p in verts if abs(p[0]-x)<.25]
        z0,z1=min(p[2] for p in selected),max(p[2] for p in selected)
        feet=[walking.grade(frame,x+u,13.545+v)[0] for u in (-.15,0,.15) for v in (-.15,0,.15)]
        heads=[canopy_rays.grade(frame,x+u,13.545+v,top=11.06)[0]
               for u in (-.12,0,.12) for v in (-.12,0,.12)]
        max_error=max([abs(z-z0) for z in feet]+[abs(z-z1) for z in heads])
        require(max_error < .002,f"Canopy column is unsupported at {x}: {max_error}")
        joints.append({"column_local_x":x,"bottom_z_m":z0,"top_z_m":z1,"max_joint_difference_m":max_error})

    connections=[]
    south = (-frame.v.x,-frame.v.y,0)
    north = (frame.v.x,frame.v.y,0)
    for x,h,face in ((22.62,10.98,wall_rays),(26.30,10.98,wall_rays),
                     (22.13,11.268,l2_rays),(24.46,11.268,l2_rays),(26.80,11.268,l2_rays)):
        wall_hit,k1=face.cast(frame.world(x,15.44,h),north,.25)
        roof_hit,k2=canopy_rays.cast(frame.world(x,15.70,h),south,.32)
        require(wall_hit is not None and roof_hit is not None, f"No flashing/wall joint {x} {h}")
        join_y=frame.local(roof_hit)[1]-frame.local(wall_hit)[1]
        require(-.006 <= join_y <= .024,f"Rain cover joint out of bounds {x}: {join_y} m")
        connections.append({"x_local_m":x,"z_m":h,"wall_component_id":k1,"embed_m":join_y})

    guard_hits=tested_baseplates(ramp_rays,frame,meshes[rail])
    stair_guards=tested_baseplates(walking,frame,meshes["entrance_treads_bolted_handrails"])
    nearby_facades=Rays(o for k,o in meshes.items() if k.startswith(("L1_facade_","L1_balcony_floor_")))
    interpenetrations=len(rail_rays.bvh.overlap(nearby_facades.bvh))
    require(interpenetrations == 0, f"Rail and facade penetrate in {interpenetrations} triangle pairs")
    section=[]
    steepest=0
    for x in (20.23,20.94,27.72,27.97,28.30,28.62,29.17):
        stations=[]
        for i in range(43):
            y=10.50+.115*i
            z,k=terrain_rays.grade(frame,x,y)
            stations.append([y,z])
        steepest=max(steepest,max(abs(a[1]-b[1])/(b[0]-a[0]) for a,b in zip(stations,stations[1:])))
        section.append({"x_local_m":x,"stations_y_z_m":stations})
    require(steepest<.027,f"Steep relaid grade close to entrance: {steepest}")


    row={
        "passed":True,"building":"169","saved_blend_sha256":blend_hash(building),
        "ramp_mesh_manifold_volume_m3":ramp_volume,
        "lower_paving_join":low,"upper_same_level_join":top,"platform_slab_joint":threshold,
        "maximum_door_sill_lip_m":max_sill,"stair_tread_samples":tread_samples,"five_stair_rises_m":rises,
        "parallel_ramp_route":route_report,"slope_samples":slopes,"ramp_bearing_samples":footprint,
        "column_to_tread_and_cover":joints,"cover_bearing_and_flashing":connections,"guard_base_samples":guard_hits,
        "stair_rail_base_samples":stair_guards,"rail_facade_overlap_triangle_pairs":interpenetrations,
        "regraded_site_sections":section,"regraded_site_steepest_section_fraction":steepest,
    }
    if reference_hash:
        final = {k:mesh_digest(o) for k,o in meshes.items()}
        replaced=sorted(k for k,v in reference.items() if k in final and v != final[k])
        added=set(final)-set(reference)
        declared=set(model["south_entry_review"]["geometry_edited_component_ids"])
        require(not set(reference)-set(final) and set(replaced)|added == declared,
                f"Changes outside the declared entrance items {replaced}")
        row["unchanged_source_meshes"]=len(reference)-len(replaced)
        row["replaced_component_ids"]=replaced
        row["added_component_ids"]=sorted(added)
        row["source_model_sha256"]=reference_hash
    return row


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--base",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    data=verify(args.building.resolve(),args.base.resolve() if args.base else None)
    args.output.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n",encoding="utf8")
    print(json.dumps({k:data[k] for k in ("passed","maximum_door_sill_lip_m","parallel_ramp_route","unchanged_source_meshes")
                      if k in data},ensure_ascii=False))




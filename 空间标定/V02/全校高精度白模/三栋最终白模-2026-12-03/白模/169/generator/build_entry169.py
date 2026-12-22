"""Assemble the inferred 169 entrance on the frozen-origin saved whole model."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


SOURCE = "D169-SOUTH-COURT-ACCESS-20261203"
BASE_SHA = "cf1f1d75c54c8075c5c95253ff86bbd06667840a185d1266cde476ff4c711618"
RAMP = "south_court_step_free_approach_and_two_flight_ramp"
RAMP_RAIL = "south_court_ramp_edge_guards_with_dual_handrails"
POSTS = "both_entrance_portico_columns_fixed_on_landings"
CANOPY = "entry_recess_flat_canopy_with_concrete_edges"
STAIR_RAIL = "entrance_treads_bolted_handrails"
STAIR = "street_stair_risers_and_front_stone_platform"
PAVEMENT = "entrance_stone_forecourt_plane"
TERRAIN = "view_grade_local_closed_transition"
L1 = "L1_actual_plate_1"
ENTRY_X = 24.46
ENTRY_Y = 15.609
STAIR_EAST = ENTRY_X + 2.80
FLOOR = 8.24
STAIR_TOE = ENTRY_Y - 4
STAIR_RUN = (4 - 1.31) / 5
TOP_INNER_X = 28.14
BEND_INNER_X = 33.41
OUTER_X = 35.05
PAVE_EAST = ENTRY_X + 2.80 + .27
TURN_Y = 13.80
BACK_Y = 15.41
RAMP_START_Y = 10.14
LOW_Y = 8.74
LANE_WEST_Y = (9.56, 11.0)
RAMP_MID_X = (BEND_INNER_X + OUTER_X) / 2
REAR_GUARD_Y = 15.184
RAMP_MID_Y = 14.527
LOW_LANE_CENTER = ((PAVE_EAST, sum(LANE_WEST_Y)/2), (BEND_INNER_X, (LOW_Y+RAMP_START_Y)/2))
COLUMN_Y = 13.545
COLUMN_X = (ENTRY_X - 2.42, ENTRY_X + 2.42)
CANOPY_REAR = 15.437
CANOPY_FRONT = 13.24
CANOPY_BOTTOM = 11.025


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


class Frame:
    def __init__(self, model):
        axes = model["reconstruction_frame"]
        self.origin = Vector(axes["origin_xy"])
        self.u = Vector(axes["u"])
        self.v = Vector(axes["v"])
        ring = [self.local((x, y, 0)) for x, y in model["design_ground_outline"]["coordinates"][0]]
        self.west, self.east = ring[7], ring[6]

    def world(self, x, y, z):
        q = self.origin + x*self.u + y*self.v
        return (q.x, q.y, z)

    def local(self, xyz):
        q = Vector(xyz[:2]) - self.origin
        return q.dot(self.u), q.dot(self.v), xyz[2]

    def wall(self, x):
        a, b = self.west, self.east
        return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])


def tree(objects):
    vertices = []
    faces = []
    names = []
    for obj in objects:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        faces.extend(tuple(offset + i for i in poly.vertices) for poly in obj.data.polygons)
        names.extend([obj.get("component_id", obj.name)] * len(obj.data.polygons))
    return BVHTree.FromPolygons(vertices, faces), names


def ray(mesh, xyz, direction, distance):
    point, _, face, _ = mesh[0].ray_cast(Vector(xyz), Vector(direction), distance)
    return (tuple(point), mesh[1][face]) if point is not None else (None, None)


def down(mesh, frame, x, y, z=8.65):
    loc, _ = ray(mesh, frame.world(x, y, z), (0, 0, -1), 3)
    if loc is None:
        raise ValueError(f"No mesh support at {x:.3f}, {y:.3f}")
    return loc[2]


class Pavement:
    def __init__(self, terrain, frame):
        self.old_z = down(terrain, frame, PAVE_EAST-.008, LOW_LANE_CENTER[0][1]) + .004
        self.low_z = down(terrain, frame, RAMP_MID_X, (LOW_Y+RAMP_START_Y)/2) + .009
        self.runs = (TURN_Y - RAMP_START_Y, BEND_INNER_X - TOP_INNER_X)
        self.slope = (FLOOR - self.low_z) / sum(self.runs)
        self.turn_z = self.low_z + self.slope * self.runs[0]

    def xz(self, x):
        a, b = TOP_INNER_X, BEND_INNER_X
        t = min(1, max(0, (x-a)/(b-a)))
        return (1-t)*FLOOR + t*self.turn_z

    def yz(self, y):
        t = min(1, max(0, (y-RAMP_START_Y)/(TURN_Y-RAMP_START_Y)))
        return (1-t)*self.low_z + t*self.turn_z

    def mass(self, assembly):
        a, b, c = BEND_INNER_X, OUTER_X, TOP_INNER_X
        u, v, w = RAMP_START_Y, TURN_Y, BACK_Y
        z, m = self.low_z, self.turn_z
        patches = [
            [(PAVE_EAST, LANE_WEST_Y[0], self.old_z), (a, LOW_Y, z),
             (a, u, z), (PAVE_EAST, LANE_WEST_Y[1], self.old_z)],
            [(a, LOW_Y, z), (b, LOW_Y, z), (b, u, z), (a, u, z)],
            [(a, u, z), (b, u, z), (b, v, m), (a, v, m)],
            [(a, v, m), (b, v, m), (b, w, m), (a, w, m)],
            [(c, v, FLOOR), (a, v, m), (a, w, m), (c, w, FLOOR)],
            [(STAIR_EAST, v, FLOOR), (c, v, FLOOR), (c, w, FLOOR), (STAIR_EAST, w, FLOOR)],
        ]
        verts = list(dict.fromkeys(point for patch in patches for point in patch))
        ids = {pt: i for i, pt in enumerate(verts)}
        faces = [tuple(ids[p] for p in corners) for corners in patches]
        outer = {}
        for face in faces:
            for a, b in zip(face, face[1:] + face[:1]):
                if (b, a) in outer:
                    del outer[(b, a)]
                else:
                    outer[(a, b)] = None
        n = len(verts)
        bottom = 7.36
        assembly.mesh(verts + [(x, y, bottom) for x, y, _ in verts],
                      faces + [tuple(n+i for i in reversed(f)) for f in faces] +
                      [(a, a+n, b+n, b) for a, b in outer], "precast")

    def railing(self, assembly):
        for x, y in ((OUTER_X-.075, REAR_GUARD_Y), (BEND_INNER_X+.072, TURN_Y+.070)):
            points = [(x, RAMP_START_Y+.16, self.yz(RAMP_START_Y+.16)),
                      (x, TURN_Y, self.turn_z),
                      (x, y, self.turn_z),
                      (BEND_INNER_X, y, self.turn_z),
                      (TOP_INNER_X, y, FLOOR),
                      (STAIR_EAST+.11, y, FLOOR)]
            for h, radius in ((.92, .027), (.68, .024), (.073, .022)):
                line = [(x1, y1, z1+h) for x1, y1, z1 in points]
                assembly.pipe(line, radius, "aluminum", 12)
            for p, q in zip(points, points[1:]):
                distance = math.dist(p, q)
                if distance < .24:
                    continue
                count = math.ceil(distance/1.2)
                for i in range(count):
                    f = (i+.17)/count
                    px, py, pz = tuple(a+(b-a)*f for a, b in zip(p,q))
                    assembly.shoe(px, py, pz-.004, .086, .086)
                    assembly.pipe([(px, py, pz+.004), (px, py, pz+.92)], .021, "metal", 10)
            for px, py, pz in (points[0], points[-1]):
                assembly.shoe(px, py, pz-.004, .086, .086)
                assembly.pipe([(px, py, pz+.004), (px, py, pz+.92)], .026, "metal", 12)


def entrance_parts(Assembly, support, frame):
    columns, canopy, rails = Assembly(), Assembly(), Assembly()
    for x in COLUMN_X:
        y = COLUMN_Y
        z = down(support, frame, x, y)
        columns.fillet((x-.202, y-.194, z, x+.202, y+.194, z+.115), "granite", .029)
        columns.fillet((x-.163, y-.155, z+.11, x+.163, y+.155, CANOPY_BOTTOM-.127), "precast", .028)
        columns.fillet((x-.200, y-.195, CANOPY_BOTTOM-.139, x+.200, y+.195, CANOPY_BOTTOM), "cream", .022)
    west, east = ENTRY_X-2.72, ENTRY_X+2.72
    front, rear = CANOPY_FRONT, CANOPY_REAR
    z0, z1 = 11.161, 11.212
    plan = [(west, front), (east, front), (east, rear), (west, rear)]
    canopy.loft([[(x, y, h) for (x,y), h in zip(plan, z)] for z in
                 ((CANOPY_BOTTOM,)*4, (z0, z0, z1, z1))], "precast")
    canopy.box((west+.05, front+.036, CANOPY_BOTTOM-.058,
                east-.05, front+.083, CANOPY_BOTTOM+.008), "granite")
    # Folded metal flashing spans over the facade trim and seats against the exposed L2 plate.
    flashing_face = [(west, rear-.055), (east, rear-.055),
                     (east, frame.wall(east)+.002), (west, frame.wall(west)+.002)]
    canopy.loft([[(x, y, h) for (x,y), h in zip(flashing_face, z)] for z in
                 ((z1-.004, z1-.004, 11.257, 11.257), (z1+.013, z1+.013, 11.279, 11.279))], "metal")
    for x in (ENTRY_X-1.84, ENTRY_X+1.84):
        # The seat connects the canopy underside to the solid wall below the belt.
        canopy.profile([(rear-.26, CANOPY_BOTTOM-.017), (frame.wall(x)+.018, CANOPY_BOTTOM-.017),
                        (frame.wall(x)+.018, 10.893)], x-.065, x+.065, "precast", axis="x")
    for x in (ENTRY_X-1.62, ENTRY_X, ENTRY_X+1.62):
        canopy.fillet((x-.28, front+.64, CANOPY_BOTTOM-.038,
                       x+.28, front+.788, CANOPY_BOTTOM+.004), "lamp", .019)
    for sign in (-1, 1):
        x = ENTRY_X + sign*2.69
        ya = STAIR_TOE+.17
        yb = 14.62 if sign == -1 else 13.716
        starts = [ya, STAIR_TOE+.82, STAIR_TOE+1.44, STAIR_TOE+2.01, yb]
        ztoes = [down(support, frame, x, y) for y in starts]
        first_z = ztoes[0]+.86
        finish_z = ztoes[-1]+.92
        ya_z, yb_z = (x, ya, first_z), (x, yb, finish_z)
        rails.pipe([ya_z, yb_z], .029, "aluminum", 12)
        for y,z in zip(starts,ztoes):
            pz = first_z+(finish_z-first_z)*(y-ya)/(yb-ya)
            rails.shoe(x,y,z-.003,.082,.082)
            rails.pipe([(x,y,z+.005),(x,y,pz)], .019, "metal", 10)
    return ((POSTS, columns, "column", "obstacle"), (CANOPY, canopy, "canopy", "obstacle"),
            (STAIR_RAIL, rails, "railing", "obstacle"))


def emit(item, root, frame, model):
    key, assembly, role, walk = item
    mesh = bpy.data.meshes.new(key)
    coords = [frame.world(*v) for v in assembly.v]
    mesh.from_pydata(coords, [], assembly.f)
    mesh.validate(verbose=True)
    mesh.update()
    used = list(dict.fromkeys(assembly.m))
    for material in used:
        mesh.materials.append(bpy.data.materials[material])
    mesh.polygons.foreach_set("material_index", [used.index(k) for k in assembly.m])
    obj = bpy.data.objects.new(key, mesh)
    root.objects.link(obj)
    for k in ("part_id", "entity_id", "geometry_revision"):
        obj[k] = model[k]
    obj["component_id"] = key
    obj["evidence_state"] = "inferred"
    obj["source_ids_json"] = json.dumps([SOURCE])
    obj["role"] = role
    obj["walk_role"] = walk
    return coords


def station_line(points, step=.22):
    stations = [points[0]]
    for a,b in zip(points,points[1:]):
        count = math.ceil(max(.01, math.dist(a,b))/step)
        stations.extend(tuple(k+(l-k)*i/count for k,l in zip(a,b)) for i in range(1,count+1))
    return stations


def blend_weight(value, low, high, feather):
    amount = min(1., max(0., (value-low+feather)/feather), max(0., (high+feather-value)/feather))
    return amount*amount*(3.-2.*amount)


def restore_grade(obj, frame, model, raw_path):
    # Use exactly the frozen terrain in the graded pocket around the main steps.
    # The old display terrain connects back through a smooth band at its edges.
    with gzip.open(raw_path, "rt", encoding="utf8") as f:
        raw=json.load(f)
    native = (BVHTree.FromPolygons([Vector(v) for v in raw["vertices"]], raw["faces"], all_triangles=True),
              ["frozen"]*len(raw["faces"]))
    inverse=obj.matrix_world.inverted()
    depths={}
    revised=0
    vertices = obj.data.vertices
    largest=0.
    for v in vertices:
        loc = obj.matrix_world @ v.co
        x,y,z=frame.local(loc)
        weight=blend_weight(x,20.32,28.75,.80)*blend_weight(y,9.58,15.67,.72)
        frozen,_=ray(native,(loc.x,loc.y,8.66),(0,0,-1),2)
        if frozen is None:
            continue
        put=(frozen[2]-z)*weight
        if abs(put)>.000005:
            v.co=inverse @ Vector((loc.x,loc.y,z+put))
            largest=max(largest,abs(put))
            revised+=1
        depths[v.index]=(put, z-frozen[2]+put)
    obj.data.update()
    source_ids=json.loads(obj["source_ids_json"])
    obj["source_ids_json"]=json.dumps(list(dict.fromkeys([*source_ids,SOURCE])))
    cut=fill=edited_cut=edited_fill=0.
    for poly in obj.data.polygons:
        if not all(i in depths for i in poly.vertices):
            continue
        a,b,c=(obj.matrix_world @ vertices[i].co for i in poly.vertices)
        area=abs((b-a).xy.cross((c-a).xy))/2
        dz,v0=(sum(depths[i][k] for i in poly.vertices)/3*area for k in (0,1))
        cut+=max(0,-v0)
        fill+=max(0,v0)
        edited_cut+=max(0,-dz)
        edited_fill+=max(0,dz)
    new_mesh=tree([obj])
    display=model["site_display"]
    display["previous_terrain_amounts"]={k:display[k] for k in ("approx_cut_m3","approx_fill_m3","max_cut_m","max_fill_m")}
    display.update({
        "approx_cut_m3":cut, "approx_fill_m3":fill,
        "max_cut_m":max(-v[1] for v in depths.values()),
        "max_fill_m":max(v[1] for v in depths.values()),
        "south_court_regrade": {
            "surface_component_id":TERRAIN, "source_id":SOURCE,
            "full_weight_local_bounds_m":[20.32,9.58,28.75,15.67],
            "transition_width_local_m":[.80,.72],"updated_vertices":revised,"max_grade_adjustment_m":largest,
            "approx_delta_cut_m3":edited_cut,"approx_delta_fill_m3":edited_fill,
        }
    })
    for profile in display["profiles"]:
        x=ENTRY_X+profile["offset_x_m"]
        for station in profile["stations"]:
            loc,_=ray(new_mesh,frame.world(x,station["y"],8.66),(0,0,-1),2)
            # The paving hole is supported by the retained pavement component.
            if loc is not None:
                station["surface_z_m"]=loc[2]
    for row in model["site_contacts"]:
        if row["id"] == "court_return_foot":
            x,y,_=frame.local(row["xyz"])
            row["xyz"]=frame.world(x,y,down(new_mesh,frame,x,y))
    return [(obj.matrix_world @ v.co)[:] for v in vertices]



def design_route(pave, roads, frame, display):
    starts = [frame.local(q) for q in roads["points"]]
    last_x, last_y, _ = starts[-1]
    mid_x, mid_y = LOW_LANE_CENTER[0]
    lane_a, lane_b = LOW_LANE_CENTER
    low_mid = (LOW_Y+RAMP_START_Y)/2
    ground = [(x,y,down(display,frame,x,y)) for x,y in
              station_line([(last_x,last_y),(ENTRY_X,mid_y),(mid_x-.012,mid_y)])[1:]]
    geometry = [
        (lane_a[0]+.009, lane_a[1], pave.old_z), (*lane_b, pave.low_z), (RAMP_MID_X, low_mid,pave.low_z),
        (RAMP_MID_X,RAMP_START_Y,pave.low_z),(RAMP_MID_X,TURN_Y,pave.turn_z),
        (RAMP_MID_X,RAMP_MID_Y,pave.turn_z), (BEND_INNER_X,RAMP_MID_Y,pave.turn_z),
        (TOP_INNER_X,RAMP_MID_Y,FLOOR),(STAIR_EAST-.009,RAMP_MID_Y,FLOOR),
        (ENTRY_X,RAMP_MID_Y,FLOOR),(ENTRY_X,18.77,FLOOR),
    ]
    local_route = starts + ground + station_line(geometry)
    return dict(id="east_campus_road_to_L1_step_free", level="L1", clearance_m=.45,
                state="inferred", source_ids=[SOURCE], points=[frame.world(*p) for p in local_route])


def build(base, out):
    if base == out:
        raise ValueError("Choose a separate output folder for the new version")
    if hashlib.file_digest((base / "model.blend").open("rb"), "sha256").hexdigest() != BASE_SHA:
        raise ValueError("The saved source does not match the reviewed 169 version")
    sys.path.insert(0, str(base / "generator"))
    from geom import Assembly

    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(base / "campus_input.json", out / "campus_input.json")
    shutil.copyfile(base / "terrain_input.json.gz", out / "terrain_input.json.gz")
    model = read_json(base / "model.json")
    frame = Frame(model)
    bpy.ops.wm.open_mainfile(filepath=str(base / "model.blend"), load_ui=False)
    bpy.context.view_layer.update()
    root = bpy.data.collections[model["collection"]]
    meshes = {o["component_id"]:o for o in root.all_objects if o.type == "MESH"}
    terrain_coords = restore_grade(meshes[TERRAIN],frame,model,base / "terrain_input.json.gz")
    site = tree([meshes[TERRAIN], meshes[PAVEMENT]])
    support = tree([meshes[STAIR], meshes[PAVEMENT], meshes[L1]])
    pave = Pavement(site,frame)
    main = bpy.data.collections.new("169 South courtyard entrances [inferred]")
    root.children.link(main)

    ramps, ramp_rails = Assembly(), Assembly()
    pave.mass(ramps)
    pave.railing(ramp_rails)
    altered = (*entrance_parts(Assembly,support,frame), (RAMP,ramps,"ramp","support"),
               (RAMP_RAIL,ramp_rails,"railing","obstacle"))
    updated_ids = {item[0] for item in altered} | {TERRAIN}
    model["control_points"] = [x for x in model["control_points"] if x["component_id"] not in updated_ids]
    for item in altered:
        key = item[0]
        if key in meshes:
            bpy.data.objects.remove(meshes[key],do_unlink=True)
        coords = emit(item, main, frame, model)
        indices = (0, 5, 12) if key == RAMP else (0,)
        model["control_points"].extend(dict(component_id=key, vertex_index=i, expected_xyz=coords[i])
                                       for i in indices)
    control_index=max(range(len(terrain_coords)), key=lambda i: -math.dist(frame.local(terrain_coords[i])[:2], (27.95,12.6)))
    model["control_points"].append(dict(component_id=TERRAIN,vertex_index=control_index,expected_xyz=terrain_coords[control_index]))
    model["site_surface_component_ids"].append(RAMP)
    roads = next(p for p in model["paths"] if p["id"] == "east_campus_road_to_south_approach")
    model["paths"].append(design_route(pave, roads, frame, site))
    for key, xyz in [
        ("south_access_low", (RAMP_MID_X,(LOW_Y+RAMP_START_Y)/2,pave.low_z)),
        ("south_access_turn", (RAMP_MID_X,RAMP_MID_Y,pave.turn_z)),
        ("south_access_upper", (TOP_INNER_X,RAMP_MID_Y,FLOOR)),
    ]:
        model["site_contacts"].append(dict(id=key, xyz=frame.world(*xyz)))
    variant = model["geometry_design_variant"]
    variant["parent_variant_id"] = variant["id"]
    variant["id"] = "169-south-court-access-20261203"
    model["south_entry_review"].update({
        "source_model_sha256":BASE_SHA, "field_location_state":"inferred",
        "step_free_path":"east_campus_road_to_L1_step_free",
        "step_free_running_slope_fraction":pave.slope,
        "step_free_flight_lengths_m":pave.runs,
        "landing_z_m":[pave.low_z,pave.turn_z,FLOOR],
        "ramp_width_nominal_m":[OUTER_X-BEND_INNER_X,BACK_Y-TURN_Y],
        "source_ids": sorted(set(model["south_entry_review"]["source_ids"] + [SOURCE])),
        "geometry_edited_component_ids":sorted(updated_ids),
        "proposal":"Inferred, reversible southern-court entrance assembly tied to the existing entry location.",
    })

    evidence = read_json(base / "evidence.json")
    evidence["records"].append(dict(
        id=SOURCE, state="inferred", title="园东169南院平行进场及雨篷收口设计",
        sources=["D169-ENTRY-2026-DESIGN","D169-ROAD-TIE"],
        source_model_sha256=BASE_SHA,
        restricted_field=["南东门洞位置","坡道及雨篷实物形制","室外铺装"],
        scope="候选南门维持原洞口，补齐到原东路的并行缓坡和柱、墙、踏面连接。",
        original_media_included=False,
    ))
    write_json(out / "model.json",model)
    write_json(out / "evidence.json",evidence)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "model.blend"),compress=True)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    build(args.base.resolve(),args.out.resolve())






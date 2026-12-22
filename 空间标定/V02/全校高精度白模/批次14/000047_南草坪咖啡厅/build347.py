"""Build the editable SYSU South Lawn Restaurant white model in V01 coordinates."""

import argparse
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixtures347 import add_rooms, dining_set
from roof347 import build_roof


W, E = -20.63, 11.94
S, COURT, N = 0., 8.07, 24.342
RECESS_W, RECESS_E, RECESS_Y = -18.45, -9.20, 21.28
PLAN = [(0., S), (E, S), (E, N), (RECESS_E, N), (RECESS_E, RECESS_Y),
        (RECESS_W, RECESS_Y), (RECESS_W, N), (W, N), (W, COURT), (0., COURT)]
LEVELS = {"L1": 18.06, "L2": 21.24, "L3": 24.34}
EAVE = 27.35
EDGE_RAIN = 17.75
WALL = .315
STAIR_X = (-3.93, .17)
START, TURN, BACK = 15.18, 18.18, 19.83
FLIGHT_L, FLIGHT_R = (-3.87, -2.11), (-1.69, .11)
ENTRY_X, SIDE_Y = -4.65, 5.35
WALK_END = [126.82208821432124, 236.0884042497963, 17.621036529541016]
PHOTO = "347-ZWC-2019-PHOTO"
HYPOTHESIS = "347-DESIGN"
GROUND = "V01/校园显示地形"
ADJACENCY = "347-348-ADJACENCY"


def json_text(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def corners(x0, x1, y0, y1, z0, z1):
    return [(x,y,z) for z in (z0,z1) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]


class Geometry:
    def __init__(self):
        self.vertices, self.faces, self.surfaces = [], [], []

    def add(self, vertices, faces, material):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(index + offset for index in face) for face in faces)
        self.surfaces.extend([material] * len(faces))

    def box(self, x0, x1, y0, y1, z0, z1, material):
        if min(x1-x0, y1-y0, z1-z0) <= 1e-6:
            return
        self.add(corners(x0,x1,y0,y1,z0,z1),
                 [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], material)

    def extrusion(self, lower, delta, material):
        count = len(lower)
        upper = [tuple(Vector(v) + Vector(delta)) for v in lower]
        faces = [tuple(reversed(range(count))), tuple(range(count, 2*count))]
        for i in range(count):
            j = (i+1) % count
            faces.append((i,j,j+count,i+count))
        self.add(list(lower) + upper, faces, material)

    def tube(self, a, b, radius, material, segments=12, top_radius=None):
        a, b = Vector(a), Vector(b)
        axis = b - a
        radial = axis.normalized().orthogonal().normalized()
        tangent = axis.normalized().cross(radial)
        radii = (radius, radius if top_radius is None else top_radius)
        pts = []
        for origin, r in zip((a,b),radii):
            for i in range(segments):
                angle = math.tau*i/segments
                pts.append(tuple(origin + r*(math.cos(angle)*radial + math.sin(angle)*tangent)))
        faces = [tuple(reversed(range(segments))), tuple(range(segments,2*segments))]
        faces.extend((i,(i+1)%segments,(i+1)%segments+segments,i+segments) for i in range(segments))
        self.add(pts, faces, material)

    def columns(self, x, y, z0, z1, radius, material, segments=16, top_radius=None):
        self.tube((x,y,z0),(x,y,z1),radius,material,segments,top_radius)

    def rotate_shift(self, angle, x, y):
        c, s = math.cos(angle), math.sin(angle)
        self.vertices = [(x+a*c-b*s,y+a*s+b*c,z) for a,b,z in self.vertices]
        return self


def material_library():
    values = {
        "masonry": (.75, .738, .712), "recess": (.68, .669, .646),
        "brick": (.706, .690, .665), "concrete": (.835, .826, .801),
        "trim": (.909, .900, .874), "tile": (.60, .613, .613),
        "tile_rib": (.649, .660, .651), "metal": (.434, .454, .450),
        "frame": (.277, .297, .294), "glass": (.449, .534, .542),
        "clear": (.639, .696, .689), "fabric": (.615, .573, .534),
        "slab": (.791, .785, .765), "ceramic": (.833, .826, .802),
        "vinyl": (.745, .746, .718), "plaster": (.894, .881, .851),
        "wood": (.653, .617, .575), "seat": (.618, .601, .579),
        "paving": (.709, .715, .689), "soil": (.62, .646, .576),
        "leaf": (.661, .676, .592), "sign": (.226, .235, .231),
        "light": (.979, .961, .887), "frozen": (.656, .610, .566)
    }
    results = {}
    for name, rgb in values.items():
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*rgb, 1.0)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = .76
        if name in ("glass", "clear"):
            alpha = .25 if name == "glass" else .50
            mat.diffuse_color = (*rgb, alpha)
            bsdf.inputs["Roughness"].default_value = .18
            bsdf.inputs["Alpha"].default_value = alpha
        if name in ("metal", "frame"):
            bsdf.inputs["Metallic"].default_value = .22
        results[name] = mat
    return results


class Building:
    def __init__(self, root):
        self.root = root
        self.campus = json.loads((root/"campus_input.json").read_text(encoding="utf-8"))
        ring = self.campus["frozen_plan"]["coordinates"][0]
        axis = (Vector(ring[1]) - Vector(ring[0])).normalized()
        north = Vector((-axis.y, axis.x))
        self.transform = Matrix(((axis.x,north.x,0.,ring[3][0]),
                                 (axis.y,north.y,0.,ring[3][1]),
                                 (0.,0.,1.,0.),(0.,0.,0.,1.)))
        self.inverse = self.transform.inverted()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.scene.name = "SYSU-SC 347 南草坪餐厅"
        self.scene.unit_settings.system = "METRIC"
        self.scene.unit_settings.scale_length = 1.
        self.scene["coordinate_reference_json"] = json_text(self.campus["coordinates"])
        self.scene["display_design_revision"] = "R347-20261203-W01"
        self.campus_collection = self.collection("Campus_Model", self.scene.collection)
        self.context = self.collection("Campus_References", self.scene.collection)
        self.collections = {name: self.collection(label, self.campus_collection)
                            for name,label in (
                                ("site","347 · 庭院与通路"), ("envelope","347 · 外墙与门窗"),
                                ("roof","347 · 瓦屋面"), ("L1","347 · 一层"),
                                ("L2","347 · 二层"), ("L3","347 · 三层"),
                                ("stairs","347 · 梯段与平台"))}
        self.materials = material_library()
        self.components, self.controls, self.routes, self.contacts, self.rooms = {}, [], [], [], []
        self.openings = []
        self.seats = {}

    @staticmethod
    def collection(name, parent):
        collection = bpy.data.collections.new(name)
        parent.children.link(collection)
        return collection

    def world(self, p):
        return list(self.transform @ Vector(p))

    def mesh(self, key, geometry, role, group, level="", layer="", walk="",
             room="", sources=(HYPOTHESIS,), state="inferred", bevel=0.):
        if key in self.components:
            raise ValueError(f"Duplicate component {key}")
        data = bpy.data.meshes.new(key)
        # Keep individual origins near the edited geometry without moving its world vertices.
        anchor = sum((Vector(v) for v in geometry.vertices), Vector((0,0,0))) / len(geometry.vertices)
        data.from_pydata([Vector(v)-anchor for v in geometry.vertices], [], geometry.faces)
        data.update()
        data.validate()
        by_name = {}
        for material in dict.fromkeys(geometry.surfaces):
            by_name[material] = len(data.materials)
            data.materials.append(self.materials[material])
        for poly, material in zip(data.polygons, geometry.surfaces):
            poly.material_index = by_name[material]
        obj = bpy.data.objects.new(key, data)
        self.collections[group].objects.link(obj)
        obj.matrix_world = self.transform @ Matrix.Translation(anchor)
        obj["part_id"] = self.campus["part_id"]
        obj["entity_id"] = self.campus["entity_id"]
        obj["geometry_revision"] = self.campus["geometry_revision"]
        obj["component_id"] = key
        obj["role"] = role
        obj["evidence_state"] = state
        obj["source_ids_json"] = json.dumps(sources,ensure_ascii=False)
        obj["level"] = level
        obj["view_layer_group"] = layer or group
        if room:
            obj["room_id"] = room
        if walk:
            obj["walk_role"] = walk
        if bevel:
            modifier = obj.modifiers.new("Geometry edge finish", "BEVEL")
            modifier.width = bevel
            modifier.segments = 2
            modifier.limit_method = "ANGLE"
        self.components[key] = obj
        return obj

    def box(self, key, bounds, material, role, group, **options):
        geo = Geometry()
        geo.box(*bounds,material)
        return self.mesh(key,geo,role,group,**options)

    def control(self, obj, local):
        target = Vector(self.world(local))
        index = min(range(len(obj.data.vertices)),key=lambda i: (obj.matrix_world @ obj.data.vertices[i].co-target).length)
        self.controls.append({"component_id":obj["component_id"],"vertex_index":index,"expected_xyz":list(target)})

    def path(self, name, level, points, clearance=.24):
        self.routes.append({"id":name,"level":level,"points":[self.world(p) for p in points],
                            "points_building_local_m":points,"clearance_m":clearance})

    def room(self, key, name, use, state, sources, access_from, outline):
        self.rooms.append({"id":key,"level":key[:2],"name":name,"use":use,"state":state,
                           "plan_state":"inferred","source_ids":list(sources),"access_from":access_from,
                           "outline_local_m":[list(p) for p in outline],"fixture_ids":[]})

    def register_seats(self, room, count):
        self.seats[room] = self.seats.get(room,0)+count

    def seal_room_fixtures(self):
        by_room = {room["id"]:room for room in self.rooms}
        for key,obj in self.components.items():
            found = by_room.get(obj.get("room_id"))
            if found is not None:
                found["fixture_ids"].append(key)
        for room in self.rooms:
            if room["id"] in self.seats:
                room["model_seat_count"] = self.seats[room["id"]]


def inside_plan(x, y):
    return W < x < E and S < y < N and (y > COURT or x > 0.) and not (
        RECESS_W < x < RECESS_E and y > RECESS_Y)


def interval_solid(g, bounds, x_values, y_values, keep, material):
    """Mesh adjoining cells with welded exterior faces and shared tops."""
    occupied = {(i,j) for i,(a,b) in enumerate(zip(x_values,x_values[1:]))
                for j,(c,d) in enumerate(zip(y_values,y_values[1:])) if keep((a+b)/2,(c+d)/2)}
    vertices, faces, index = [], [], {}

    def vertex(v):
        if v not in index:
            index[v] = len(vertices)
            vertices.append(v)
        return index[v]

    z0,z1 = bounds
    for i,j in sorted(occupied):
        p = corners(x_values[i],x_values[i+1],y_values[j],y_values[j+1],z0,z1)
        sides = [((i,j-1),(0,1,5,4)),((i+1,j),(1,2,6,5)),
                 ((i,j+1),(2,3,7,6)),((i-1,j),(3,0,4,7))]
        for face in [(3,2,1,0),(4,5,6,7)] + [face for neighbor,face in sides if neighbor not in occupied]:
            faces.append(tuple(vertex(p[k]) for k in face))
    g.add(vertices,faces,material)


def is_stair_void(x,y):
    return STAIR_X[0]<x<STAIR_X[1] and START<y<BACK


def slabs(b):
    xs = sorted({W,RECESS_W,RECESS_E,STAIR_X[0],0.,STAIR_X[1],E})
    ys = sorted({S,COURT,START,BACK,RECESS_Y,N})
    inset=.08
    slab_x=sorted({W+inset,RECESS_W-inset,RECESS_E+inset,STAIR_X[0],inset,STAIR_X[1],E-inset})
    slab_y=sorted({S+inset,COURT+inset,START,BACK,RECESS_Y-inset,N-inset})

    def inset_plan(x,y):
        return (W+inset<x<E-inset and S+inset<y<N-inset and
                (x>inset or y>COURT+inset) and
                not (RECESS_W-inset<x<RECESS_E+inset and y>RECESS_Y-inset))

    foundation = Geometry()
    interval_solid(foundation, (17.25, LEVELS["L1"]-.23), xs,ys,inside_plan,"concrete")
    obj = b.mesh("347-FND-01",foundation,"foundation","envelope",layer="foundation",walk="obstacle",
                 sources=(GROUND,HYPOTHESIS))
    b.control(obj,(W,COURT,17.25))
    for level,z in LEVELS.items():
        g = Geometry()
        if level=="L1":
            interval_solid(g,(z-.23,z),xs,ys,inside_plan,"slab")
            anchor=(E,S,z)
        else:
            interval_solid(g,(z-.23,z),slab_x,slab_y,lambda x,y:inset_plan(x,y) and not is_stair_void(x,y),"slab")
            anchor=(E-inset,S+inset,z)
        obj = b.mesh(f"347-SLAB-{level}",g,"floor",level,level,walk="both",
                     sources=("347-ZWC-2021-PLAN",HYPOTHESIS))
        b.control(obj,anchor)
    g = Geometry()
    interval_solid(g,(EAVE-.25,EAVE-.10),slab_x,slab_y,inset_plan,"plaster")
    b.mesh("347-ATTIC-DECK",g,"ceiling","roof",layer="roof",walk="obstacle",
           sources=("347-AERIAL-2021",HYPOTHESIS))


def wall_mapping(axis, inner, outer):
    if axis == "x":
        return lambda g,lo,hi,z0,z1,material: g.box(lo,hi,inner,outer,z0,z1,material)
    return lambda g,lo,hi,z0,z1,material: g.box(inner,outer,lo,hi,z0,z1,material)


def wall_point(axis, span, depth, z):
    return (span,depth,z) if axis == "x" else (depth,span,z)


def window(b,key,level,axis,depth,inside,span,z,kind,photo):
    lo,hi = span
    bottom,head = z
    outer = depth
    frame_center = depth + (inside-depth)*.49
    spans = wall_mapping(axis,frame_center-.045,frame_center+.045)
    g = Geometry()
    jamb=.058
    for a,c in ((lo,lo+jamb),(hi-jamb,hi)):
        spans(g,a,c,bottom,head,"frame")
    spans(g,lo+jamb,hi-jamb,bottom,bottom+jamb,"frame")
    spans(g,lo+jamb,hi-jamb,head-jamb,head,"frame")
    muntins = 3 if hi-lo > 2.60 else 2
    mid_bar = bottom+(head-bottom)*.69
    spans(g,lo+jamb,hi-jamb,mid_bar-.022,mid_bar+.022,"frame")
    for i in range(1,muntins):
        center = lo+(hi-lo)*i/muntins
        spans(g,center-.028,center+.028,bottom+jamb,head-jamb,"frame")
    outward = -.08 if depth < inside else .08
    sill=wall_mapping(axis,min(outer+outward,inside),max(outer+outward,inside))
    sill(g,lo-.055,hi+.055,bottom-.055,bottom+.003,"trim")
    b.mesh(f"{key}-FRAME",g,"window","envelope",level,walk="obstacle",
           sources=(PHOTO,HYPOTHESIS) if photo else (HYPOTHESIS,),state="photo_estimated" if photo else "inferred")
    glass=Geometry()
    make_pane = wall_mapping(axis,frame_center-.008,frame_center+.008)
    borders = [lo+jamb]+[lo+(hi-lo)*i/muntins for i in range(1,muntins)]+[hi-jamb]
    for a,c in zip(borders,borders[1:]):
        for low,high in ((bottom+jamb,mid_bar-.021),(mid_bar+.021,head-jamb)):
            make_pane(glass,a+.008,c-.008,low,high,"glass")
    b.mesh(f"{key}-GLASS",glass,"glazing","envelope",level,walk="obstacle",
           sources=(PHOTO,HYPOTHESIS) if photo else (HYPOTHESIS,),state="photo_estimated" if photo else "inferred")
    if kind=="barred":
        grille=Geometry()
        face=frame_center+outward*.75
        create=wall_mapping(axis,face-.012,face+.012)
        for i in range(1,9):
            x=lo+(hi-lo)*i/9
            create(grille,x-.009,x+.009,bottom+.05,head-.05,"metal")
        for rel in (.33,.66):
            h=bottom+(head-bottom)*rel
            create(grille,lo+.045,hi-.045,h-.009,h+.009,"metal")
        b.mesh(f"{key}-GRILLE",grille,"window","envelope",level,sources=(PHOTO,HYPOTHESIS),
               state="photo_estimated",walk="obstacle")


def door(b,key,group,level,axis,depth,inside,span,z,mode,photo=False):
    left,right=span
    bottom,head=z
    close=depth+(inside-depth)*.40
    create=wall_mapping(axis,close-.049,close+.049)
    g=Geometry()
    jamb=.055
    for a,c in ((left,left+jamb),(right-jamb,right)):
        create(g,a,c,bottom,head,"metal")
    create(g,left+jamb,right-jamb,head-.06,head,"frame")
    b.mesh(f"{key}-FRAME",g,"door_frame",group,level,walk="obstacle",
           state="photo_estimated" if photo else "inferred",sources=(PHOTO,HYPOTHESIS) if photo else (HYPOTHESIS,))
    # Hinges at the actual jambs. The open leaves project inward at right angles.
    direction=1. if inside>=depth else -1.
    leaf_width=(right-left-2*jamb)*(.50 if mode=="double" else .96)
    leaves=[left+jamb+.029]
    if mode=="double":
        leaves.append(right-jamb-.029)
    for i,hinge in enumerate(leaves,1):
        a,c=sorted((close+.014*direction,close+direction*leaf_width))
        make=wall_mapping(axis,a,c)
        leaf=Geometry()
        skin="frame" if mode=="double" else "wood"
        make(leaf,hinge-.024,hinge+.024,bottom+.018,bottom+.24,skin)
        make(leaf,hinge-.024,hinge+.024,head-.22,head-.067,skin)
        for low,high in ((a,a+.055),(c-.055,c)):
            wall_mapping(axis,low,high)(leaf,hinge-.025,hinge+.025,bottom+.22,head-.208,skin)
        wall_mapping(axis,a+.055,c-.055)(leaf,hinge-.013,hinge+.013,bottom+.24,head-.22,"glass")
        for face in (-.040,.040):
            leaf.tube(wall_point(axis,hinge+face,c-.11, bottom+.97),
                      wall_point(axis,hinge+face,c-.11,bottom+1.16),.014,"metal")
        b.mesh(f"{key}-LEAF-{i}",leaf,"door",group,level,walk="obstacle",
               state="photo_estimated" if photo else "inferred",sources=(PHOTO,HYPOTHESIS) if photo else (HYPOTHESIS,))
    b.openings.append({"id":key,"axis":axis,"wall_depth_m":depth,"inner_depth_m":inside,
                       "extent_m":[left,right],"z_m":[bottom,head],"mode":mode,"level":level})


def wall(b,key,axis,ext,inner,t0,t1,bottom,top,openings,material,level,
         group="envelope",photo=False):
    g=Geometry()
    create=wall_mapping(axis,min(ext,inner),max(ext,inner))
    wall_cursor=t0
    for x,wide,sill,lintel,kind,op in sorted(openings):
        lo,hi = x-wide*.5,x+wide*.5
        if lo < wall_cursor-1e-6 or hi > t1+1e-6:
            raise ValueError(f"Opening {key} {op} outside available wall")
        create(g,wall_cursor,lo,bottom,top,material)
        create(g,lo,hi,bottom,sill,material)
        create(g,lo,hi,lintel,top,material)
        opening_id=f"{key}-{op}"
        if kind in ("single","double"):
            door(b,opening_id,group,level,axis,ext,inner,(lo,hi),(sill,lintel),kind,photo)
        elif kind!="hatch":
            window(b,opening_id,level,axis,ext,inner,(lo,hi),(sill,lintel),kind,photo)
        elif kind=="hatch":
            counter=Geometry()
            wall_mapping(axis,min(ext,inner)-.13,max(ext,inner)+.13)(counter,lo-.04,hi+.04,sill-.04,sill+.04,"trim")
            b.mesh(f"{opening_id}-SILL",counter,"serving_hatch",group,level,walk="obstacle")
        wall_cursor=hi
    create(g,wall_cursor,t1,bottom,top,material)
    if photo and group=="envelope":
        brickwork(b,key,axis,ext,t0,t1,bottom,top,openings,level)
    return b.mesh(key,g,"wall",group,level,walk="obstacle",
                  sources=(PHOTO,HYPOTHESIS) if photo else (HYPOTHESIS,),
                  state="photo_estimated" if photo else "inferred")


def facade_windows(centers,z,width=2.18):
    return [(c,width,z+.91,z+2.29,"window",f"W{i:02d}") for i,c in enumerate(centers,1)]


def shell(b):
    for number,(level,z) in enumerate(LEVELS.items()):
        top=list(LEVELS.values())[number+1] if number+1<len(LEVELS) else EAVE
        if level=="L1":
            longs=[(c,2.46,z+.54,z+1.94,"barred",f"W{i:02d}") for i,c in enumerate((-18.2,-14.05,-9.9),1)]
            longs.append((ENTRY_X,2.65,z,z+2.57,"double","D01"))
            short=[(2.06,2.28,z+.67,z+2.18,"window","W01"),(SIDE_Y,2.35,z,z+2.42,"double","D02")]
        else:
            longs=facade_windows((-18.1,-14.08,-10.07,-6.06,-2.42),z,2.52)
            short=facade_windows((2.12,5.86),z,2.76)
        wall(b,f"347-COURT-{level}","x",COURT,COURT+WALL,W+WALL,0.,
             z,top,longs,"masonry",level,photo=True)
        wall(b,f"347-RETURN-{level}","y",0.,WALL,S+WALL,COURT+WALL,
             z,top,short,"masonry",level,photo=True)
        west=facade_windows((10.72,14.63,18.35,22.34),z,1.87)
        wall(b,f"347-WEST-{level}","y",W,W+WALL,COURT,N,z,top,west,"masonry",level)
        east=facade_windows((2.94,6.61,10.29,14.48,18.08,21.80),z,1.95)
        if level=="L1":
            east[3]=(13.53,1.20,z+1.46,z+2.27,"window","W04")
            east.append((15.78,1.24,z,z+2.26,"single","D03"))
        wall(b,f"347-EAST-{level}","y",E,E-WALL,S,N,z,top,east,"masonry",level)
        south=facade_windows((2.31,5.92,9.62),z,2.35)
        if level=="L1":
            south=[(2.4,2.56,z+.69,z+2.22,"window","W01"),
                   (6.0,2.5,z+.69,z+2.22,"window","W02"),
                   (9.6,2.55,z+.69,z+2.22,"window","W03")]
        wall(b,f"347-TIP-{level}","x",S,S+WALL,0.,E-WALL,z,top,south,"masonry",level)
        wall(b,f"347-NORTHEAST-{level}","x",N,N-WALL,RECESS_E,E-WALL,
             z,top,facade_windows((-6.1,-2.64,2.51,6.44,9.95),z,1.94),"masonry",level)
        wall(b,f"347-NORTHWEST-{level}","x",N,N-WALL,W+WALL,RECESS_W,
             z,top,[],"recess",level)
        wall(b,f"347-SEAM-W-{level}","y",RECESS_W,RECESS_W-WALL,RECESS_Y,N,
             z,top,[],"recess",level)
        wall(b,f"347-SEAM-E-{level}","y",RECESS_E,RECESS_E+WALL,RECESS_Y,N,
             z,top,[],"recess",level)
        wall(b,f"347-SEAM-S-{level}","x",RECESS_Y,RECESS_Y-WALL,RECESS_W,RECESS_E,
             z,top,[],"recess",level)
        belt=Geometry()
        for x0,x1,y,face in ((W+.16,-.07,COURT,-1),(0.,E-.18,S,-1),
                             (RECESS_E+.17,E-.18,N,1)):
            # Thin projecting cast sill bands at the upper levels, interrupted at doors.
            if level!="L1":
                y0,y1=sorted((y-.002*face,y+.064*face))
                belt.box(x0,x1,y0,y1,z+.65,z+.72,"concrete")
        if level!="L1":
            belt.box(-.064,.002,.02,COURT,z+.65,z+.72,"concrete")
            belt.box(E-.002,E+.05,.18,N-.18,z+.65,z+.72,"concrete")
            b.mesh(f"347-FACADE-BELT-{level}",belt,"facade_trim","envelope",level,
                   state="photo_estimated",sources=(PHOTO,HYPOTHESIS))
    corner=Geometry()
    corner.box(-2.61,-2.37,COURT-.058,COURT+.010,LEVELS["L1"],EAVE,"trim")
    corner.box(W+.43,W+.61,COURT-.030,COURT+.01,LEVELS["L1"],EAVE,"concrete")
    b.mesh("347-COURT-PILASTERS",corner,"facade_trim","envelope",layer="facade_detail",
           state="photo_estimated",sources=(PHOTO,HYPOTHESIS))
    b.control(b.components["347-TIP-L3"],(0.,S,EAVE))


def sloped_shell(g, row, offset, material):
    n = len(row)
    thick = [(x,y,z-offset) for x,y,z in row]
    faces = [tuple(range(n)), tuple(reversed(range(n,2*n)))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    g.add(row+thick,faces,material)


def awnings_and_sign(b):
    z = LEVELS["L1"]
    curved=Geometry()
    for x in (-18.2,-14.05,-9.9):
        xs=(x-1.43,x+1.43)
        profile=[(COURT-.022-.91*math.sin(math.pi/2*k/14),
                  z+2.48-.39*(1-math.cos(math.pi/2*k/14))) for k in range(15)]
        for (y0,z0),(y1,z1) in zip(profile,profile[1:]):
            sloped_shell(curved,[(xs[0],y1,z1),(xs[1],y1,z1),(xs[1],y0,z0),(xs[0],y0,z0)],
                         .025,"fabric")
        edge_y,edge_z=profile[-1]
        curved.box(*xs,edge_y-.018,edge_y+.018,edge_z-.145,edge_z-.013,"fabric")
        for x1 in (xs[0]+.04,x,xs[1]-.04):
            for (y0,z0),(y1,z1) in zip(profile,profile[1:]):
                curved.tube((x1,y0,z0-.025),(x1,y1,z1-.025),.014,"metal",8)
    b.mesh("347-COURT-THREE-AWNINGS",curved,"canopy","envelope",layer="facade_detail",
           state="photo_estimated",sources=(PHOTO,HYPOTHESIS),walk="obstacle")
    front_frame=Geometry()
    front_frame.box(ENTRY_X-1.53,ENTRY_X-1.315,COURT-.115,COURT+.010,z,z+2.80,"trim")
    front_frame.box(ENTRY_X+1.315,ENTRY_X+1.53,COURT-.115,COURT+.010,z,z+2.80,"trim")
    front_frame.box(ENTRY_X-1.53,ENTRY_X+1.53,COURT-.115,COURT+.010,z+2.57,z+2.80,"trim")
    front_frame.box(-.125,.015,SIDE_Y-1.33,SIDE_Y-1.17,z,z+2.62,"trim")
    front_frame.box(-.125,.015,SIDE_Y+1.17,SIDE_Y+1.33,z,z+2.62,"trim")
    front_frame.box(-.125,.015,SIDE_Y-1.33,SIDE_Y+1.33,z+2.42,z+2.62,"trim")
    b.mesh("347-COURT-ENTRY-STONE",front_frame,"facade_trim","envelope",layer="facade_detail",
           state="photo_estimated",sources=(PHOTO,HYPOTHESIS))
    g,panes=Geometry(),Geometry()
    xa,xb,ya,yb=-7.44,-.105,5.62,COURT-.022
    def height(y): return z+2.99+.095*(y-ya)/(yb-ya)
    rails=[xa+(xb-xa)*i/8 for i in range(9)]
    for i,x in enumerate(rails):
        g.tube((x,ya,height(ya)),(x,yb,height(yb)),.040 if i in (0,8) else .025,"metal",8)
    for x0,x1 in zip(rails,rails[1:]):
        sloped_shell(panes,[(x0+.027,ya+.034,height(ya+.034)),(x1-.027,ya+.034,height(ya+.034)),
                            (x1-.027,yb-.032,height(yb-.032)),(x0+.027,yb-.032,height(yb-.032))],.019,"clear")
    for y in (ya,yb):
        g.tube((xa,y,height(y)),(xb,y,height(y)),.052,"metal",8)
    for front,anchor in ((-7.22,-7.61),(-4.60,-4.57),(-.82,-.82)):
        g.tube((front,ya+.09,height(ya+.09)+.018),(anchor,yb,z+4.54),.028,"metal",12)
        g.box(anchor-.10,anchor+.10,yb-.068,yb+.040,z+4.38,z+4.71,"metal")
    b.mesh("347-COURT-CANOPY-FRAME",g,"canopy","envelope",layer="facade_detail",
           state="photo_estimated",sources=(PHOTO,HYPOTHESIS),walk="obstacle")
    b.mesh("347-COURT-CANOPY-PANELS",panes,"canopy_glazing","envelope",layer="facade_detail",
           state="photo_estimated",sources=(PHOTO,HYPOTHESIS))
    side=Geometry()
    x0,x1,y0,y1=-1.36,-.14,3.82,6.78
    sloped_shell(side,[(x0,y0,z+2.71),(x1,y0,z+2.78),(x1,y1,z+2.78),(x0,y1,z+2.71)],.045,"clear")
    for y in (y0, y1):
        side.tube((x0,y,z+2.71),(x1,y,z+2.78),.036,"metal",8)
        side.tube((x0,y,z+2.73),(x1,y,z+3.21),.023,"metal",8)
    side.tube((x0,y0,z+2.71),(x0,y1,z+2.71),.038,"metal",8)
    b.mesh("347-RETURN-CANOPY",side,"canopy","envelope",layer="facade_detail",
           state="photo_estimated",sources=(PHOTO,HYPOTHESIS),walk="obstacle")
    b.box("347-COURT-NAME-PLAQUE",(ENTRY_X-1.05,ENTRY_X+1.05,COURT-.167,COURT-.11,z+2.58,z+2.96),
          "sign","sign","envelope",layer="facade_detail",state="photo_estimated",sources=(PHOTO,HYPOTHESIS),bevel=.012)
    font_path=Path("C:/Windows/Fonts/simhei.ttf")
    bpy_font=bpy.data.fonts.load(str(font_path)) if font_path.is_file() else bpy.data.fonts.get("Bfont")
    text=bpy.data.curves.new("347 entrance lettering","FONT")
    text.body="南草坪餐厅" if font_path.is_file() else "347"
    text.font=bpy_font
    text.align_x="CENTER"
    text.align_y="CENTER"
    text.size=.237
    text.extrude=.004
    obj=bpy.data.objects.new("347 temporary lettering shape",text)
    b.context.objects.link(obj)
    obj.matrix_world=Matrix.Identity(4)
    bpy.context.view_layer.update()
    obj_eval=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data=obj_eval.to_mesh()
    lettering=Geometry()
    lettering.add([(ENTRY_X+v.co.x,COURT-.172-v.co.z,z+2.76+v.co.y) for v in data.vertices],
                  [tuple(p.vertices) for p in data.polygons],"trim")
    obj_eval.to_mesh_clear()
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.curves.remove(text)
    b.mesh("347-COURT-NAME-LETTERS",lettering,"sign","envelope",layer="facade_detail",
           sources=(PHOTO,HYPOTHESIS),state="photo_estimated")


def brickwork(b,key,axis,ext,start,end,z0,z1,openings,level):
    """Score the photographed clay masonry around the actual frame openings."""
    g=Geometry()
    add=wall_mapping(axis,ext-.006,ext+.004)
    for r in range(int((z1-z0)/.085)):
        bottom=z0+.005+.085*r
        top=bottom+.077
        offset=start-(.118 if r%2 else 0.)
        breaks=[(x-w*.5-.003,x+w*.5+.003) for x,w,s,h,_,_ in openings if top>s and bottom<h]
        spans=[]
        cursor=start+.003
        for a,c in sorted(breaks):
            spans.append((cursor,a))
            cursor=c
        spans.append((cursor,end-.003))
        for j in range(math.ceil((end-offset)/.236)):
            left,right=offset+j*.236,offset+(j+1)*.236-.008
            for a,c in spans:
                add(g,max(left,a),min(right,c),bottom,top,"brick")
    b.mesh(f"{key}-BRICK-RELIEF",g,"brickwork","envelope",level,
           state="photo_estimated",sources=(PHOTO,HYPOTHESIS))


def side_profile(g, x0,x1, points, material):
    yz=list(points)
    area=sum(y*zz-yy*z for (y,z),(yy,zz) in zip(yz,yz[1:]+yz[:1]))
    if area<0:
        yz.reverse()
    g.extrusion([(x0,y,z) for y,z in yz],(x1-x0,0.,0.),material)


def stair_run(g, bounds, src_y, dst_y, src_z, dst_z, count):
    run=(dst_y-src_y)/count
    rise=(dst_z-src_z)/count
    profile=[(src_y,src_z-.18)]
    for i in range(count):
        landing_z=src_z+(i+1)*rise
        profile.extend(((src_y+i*run,landing_z),(src_y+(i+1)*run,landing_z)))
    profile.append((dst_y,dst_z-.18))
    side_profile(g,*bounds,profile,"concrete")


def stair_guard(g, bounds, start, end, z0, z1, count, height=.98):
    rise=(z1-z0)/count
    run=(end-start)/count
    for x in bounds:
        a=(x,start,z0+rise+height)
        c=(x,end,z1+rise+height)
        g.tube(a,c,.034,"metal",12)
        for i in range(count):
            y=start+(i+.20)*run
            z=z0+(i+1)*rise
            g.tube((x,y,z),(x,y,z+height+rise*.22),.014,"metal",8)


def staircase(b):
    flights={}
    items=list(LEVELS.items())
    for index, ((level,z0),(dst,z1)) in enumerate(zip(items,items[1:]),1):
        center=(z0+z1)*.5
        g=Geometry()
        stair_run(g,FLIGHT_L,START,TURN,z0,center,10)
        stair_run(g,FLIGHT_R,TURN,START,center,z1,10)
        g.box(STAIR_X[0],STAIR_X[1],TURN,BACK,center-.22,center,"concrete")
        b.mesh(f"347-STAIR-FLIGHTS-{level}-{dst}",g,"stair","stairs",level,
               layer=f"stair_{level}_{dst}",walk="both")
        rail=Geometry()
        stair_guard(rail,(FLIGHT_L[0]+.08,FLIGHT_L[1]-.08),START,TURN,z0,center,10)
        stair_guard(rail,(FLIGHT_R[0]+.08,FLIGHT_R[1]-.08),TURN,START,center,z1,10)
        for x0,x1 in ((STAIR_X[0]+.06,STAIR_X[1]-.06),):
            rail.tube((x0,BACK-.04,center+.99),(x1,BACK-.04,center+.99),.034,"metal",12)
            for index_post in range(17):
                x=x0+(x1-x0)*index_post/16
                rail.tube((x,BACK-.04,center),(x,BACK-.04,center+.99),.014,"metal",8)
        for x in (STAIR_X[0]+.06,STAIR_X[1]-.06):
            rail.tube((x,TURN,center+1.13),(x,BACK-.04,center+.99),.034,"metal",12)
            for y in (TURN+.30,TURN+.60,TURN+.90,TURN+1.20):
                rail.tube((x,y,center),(x,y,center+1.11),.014,"metal",8)
        b.mesh(f"347-STAIR-RAILS-{level}-{dst}",rail,"handrail","stairs",level,
               layer=f"stair_{level}_{dst}",walk="obstacle")
        x1=(FLIGHT_L[0]+FLIGHT_L[1])*.5
        x2=(FLIGHT_R[0]+FLIGHT_R[1])*.5
        step=lambda i: (i+.5)*(TURN-START)/10
        rows=[(x1,START+step(i),z0+(center-z0)*(i+1)/10) for i in range(10)]
        rows.extend(((x1,TURN+.87,center),(x2,TURN+.87,center)))
        rows.extend((x2,TURN-step(i),center+(z1-center)*(i+1)/10) for i in range(10))
        flights[level]=rows
    for level,z in LEVELS.items():
        upper={"L1":LEVELS["L2"]-.23,"L2":LEVELS["L3"]-.23,"L3":EAVE-.25}[level]
        g=Geometry()
        for x0,x1 in ((STAIR_X[0]-.135,STAIR_X[0]),(STAIR_X[1],STAIR_X[1]+.135)):
            g.box(x0,x1,START+.02,BACK+.13,z,upper+.004,"plaster")
        g.box(STAIR_X[0],STAIR_X[1],BACK,BACK+.13,z,upper+.004,"plaster")
        if level!="L1":
            g.box(FLIGHT_L[1]+.02,FLIGHT_R[0]-.02,START-.15,START,z,z+1.08,"plaster")
        b.mesh(f"347-STAIR-CORE-{level}",g,"wall",level,level,walk="obstacle")
    return flights


def site(b):
    points = json.loads(gzip.decompress((b.root/"terrain_input.json.gz").read_bytes()))
    original = [tuple(b.inverse @ Vector(v)) for v in points["vertices"]]
    tree = BVHTree.FromPolygons(original,points["faces"],all_triangles=True)
    out_x,out_y,_ = b.inverse @ Vector(WALK_END)
    out_x,out_y=float(out_x),float(out_y)
    a,c,d,e=-28.,17.,-8.,26.1
    court_bounds=(-20.95,-.06,.58,COURT)
    lane_y=4.14

    def ground(x,y):
        hit=tree.ray_cast(Vector((x,y,35)),Vector((0,0,-1)),35)[0]
        if hit is None:
            raise ValueError(f"Terrain is missing at {x:.3f},{y:.3f}")
        return hit.z

    def band(v,lo,hi,margin):
        return max(0.,1.-max(lo-v,v-hi,0.)/margin)

    def edge(v):
        return v*v*(3.-2.*v)

    def surface(x,y):
        base=ground(x,y)
        xmin,xmax,ymin,ymax=court_bounds
        alpha=edge(min(band(x,xmin,xmax,2.4),band(y,ymin,ymax,2.1)))
        target=EDGE_RAIN + (.013*(y-COURT)/COURT)
        h=base+(target-base)*alpha
        # The west walking strip returns continuously to the previously published endpoint.
        north_weight=edge(min(band(x,out_x-1.04,out_x+1.04,1.4),band(y,lane_y,out_y,1.4)))
        along=min(1.,max(0.,(out_y-y)/(out_y-lane_y)))
        road_level=WALK_END[2]+(EDGE_RAIN-.009-WALK_END[2])*along
        h+=(road_level-h)*north_weight
        east_weight=edge(min(band(x,out_x,ENTRY_X,1.5),band(y,lane_y-.91,lane_y+.91,1.3)))
        h+=(EDGE_RAIN-.009-h)*east_weight
        if -2.9<x<.32 and SIDE_Y-1.45<y<SIDE_Y+1.45:
            # End of the patio under the return door is a continuation of the court.
            regular=edge(min(band(x,-1.86,.35,.90),band(y,SIDE_Y-.75,SIDE_Y+.75,.7)))
            h+=(EDGE_RAIN-h)*regular
        return h

    def axis(a,c,count,additional):
        return sorted(set([a+(c-a)*index/count for index in range(count+1)]+list(additional)))

    xs=axis(a,c,66,[W,0.,E,RECESS_W,RECESS_E,out_x,ENTRY_X,-2.86,-1.7,-1.36,-.08])
    ys=axis(d,e,52,[S,COURT,N,RECESS_Y,lane_y,out_y,SIDE_Y,6.20,6.60,7.04])
    vertices=[(x,y,surface(x,y)) for y in ys for x in xs]
    stride=len(xs)
    faces=[]
    for j,(y0,y1) in enumerate(zip(ys,ys[1:])):
        for i,(x0,x1) in enumerate(zip(xs,xs[1:])):
            k=j*stride+i
            cx,cy=(x0+x1)/2,(y0+y1)/2
            is_path=(abs(cx-out_x)<1.05 and lane_y-1.04<cy<out_y+.17) or (
                out_x-1.05<cx<ENTRY_X+1 and abs(cy-lane_y)<.92)
            is_court=court_bounds[0]<cx<court_bounds[1] and court_bounds[2]<cy<court_bounds[3]
            is_east=E-.2<cx<E+2.4 and 14.90<cy<16.65
            material="paving" if is_path or is_court or is_east else "soil"
            faces.append(((k,k+1,k+stride+1),material))
            faces.append(((k,k+stride+1,k+stride),material))
    g=Geometry()
    g.vertices=vertices
    g.faces=[record[0] for record in faces]
    g.surfaces=[record[1] for record in faces]
    b.mesh("347-SITE-SURFACE",g,"site","site",walk="support",
           sources=(GROUND,"347-WEST-ROUTE",HYPOTHESIS),state="inferred")
    # Keep the source terrain and original trial volume outside the appendable Campus_Model.
    for key,vs,fs in (("347_FROZEN_TERRAIN_REFERENCE",original,points["faces"]),
                      ("347_FROZEN_VOLUME_REFERENCE",[],[])):
        if not vs:
            ring=b.campus["frozen_plan"]["coordinates"][0][:-1]
            vs=[tuple(b.inverse @ Vector((x,y,z))) for z in (17.40,b.campus["display_roof_z_m"]) for x,y in ring]
            count=len(ring)
            fs=[tuple(reversed(range(count))),tuple(range(count,count*2))]
            fs.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
        data=bpy.data.meshes.new(key)
        data.from_pydata(vs,[],fs)
        obj=bpy.data.objects.new(key,data)
        b.context.objects.link(obj)
        obj.matrix_world=b.transform
        obj.hide_render=True
        obj.hide_set(True)
        obj.display_type="WIRE"
    # Route elevation and cut/fill are recomputed from the same triangulated display mesh.
    display_tree=BVHTree.FromPolygons(vertices,g.faces,all_triangles=True)

    def grade(x,y):
        return float(display_tree.ray_cast(Vector((x,y,35)),Vector((0,0,-1)),35)[0].z)

    cut, fill = 0., 0.
    shifts=[z-ground(x,y) for x,y,z in vertices]
    for indices,_ in faces:
        p0,p1,p2=[Vector(vertices[i][:2]) for i in indices]
        area=abs((p1-p0).cross(p2-p0))*.5
        dz=sum(shifts[i] for i in indices)/3.
        cut+=max(0.,-area*dz)
        fill+=max(0.,area*dz)
    edge_runs=[[(x,y) for x in xs] for y in (ys[0],ys[-1])]+[[(x,y) for y in ys] for x in (xs[0],xs[-1])]
    outer_shifts=[]
    for run in edge_runs:
        outer_shifts.extend(abs(surface(x,y)-ground(x,y)) for x,y in run)
        for (x,y),(xx,yy) in zip(run,run[1:]):
            original_height=ground((x+xx)*.5,(y+yy)*.5)
            display_height=(surface(x,y)+surface(xx,yy))*.5
            outer_shifts.append(abs(display_height-original_height))
    b.site_cut_fill={"max_cut_m":abs(min(shifts)),"max_fill_m":max(shifts),"cut_m3_approx":cut,
                     "fill_m3_approx":fill,"max_boundary_delta_m":max(outer_shifts),"triangles":len(faces),
                     "bounds_local_m":[a,d,c,e]}
    steps=Geometry()
    deck_z=LEVELS["L1"]
    steps.box(ENTRY_X-1.55,ENTRY_X+1.55,6.27,COURT,EDGE_RAIN-.22,17.89,"concrete")
    steps.box(ENTRY_X-1.54,ENTRY_X+1.54,6.69,COURT,17.89,deck_z,"concrete")
    steps.box(-1.65,0.,SIDE_Y-1.38,SIDE_Y+1.38,EDGE_RAIN-.22,17.89,"concrete")
    steps.box(-1.19,0.,SIDE_Y-1.37,SIDE_Y+1.37,17.89,deck_z,"concrete")
    e0=grade(E+2.0,15.78)
    steps.box(E,E+1.80,14.92,16.64,e0-.22,min(e0+.14,deck_z-.01),"concrete")
    steps.box(E,E+1.40,14.94,16.62,min(e0+.14,deck_z-.01),deck_z,"concrete")
    b.mesh("347-SITE-STAIR-PLATFORMS",steps,"entry_steps","site",walk="both",
           state="photo_estimated",sources=(PHOTO,GROUND,HYPOTHESIS))
    for key,x,y in (("west",W-.10,12.32),("west_north",W-.10,21.30),
                    ("north",2.54,N+.10),("east",E+.10,19.72),("south",5.98,-.10),
                    ("return",-.16,2.32),("notch",-13.72,RECESS_Y+.10)):
        b.contacts.append({"id":key,"xyz":b.world((x,y,grade(x,y))),"state":"inferred"})
    for key,point in (
        ("walk_join",(out_x,out_y,WALK_END[2])),("main_threshold",(ENTRY_X,COURT-.052,deck_z)),
        ("court_secondary_threshold",(-.052,SIDE_Y,deck_z)),("east_service_threshold",(E+.052,15.78,deck_z))):
        b.contacts.append({"id":key,"xyz":b.world(point),"state":"inferred"})
    b.control(b.components["347-SITE-STAIR-PLATFORMS"],(ENTRY_X-1.54,6.69,deck_z))
    return grade,(out_x,out_y)


def patio(b,grade):
    for i,(x,y) in enumerate(((-19.2,6.03),(-16.23,6.0),(-13.05,6.01),(-9.83,6.07),
                               (-18.8,1.68),(-15.92,1.68),(-12.98,1.68),(-10.0,1.68),
                               (-6.37,1.66),(-3.83,1.65)),1):
        dining_set(b,Geometry,f"347-PATIO-SET-{i:02d}","PATIO",(x,y,grade(x,y)),
                   style="terrace",chairs=4)
    for i,(x,y) in enumerate(((-20.08,3.07),(-7.48,6.04),(-2.11,3.46),(-.65,7.5)),1):
        z=grade(x,y)
        g=Geometry()
        for q in range(12):
            angle=math.tau*q/12
            g.tube((x+.60*math.cos(angle),y+.60*math.sin(angle),z-.045),
                   (x+.60*math.cos(angle),y+.60*math.sin(angle),z+.18),.080,"concrete",10)
        g.columns(x,y,z-.035,z+.135,.65,"concrete",24)
        g.columns(x,y,z+.136,z+.151,.48,"soil",24)
        g.columns(x,y,z+.125,z+.95,.16,"wood",12,.077)
        for q in range(8):
            angle=math.tau*q/8
            x1,y1=x+.31*math.cos(angle),y+.31*math.sin(angle)
            g.tube((x,y,z+.72),(x1,y1,z+1.02),.042,"wood",8,.016)
            g.tube((x1,y1,z+.88),(x1,y1,z+1.04),.19,"leaf",10,.12)
        b.mesh(f"347-PATIO-TREE-PIT-{i:02d}",g,"landscape","site",walk="obstacle",
               state="photo_estimated",sources=(PHOTO,HYPOTHESIS),bevel=.006)
    g=Geometry()
    # Bypass the main pavement; the documented lightweight side sunshade remains independently editable.
    xa,xb,ya,yb=-2.0,2.42,-3.55,-.90
    stand=grade((xa+xb)*.5,(ya+yb)*.5)
    for x,y in ((xa,ya),(xb,ya),(xa,yb),(xb,yb)):
        z=grade(x,y)
        g.columns(x,y,z-.025,stand+2.46,.036,"metal")
        g.columns(x,y,z-.015,z+.04,.11,"concrete")
    ridge=(ya+yb)*.5
    for a,d,aa,dd in ((ya,ridge,stand+2.43,stand+2.85),(ridge,yb,stand+2.85,stand+2.43)):
        sloped_shell(g,[(xa-.12,a,aa),(xb+.12,a,aa),(xb+.12,d,dd),(xa-.12,d,dd)],.027,"fabric")
    for y in (ya,yb):
        g.tube((xa,y,stand+2.42),(xb,y,stand+2.42),.028,"metal",8)
    b.mesh("347-PATIO-INDEPENDENT-SHADE",g,"canopy","site",walk="obstacle",state="photo_estimated",
           sources=(PHOTO,HYPOTHESIS))
    for i,x in enumerate((-.95,1.35),1):
        y=(ya+yb)*.5
        dining_set(b,Geometry,f"347-PATIO-SHADE-SET-{i}","PATIO",(x,y,grade(x,y)),
                   style="terrace",chairs=4)


def route_points(b,grade,start,flights,room_paths):
    out_x,out_y=start
    z1,z2,z3=LEVELS.values()
    y_a=4.14
    outside=[]
    for a,c,count in (((out_x,out_y),(out_x,y_a),15),
                      ((out_x,y_a),(ENTRY_X,y_a),27),
                      ((ENTRY_X,y_a),(ENTRY_X,6.19),5)):
        outside.extend((a[0]+(c[0]-a[0])*i/count,a[1]+(c[1]-a[1])*i/count) for i in range(count))
    outside.append((ENTRY_X,6.19))
    row=[(x,y,grade(x,y)) for x,y in outside]
    row[0]=(out_x,out_y,WALK_END[2])
    row.extend(((ENTRY_X,6.49,17.89),(ENTRY_X,6.91,z1),(ENTRY_X,7.71,z1),
                (ENTRY_X,8.22,z1),(ENTRY_X,9.94,z1),(ENTRY_X,12.55,z1)))
    b.path("west_campus_path_to_L1", "L1",row,.28)
    left=sum(FLIGHT_L)*.5
    right=sum(FLIGHT_R)*.5
    b.path("L1_lobby_through_stair_to_L2","L2",
           [(ENTRY_X,12.55,z1),(left,14.22,z1),(left,15.06,z1),*flights["L1"],
            (right,14.48,z2),(right,13.63,z2),(-2.9,13.63,z2)],.28)
    b.path("L2_lobby_through_stair_to_L3","L3",
           [(-2.9,13.63,z2),(left,14.20,z2),(left,15.06,z2),*flights["L2"],
            (right,14.48,z3),(right,13.53,z3),(-2.9,13.53,z3)],.28)
    b.path("terrace_to_east_wing","L1",
           [(-2.32,SIDE_Y,grade(-2.32,SIDE_Y)),(-1.80,SIDE_Y,grade(-1.80,SIDE_Y)),
            (-1.41,SIDE_Y,17.89),(-.86,SIDE_Y,z1),(-.19,SIDE_Y,z1),(.21,SIDE_Y,z1),(.98,SIDE_Y,z1)],.25)
    e0=grade(E+2.,15.78)
    b.path("east_site_to_service_entry","L1",
           [(E+2.35,15.78,grade(E+2.35,15.78)),(E+1.96,15.78,grade(E+1.96,15.78)),
            (E+1.66,15.78,min(e0+.14,z1-.01)),(E+1.20,15.78,z1),
            (E+.27,15.78,z1),(E-.27,15.78,z1),(E-1.15,15.78,z1)],.25)
    for name,level,xy in room_paths:
        b.path(name,level,[(x,y,LEVELS[level]) for x,y in xy],.22)


def context_camera(b):
    data=bpy.data.cameras.new("347 exterior overview")
    obj=bpy.data.objects.new("347 exterior overview",data)
    b.context.objects.link(obj)
    target=Vector(b.world((-4.8,10.,22.6)))
    obj.location=b.world((-44.,-38.,37.5))
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
    data.type="PERSP"
    data.lens=47
    b.scene.camera=obj
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_location=target
                area.spaces.active.region_3d.view_distance=54.
                area.spaces.active.region_3d.view_rotation=obj.rotation_euler.to_quaternion()
                area.spaces.active.clip_end=3500


def digest(path):
    return hashlib.file_digest(path.open("rb"),"sha256").hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,nargs="?",default=Path(__file__).resolve().parent)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    b=Building(args.root.resolve())
    slabs(b)
    shell(b)
    awnings_and_sign(b)
    grade,start=site(b)
    patio(b,grade)
    flights=staircase(b)
    room_paths=add_rooms(b,Geometry,wall,LEVELS,W,E,COURT,N)
    roof_info=build_roof(b,Geometry,PLAN,EAVE,RECESS_W,RECESS_E,RECESS_Y)
    route_points(b,grade,start,flights,room_paths)
    b.seal_room_fixtures()
    context_camera(b)
    manifest={
        **{key:b.campus[key] for key in ("part_id","entity_id","geometry_revision","coordinates")},
        "building_number":"东北区347栋","name":"南草坪餐厅",
        "legacy_names":["南草坪咖啡厅","南草坪西餐厅","继续教育楼"],
        "scene":b.scene.name,"collection":b.campus_collection.name,
        "design_revision":"R347-20261203-W01","status":"candidate_for_independent_review",
        "levels":[{"id":name,"floor_z_m":z,"state":"inferred","level_existence_state":"documented",
                   "source_ids":["347-ZWC-2021-PLAN","347-ZWC-2019-PHOTO",
                                 "347-INC-2021" if name=="L2" else "347-MEAL-2017"]}
                  for name,z in LEVELS.items()],
        "rooms":b.rooms,"site_contacts":b.contacts,"control_points":b.controls,"paths":b.routes,
        "door_openings":b.openings,"roof":roof_info,"site_display_patch":b.site_cut_fill,
        "site_fixtures":{"patio_actual_model_seats":b.seats["PATIO"],
                         "patio_evidence_state":"photo_estimated"},
        "building_local_frame":[list(row) for row in b.transform],
        "selected_wall_outline":{"type":"Polygon","coordinates":[[b.world((x,y,0.))[:2] for x,y in PLAN+[PLAN[0]]]]},
        "selected_wall_outline_local_m":PLAN+[PLAN[0]],
        "wall_outline_design_area_m2":abs(sum(x*yy-xx*y for (x,y),(xx,yy) in zip(PLAN,PLAN[1:]+PLAN[:1])))*.5,
        "frozen_outline":b.campus["frozen_plan"],"frozen_outline_area_m2":b.campus["frozen_plan_area_m2"],
        "frozen_roof_Z_m":b.campus["display_roof_z_m"],
        "indoor_seats_design":sum(count for room,count in b.seats.items() if room!="PATIO"),
        "north_connection":{"status":"independent_building_candidate", "link_to_348_stair":None,
                            "physical_joint":"待现场查证"},
        "frozen_input_sha256":{name:digest(b.root/name) for name in ("campus_input.json","terrain_input.json.gz")},
    }
    (b.root/"model.json").write_text(json_text(manifest),encoding="utf-8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(b.root/"model.blend"),compress=True)
    print("Saved",len(b.components),"editable components and",len(b.rooms),"interior rooms")


if __name__=="__main__":
    main()

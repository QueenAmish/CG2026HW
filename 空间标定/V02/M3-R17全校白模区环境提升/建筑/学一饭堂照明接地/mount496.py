"""Reversible mounts for the saved 496 lamp housings and the photographed entrance rows."""

from dataclasses import dataclass
import gzip
from hashlib import file_digest
import json
from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PART = "000272"
SOURCE = ROOT / "实景精修/建筑/材质库/000272.blend"
PACKED = ROOT / "实景精修/装配/实网格/000272.blend"
INDEX = ROOT / "实景精修/装配/构件定位/000272.json.gz"
DESIGN = ROOT.parent / "全校高精度白模/批次23/000272_研究生饭堂/design_496.json"
FRAME = json.loads(DESIGN.read_text(encoding="utf-8"))["local_frame"]
ORIGIN = Vector((*FRAME["origin_xy_m"], 0.))
U = Vector((*FRAME["u_unit"], 0.))
V = Vector((*FRAME["v_unit"], 0.))
UP = Vector((0., 0., 1.))
TAG = "r171_dining_496_mount"
OBS_B1 = "496.B1.HallCeilingLightBatten"
OBS_L1 = "496.L1.HallLightPanels"
OBS_NORTH = "496.North.SoffitLightsAndJointCovers"
CANOPY = "496.North.EntryCanopy"
MAIN = "L1-LOBBY"
B1 = "B1-DINING"
NORTH = "NORTH-CANOPY"


def xyz(u, v, z):
    return ORIGIN + U*u + V*v + UP*z


def local(point):
    measure = point - ORIGIN
    return Vector((measure.dot(U), measure.dot(V), point.z))


def rounded(values):
    return [round(float(x), 6) for x in values]


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


@dataclass(frozen=True)
class Piece:
    component: str
    obj: object
    first_face: int
    faces: int
    first_vertex: int
    vertices: int


@dataclass(frozen=True)
class Fixture:
    uid: str
    fixture_type: str
    room: str
    center: tuple
    size: tuple
    underside: float
    ceiling: str
    evidence: str
    native_component: str = ""
    native_index: int = -1
    old_center: tuple = ()
    old_size: tuple = ()
    old_bottom: float = 0.
    thickness: float = 0.

    @property
    def body_top(self):
        return self.underside + self.thickness + .003

    @property
    def old_top(self):
        return self.old_bottom + self.thickness


def inventory(scene):
    packed = scene.collection.children_recursive if hasattr(scene.collection, "children_recursive") else bpy.data.collections
    packed = next((c for c in packed if c.name == "R17_In_000272" and any(scene.objects.get(o.name) for o in c.all_objects)), None)
    scene_objects = scene.objects
    records = {}
    if packed:
        with gzip.open(INDEX, "rt", encoding="utf-8") as stream:
            data = json.load(stream)
        if not data["part_id"].endswith(PART):
            raise ValueError("The localization table does not belong to 000272")
        for group in ("R17_In_000272", "R17_Out_000272"):
            for values in data["parts"].get(group, []):
                row = dict(zip(data["columns"], values, strict=True))
                obj = scene_objects.get(row["mesh"])
                if obj:
                    key = row["component_id"]
                    records[key] = Piece(key, obj, row["face_start"], row["face_count"], row["vertex_start"], row["vertex_count"])
        return "packed", records
    for obj in scene_objects:
        key = obj.get("component_id")
        if key and obj.type == "MESH" and not obj.get(TAG):
            records[key] = Piece(key, obj, 0, len(obj.data.polygons), 0, len(obj.data.vertices))
    return "editable", records


def interior_layout():
    units = []
    for col, u in enumerate((5., 8., 11., 14.7, 17.7)):
        for row, v in enumerate((8.35, 14.1, 20.7)):
            fitted_u = {(0, 2): 5.13, (2, 2): 10.27}.get((col, row), u)
            index = col*3 + row
            units.append(Fixture(f"B1-{index:02d}", "batten", B1, (fitted_u,v), (.98,.15),
                                 14.010-.038, "496.L1.StructuralSlab", "inferred", OBS_B1, index,
                                 (u,v), (.98,.15), 13.828, .038))
    for col, u in enumerate((-8.,-4.,0.,4.,9.,13.,17.,21.)):
        for row, v in enumerate((22.3,29.,34.2,39.6)):
            target = (u,v)
            evidence = "inferred"
            room = "L1-WEST-DINING" if u < 5. else "L1-EAST-DINING"
            if u in (9., 13.):
                target = ((11.22 if u==9. else 14.08), (24.45,29.50,34.70,39.75)[row])
                room, evidence = MAIN, "photo_estimated"
            if u==-8.:
                target = (-8.35,v)
            if u==17. and row in (1,2):
                target = (16.68,v)
            if u==21. and row in (1,2):
                target = (21., 25.46 if row==1 else 35.05)
            index = col*4 + row
            units.append(Fixture(f"L1-{index:02d}", "louver", room, target, (.62,.62),
                                 17.538-.039, "496.L2.StructuralSlab", evidence, OBS_L1, index,
                                 (u,v), (1.2,.28), 17.285, .039))
    for i, center in enumerate(((11.22,21.0),(14.08,21.0),(13.06,42.28)),1):
        units.append(Fixture(f"L1-photo-{i:02d}", "louver", MAIN, center, (.62,.62), 17.538-.039,
                             "496.L2.StructuralSlab", "photo_estimated", thickness=.039))
    return units


def canopy_layout(components):
    piece = components[OBS_NORTH]
    face_ids = (58,82,106,130,154,178)
    units = []
    for ordinal, face_id in enumerate(face_ids,1):
        face = piece.obj.data.polygons[piece.first_face+face_id]
        center = local(piece.obj.matrix_world @ face.center)
        corners = {p for p in face.vertices}
        if len(corners)!=22 or face.area<.021 or face.area>.029 or abs(center.z-16.867)>.003:
            raise ValueError("The saved round soffit lens geometry no longer matches 000272")
        units.append(Fixture(f"N-{ordinal:02d}", "disc", NORTH, (center.x,center.y), (.176,.176), center.z,
                             CANOPY, "photo_estimated", OBS_NORTH, face_id, thickness=.033))
    return units


def index_by_object(components):
    by_object = {}
    for piece in components.values():
        by_object.setdefault(piece.obj.name, []).append(piece)
    for pieces in by_object.values():
        pieces.sort(key=lambda p:p.first_face)
    return by_object


def canopy_surface(piece):
    matrix = piece.obj.matrix_world
    start = piece.first_vertex
    vertices = [matrix @ v.co for v in piece.obj.data.vertices[start:start+piece.vertices]]
    faces = [tuple(v-start for v in p.vertices) for p in piece.obj.data.polygons[piece.first_face:piece.first_face+piece.faces]]
    if any(not 0<=v<len(vertices) for face in faces for v in face):
        raise ValueError("A canopy polygon falls outside the saved mesh localization range")
    return BVHTree.FromPolygons(vertices,faces)


def ray(scene, deps, by_object, begin, direction, length, skip=()):
    step = begin
    for _ in range(15):
        available = length - (step-begin).length
        if available<=0.:
            return None
        ok, p, n, face, obj, _ = scene.ray_cast(deps, step, direction, distance=available)
        if not ok:
            return None
        if not (obj.hide_render or obj.get(TAG) or obj.get("r171_dining_496_light")):
            labels = by_object.get(obj.name, ())
            key = next((r.component for r in labels if r.first_face<=face<r.first_face+r.faces),
                       obj.get("component_id") or obj.name)
            if key not in skip:
                return key,p,n,face
        step = p+direction*.0011
    raise ValueError("A ray could not leave the original lamp envelope")


def bearing(scene, deps, by_object, canopy_mesh, unit):
    u,v = unit.center
    w,h = unit.size
    down, above = [], []
    probes = ((0.,0.),(.43,0.),(-.43,0.),(0.,.42),(0.,-.42),(.43,.42),(.43,-.42),(-.43,.42),(-.43,-.42))
    canopy = unit.fixture_type=="disc"
    skip = (OBS_B1,OBS_L1,OBS_NORTH)
    top = unit.underside+unit.thickness
    for a,b in probes:
        start = xyz(u+a*w,v+b*h,top-.34)
        if canopy:
            spot,normal,face,_=canopy_mesh.ray_cast(start,UP,.405)
            contact=(CANOPY,spot,normal,face) if spot is not None else None
        else:
            contact = ray(scene,deps,by_object,start,UP,.405,skip)
        if not contact or contact[0]!=unit.ceiling or abs(contact[1].z-top)>.005:
            return {"fixture":unit.uid,"passed":False,"reason":"ceiling-contact","local_probe":rounded(local(start)),
                    "expected":unit.ceiling,"hit":None if not contact else [contact[0],round(contact[1].z,6)]}
        below = xyz(u+a*w,v+b*h,unit.underside-(.025 if canopy else .012))
        floor = ray(scene,deps,by_object,below,-UP,5.,skip)
        if not floor or below.z-floor[1].z<(1.8 if not canopy else 1.6):
            return {"fixture":unit.uid,"passed":False,"reason":"below-clearance","local_probe":rounded(local(below)),
                    "hit":None if not floor else [floor[0],round(floor[1].z,6)]}
        if not canopy and ("Stair" in floor[0] or "Guard" in floor[0]):
            return {"fixture":unit.uid,"passed":False,"reason":"stair-overlap","below":floor[0]}
        above.append(round(contact[1].z,6))
        down.append(round(below.z-floor[1].z,6))
    return {"fixture":unit.uid,"passed":True,"mount_component":unit.ceiling,"ceiling_z_m":above,
            "clearance_m":down,"native_face":unit.native_index,"evidence_state":unit.evidence}


def plan(scene):
    view = bpy.context.view_layer
    view.update()
    mode, components = inventory(scene)
    if not all(c in components for c in (OBS_B1,OBS_L1,OBS_NORTH,CANOPY)):
        raise ValueError("The complete local 000272 interior and north-entry shell are required")
    units = interior_layout() + canopy_layout(components)
    dependencies = bpy.context.evaluated_depsgraph_get()
    ranges = index_by_object(components)
    soffit = canopy_surface(components[CANOPY])
    bearings = [bearing(scene,dependencies,ranges,soffit,unit) for unit in units]
    return mode,components,units,bearings


def fixture_vertices(piece, unit):
    offset = piece.first_vertex+8*unit.native_index
    a = piece.first_face+6*unit.native_index
    result = set(range(offset,offset+8))
    found = {k for poly in piece.obj.data.polygons[a:a+6] for k in poly.vertices}
    if found!=result:
        raise ValueError(f"The six fixture sides no longer have a separate original vertex island: {unit.uid}")
    return sorted(result)


def has_corners(points, center, size, low, high):
    for p in points:
        if abs(abs(p.x-center[0])-size[0]/2.)>.002 or abs(abs(p.y-center[1])-size[1]/2.)>.002:
            return False
        if min(abs(p.z-low),abs(p.z-high))>.002:
            return False
    return True


def vertex_plan(components, units, restore=False):
    moves = {}
    states = {}
    for unit in units:
        if not unit.old_center:
            continue
        piece = components[unit.native_component]
        matrix = piece.obj.matrix_world
        inverse = matrix.inverted()
        ids = fixture_vertices(piece,unit)
        points = [local(matrix @ piece.obj.data.vertices[k].co) for k in ids]
        before = (unit.old_center,unit.old_size,unit.old_bottom,unit.old_top)
        after = (unit.center,unit.size,unit.underside,unit.body_top)
        if has_corners(points,*before):
            state = "original"
        elif has_corners(points,*after):
            state = "mounted"
        else:
            raise ValueError(f"The signed fixture was changed outside the known two positions: {unit.uid}")
        states[unit.uid] = state
        if (restore and state=="original") or (not restore and state=="mounted"):
            continue
        source,target = (after,before) if restore else (before,after)
        destination = moves.setdefault(piece.obj.name,{})
        for k,p in zip(ids,points,strict=True):
            u = target[0][0] + (target[1][0]/2.)*(1. if p.x>source[0][0] else -1.)
            v = target[0][1] + (target[1][1]/2.)*(1. if p.y>source[0][1] else -1.)
            z = target[3] if abs(p.z-source[3])<abs(p.z-source[2]) else target[2]
            destination[k] = inverse @ xyz(u,v,z)
    return states,moves


def transform(scene, moves):
    for name in moves:
        obj = scene.objects[name]
        if obj.library or obj.data.library:
            raise ValueError(f"The 000272 fixture must be a local editable derivative: {name}")
    for name, items in moves.items():
        obj = scene.objects[name]
        if obj.data.users>1:
            obj.data = obj.data.copy()
        for index,position in items.items():
            obj.data.vertices[index].co = position
        obj.data.update()


class Mesh:
    def __init__(self):
        self.points=[]
        self.faces=[]
        self.indices=[]

    def box(self, u0,v0,z0,u1,v1,z1,slot):
        if u1<=u0 or v1<=v0 or z1<=z0:
            raise ValueError("Invalid luminaire component dimensions")
        k=len(self.points)
        self.points.extend(xyz(u,v,z) for z in (z0,z1) for u,v in ((u0,v0),(u1,v0),(u1,v1),(u0,v1)))
        for poly in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.faces.append(tuple(k+i for i in poly))
            self.indices.append(slot)

    def ring(self,u,v,z,rings,slot,sections=32,cap=False):
        k=len(self.points)
        for radius,depth in rings:
            self.points.extend(xyz(u+radius*cos(i*2*pi/sections),v+radius*sin(i*2*pi/sections),z+depth)
                               for i in range(sections))
        for interval in range(len(rings)-1):
            for i in range(sections):
                a=k+interval*sections+i
                b=k+interval*sections+(i+1)%sections
                self.faces.append((a+sections,b+sections,b,a))
                self.indices.append(slot)
        if cap:
            final=k+(len(rings)-1)*sections
            self.faces.append(tuple(reversed(range(final,final+sections))))
            self.indices.append(slot)

    def create(self, name, group, mats):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.points,[],self.faces)
        for material in mats:
            mesh.materials.append(material)
        for poly,index in zip(mesh.polygons,self.indices,strict=True):
            poly.material_index=index
            poly.use_smooth=bool(index==2 and len(poly.vertices)==4 and len(self.points)>64)
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        group.objects.link(obj)
        return obj


def hardware_material(name, color, metal, rough):
    m=bpy.data.materials.get(name)
    if m:
        return m
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1.)
    m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metal
    return m


def rim(mesh, center, size, z, band, thickness, slot):
    u,v=center
    x,y=size[0]/2.,size[1]/2.
    mesh.box(u-x,v-y,z,u+x,v-y+band,z+thickness,slot)
    mesh.box(u-x,v+y-band,z,u+x,v+y,z+thickness,slot)
    mesh.box(u-x,v-y+band,z,u-x+band,v+y-band,z+thickness,slot)
    mesh.box(u+x-band,v-y+band,z,u+x,v+y-band,z+thickness,slot)


def make_hardware(unit, group, mats):
    mesh=Mesh()
    u,v=unit.center
    w,h=unit.size
    z=unit.underside
    if unit.fixture_type=="disc":
        mesh.ring(u,v,z,((.090,.009),(.088,-.002),(.080,-.009),(.076,-.009)),0)
        mesh.ring(u,v,z,((.075,-.008),(.050,-.012),(.001,-.015)),2,cap=True)
        support_state="existing_soffit_disc"
    else:
        band=.015 if unit.fixture_type=="louver" else .011
        rim(mesh,unit.center,(w+.014,h+.014),z-.006,band,.012,0)
        # Discrete screw heads and rear keeper are embedded in the measured slab face.
        for sign in (-1.,1.):
            mesh.box(u+sign*w*.31-.009,v-.008,unit.body_top-.014,u+sign*w*.31+.009,v+.008,unit.body_top+.013,1)
        if unit.fixture_type=="louver":
            for x in (u-w/6.,u+w/6.):
                mesh.box(x-.004,v-h/2.+band,z-.006,x+.004,v+h/2.-band,z+.006,1)
            for j in (-2,-1,0,1,2):
                y=v+j*.095
                mesh.box(u-w/2.+band,y-.003,z-.006,u+w/2.-band,y+.003,z+.004,1)
        if not unit.old_center:
            mesh.box(u-w/2.,v-h/2.,z,u+w/2.,v+h/2.,unit.body_top,2)
        support_state="fixed_to_existing_slab"
    uid=f"496.LightingMount.{unit.uid}"
    obj=mesh.create(uid,group,mats)
    obj[TAG]=True
    obj["component_id"]=uid
    obj["part_id"]="SYSU-SC-DRAFT-PART-000272"
    obj["entity_id"]="SYSU-SC-DRAFT-BLDG-000272"
    obj["geometry_revision"]="SYSU-SC-DRAFT-GEOM-000272-R001"
    obj["room_id"]=unit.room
    obj["evidence_state"]=unit.evidence
    obj["mount_record"]=support_state
    return obj


def _patch_group(scene):
    return next((c for c in scene.collection.children if c.get(TAG)==PART),None)


def review(scene, code=PART):
    if str(code)!=PART:
        return {"code":str(code),"passed":True,"applicable":False}
    mode, pieces, units, contacts = plan(scene)
    states,_=vertex_plan(pieces,units)
    group=_patch_group(scene)
    expected={f"496.LightingMount.{u.uid}" for u in units}
    actual={o.get("component_id"):o for o in group.all_objects if o.get(TAG)} if group else {}
    present=set(actual)
    errors=[r for r in contacts if not r["passed"]]
    hardware=[]
    for u in units:
        obj=actual.get(f"496.LightingMount.{u.uid}")
        if not obj:
            continue
        corners=[local(obj.matrix_world @ v.co) for v in obj.data.vertices]
        footprint=[min(v.x for v in corners),max(v.x for v in corners),min(v.y for v in corners),max(v.y for v in corners)]
        top=max(v.z for v in corners)
        intended=u.underside+.009 if u.fixture_type=="disc" else u.body_top+.013
        if abs((footprint[0]+footprint[1])/2.-u.center[0])>.002 or abs((footprint[2]+footprint[3])/2.-u.center[1])>.002 or abs(top-intended)>.003:
            errors.append({"fixture":u.uid,"reason":"installed-base-displaced"})
        hardware.append({"fixture":u.uid,"actual_xy_extent_m":rounded(footprint),"actual_hardware_top_m":round(top,6)})
    return {"code":PART,"passed":not errors and present==expected and set(states.values())=={"mounted"},
            "mode":mode,"applied":bool(group),"mounts":len(present),"relocated_original_box_islands":len(states),
            "contacts":contacts,"hardware":hardware,"errors":errors,"present":sorted(present),"missing":sorted(expected-present),
            "rooms":sorted({u.room for u in units})}


def apply(scene, code=PART):
    if str(code)!=PART:
        return {"code":str(code),"passed":True,"applicable":False}
    _,pieces,units,contacts=plan(scene)
    problems=[r for r in contacts if not r["passed"]]
    if problems:
        raise ValueError(json.dumps(problems,ensure_ascii=False))
    _,moves=vertex_plan(pieces,units)
    group=_patch_group(scene)
    if not group:
        group=bpy.data.collections.new("R17.1 · 496 食堂灯具安装")
        group[TAG]=PART
        scene.collection.children.link(group)
        saved={name:{str(i):list(scene.objects[name].data.vertices[i].co) for i in items}
               for name,items in moves.items()}
        group["original_vertices_json"]=json.dumps(saved,separators=(",",":"))
        transform(scene,moves)
        mats=(hardware_material("496 · 消光浅灰灯框",(.58,.57,.54),.62,.34),
              hardware_material("496 · 灯具反射格片",(.70,.69,.65),.78,.28),
              hardware_material("496 · 乳白漫面",(.75,.75,.72),.02,.40))
        for unit in units:
            make_hardware(unit,group,mats)
    elif moves:
        raise ValueError("An installed 496 group exists but its original housings have not moved")
    return review(scene)


def restore(scene, code=PART):
    if str(code)!=PART:
        return {"code":str(code),"passed":True,"applicable":False}
    _,pieces,units,_=plan(scene)
    _,moves=vertex_plan(pieces,units,restore=True)
    group=_patch_group(scene)
    if group:
        before=json.loads(group.get("original_vertices_json","{}"))
        for name, items in before.items():
            known=moves.get(name,{})
            if set(map(int,items))!=set(known):
                raise ValueError(f"The reversible 496 vertex record no longer matches {name}")
            moves[name]={int(k):Vector(co) for k,co in items.items()}
        transform(scene,moves)
        for obj in list(group.objects):
            if obj.get(TAG):
                bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(group)
    elif moves:
        raise ValueError("The saved exact 496 undo record is missing")
    return {"code":PART,"passed":set(vertex_plan(pieces,units)[0].values())=={"original"}}

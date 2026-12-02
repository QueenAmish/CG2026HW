"""Local metre coordinates and the editable building mesh manifest."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
sys.path.insert(0, str(V02 / "格兰堂高精度白模"))
sys.path.insert(0, str(V02 / "M2-B3-B1"))
from model_mesh import cuboid, eased_box, ellipse, loft, prism, sphere, tube, turned

PLAN = json.loads((HERE / "空间方案.json").read_text(encoding="utf-8"))
Z = PLAN["vertical_preview_z_m"]
STAGE = Z["L1_stage"]
FRONT = Z["L1_front_stalls"]
L1 = Z["L1_foyer"]
L2 = Z["L2_foyer"]
BAL1 = Z["L2_first_row"]
BAL12 = Z["L2_last_row"]
TECH = 27.22
EXTERIOR_SOURCES = ("LQ-HZ69", "LQ-DETAIL26", "LQ-PROJECT")
ENTRY_SOURCES = ("LQ-HZ69", "LQ-NEWS24", "LQ-DETAIL26")
LIGHT_SOURCES = ("LQ-STAGE24", "LQ-BALC24", "LQ-FACILITY26")
STAIRS_SOURCES = ("LQ-SEAT18", "LQ-ROUTE18", "LQ-NEWS24")
SITE_SOURCES = ("LQ-PROJECT", "LQ-WESTROADS", "LQ-HZ69", "V01/校园显示地形")
PALETTE = {
    "wall": (.81, .807, .782), "fine": (.875, .867, .837), "stone": (.742, .744, .726),
    "reveal": (.687, .697, .681), "ground": (.695, .720, .676), "paver": (.787, .785, .750),
    "road": (.670, .680, .650), "roof": (.682, .707, .682), "canopy": (.839, .818, .778),
    "trim": (.867, .858, .829), "metal": (.595, .611, .596), "glass": (.719, .765, .754),
    "shadow": (.473, .490, .472), "ceiling": (.922, .914, .884), "lining": (.831, .798, .755),
    "lining_cut": (.774, .757, .720), "floor": (.824, .813, .776), "risers": (.731, .735, .698),
    "seat_shell": (.687, .699, .676), "seat_pad": (.817, .822, .794), "seat_metal": (.585, .602, .582),
    "upholstery": (.782, .786, .757), "stage": (.801, .768, .719), "curtain": (.680, .680, .651),
    "screen": (.897, .902, .874), "desk": (.752, .726, .692), "lamp": (.970, .965, .939),
    "porcelain": (.915, .900, .860), "equipment": (.644, .665, .645),
}


def read(name: str):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def write(name: str, data) -> None:
    (HERE / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def shifted(mesh, x=0., y=0., z=0., angle=0.):
    c, s = math.cos(angle), math.sin(angle)
    return {"vertices": [(x+a*c-b*s, y+a*s+b*c, z+d) for a,b,d in mesh["vertices"]],
            "faces": mesh["faces"]}


def add_box(put, material, x0, y0, x1, y1, z0, z1, radius=.015):
    if min(x1-x0, y1-y0, z1-z0) <= 1e-5:
        return
    shape = eased_box(x0,y0,x1,y1,z0,z1,min(radius,(x1-x0)*.26,(y1-y0)*.26,(z1-z0)*.26)) if radius else cuboid(x0,y0,x1,y1,z0,z1)
    put(material, shape)


def pieces(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type == "Polygon":
        yield geometry
    else:
        for child in getattr(geometry,"geoms",()):
            yield from pieces(child)


def combined(parts):
    vertices, faces, indexes, materials = [], [], [], []
    for material, mesh in parts:
        if not mesh["faces"]:
            continue
        if material not in materials:
            materials.append(material)
        offset, mat = len(vertices), materials.index(material)
        vertices.extend(mesh["vertices"])
        faces.extend(tuple(offset+i for i in face) for face in mesh["faces"])
        indexes.extend([mat] * len(mesh["faces"]))
    return dict(vertices=vertices, faces=faces, materials=materials, face_materials=indexes)


class Hall:
    def __init__(self):
        self.campus = read("campus_input.json")
        self.facts = read("取证计算.json")
        self.plan = read("空间方案.json")
        self.evidence = read("evidence.json")
        frame = self.facts["frame"]
        self.center, self.east, self.north = (np.array(frame[k]) for k in ("center_v01_xy_m", "u_world", "v_world"))
        self.footprint = Polygon(self.facts["comparison"]["preliminary_display_wall_local_uv"])
        self.source_ids = set(self.campus["frozen_source_ids"]) | {r["id"] for r in self.evidence["records"]}
        self.meshes = {}
        self.rooms = {}
        self.paths = []
        self.site_contacts = []
        self.control_points = []
        self.signs = []
        self.prototypes = {}
        self.instances = []
        self.transition_notes = []
        self.seat_checks = []
        self.doors = []
        self.stairs = []
        self.screen_checks = []
        self.site = {}
        self.z_at = None

    def xy(self, u, v):
        return self.center + u*self.east + v*self.north

    def world(self, xyz):
        x,y,z = xyz
        return [*map(float,self.xy(x,y)),float(z)]

    def local(self, xyz):
        d = np.asarray(xyz[:2]) - self.center
        return [float(d@self.east),float(d@self.north),float(xyz[2])]

    def component(self,id,role,sources,*,level="shell",state="inferred",room=None,walk=None,group="",extra=None):
        if id in self.meshes or not sources or not set(sources) <= self.source_ids:
            raise ValueError((id,sources))
        row = dict(id=id,role=role,sources=list(sources),level=level,state=state,
                   room=room,walk=walk,group=group,extra=extra or {},parts=[])
        self.meshes[id] = row
        if room and role in {"furniture","equipment","fixture","light","seat"}:
            self.rooms[room]["fixture_ids"].append(id)
        def append(material,mesh):
            if material not in PALETTE:
                raise ValueError(material)
            if mesh["faces"]:
                row["parts"].append((material,mesh))
        return append

    def room(self,id,name,level,use,bounds,sources,program_state):
        if id in self.rooms:
            raise ValueError(id)
        self.rooms[id] = dict(id=id,name=name,level=level,use=use,bounds_local_m=list(bounds),sources=list(sources),
                              state="inferred",program_state=program_state,fixture_ids=[])

    def fixture(self,room,tag,kind,at=(0.,0.,0.),angle=0.,*,role="furniture",walk="obstacle",state="inferred"):
        record=self.rooms[room]
        slot = self.component(room+"."+tag,role,record["sources"],level=record["level"],room=room,
                              walk=walk,group=kind,state=state,extra={"asset_type":kind})
        return lambda material,mesh: slot(material,shifted(mesh,*at,angle=angle))

    def instances_group(self,key,parts):
        if key in self.prototypes:
            raise ValueError(key)
        self.prototypes[key] = combined(parts)

    def instance(self,key,id,room,xyz,angle,*,extra=None,state="photo_estimated",role="seat"):
        record = self.rooms[room]
        row=dict(prototype=key,id=id,role=role,room=room,level=record["level"],group="seating" if role=="seat" else "meeting_furniture",
                 walk="obstacle",state=state,sources=record["sources"],xyz=list(xyz),angle=angle,extra=extra or {})
        self.instances.append(row)
        record["fixture_ids"].append(id)

    def path(self,id,level,points,reach=.195,**meta):
        if len(points)<2:
            raise ValueError(id)
        self.paths.append(dict(id=id,level=level,points=[self.world(p) for p in points],clearance_m=reach,**meta))

    def contact(self,id,point):
        self.site_contacts.append({"id":id,"xyz":self.world(point)})

    def anchor(self,id,index=0):
        part = self.meshes[id]["parts"][0][1]
        self.control_points.append({"component_id":id,"vertex_index":index,"expected_xyz":self.world(part["vertices"][index])})

    def sign(self,id,title,xyz,clock,height,sources,level="shell",room=None):
        self.signs.append(dict(id=id,text=title,local_xyz=list(xyz),angle_rad=clock,height_m=height,
                               sources=list(sources),level=level,room=room))


def axis_rect(axis,wall,s0,s1,lo,hi,depth):
    if axis == "x":
        return cuboid(wall-depth/2,s0,wall+depth/2,s1,lo,hi)
    return cuboid(s0,wall-depth/2,s1,wall+depth/2,lo,hi)


def face_strip(put,material,axis,wall,outline,thickness):
    for item in pieces(outline):
        if item.area > 1e-7:
            put(material,prism(item,wall-thickness/2,wall+thickness/2,axis="yz" if axis=="x" else "xz"))


def slope_slab(plan,surface,thickness):
    mesh=prism(plan,0.,1.)
    mesh["vertices"]=[(x,y,surface(x,y)-(thickness if z==0. else 0.)) for x,y,z in mesh["vertices"]]
    return mesh


def stair_strip(put,axis,start,end,across,z_start,z_end,count,material="stone",body_depth=.34,to_grade=False):
    if count < 1 or start == end or z_start == z_end:
        raise ValueError("stair endpoints or count")
    low=min(z_start,z_end)
    lo,hi=map(float,across)
    s=np.linspace(start,end,count+1)
    h=np.linspace(z_start,z_end,count+1)
    top=[max(h[i],h[i+1]) if z_end < z_start else min(h[i],h[i+1]) for i in range(count)]
    top=np.asarray(top)
    depth_start,depth_end=(low-body_depth,low-body_depth) if to_grade else (float(top[0])-body_depth,float(top[-1])-body_depth)
    profile=[(float(s[0]),depth_start),(float(s[-1]),depth_end)]
    for i in range(count-1,-1,-1):
        profile.extend(((float(s[i+1]),float(top[i])),(float(s[i]),float(top[i]))))
    # Profile lies in XZ for a run along X, or YZ for a run along Y.
    face_strip(put,material,"y" if axis=="x" else "x",(lo+hi)*.50,Polygon(profile),hi-lo)
    for i in range(count):
        leading=s[i+1] if z_end > z_start else s[i]
        a,b=sorted((leading,leading + (-1 if (end>start)==(z_end>z_start) else 1)*.027))
        if axis == "x":
            add_box(put,"trim",a,lo+.035,b,hi-.035,top[i]-.019,top[i]-.004,.003)
        else:
            add_box(put,"trim",lo+.035,a,hi-.035,b,top[i]-.019,top[i]-.004,.003)
    centers=[((float((s[i]+s[i+1])*.5),(lo+hi)*.5,float(top[i])) if axis=="x" else
              ((lo+hi)*.5,float((s[i]+s[i+1])*.5),float(top[i]))) for i in range(count)]
    return centers


def rail(put,points,height=.865):
    line=[(x,y,z+height) for x,y,z in points]
    put("metal",tube(line,.036,12))
    if len(points)>1:
        for x,y,z in points:
            put("metal",tube([(x,y,z),(x,y,z+height)],.023,9))
            put("stone",turned(x,y,((z,.054),(z+.024,.054),(z+.028,.040)),14))


def partition(hall,id,level,axis,pos,span,z,ceiling,doors,refs,*,outside=False,thickness=.18,group="partition"):
    s0,s1=span
    profile=box(s0,z,s1,ceiling)
    for center,width,height in doors:
        profile=profile.difference(box(center-width*.5,z-.05,center+width*.5,z+height))
    put=hall.component(id,"wall",refs,level=level,walk="obstacle",group=group)
    face_strip(put,"wall" if outside else "fine",axis,pos,profile,thickness)
    for index,(center,width,height) in enumerate(doors,1):
        left,right=center-width*.5,center+width*.5
        door=hall.component(f"{id}.door.{index:02}","door",refs,level=level,walk="obstacle",group=group)
        door("trim",axis_rect(axis,pos,left-.052,left+.045,z,z+height+.105,thickness+.08))
        door("trim",axis_rect(axis,pos,right-.045,right+.052,z,z+height+.105,thickness+.08))
        door("trim",axis_rect(axis,pos,left+.043,right-.043,z+height-.047,z+height+.104,thickness+.08))
        # Park the modeled door against the jamb, leaving an actual through opening.
        if axis=="x":
            add_box(door,"desk",pos+.05,left+.054,pos+min(width*.82,1.045),left+.10,z+.018,z+height-.055,.006)
            door("metal",tube([(pos+.79,left+.051,z+1.062),(pos+.95,left+.051,z+1.062)],.017,9))
        else:
            add_box(door,"desk",left+.053,pos+.05,left+.10,pos+min(width*.82,1.045),z+.018,z+height-.055,.006)
            door("metal",tube([(left+.05,pos+.79,z+1.062),(left+.05,pos+.95,z+1.062)],.017,9))
        hall.doors.append({"component_id":f"{id}.door.{index:02}","local_axis":axis,"wall":pos,"center":center,
                           "width":width,"height":height,"z":z})

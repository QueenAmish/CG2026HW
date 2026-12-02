"""Georeferenced white-model primitives, annotations and acceptance interfaces."""

import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
sys.path.insert(0,str(V02/"格兰堂高精度白模"))
sys.path.insert(0,str(V02/"M2-B3-B1"))
from model_mesh import cuboid, eased_box, ellipse, elliptical_arch, loft, prism, relief_bricks, ring_segment, sphere, tube, turned

XW,YS,XE,YN=-17.65,-15.82,17.75,-1.02
PORCH_X=1.85
PORCH_TIP=5.92
ANNEX=(-20.15,-15.78,XW,-1.03)
WALL=box(XW,YS,XE,YN)
FOOTPRINT=WALL.union(box(*ANNEX))
ROOF=(-18.66,-16.84,18.66,0.)
FLOORS={"B1":10.43,"L1":13.12,"L2":16.83,"L3":20.20,"L4":23.54}
EAVE,RIDGE=26.73,31.43
ANNEX_ROOF=16.54
WALL_THICKNESS=.398
SLAB=.218
ENTRY_Z=12.57
OUTSIDE_TOE_Z=12.43
ENTRY_HALF=1.109
STEP_BEGIN=-2.63
STEP_END=-3.86
RAMP_IN=-4.57
STAIR=(-2.70,-11.74,2.70,-5.22)
CENTRAL_AISLE_Y=-4.63
SIDE_AISLE_Y=-8.61
N_ROOM_BOUNDARY=-7.68
S_ROOM_BOUNDARY=-9.56
VOID_LEVELS=("L1","L2","L3","L4")
BUST_LOCAL=(5.38,-3.09,FLOORS["L1"])

COLORS={
 "brick":(.76,.729,.688),"brick_edge":(.836,.804,.745),"stone":(.808,.792,.748),
 "granite":(.715,.694,.653),"stone_light":(.881,.855,.800),"metal":(.521,.545,.514),
 "glass":(.695,.746,.717),"frost":(.596,.638,.599),"roof_tile":(.731,.732,.675),
 "ridge":(.741,.755,.699),"mortar":(.838,.830,.786),"ground":(.767,.771,.681),
 "paving":(.821,.802,.749),"joint":(.749,.725,.669),"plaster":(.900,.878,.834),
 "inner_floor":(.784,.772,.717),"ceiling":(.903,.899,.855),"frame":(.602,.598,.561),
 "timber":(.808,.769,.708),"soft":(.796,.780,.732),"textile":(.937,.915,.859),
 "chair":(.744,.731,.681),"porcelain":(.914,.896,.847),"rest_panel":(.840,.819,.766),
 "equip":(.699,.718,.681),"inset":(.577,.596,.559),"shelf":(.800,.776,.712),
 "letter":(.545,.546,.495),"portrait":(.783,.759,.713),"portrait_dark":(.675,.670,.627),
 "trim":(.868,.850,.795),"vent":(.573,.585,.531)
}


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def dump(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def polygons(shape):
    if shape.geom_type in {"Polygon","MultiPolygon"}:
        return shape
    return unary_union([r for r in getattr(shape,"geoms",()) if r.geom_type in {"Polygon","MultiPolygon"} and r.area>1e-10])


def transformed(mesh,point=(0,0,0),angle=0.,reflection=False):
    a,b,c=point
    cs,sn=math.cos(angle),math.sin(angle)
    raw=[((-x if reflection else x),y,z) for x,y,z in mesh["vertices"]]
    return {"vertices":[(a+x*cs-y*sn,b+x*sn+y*cs,c+z) for x,y,z in raw],
            "faces":[q[::-1] for q in mesh["faces"]] if reflection else mesh["faces"]}


class SceneData:
    def __init__(self):
        self.campus=read("campus_input.json")
        self.evidence=read("evidence.json")
        self.references={r["id"] for r in self.evidence["records"]}|set(self.campus["frozen_source_ids"])
        a=self.evidence["geometry_basis"]
        self.origin=np.array(a["origin_xy"])
        self.east=np.array(a["u_east"])
        self.north=np.array(a["v_north"])
        self.meshes={}
        self.rooms={}
        self.paths=[]
        self.anchors=[]
        self.contacts=[]
        self.thresholds=[]
        self.landmarks=[]
        self.signs=[]
        self.roof_ports=[]

    def world(self,xyz):
        x,y,z=xyz
        q=self.origin+x*self.east+y*self.north
        return [float(q[0]),float(q[1]),float(z)]

    def local(self,xyz):
        delta=np.array(xyz[:2])-self.origin
        return [float(delta@self.east),float(delta@self.north),float(xyz[2])]

    def add(self,key,mat,mesh,role,refs,*,level="shell",state="inferred",room=None,
            walk=None,smooth=False,extras=None):
        if not mesh["faces"]:
            return
        if mat not in COLORS or not refs or not set(refs)<=self.references:
            raise ValueError((key,mat,refs))
        row=self.meshes.setdefault(key,{"id":key,"material":mat,"role":role,"sources":list(refs),"level":level,
            "state":state,"room":room,"walk":walk,"smooth":smooth,"extras":extras or {},"vertices":[],"faces":[]})
        if (row["material"],row["role"],row["room"])!=(mat,role,room):
            raise ValueError(key)
        start=len(row["vertices"])
        row["vertices"].extend(mesh["vertices"])
        row["faces"].extend(tuple(i+start for i in f) for f in mesh["faces"])
        row["smooth"]|=smooth

    def group(self,key,role,refs,**options):
        def piece(mat,shape,smooth=False):
            self.add(key+"."+mat,mat,shape,role,refs,smooth=smooth,**options)
        return piece

    def room(self,key,level,name,use,bounds,refs,state="inferred"):
        if key in self.rooms:
            raise ValueError(key)
        row={"id":key,"name":name,"level":level,"use":use,"state":state,"layout_state":"inferred",
             "local_bounds_m":list(bounds),"sources":list(refs),"fixture_ids":[]}
        self.rooms[key]=row
        return row

    def fixture(self,room,key,category,*,kind="furniture",state="inferred",walk="obstacle",point=(0,0,0),
                angle=0.,reflection=False,**extra):
        record=self.rooms[room]
        id=f"{room}.{key}"
        details={"fixture_id":id,"asset_type":category,**extra}
        def piece(mat,mesh,smooth=False):
            component=f"{id}.{mat}"
            geometry=transformed(mesh,point,angle,reflection)
            self.add(component,mat,geometry,kind,record["sources"],level=record["level"],state=state,room=room,
                     walk=walk,smooth=smooth,extras=details)
            if component in self.meshes and component not in record["fixture_ids"]:
                record["fixture_ids"].append(component)
        return piece

    def path(self,key,level,points,clearance=.18,**other):
        self.paths.append({"id":key,"level":level,"points":[self.world(a) for a in points],
                           "clearance_m":clearance,**other})

    def anchor(self,id,i):
        self.anchors.append({"component_id":id,"vertex_index":i,"expected_xyz":self.world(self.meshes[id]["vertices"][i])})

    def contact(self,key,point):
        self.contacts.append({"id":key,"xyz":self.world(point)})

    def sign(self,key,text,xyz,angle,height,refs,level="shell",room=None):
        self.signs.append({"id":key,"text":text,"local_xyz":list(xyz),"angle_rad":angle,"font_height_m":height,
                           "sources":list(refs),"level":level,"room":room})

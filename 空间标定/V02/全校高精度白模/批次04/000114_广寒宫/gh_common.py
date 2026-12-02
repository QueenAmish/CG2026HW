"""Guanghan Hall's approved local design, mesh batches and recorded survey references."""

import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box, Polygon
from shapely.ops import unary_union

HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
sys.path.insert(0,str(V02/"格兰堂高精度白模"))
sys.path.insert(0,str(V02/"M2-B3-B1"))
from model_mesh import cuboid, eased_box, ellipse, elliptical_arch, loft, prism, relief_bricks, ring_segment, sphere, tube, turned

SPEC=json.loads((HERE/"空间方案.json").read_text(encoding="utf-8"))
H=SPEC["horizontal_candidate_m"]
Z=SPEC["vertical_candidate_m"]
LEVELS={key:Z[key] for key in ("B1","L1","L2","L3","A1")}
BODY=box(*H["body_wall_bounds"])
TOP=box(*H["upper_wall_bounds"])
LOW_EAVE=tuple(H["lower_eave_bounds"])
HIGH_EAVE=tuple(H["upper_eave_bounds"])
TERRACE=box(*H["north_terrace_bounds"])
NORTH_STAIR=tuple(H["north_stair_bounds"])
WEST_PORCH=box(*H["west_porch_bounds"])
EAST_PORCH=box(*H["east_porch_bounds"])
BASEMENT=BODY.union(TERRACE).union(WEST_PORCH).union(EAST_PORCH)
XW,YS,XE,YN=BODY.bounds
STAIR_BOX=(-2.22,-6.50,2.23,-1.18)
LANES=(-1.20,1.20)
MAIN_STAIR_HALF=4.29
SLAB=.205
MASONRY=.373
NORTH_REFS=("GH-N23","GH-1936-OPEN","GH-1936-YALE","GH-FILM26")
SIDES_REFS=("GH-1930S","GH-W-ARCH","GH-HOSPITAL","GH-CIV")
DORM_REFS=("GH-FEE-26","GH-MEMOIR","GH-CIV")
ROOF_REFS=("GH-1930S","GH-W-ARCH","GH-FILM-DETAIL","GH-N23")
SITE_REFS=("GH-SITE","GH-GIS","GH-N23","V01/校园显示地形")

COLORS={
 "mortar":(.76,.75,.713),"brick":(.808,.794,.752),"brick_edge":(.854,.829,.782),
 "granite":(.677,.673,.635),"stone":(.851,.832,.788),"stone_light":(.903,.880,.835),
 "stone_shadow":(.732,.719,.675),"metal":(.520,.541,.519),"glass":(.698,.737,.726),
 "frame":(.613,.608,.568),"dark":(.476,.492,.463),"roof":(.656,.696,.672),
 "crest":(.701,.733,.696),"beam":(.755,.753,.713),"panel":(.842,.830,.792),
 "ground":(.716,.741,.664),"path":(.788,.781,.736),"indoor":(.780,.773,.728),
 "plaster":(.877,.862,.827),"ceiling":(.905,.893,.862),"trim":(.860,.843,.805),
 "timber":(.784,.748,.694),"shelf":(.818,.795,.751),"fabric":(.916,.898,.848),
 "soft":(.791,.778,.728),"equipment":(.690,.715,.686),"porcelain":(.905,.892,.852)
}


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def dump(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def polygons(g):
    if g.geom_type in {"Polygon","MultiPolygon"}:
        return g
    return unary_union([p for p in getattr(g,"geoms",[]) if p.geom_type in {"Polygon","MultiPolygon"} and p.area>1e-9])


def transformed(mesh,origin=(0.,0.,0.),angle=0.,reflect_y=False,scale=(1.,1.,1.)):
    dx,dy,dz=origin
    c,s=math.cos(angle),math.sin(angle)
    u,v,w=scale
    if reflect_y:
        v=-v
    coords=[(dx+x*u*c-y*v*s,dy+x*u*s+y*v*c,dz+z*w) for x,y,z in mesh["vertices"]]
    faces=[tuple(reversed(f)) for f in mesh["faces"]] if u*v*w<0. else mesh["faces"]
    return {"vertices":coords,"faces":faces}


def ring_on_axis(x,y,z,rx,rz,count=36,angle=0.):
    return [(x+rx*math.cos(t)*math.cos(angle),y+rx*math.cos(t)*math.sin(angle),z+rz*math.sin(t))
            for t in np.linspace(0.,math.tau,count+1)]


class Hall:
    def __init__(self):
        self.campus=read("campus_input.json")
        self.evidence=read("evidence.json")
        self.valid_sources={r["id"] for r in self.evidence["records"]}|set(self.campus["frozen_source_ids"])
        basis=self.evidence["geometry_basis"]
        self.origin=np.array(basis["origin_xy"])
        self.east=np.array(basis["u_east"])
        self.north=np.array(basis["v_north"])
        self.meshes={}
        self.rooms={}
        self.paths=[]
        self.controls=[]
        self.site=[]
        self.thresholds=[]
        self.signs=[]
        self.ornament_slots=[]
        self.level_openings=[]
        self.stair_flights=[]

    def world(self,xyz):
        x,y,z=xyz
        w=self.origin+x*self.east+y*self.north
        return [float(w[0]),float(w[1]),float(z)]

    def local(self,xyz):
        delta=np.array(xyz[:2])-self.origin
        return [float(delta@self.east),float(delta@self.north),float(xyz[2])]

    def add(self,id,material,mesh,role,refs,*,level="shell",state="inferred",room=None,walk=None,smooth=False,extra=None):
        if not mesh["faces"]:
            return
        if material not in COLORS or not refs or not set(refs)<=self.valid_sources:
            raise ValueError((id,material,refs))
        row=self.meshes.setdefault(id,{"id":id,"material":material,"role":role,"sources":list(refs),"level":level,
                "state":state,"room":room,"walk":walk,"smooth":smooth,"extra":extra or {},"vertices":[],"faces":[]})
        if (row["material"],row["role"],row["state"],row["room"],row["walk"])!=(material,role,state,room,walk):
            raise ValueError("Inconsistent component "+id)
        n=len(row["vertices"])
        row["vertices"].extend(mesh["vertices"])
        row["faces"].extend(tuple(i+n for i in face) for face in mesh["faces"])
        row["smooth"]|=smooth

    def group(self,id,role,refs,**options):
        def add(material,mesh,smooth=False):
            self.add(id+"."+material,material,mesh,role,refs,smooth=smooth,**options)
        return add

    def room(self,id,level,name,use,bounds,refs,state="inferred",**extra):
        if id in self.rooms:
            raise ValueError(id)
        self.rooms[id]={"id":id,"level":level,"name":name,"use":use,"state":state,
                        "bounds_local_m":list(bounds),"sources":list(refs),"fixture_ids":[],**extra}
        return self.rooms[id]

    def fixture(self,room,tag,category,*,role="furniture",walk="obstacle",at=(0.,0.,0.),
                angle=0.,reflect_y=False,state="inferred",**extra):
        record=self.rooms[room]
        prefix=room+"."+tag
        def add(material,mesh,smooth=False):
            id=prefix+"."+material
            self.add(id,material,transformed(mesh,at,angle,reflect_y),role,record["sources"],level=record["level"],
                     state=state,room=room,walk=walk,smooth=smooth,extra={"fixture_id":prefix,"asset_type":category,**extra})
            if id in self.meshes and id not in record["fixture_ids"]:
                record["fixture_ids"].append(id)
        return add

    def path(self,id,level,points,reach=.185,**meta):
        self.paths.append({"id":id,"level":level,"points":[self.world(p) for p in points],"clearance_m":reach,**meta})

    def control(self,id,index):
        vertex=self.meshes[id]["vertices"][index]
        self.controls.append({"component_id":id,"vertex_index":index,"expected_xyz":self.world(vertex)})

    def contact(self,id,point):
        self.site.append({"id":id,"xyz":self.world(point)})

    def sign(self,id,title,point,angle,height,refs,level="shell",room=None):
        self.signs.append({"id":id,"text":title,"local_xyz":list(point),"angle_rad":angle,"height_m":height,
                           "sources":list(refs),"level":level,"room":room})

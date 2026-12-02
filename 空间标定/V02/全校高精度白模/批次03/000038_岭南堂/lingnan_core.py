"""V01 coordinates and the shared contract for Lingnan Hall's editable white model."""

import gzip
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon, box, shape

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
sys.path[:0] = [str(V02 / "格兰堂高精度白模"), str(V02 / "M2-B3-B1")]
from model_mesh import cuboid, eased_box, loft, prism, sphere, tube, turned
from terrain_surface import HeightField, mesh_on_ground


FLOORS = {"L1": 12.235, "L2": 16.095, "L3": 19.935}
UPPER_FLAT = 23.715
CROWN_Z = 25.185
SIDE = 14.35
PORTAL_HALF = 2.38
ATRIUM_RADIUS = 4.85
NORTH = ("LN-FUND", "LN-NORTH", "LN-FACADE24", "LN-NORTHDETAIL")
COURT = ("LN-FUND", "LN-ROOF", "LN-FOYER17")
CAPACITY = ("LN-CAP26", "LN-CONF26")
HALL = ("LN-CAP26", "LN-HALL23", "LN-HALL26")
GROUND = ("V01/校园显示地形", "LN-FUND", "LN-ROOF")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def disk(radius, x=0, y=0, precision=80):
    return Point(x, y).buffer(radius, quad_segs=precision)


def frontage(x):
    if abs(x) >= 4.65:
        return SIDE
    return SIDE + .66*(1-(x/4.65)**2)


def rectangle(add, code, bounds, bottom, top, bevel=0.0):
    a,b,c,d=bounds
    form=eased_box(a,b,c,d,bottom,top,bevel) if bevel else cuboid(a,b,c,d,bottom,top)
    return add(code,form,False)


def local_prism(f, lower, upper, axis="xy", offset=0.0, facing=1):
    return prism(f, lower, upper, axis, offset, facing)


class Hall:
    def __init__(self):
        self.input=load(HERE/"campus_input.json")
        self.source=shape(self.input["frozen_plan"])
        self.origin=np.asarray(self.source.centroid.coords[0])
        outline=np.asarray(self.source.exterior.coords)
        east=outline[2]-outline[0]
        east/=np.linalg.norm(east)
        self.matrix=np.column_stack((east,[-east[1],east[0]]))
        self.foot=self.input["geometry_revision"]
        points=np.sort(np.concatenate((np.linspace(-4.65,4.65,80),[-SIDE,SIDE])))
        self.plan=Polygon([(x,-frontage(x)) for x in points]+[(x,frontage(x)) for x in points[::-1]])
        with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            t=json.load(f)
        self.terrain_bounds=t["bounds_xy_m"]
        self.terrain_raw=t
        vertices=np.asarray(t["vertices"])
        local_vertices=np.column_stack((self.local(vertices[:,:2]),vertices[:,2]))
        self.field=HeightField(local_vertices,[],t["faces"],{})
        self.rows={}
        self.views={}
        self.rooms=[]
        self.paths=[]
        self.control=[]
        self.site_contacts=[]
        self.inventory={}
        self.roof_spec={}
        self.site={}

    def local(self, xy):
        return (np.asarray(xy)-self.origin) @ self.matrix

    def apply(self, x,y,z):
        u,v=self.origin+self.matrix@(x,y)
        return [float(u),float(v),float(z)]

    def xy_polygon(self,f):
        return Polygon([self.apply(x,y,0)[:2] for x,y in f.exterior.coords],
                       [[self.apply(x,y,0)[:2] for x,y in hole.coords] for hole in f.interiors])

    def group(self, prefix, role, sources, *, state="inferred", walk=None, level=None, room=None):
        def add(surface, mesh, shade=False):
            key=f"{prefix}/{surface}"
            row=self.rows.setdefault(key,{"id":key,"role":role,"sources":list(sources),"state":state,
                                         "walk":walk,"level":level,"room":room,"material":surface,
                                         "vertices":[],"faces":[],"smooth":shade})
            offset=len(row["vertices"])
            row["vertices"].extend(self.apply(*p) for p in mesh["vertices"])
            row["faces"].extend([i+offset for i in face] for face in mesh["faces"])
            return key
        return add

    def anchors(self, key, indices):
        for i in indices:
            self.control.append({"component_id":key,"vertex_index":i,
                                 "expected_xyz":self.rows[key]["vertices"][i]})

    def room(self, key,level,title,use,state="inferred"):
        fixtures=sorted(code for code,r in self.rows.items() if r["room"]==key)
        self.rooms.append({"id":key,"level":level,"name":title,"use":use,"state":state,"fixture_ids":fixtures})

    def path(self,key,floor,coords,half=.245):
        self.paths.append({"id":key,"level":floor,"clearance_m":half,
                           "points":[self.apply(*p) for p in coords]})

    def contact(self,key,x,y,z):
        self.site_contacts.append({"id":key,"xyz":self.apply(x,y,z)})

    def label(self,prefix,words,point,size,facing,sources,level=None):
        directions={"E":self.matrix[:,1],"W":-self.matrix[:,1],
                    "N":-self.matrix[:,0],"S":self.matrix[:,0]}
        key=prefix+"/letter"
        self.rows[key]={"id":key,"role":"sign","sources":list(sources),"state":"documented","walk":None,
                        "level":level,"room":None,"material":"letter","text":words,
                        "size":size,"xyz":self.apply(*point),"right":directions[facing].tolist()}

    def camera(self,name,eye,target,scale=None,*,lens=29,technical=False,level=None,cut=None,res=(1380,920)):
        self.views[name]={"eye":self.apply(*eye),"target":self.apply(*target),"scale":scale,"lens":lens,
                          "technical":technical,"level":level,"cut":cut,"pixels":res}

"""Meter-based architectural frame of the 260 block, tied to the frozen source."""

import gzip
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box, shape
from shapely.ops import unary_union

HERE=Path(__file__).resolve().parent
PROGRAM=HERE.parents[1]
sys.path.insert(0,str(PROGRAM/"批次03/000038_岭南堂"))
from lingnan_core import Hall, HeightField, load, mesh_on_ground, rectangle, save
from model_mesh import cuboid, eased_box, loft, prism, sphere, tube, turned

W,E,N,S,SW,KNEE=-29.94,29.94,6.261,-6.245,-13.44,-21.80
ENTRY=-15.22
FLOORS={"L1":16.86,"L2":20.26,"L3":23.22}
ROOF=26.16
PLAN=unary_union([box(W,S,E,N),box(W,SW,KNEE,S)])
ENTRY_STONE=(-21.68,-8.01)
FOYER=(-21.52,-8.46)
AXES={"west":(-27.04,-22.91),"main":(-7.74,-3.54)}
FRONT=-2.16
TURN=-5.01
BACK=-6.22
HALL_X=(-2.88,29.54)
CAPACITIES={"LECTURE":210,"111":50,"112":30,"117":60,"L3-CONFERENCE":60}
PHOTOS=("XW-ENT25","XW-ENT24","XW-ENT17")
FORM=("SYSU-SC-DRAFT-GEOM-000122-R001","XW-CAD","XW-ESRI")
LAND=("V01/校园显示地形","XW-CAD","XW-ENT25","XW-ESRI")
ACADEMIC=("XW-CAP","XW-CAP3","XW-203","XW-INNER","XW-LIT")


class AcademicHall(Hall):
    def __init__(self):
        self.input=load(HERE/"campus_input.json")
        self.source=shape(self.input["frozen_plan"])
        points=np.asarray(self.source.exterior.coords)[:-1]
        a=points[0]-points[1]
        a/=np.linalg.norm(a)
        b=np.array((-a[1],a[0]))
        self.matrix=np.column_stack([a,b])
        self.origin=(points[0]+points[1])*.5-b*N
        self.foot=self.input["geometry_revision"]
        self.plan=PLAN
        with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            self.terrain_raw=json.load(f)
        self.terrain_bounds=self.terrain_raw["bounds_xy_m"]
        values=np.asarray(self.terrain_raw["vertices"])
        vs=np.column_stack((self.local(values[:,:2]),values[:,2]))
        self.field=HeightField(vs,[],self.terrain_raw["faces"],{})
        self.rows,self.views={},{}
        self.rooms,self.paths,self.control,self.site_contacts=[],[],[],[]
        self.inventory,self.site,self.roof_spec={},{},{}

    def ground(self,x,y):
        return self.field.z_mapping((x,y))[0]

    def label(self,*args,state="documented",**kwargs):
        super().label(*args,**kwargs)
        self.rows[args[0]+"/letter"]["state"]=state


def transformed(add,t):
    def apply(name,g,smooth=False):
        return add(name,{"vertices":[t(*p) for p in g["vertices"]],"faces":g["faces"]},smooth)
    return apply


def flat_skin(builder,shape,z0,z1,axis="xy",offset=0.,facing=1,material="stone"):
    return builder(material,prism(shape,z0,z1,axis,offset,facing))


def across(add, material, a,b,t=.06,sides=14):
    return add(material,tube([a,b],t,sides),True)


def angled_surface(plan,grade):
    """Emit the same grade at every corner of a triangulated slope or landing."""
    base=prism(plan,0,.14)
    base["vertices"]=[(x,y,grade(x,y)+z-.14) for x,y,z in base["vertices"]]
    return base

"""Metric geometry and source bindings for building 486."""

import gzip
import json
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import Polygon, box, shape

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"批次03/000038_岭南堂"))
from lingnan_core import Hall, HeightField, load, save, mesh_on_ground, rectangle
from model_mesh import cuboid, eased_box, loft, prism, sphere, tube, turned


FLOORS = {"B1": 13.46, "L1": 15.91, "L2": 19.83, "L3": 23.60}
WALL_X, WALL_Y, WALL = 17.60, 7.80, .355
EAVE, RIDGE, LO_EAVE = 27.54, 30.95, 19.66
ROOF_X, ROOF_Y, RIDGE_X = 18.60, 8.80, 14.67
HISTORY = ("ZB-HISTORY","ZB-AERIAL","ZB-REPAIR")
PHOTO = ("ZB-HISTORY","ZB-PHOTO-CORNER","ZB-PHOTO-PLAQUE")
ROOMS = ("ZB-ROOMS24","ZB-ROOM305","ZB-ROOM302")
GROUND = ("V01/校园显示地形","ZB-PHOTO-CORNER","ZB-ROAD")
ENTRY_X = 14.52
OUTER_ENTRY = -9.62
FOOT_Y = -11.39
STAIR_START, STAIR_END = .48, 4.22
SHAFT_Y_END = 5.43
STAIRS = {"W":(-15.80,-12.26),"E":(11.40,14.94)}


class ChangHall(Hall):
    def __init__(self):
        self.input=load(HERE/"campus_input.json")
        self.source=shape(self.input["frozen_plan"])
        self.origin=np.asarray(self.source.centroid.coords[0])
        points=np.asarray(self.source.exterior.coords)
        long_axis=points[1]-points[0]
        long_axis/=np.linalg.norm(long_axis)
        self.matrix=np.column_stack((long_axis,[-long_axis[1],long_axis[0]]))
        self.foot=self.input["geometry_revision"]
        self.plan=box(-WALL_X,-WALL_Y,WALL_X,WALL_Y)
        with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as handle:
            terrain=json.load(handle)
        nodes=np.asarray(terrain["vertices"])
        self.field=HeightField(np.column_stack((self.local(nodes[:,:2]),nodes[:,2])),[],terrain["faces"],{})
        self.terrain_bounds=terrain["bounds_xy_m"]
        self.rows={}
        self.views={}
        self.rooms=[]
        self.paths=[]
        self.control=[]
        self.site_contacts=[]
        self.inventory={}
        self.roof_spec={}
        self.site={}


def opening(center, width, sill, head, rise=0.):
    if rise==0:
        return box(center-width*.5,sill,center+width*.5,head)
    spring=head-rise
    arc=[(center+width*.5*np.cos(t),spring+rise*np.sin(t)) for t in np.linspace(0,np.pi,37)]
    return Polygon([(center-width*.5,sill),(center+width*.5,sill),*arc])


def plane_prism(region, normal, face, a, b):
    return prism(region,min(a,b),max(a,b),normal,face)


def beam(add, material, start, end, breadth, height):
    p=np.asarray(start,dtype=float)
    q=np.asarray(end,dtype=float)
    vector=q-p
    normal=np.cross(vector,[0.,0.,1.])
    if np.linalg.norm(normal)<1e-6:
        normal=np.array([1.,0.,0.])
    normal/=np.linalg.norm(normal)
    upright=np.cross(normal,vector)
    upright/=np.linalg.norm(upright)
    w,d=normal*breadth*.5,upright*height*.5
    corners=(-w-d,-w+d,w+d,w-d)
    add(material,loft([[list(origin+delta) for delta in corners] for origin in (p,q)]))

"""474 coordinate frame and independent architecture conventions."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from shapely.affinity import affine_transform
from shapely.geometry import Polygon, box, shape

HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
OLDER=HERE.parents[1]/"批次05/000135_梁銶琚堂"
sys.path.insert(0,str(OLDER))
from lq_common import (PALETTE, Hall as EditableHall, add_box, axis_rect, combined, cuboid, eased_box, ellipse, face_strip,
                       loft, partition, pieces, prism, rail, shifted, slope_slab, sphere, stair_strip, tube, turned)

PLAN=json.loads((HERE/"空间方案.json").read_text("utf-8"))
Z=PLAN["vertical_preview_z_m"]
LEVELS={k:Z[k] for k in ("L1","L2","L3","L4","L5","L6","L7")}
L1=LEVELS["L1"]
TOP=Z["roof_east_parapet_candidate"]
EAST_WALL=25.1168
NORTH_WALL=32.47018
SOUTH_WALL=-28.545
COURT_WALL=7.73
PORTAL_END=29.78
PORTAL_LO,PORTAL_HI=-7.62,11.62
PORTAL_CENTRE=1.98
N_DOOR_U=-5.38
S_DOOR_U=1.26
TERRAIN_LIMITS=(-49.2,-44.1,49.1,48.3)
ATRIUM=box(19.50,-1.50,24.72,5.46)
L7_TERRACE=box(24.03,-20.15,29.,22.8)
STRUCTURE_REFS=("ZS-R001","ZS-ROADS24","ZS-ORTHO25")
FRONT_REFS=("ZS-FRONT23","ZS-NOV26","ZS-VR21","ZS-DRONE-CURRENT")
SIDE_REFS=("ZS-L1-CAD21","ZS-ROADS24","ZS-ORTHO25","ZS-VR-NW")
ROOF_REFS=("ZS-ORTHO25","ZS-DRONE-CURRENT","ZS-VR-NW")
CROSS_REFS=("ZS-L1-CAD21","ZS-STAIR25","ZS-R001")
SOCIAL_REFS=("ZS-USC21","ZS-USC25")


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def write(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


class Hall(EditableHall):
    def __init__(self):
        self.campus=read("campus_input.json")
        self.facts=read("取证计算.json")
        self.plan=PLAN
        self.evidence=read("evidence.json")
        basis=self.facts["world_frame"]
        self.center,self.east,self.north=(np.asarray(basis[p]) for p in ("center_v01","unit_u","unit_v"))
        self.plan_world=shape(self.campus["frozen_plan"])
        self.footprint=affine_transform(self.plan_world,[*self.east,*self.north,-self.east@self.center,-self.north@self.center])
        self.source_ids=set(self.campus["frozen_source_ids"])|{x["id"] for x in self.evidence["records"]}
        self.meshes={}
        self.rooms={}
        self.paths=[]
        self.site_contacts=[]
        self.control_points=[]
        self.signs=[]
        self.prototypes={}
        self.instances=[]
        self.transition_notes=[]
        self.stairs=[]
        self.doors=[]
        self.site={}
        self.entry_routes={}
        self.z_at=None

    def interior_component(self,id,role,level,**opts):
        row=next(r for r in PLAN["floors"] if r["level"]==level)
        return self.component(id,role,tuple(row["evidence_ids"]),level=level,**opts)


def floor_top(level):
    n=int(level[1:])
    return LEVELS[f"L{n+1}"] if n<7 else TOP


def projected_wall(put,material,surface,p0,p1,inset0,inset1,direction):
    """Extrude a vertical wall section along the actual frozen boundary segment."""
    d0=np.array(p0);s=np.asarray(p1)-d0
    s/=np.linalg.norm(s)
    n=np.asarray(direction)
    for poly in pieces(surface):
        if poly.area<1e-7:
            continue
        m=prism(poly,inset0,inset1,axis="xz")
        mapped=[]
        for stride,depth,z in m["vertices"]:
            xy=d0+s*stride+n*depth
            mapped.append((float(xy[0]),float(xy[1]),z))
        if s[0]*n[1]-s[1]*n[0]<0.:
            m["faces"]=[tuple(reversed(f)) for f in m["faces"]]
        m["vertices"]=mapped
        put(material,m)

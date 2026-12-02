"""Evidence-backed display dimensions for Java Hall, in a centred building frame."""

import json
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

from kit import Registry

ROOT=Path(__file__).resolve().parent
E=json.loads((ROOT/"evidence.json").read_text(encoding="utf-8"))
C=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8"))
PREVIEW=E["independent_display_candidate"]
REF=E["geometry_basis"]
U=np.asarray(REF["x_hat_eastward_longitudinal"])
V=np.asarray(REF["y_hat_northward"])
Y0=-8.205
O=np.asarray(REF["north_edge_midpoint_world_xy_m"])+Y0*V
Z=PREVIEW["level_display_z_m"]
L1,L2,L3,L4=Z.values()
A,B=np.asarray(PREVIEW["proposed_wall_w_d_m"])*.5
BODY=box(-A,-B,A,B)
UPPER=Polygon([(x,v-Y0) for x,v in PREVIEW["upper_usable_outline_local_m"]])
TOP_BODY=box(-18.87,-6.76,18.87,6.76)
ROOF=Polygon([(x,v-Y0) for x,v in PREVIEW["eave_bounds_outline_local_m"]])
EAVE=PREVIEW["upper_eave_display_z_m"]
RIDGE=PREVIEW["working_roof_peak_display_z_m"]
CANOPY=PREVIEW["lower_tiled_canopy_display_z_m"]
TIN="V01/校园显示地形"
GIS="SRC/osm_v01/way/301184028"
STAIRS=(-10.50,10.50)
TOE=1.58-Y0
RUN=.34
GATE_HALF=1.22
PLINTH_BOTTOM=14.61
NORTH_KEYS=("JH-02","JH-04","JH-05","JH-07","JH-21")
OTHER_WALL=("JH-02","JH-06","JH-09","JH-12")


def warp(p):
    a=np.asarray(p)-O
    return np.stack([a@U,a@V],axis=-1)


def registry():
    return Registry(O,U,V)


def gate(x,stairs,base):
    return {"x":x,"treads":stairs,"toe_z":base,"landing":TOE-RUN*stairs,
            "rise":(L1-base)/stairs,"name":"west" if x<0 else "east"}


GATES=tuple(gate(v["axis_local_xy_m"][0],v["stair_count_preview"],v["toe_display_z_m"])
            for v in PREVIEW["north_portals"])
LANDINGS=[box(k["x"]-GATE_HALF,B-.021,k["x"]+GATE_HALF,k["landing"]) for k in GATES]

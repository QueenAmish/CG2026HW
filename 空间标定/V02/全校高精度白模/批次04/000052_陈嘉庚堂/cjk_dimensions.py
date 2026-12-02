"""Evidence-anchored display dimensions. XY follows the sealed V01 origin."""
from pathlib import Path
import json

DIR=Path(__file__).resolve().parent
STUDY=json.loads((DIR/'平面高程与路线策划.json').read_text(encoding='utf-8'))
CENTER=STUDY['center_v01_xy_m']
U=STUDY['basis_u_east']
V=STUDY['basis_v_north']
FRAME={'u':U,'v':V,'translation':CENTER}
HALF_LENGTH,HALF_WIDTH=(v/2 for v in STUDY['registered_wall_candidate']['dimensions_u_v_m'])
UPPER=(-7.64,-3.73,8.50,3.73)
LEVELS=STUDY['proposed_floor_Z_display_m']
ROOF_ELEVATIONS=STUDY['roof_Z_display_m']
B1,L1,L2=(LEVELS[x] for x in ('B1','L1','L2'))
FLOOR_OUTLINES={'B1':(-HALF_LENGTH,-HALF_WIDTH,HALF_LENGTH,HALF_WIDTH),'L1':(-HALF_LENGTH,-HALF_WIDTH,HALF_LENGTH,HALF_WIDTH),'L2':UPPER}
CORE_X=(4.51,8.48)
CORE_Y=(1.574,3.62)
STAIR_LANES=(2.075,3.115)
STAIR_X=(4.60,7.22,8.43)
EXTERNAL_Y=(3.05,-3.05)
EXTERNAL_Z=(18.151,18.174)
FIRST_STAIR_X=-12.89
PORCH_EDGE_X=-10.57
SIGN_X=-11.47
WELL_Y=(2.075,-2.075)
ROOF_WEST_RIDGE_X=-1.38
WALL=.34
SHELL='陈嘉庚堂 341 栋 · 研究设施与可选历史陈设'


def to_world(x,y):
    return (CENTER[0]+U[0]*x+V[0]*y,CENTER[1]+U[1]*x+V[1]*y)


def to_local(x,y):
    dx,dy=x-CENTER[0],y-CENTER[1]
    return (dx*U[0]+dy*U[1],dx*V[0]+dy*V[1])

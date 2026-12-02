"""Shared dimensions and stable project coordinates for the editable 478 scene."""
import json
from pathlib import Path

DIR=Path(__file__).resolve().parent
STUDY=json.loads((DIR/'平面高程与功能策划.json').read_text(encoding='utf-8'))
SEATS=json.loads((DIR/'101讲学厅座席尺度策划.json').read_text(encoding='utf-8'))
T=STUDY['center_v01_xy']
U=STUDY['grid_basis_u']
V=STUDY['grid_basis_v']
FRAME={'u':U,'v':V,'translation':T}
LEVELS=STUDY['height_preview']['floors_m']
L1=LEVELS['L1']
ROOFS=STUDY['height_preview']['roof_m']
SITE_Y=-7.90
WALK_RAMP_Y=-4.50
WALL=.29
HALL=tuple(SEATS['room_candidate_bounds_uv_m'])
STAIRS={'west':(-18.70,-17.54),'east':(12.75,13.91)}
STAIR_Y_START=5.62
STAIR_Y_FLIGHT_END=2.50
STAIR_Y_LANDING_END=1.27
STAIR_HALF=.529
SHELL='贺丹青堂 478 · 六层与会务白模'
LIFT=(-.49,3.48,1.68,5.53)


def to_world(x,y):
    return (T[0]+U[0]*x+V[0]*y,T[1]+U[1]*x+V[1]*y)


def to_local(x,y):
    du,dv=x-T[0],y-T[1]
    return (U[0]*du+U[1]*dv,V[0]*du+V[1]*dv)


def stair_bounds(lanes):
    return (lanes[0]-STAIR_HALF,STAIR_Y_LANDING_END,lanes[1]+STAIR_HALF,STAIR_Y_START)

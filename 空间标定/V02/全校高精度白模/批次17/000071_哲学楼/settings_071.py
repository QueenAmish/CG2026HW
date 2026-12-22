"""The building-specific dimensions selected in the pre-construction evidence review."""
import json
from pathlib import Path


ROOT=Path(__file__).resolve().parent
PLAN=json.loads((ROOT/"构造与平面预审.json").read_text(encoding="utf8"))
FLOORS=tuple(PLAN["base"]+z for z in PLAN["floors_above_base"])
ENTRY=PLAN["entry_center_x"]
ROOF=PLAN["base"]+PLAN["roof_above_base"]
CORE_TOWER=PLAN["base"]+PLAN["west_tower_roof_above_base"]
RING=PLAN["ring"]
WEST_STAIR=PLAN["primary_stair"]
EAST_STAIR=PLAN["secondary_stair"]


def level(i):
    return f"L{i+1}"


def put(b,key,buf,role,source="XC-INF",floor="",walk=None,room=None,status="inferred",group=None):
    return b.emit(key,key,buf,role,(source,),status,floor,walk,room,group)

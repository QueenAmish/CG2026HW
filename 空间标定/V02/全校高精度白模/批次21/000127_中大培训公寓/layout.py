"""The measured axes and proposed building spaces used by build and render."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PLAN = json.loads((ROOT/"research_geometry.json").read_text(encoding="utf-8"))
LEVELS = tuple(item["floor_z_m"] for item in PLAN["levels"])
D = 10.79
LENGTH = 50.54
CORE_L = 16.71
CORE_R = 31.82
CORE_N = 14.535
ROOF = PLAN["roof"]["main_deck_z_m"]
ENTRY = {key:item["uv"][0] for key,item in PLAN["presumed_entry_doors"].items()}
BUILDING_PLATE = ((0., LENGTH, 0., D), (CORE_L, CORE_R, D, CORE_N))
SOUTH_ROOM_BANDS = ((.24, 8.08), (8.08, 15.91), (15.91, 23.73), (23.73, 31.55), (39.35, 47.37))
NORTH_ROOM_BANDS = ((.24, 8.26), (8.26, CORE_L), (CORE_R, 41.22), (41.22, LENGTH-.24))
MAIN_CAVITY = (17.72, 22.14, 11.02, 14.22)
AUX_CAVITY = (34.13, 37.46, .29, 3.76)
LIFT_CAVITY = (29.58, 31.37, 11.38, 13.51)

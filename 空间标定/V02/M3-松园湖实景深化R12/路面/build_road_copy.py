"""Create the local road-only saved witness used by independent verification."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from road_detail import apply
from survey_r12 import open_copy
from verify_r12 import SAVED


def main():
    scene=open_copy()
    result=apply(scene)
    if result!=apply(scene):
        raise ValueError("道路模块必须可以重复读取同一实施回执。")
    print("R12 ROAD APPLIED",[(p["id"],p["units"],p["skipped"],p["edge_units"]) for p in result["sections"]],
          [p["cover_clearance_to_paving_base_m"] for p in result["existing_recessed_drainage"]],flush=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVED),compress=True,relative_remap=False)


if __name__=="__main__":
    main()

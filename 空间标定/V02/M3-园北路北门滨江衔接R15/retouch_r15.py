"""Reapply the shared grass/soil field to the existing approved road shoulders."""

from pathlib import Path
import sys
import json

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from compose_finish_r15 import geometry
from grow_campus_r15 import share_soil
from project_r15 import FINAL,REVIEW,WORK,digest,read,write


def main():
    record=read(REVIEW/"R15精修装配记录.json")
    assert digest(FINAL)==record["scene_sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    prior=geometry(scene)
    plot=json.loads(scene["r15_campus_planting"])
    applied=share_soil(scene,plot["includes_city_wood_reference"])
    plot["sward"].update(applied)
    scene["r15_campus_planting"]=json.dumps(plot,ensure_ascii=False)
    assert prior==geometry(scene)
    bpy.context.preferences.filepaths.save_version=0
    work=WORK/"R15路肩材质已协调.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(work),compress=True,relative_remap=False)
    work.replace(FINAL)
    record["stages"]["campus_planting"]=plot
    record["scene_sha256"]=digest(FINAL)
    record["soft_grade_retouch"]=applied
    write(REVIEW/"R15精修装配记录.json",record)
    print("R15 scenes with a shared shoulder colour field",applied,record["scene_sha256"],flush=True)


if __name__=="__main__":
    main()

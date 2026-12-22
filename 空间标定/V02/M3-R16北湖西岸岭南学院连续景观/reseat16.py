"""Keep all verified plan positions and recalculate roots after the perimeter adjustment."""
from project_r16 import *
from survey_r16 import Mesh
import numpy as np

def main():
    approved=read(REVIEW/"接缝复查白模预审.json")
    assert approved["passed"] and approved.get("perimeter",{}).get("passed")
    assert approved["scene_sha256"]==digest(ROOT/"北湖西侧岭南学院_接缝复查白模R16.blend")
    index=read(WORK/"衔接支承索引.json")
    index["original_support_source"]=index["source"];index["source"]=approved["scene_sha256"]
    write(WORK/"整坡支承索引.json",index)
    filepath=ROOT/"园林/乔木根位与冠幅R16.json"
    source=ROOT/"园林/整坡前树位.json"
    if not source.exists():write(source,read(filepath))
    data=read(source)
    surfaces={}
    with np.load(WORK/"整坡支承.npz") as archive:
        for spec in index["surfaces"]:
            if spec["token"] in ("a12","a08","a10","a13","a14"):surfaces[spec["k"]]=Mesh(archive[spec["token"]])
    changes=[]
    for item in data["trees"]:
        if item["ground_component"] not in surfaces:continue
        xy=np.array([item["root_xyz_m"][:2]])
        new=round(float(surfaces[item["ground_component"]].sample(xy)[0][0]),5)
        assert np.isfinite(new)
        old=item["root_xyz_m"][2]
        if abs(old-new)>.0001:
            changes.append([item["id"],old,new])
            item["root_xyz_m"][2]=new
    data["source_support_sha256"]=approved["scene_sha256"]
    data["source_support_archive_sha256"]=digest(WORK/"整坡支承.npz")
    write(filepath,data)
    write(REVIEW/"乔木重落与保留.json",{"fixed_xy":len(data["trees"]),"changed_root_heights":changes})
    plan=read(REVIEW/"林下与草皮布置.json")
    plan["basis"]=approved["scene_sha256"]
    plan["new_z_source"]=data["source_support_archive_sha256"]
    write(REVIEW/"林下与草皮布置.json",plan)
    print("Reseated",len(changes))
if __name__=="__main__":main()

"""Read saved point-array positions without loading tree modifiers or canopy geometry."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import HERE, LAND, WORK, read, sha, write


def source():
    with bpy.data.libraries.load(str(LAND),link=False) as (found,chosen):
        names=[name for name in found.meshes if name.startswith("R17 · ") and (" 株" in name or name.endswith("landmark points"))]
        chosen.meshes=names
    arrays={};shelf=[]
    for data in chosen.meshes:
        if data is None or data.attributes.get("plant_variant") is None:
            continue
        data_coords=np.empty((len(data.vertices),3),dtype="f4")
        data.vertices.foreach_get("co",data_coords.ravel())
        token=f"n{len(shelf):03d}"
        x,y,z=data_coords.T
        mask=(x>476)&(x<595)&(y>-124)&(y<-54)
        if mask.any():
            shelf.append({"datablock":data.name,"token":token,"active_rows":int(mask.sum()),"all_rows":len(x)})
            arrays[token]=data_coords[mask]
            arrays[token+"_source_index"]=np.flatnonzero(mask).astype("i4")
    if len(bpy.data.objects) or len(bpy.data.scenes)!=1:
        raise ValueError("园东湖树脚读点不应进入额外树冠或场景依赖")
    np.savez_compressed(WORK/"园东湖树位真实点.npz",**arrays)
    write(HERE/"园东湖树位真实点来源.json",{"records":shelf,"source_sha256":sha(LAND),"source_group_rows":len(names),"geometry_nodes_not_invoked":True})
    print("East actual planted rows",sum(row["active_rows"] for row in shelf),len(names),flush=True)


if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source()

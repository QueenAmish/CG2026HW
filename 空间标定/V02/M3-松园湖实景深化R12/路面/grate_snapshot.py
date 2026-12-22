"""Read the finished R12 drain pockets and their surrounding paving unit footprints."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey_r12 import WORK, HERE, digest, keys, native, visible, world


BASE=HERE.parent/"工作/合成试样.blend"
NPZ=WORK/"合成试样两格栅与相邻石板.npz"


def snapshot(scene):
    objs={keys(o)[0]:o for o in scene.objects if visible(o)}
    records={}
    for role,key in (
        ("apron","R12/ROAD/N01"),
        ("collar1","R12/ROAD/D01"),
        ("collar2","R12/ROAD/D02"),
        ("iron1","R10.GARDEN.songtao.north.drain.1"),
        ("iron2","R10.GARDEN.songtao.north.drain.2"),
    ):
        obj=objs[key]
        xyz=world(obj)
        records[role+"_xyz"]=xyz
        if "r12_road_unit" in obj.data.attributes:
            count=len(obj.data.polygons)
            rows=native(obj.data.attributes["r12_road_unit"].data,"value",count,np.int32)
            loops=native(obj.data.loops,"vertex_index",len(obj.data.loops),np.int32)
            ctr=native(obj.data.polygons,"loop_total",count,np.int32)
            ids=np.zeros(len(xyz),dtype=np.int32)
            ids[loops]=np.repeat(rows,ctr)
            if not np.all(ids>0):
                raise ValueError(f"不完整的铺装石顶点 {key}")
            records[role+"_ids"]=ids
        else:
            metal=next(i for i,s in enumerate(obj.material_slots) if "铸铁" in s.material.name)
            use=np.array(sorted({j for p in obj.data.polygons if p.material_index==metal for j in p.vertices}),dtype=int)
            records[role+"_metal"]=xyz[use]
    return records


if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    data=snapshot(bpy.context.scene)
    np.savez_compressed(NPZ,**data)
    print("R12 DRAINS CAPTURE",digest(BASE),[(k,len(v)) for k,v in data.items()],flush=True)

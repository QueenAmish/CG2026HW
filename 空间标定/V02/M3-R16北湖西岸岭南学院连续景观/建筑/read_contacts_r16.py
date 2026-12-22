"""Export actual floor caps, building terrain and outdoor support geometry in V01."""

from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inspect_inputs_r16 import registered,digest,read


FLOORS={
    "000010":(("B1/structural_slab/white","B1"),("L1/structural_slab/white","L1")),
    "000011":(("floor-L1","L1"),),
    "000037":(("A1-slab","A1"),("A101-tiered-floor","A1_tier"),("B1-slab","B1"),
              ("B-round-floor","B1"),("C1-slab","C1"),("C-round-floor","C1")),
    "000038":(("slab.L1/floor_tile","L1"),),
}
TERRAIN={"000010":"site/world_display_surface/site","000011":"site-ground",
         "000037":"site-locally-graded","000038":"site.blended_approaches/terrain"}
OUTDOOR={
    "000010":("entry/ten_stair_and_stone_cheeks/stone","L1/entry_threshold_slab/stone","site/world_display_surface/paving"),
    "000011":("entry-east-steps","entry-west-steps"),
    "000037":("east-grand-stairs","site-B-South","site-C-West","site-B-Round","site-C-Round",
              "A-B-south-connection","A-C-north-connection"),
    "000038":("site.stair.N/limestone","site.stair.S/limestone"),
}
FOUNDATIONS={
    "000010":("site/closed_stone_base/stone","site/context_perimeter_cut/stone"),
    "000011":("east-rain-portico","west-service-recess-canopy","entry-flank-cut-stone","site-crop-closure"),
    "000037":("plinth-A","plinth-B","plinth-C","east-landing-understructure"),
    "000038":("facade.N.plinth/plinth","facade.S.plinth/plinth","facade.E.plinth/plinth","facade.W.plinth/plinth"),
}


def world_data(o):
    mesh=o.data
    mesh.calc_loop_triangles()
    v=np.asarray([tuple(o.matrix_world@p.co) for p in mesh.vertices],np.float64)
    f=np.asarray([p.vertices[:] for p in mesh.loop_triangles],np.int32)
    polygons=np.asarray([p.polygon_index for p in mesh.loop_triangles],np.int32)
    a,b,c=v[f].transpose(1,0,2)
    normal_z=np.cross(b-a,c-a)[:,2]
    return v,f,polygons,normal_z


def chunks(v,f,ids):
    return {"triangles":v[f].tolist(),"source_face_indices":ids.tolist()}


def cap_rows(obj,level,z):
    v,f,ids,normal_z=world_data(obj)
    levels=defaultdict(list)
    if level=="A1_tier":
        for i in np.where((normal_z>1.e-7)&(np.ptp(v[f,2],axis=1)<.003))[0]:
            levels[round(float(v[f[i],2].mean()),5)].append(i)
    else:
        levels[z]=np.where((abs(normal_z)>1e-7)&(np.max(abs(v[f,2]-z),axis=1)<.004))[0]
    if not levels or any(not len(x) for x in levels.values()):
        raise RuntimeError(f"No actual top caps for {obj.name} at {z}")
    return [{"level":level,"slab_m":height,"component_id":obj["component_id"],
             **chunks(v,f[select],ids[select])} for height,select in sorted(levels.items())]


def export(unit,row,source,manifest):
    sig=digest(source)
    assert sig==row["source_sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    objects={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    cfg=read(manifest)
    heights={r["id"]:r["floor_z_m"] for r in cfg["levels"]}
    dependencies={name:[] for name in heights}
    for r in cfg["rooms"]:
        level=r.get("level")
        if level in dependencies:
            dependencies[level].append(r.get("id",r.get("room_id")))
    floors=[]
    for name,level in FLOORS[unit]:
        floors.extend(cap_rows(objects[name],level,heights.get(level)))
    outdoor={}
    for name in OUTDOOR[unit]:
        v,f,idx,area=world_data(objects[name]); keep=abs(area)>1e-7
        outdoor[name]=chunks(v,f[keep],idx[keep])
    terrain=objects[TERRAIN[unit]]
    v,f,idx,area=world_data(terrain)
    keep=abs(area)>1e-9
    npz=f"{unit}_自带地表三角.npz"
    np.savez_compressed(HERE/npz,vertices=v,faces=f[keep],original_polygon_index=idx[keep])
    result={"part_id":row["part_id"],"source_model":source.name,"model_sha256":sig,
            "source_path":source.relative_to(HERE.parents[1]).as_posix(),"geometry_revision":row["geometry_revision"],
            "floors":floors,"room_ids_by_floor":dependencies,"outdoor":outdoor,
            "foundation_keep":list(FOUNDATIONS[unit]),"terrain_component":TERRAIN[unit],"terrain_npz":npz,
            "terrain_counts":{"vertices":len(v),"faces":int(keep.sum())},
            "site_contacts":cfg.get("site_contacts",[])}
    print("R16 CAPS",unit,[(q["component_id"],q["slab_m"],len(q["triangles"])) for q in floors],
          "site",len(v),int(keep.sum()),flush=True)
    assert digest(source)==sig
    return result


if __name__=="__main__":
    raw={k:export(k,*p) for k,p in registered().items()}
    (HERE/"取证暂存/四栋保存接地网格源.json").write_text(json.dumps(raw,ensure_ascii=False,separators=(",",":")),encoding="utf8")

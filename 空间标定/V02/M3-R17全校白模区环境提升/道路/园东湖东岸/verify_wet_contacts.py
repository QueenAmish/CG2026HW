"""Verify the visible stones and tapered dry joins on the saved scene's meshes."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import CLIP, HERE, PBR, R17, TARGET_GROUP, WATER_Z, read, sha, write
from east_lake17 import identity, tree


def ray(index,xy,height,direction):
    p=index.ray_cast((*xy,height),(0.,0.,direction),8.)[0]
    return float(p.z) if p is not None else None


def existing_groundcover_contact(authored):
    roots=R17/"园林"/"接地复筛"
    with np.load(roots/"ground_surface_eligibility.npz") as saved,np.load(roots/"ground_building_eligibility.npz") as rooms:
        xyz=saved["xyz"]
        inside=(xyz[:,0]>480.)&(xyz[:,0]<586.)&(xyz[:,1]>-119.)&(xyz[:,1]<-59.)
        selected=np.flatnonzero(inside&saved["valid"]&rooms["valid"])
        rows=xyz[selected]
    result=[]
    locally_supported=tree([o for key,o in authored.items() if key.endswith("/BANK")])
    for original,(x,y,z) in zip(selected,rows,strict=True):
        hit=ray(locally_supported,(x,y),20.,-1.)
        if hit is not None:
            result.append({"source_saved_row":int(original),"existing_xyz":[float(x),float(y),float(z)],"new_local_ground_m":hit,
                           "surface_above_original_m":hit-float(z)})
    high=[row for row in result if row["surface_above_original_m"]>.024]
    return {"eligible_region_points_screened":len(rows),"positions_over_new_banks":len(result),
            "possible_existing_low_plant_burial":high,"existing_plant_rows_modified":0}


def receipt(scene):
    control=read(CLIP.with_suffix(".json"))
    root=scene.collection.children[TARGET_GROUP]
    authored={identity(obj):obj for obj in root.objects if obj.type=="MESH"}
    public=[o for o in scene.objects if o.type=="MESH" and not o.hide_render and (identity(o) in {"CAMPUS/R17/EXTRA/E03-E04/SOFT-BANK",
                    "CAMPUS/R17/EXTRA/E03/NORTH-EDGE","CAMPUS/TERRAIN/1/-1/0","CAMPUS/TERRAIN/2/-1/0"})]
    reference=tree(public)
    terrain_receipt=[];stone_receipt=[]
    for record in control:
        role=record["type"]
        key=record["component_id"]
        if role=="plant":
            continue
        placed=tree([authored[key]])
        if role=="bank":
            stations=record["old"]
            for i in range(0,len(stations)-1,7):
                entry,next_=stations[i:i+2]
                if abs(next_["station_m"]-entry["station_m"])>.37:
                    continue
                # Probe between profiles so a cap or exact triangle boundary does not hide a valid active surface.
                x,y,wanted=(np.asarray(entry["top"][-2])+np.asarray(next_["top"][-2]))*.5
                present=ray(reference,(x,y),19.3,-1.)
                tucked=ray(placed,(x,y),19.3,-1.)
                if tucked is None:
                    # Test 1 millimetre inward if the profile joint lies numerically on a triangle edge.
                    q=np.asarray((x,y));before=(np.asarray(entry["top"][-3][:2])+np.asarray(next_["top"][-3][:2]))*.5;q=q+(before-q)*.002
                    tucked=ray(placed,q,19.3,-1.)
                    present=ray(reference,q,19.3,-1.)
                terrain_receipt.append({"id":key,"station_m":entry["station_m"],"soil_z_m":present,"taper_z_m":tucked,
                                        "overlap_m":None if present is None or tucked is None else present-tucked})
        else:
            body=authored[key.rsplit("/",1)[0]+"/BANK"]
            bedding=tree([body])
            for entry in record["old"]:
                xy=entry["xy"]
                bottom=ray(placed,xy,15.65,1.)
                head=ray(placed,xy,18.1,-1.)
                contact=ray(bedding,xy,18.1,-1.)
                terrain=ray(reference,xy,18.1,-1.)
                dry=[x for x in (contact,terrain) if x is not None]
                support=max(dry,default=None)
                stone_receipt.append({"id":key,"xy":xy,"actual_foot_m":bottom,"actual_surface_m":support,"active_head_m":head,
                                      "foot_embed_m":None if bottom is None or support is None else support-bottom})
    toes=[v["foot_embed_m"] for v in stone_receipt if v["foot_embed_m"] is not None]
    exposed=[v for v in stone_receipt if v["active_head_m"] is not None and v["actual_surface_m"] is not None and
             v["active_head_m"]>max(v["actual_surface_m"],WATER_Z)+.012]
    laps=[v["overlap_m"] for v in terrain_receipt if v["overlap_m"] is not None]
    stage={"passed":len(toes)==len(stone_receipt) and len(laps)==len(terrain_receipt) and min(toes,default=0.)>.007 and min(laps,default=-1)>.001,
           "stored_material_library_sha256":sha(PBR),"contacted_stone_roots":len(toes),"sampled_stones":len(stone_receipt),
           "minimum_stone_embed_m":min(toes,default=None),"maximum_stone_embed_m":max(toes,default=None),"visibly_projecting_stones":len(exposed),
           "saved_outer_shoulders":len(laps),"sampled_outer_shoulders":len(terrain_receipt),"minimum_outer_bank_burial_m":min(laps,default=None),
           "water_level_m":WATER_Z,"existing_groundcover_contacts":existing_groundcover_contact(authored),
           "all_stone_samples":stone_receipt,"all_bank_samples":terrain_receipt}
    write(HERE/"园东湖实物湿脚与外侧埋接回读.json",stage)
    print({k:v for k,v in stage.items() if not k.startswith("all_")},flush=True)
    if not stage["passed"]:
        raise ValueError("园东湖实体湿脚或肩带外缘出现露底悬空")


if __name__=="__main__":
    receipt(bpy.context.scene)

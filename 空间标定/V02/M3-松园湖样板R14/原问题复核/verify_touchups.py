"""Open, repair, save and independently read back the two stair-foot contacts."""

from collections import Counter
from itertools import pairwise
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit_previous_issues import FILES, digest, write
from building_touchups import (
    GYM_PLANTER, GYM_STAIR, SONGTAO_STAIR, Ground, apply, gym_xy, indexed_meshes,
    low_edge, ray_height, surface,
)
from lake_probe import matrix_id


SCRATCH=HERE/"取证暂存"
CHECKED=SCRATCH/"R14_两馆阶脚独立复验.blend"


def geometry_counts(by, ids):
    result={}
    for key in ids:
        obj=by[key]
        uses=Counter(tuple(sorted(edge)) for p in obj.data.polygons for edge in p.edge_keys)
        result[key]={"faces":len(obj.data.polygons),"nonmanifold_edges":sum(v!=2 for v in uses.values())}
    return result


def rises(ground, over, stair, path):
    levels=[]
    for x,y in path:
        choices=[ground.walk(x,y)]
        for mesh in (over,stair):
            z=ray_height(mesh,x,y)
            if z is not None:
                choices.append(z)
        levels.append(max(choices))
    return levels, [b-a for a,b in pairwise(levels)]


def merge_summary(rows):
    verdict={"tested_lines":len(rows),"largest_visible_step_m":max(r["largest_visible_step_m"] for r in rows),
             "worst_foundation_embed_m":min(r["minimum_embed_m"] for r in rows),
             "headroom_collision_probes":sum(r["headroom_collision_probes"] for r in rows),
             "violations":sum(r["headroom_collisions"] for r in rows)}
    return {**verdict,"lines":rows}


def gym_readback(by,ground,recipe):
    original=surface([by[GYM_STAIR]])
    data={}
    for row in recipe:
        cid=row["component_id"]
        new=surface([by[cid]])
        combined=surface([by[cid],by[GYM_STAIR]])
        a,b=row["span_u_m"]
        front,existing=row["new_front_v_m"],row["old_front_v_m"]
        results=[]
        for u in np.linspace(a+.025,b-.025,max(9,int((b-a)/.27)+1)):
            path=[gym_xy(u,float(v)) for v in np.linspace(front-.090,existing+.24,58)]
            z,steps=rises(ground,new,original,path)
            contacts=[]
            for v in np.linspace(front+.008,existing+.012,9):
                x,y=gym_xy(u,v)
                bottom=ray_height(new,x,y,5,1,10)
                if bottom is None:
                    raise RuntimeError(f"Missing swept stair foot at {x}, {y}")
                contacts.append(ground.geology(x,y)-bottom)
            x,y=gym_xy(u,existing+.012)
            low=ray_height(original,x,y,5,1,10)
            new_top=ray_height(new,x,y)
            old_top=ray_height(original,x,y)
            overlap=min(new_top,old_top)-max(low,ray_height(new,x,y,5,1,10))
            clear=0
            for i,(p,q) in enumerate(pairwise(path)):
                a0=Vector((*p,z[i]+.28))
                b0=Vector((*q,z[i+1]+.28))
                d=b0-a0
                clear += combined.ray_cast(a0,d.normalized(),d.length)[0] is None
            results.append({"u_m":u,"largest_visible_step_m":max(steps),"minimum_embed_m":min(contacts),
                            "new_to_old_stair_overlap_m":overlap,"headroom_collision_probes":len(steps),
                            "headroom_collisions":len(steps)-clear})
        data[row["flight"]]=merge_summary(results)
    return data


def songtao_readback(by,ground,recipe):
    original=surface([by[SONGTAO_STAIR]])
    edge=low_edge(by[SONGTAO_STAIR],True)
    data={}
    for row in recipe:
        obj=by[row["component_id"]]
        new=surface([obj])
        combined=surface([obj,by[SONGTAO_STAIR]])
        a,b=row["x_interval_m"]
        results=[]
        for x in np.linspace(a+.032,b-.032,max(9,round((b-a)/.12))):
            rim=edge(x)
            path=[(x,float(y)) for y in np.linspace(rim+row["maximum_extension_y_m"]+.06,rim-.24,66)]
            z,steps=rises(ground,new,original,path)
            contacts=[]
            for t in np.linspace(.004,.995,10):
                y=rim-.005+t*row["maximum_extension_y_m"]
                bottom=ray_height(new,x,y,8,1,8)
                if bottom is None:
                    continue
                contacts.append(ground.geology(x,y)-bottom)
            clear=0
            for i,(p,q) in enumerate(pairwise(path)):
                a0=Vector((*p,z[i]+.284))
                b0=Vector((*q,z[i+1]+.284))
                d=b0-a0
                clear += combined.ray_cast(a0,d.normalized(),d.length)[0] is None
            y=rim-.012
            historic_bottom=ray_height(original,x,y,8,1,8)
            raised=ray_height(new,x,y)
            old=ray_height(original,x,y)
            low=ray_height(new,x,y,8,1,8)
            overlap=min(raised,old)-max(historic_bottom,low) if None not in (raised,old,historic_bottom,low) else None
            results.append({"x_world_m":x,"largest_visible_step_m":max(steps),"minimum_embed_m":min(contacts),
                            "new_to_old_stair_overlap_m":overlap,"headroom_collision_probes":len(steps),
                            "headroom_collisions":len(steps)-clear})
        data[row["end"]]=merge_summary(results)
    return data


def planter_readback(by,ground,recipe):
    old=surface([by[GYM_PLANTER]])
    result={}
    for row in recipe:
        support=surface([by[row["component_id"]]])
        a,b=row["native_u_m"]
        front,back=row["native_v_m"]
        contacts=[]
        for u in np.linspace(a+.021,b-.021,11):
            for v in np.linspace(front+.028,back-.022,24):
                x,y=gym_xy(u,v)
                upper=ray_height(old,x,y,7.,1,11.)
                top=ray_height(support,x,y)
                lowest=ray_height(support,x,y,5.,1,13.)
                bottom=ground.geology(x,y)
                if None in (upper,top,lowest):
                    raise RuntimeError(f"Missing planter connection at ({x:.3f}, {y:.3f})")
                contacts.append({"world_xy":[x,y],"gap_before_m":upper-bottom,
                                 "planter_cap_overlap_m":top-upper,"ground_foot_embed_m":bottom-lowest})
        result[row["side"]]={"contact_probe_count":len(contacts),
                             "largest_original_open_height_m":max(v["gap_before_m"] for v in contacts),
                             "front_original_open_height_m":max(v["gap_before_m"] for v in contacts[::24]),
                             "least_upper_overlap_m":min(v["planter_cap_overlap_m"] for v in contacts),
                             "least_lower_embed_m":min(v["ground_foot_embed_m"] for v in contacts),
                             "controls":contacts}
    return result


def output_head(summary):
    return {k:{i:v for i,v in m.items() if i!="lines"} for k,m in summary.items()}


def main():
    source,expected=FILES["R13"]
    if digest(source)!=expected:
        raise RuntimeError("R13 archived baseline differs")
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    by=indexed_meshes(scene)
    check_keys={k for k in by if k in {GYM_STAIR,SONGTAO_STAIR,"R11/SITE/GROUND/359-BASEMENT-CLIP"}
                or k.startswith(("R12/ROAD/N01","369-S-planting-beds","R11/GYM369/EDGE/"))}
    before={k:matrix_id(by[k]) for k in sorted(check_keys)}
    changes=apply(scene)
    if not apply(scene)["already_applied"]:
        raise RuntimeError("Second invocation should reuse the same display geometry")
    SCRATCH.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(CHECKED),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(CHECKED),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    by=indexed_meshes(scene)
    ground=Ground(scene,by)
    gym=gym_readback(by,ground,changes["gym"])
    songtao=songtao_readback(by,ground,changes["songtao"])
    planters=planter_readback(by,ground,changes["gym_planter_feet"])
    ids=[r["component_id"] for r in (*changes["gym"],*changes["songtao"],*changes["gym_planter_feet"])]
    closed=geometry_counts(by,ids)
    unchanged=all(matrix_id(by[k])==fingerprint for k,fingerprint in before.items())
    report={"original_sha256":expected,"reopened_sha256":digest(CHECKED),"revision":changes,
            "original_checks_identical":unchanged,"preserved_component_count":len(before),"closed_stone_meshes":closed,
            "369_south":gym,"359_north":songtao,"369_planter_feet":planters}
    write(HERE/"阶脚修订保存版复验.json",report)
    print("369 SOUTH",output_head(gym),flush=True)
    print("359 NORTH",output_head(songtao),flush=True)
    print("369 PLANTER",{k:{field:value for field,value in row.items() if field!="controls"}
                         for k,row in planters.items()},flush=True)
    scores=[*gym.values(),*songtao.values()]
    if any(s["largest_visible_step_m"]>.20 or s["worst_foundation_embed_m"]<.02 or s["violations"]
           or any(r["new_to_old_stair_overlap_m"] is None or r["new_to_old_stair_overlap_m"]<=.009 for r in s["lines"])
           for s in scores):
        raise RuntimeError("Stair toe or supporting solid did not meet the sample criteria")
    assert unchanged and not any(c["nonmanifold_edges"] for c in closed.values()) and digest(source)==expected
    assert all(p["least_upper_overlap_m"]>.019 and p["least_lower_embed_m"]>.025 for p in planters.values())


if __name__=="__main__":
    main()

"""Give the garden assembly exact eligible root rows and independent hard/soft exclusion masks."""

import numpy as np
import shapely as sh
from shapely.geometry import Point, mapping, shape

from plan_song import PLAN, SUPPORTS, region
from song_common import HERE, R17, WORK, read, sha, write


MASK=HERE/"松园湖硬面与树草排让.geojson"
HANDOFF=HERE/"园林排让候选与实际源索引.json"


def compute():
    features=read(MASK)["features"]
    basis={row["properties"]["id"]:shape(row["geometry"]) for row in features}
    grade=basis["R17/SONG/ROUTE-PROTECT"]
    water=basis["R10/LAKE/BED"]
    explicit_pavement=basis["R17/SONG/NORTH-PLAZA"].union(basis["R11/PAVING/P01-P03"])
    rows=read(WORK/"旧版松园湖原件.json")
    zones=[]
    with np.load(WORK/"旧版松园湖保存三角.npz") as donor:
        for row in rows:
            if row["id"] in SUPPORTS and "soft.closed-banks" not in row["id"]:
                key=row["token"]
                m=donor[key+"_world"][donor[key+"_tri"]]
                zones.append(region(m[np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0])[:,2]>1.e-8]))
    grade_hard=grade.intersection(sh.union_all(zones,grid_size=.00001)).buffer(0)
    grade_soft=grade.difference(grade_hard).buffer(0)
    strict=explicit_pavement.union(grade_hard).union(water)
    replay_ids={"R17/SONG/ROUTE-PROTECT","R17/SONG/SHORE-HARD-SEATS","R17/SONG/SHORE-SOFT-SEATS"}
    updated=[r for r in features if r["properties"]["id"] not in replay_ids]
    updated.extend([{"type":"Feature","properties":{"id":"R17/SONG/SHORE-HARD-SEATS","kind":"threshold","source_component":"R10 and R11 closed shore structures"},"geometry":mapping(grade_hard)},
                    {"type":"Feature","properties":{"id":"R17/SONG/SHORE-SOFT-SEATS","kind":"soft","source_component":"R11.SHORE.soft.closed-banks"},"geometry":mapping(grade_soft)},
                    {"type":"Feature","properties":{"id":"R17/SONG/ROUTE-PROTECT","kind":"diagnostic_mixed","source_component":"full edited footprint"},"geometry":mapping(grade)}])
    write(MASK,{"type":"FeatureCollection","features":updated})
    folder=R17/"园林"/"接地复筛"
    source=folder/"ground_candidates.npz"
    live_z=folder/"ground_surface_eligibility.npz"
    foot=folder/"ground_building_eligibility.npz"
    hashes={str(p.relative_to(R17)):sha(p) for p in (source,live_z,foot)}
    with np.load(source) as ground,np.load(live_z) as checked,np.load(foot) as building:
        xyz=checked["xyz"]
        original=ground["xyz"]
        allow=checked["valid"]&building["valid"]
        hard=sh.intersects_xy(strict,xyz[:,0],xyz[:,1])
        soft=sh.intersects_xy(grade_soft,xyz[:,0],xyz[:,1])&~hard
        source_part=ground["part_owner"]
        names=ground["part_ids"]
        grasses=[{"candidate_index_zero_based":int(i),"current_xyz_m":xyz[i].tolist(),"source_xyz_m":original[i].tolist(),
                  "part_id":str(names[source_part[i]-1]) if source_part[i]>0 else None,"active":bool(allow[i]),
                  "decision":"send_to_garden_hard_cut" if hard[i] else "survey_reseat_on_soft_contact"} for i in np.flatnonzero(allow&(hard|soft))]
    raw=read(folder/"tree_candidates.json")["proposed"]
    actual={q["id"]:q for q in read(folder/"保存环境试算.json")["points"]}
    trees=[]
    for q in raw:
        point=q.get("xy_z_m") or q.get("xy")
        if not point or len(point)<2:
            continue
        spatial=Point(point[:2])
        if spatial.distance(strict)>.45 and not grade_soft.covers(spatial):
            continue
        rec=actual.get(q["id"],{})
        trees.append({"id":q["id"],"source_tree_id":q.get("source_tree_id"),"planned_xyz_m":point,"r17_actual_survey":rec,
                      "hard_mask":strict.covers(spatial),"near_hard_mask_m":spatial.distance(strict),"soft_mask":grade_soft.covers(spatial)})
    result={"surface_override_face_tag":"r17_song_connected_surface_override","source_to_display_object_id_preserved":True,
            "roles":{"1":"historic plaza stone", "2":"registered gym lawn pockets", "3":"local submerged or solid bearing grade", "4":"legacy footway subbase"},
            "static_donor_collection":"R17 · 松园湖及松涛园广场接回","receiver_ids":["CAMPUS/TERRAIN/0/1/0","CAMPUS/TERRAIN/1/1/0"],
            "source_sha256":hashes,"leaf_rows":grasses,"tree_rows":trees,
            "counts":{"active_hard":sum(g["decision"]=="send_to_garden_hard_cut" for g in grasses),
                      "active_soft_reseat":sum(g["decision"]=="survey_reseat_on_soft_contact" for g in grasses),"tree_checks":len(trees)}}
    write(HANDOFF,result)
    source_plan=read(PLAN)
    source_plan["vegetation_conflicts"]["intersections"]=[{"id":row["id"],"xy":row["planned_xyz_m"][:2],
                                                          "new_hard_surface":row["hard_mask"],"localized_grade_mask":row["soft_mask"]} for row in trees]
    source_plan["vegetation_conflicts"]["active_ground_point_receipt"]=HANDOFF.name
    source_plan["vegetation_conflicts"].update(result["counts"])
    write(PLAN,source_plan)
    print(result["counts"],[(r["id"],round(r["near_hard_mask_m"],3),r["hard_mask"]) for r in trees],flush=True)


if __name__=="__main__":
    compute()

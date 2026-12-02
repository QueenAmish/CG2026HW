"""Generate the metric 583 geometry stream, complete room registry and review routes."""

from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from shapely import Point, Polygon, box, geometry
from shapely.ops import unary_union

from architecture import atrium_details, build_floors, floor_stairs, lift_doors, thin_partitions
from design import (A_MAIN,A_REF,B_CORR,B_LOWER,B_MAIN,B_ROUND,C_CORR,C_MAIN,C_ROUND,
                    CAL,CORES,FROZEN,INPUT,O,ROOF,ROOT,ROUND_ROOFS,SPACES,U,V,Z,
                    entry_arc,floor_shape,make_registry,stage_depth,world)
from fixtures import build_furniture
from roof import east_portico, main_roofs, round_ends
from site_display import connectors,prepare_site


class Routes:
    def __init__(self):
        self.items=[]

    def add(self,id,lvl,points,width=.17):
        local=[tuple(float(k) for k in p) for p in points]
        self.items.append({"id":id,"level":lvl,"points":[world(*t) for t in local],
                           "local_geometry_points":local,"clearance_m":width})

    def level(self,id,lvl,points,width=.17):
        self.add(id,lvl,[(*r,Z[lvl]) for r in points],width)


def origin_contacts(terrain,entries):
    coords=[(-41.5,-24.1),(-43.12,20.48),(-22.0,36.7),(-9.4,-36.2),(28.0,40.8),
            (39.1,-38.28),(39.8,0.),(-31.2,-.95),(4.31,4.42)]
    rows=[]
    for i,(a,b) in enumerate(coords):
        try:
            z=terrain.height(a,b)
        except ValueError:
            continue
        rows.append({"id":f"margin-{i+1:02}","xyz":world(a,b,z),"local_xyz_m":[a,b,z]})
    for lab,v in entries.items():
        p=v["steps"][-1]
        rows.append({"id":"gate-"+lab,"xyz":world(*p),"local_xyz_m":list(p)})
    rows.append({"id":"A-column-plaza-hinge","xyz":world(29.9,2.59,Z["A1"]),"local_xyz_m":[29.9,2.59,Z["A1"]]})
    return rows


def probe_routes(terrain,entry,entries,stairs,b_link,c_link):
    r=Routes()
    r.add("A-main-street-to-foyer","A1",entry,.22)
    for lab,v in entries.items():
        r.add("outer-door-"+lab,lab[0]+"1",v["steps"][::-1],.20)
    r.add("B1-to-A1-discrete-levels","B1",b_link,.17)
    r.add("C1-to-A1-discrete-levels","C1",c_link,.17)
    for lvl,points in stairs.items():
        r.add(lvl+"-physical-two-flight-stair",lvl,points,.19)
        core=CORES[lvl[0]]
        if lvl[0]=="B":
            r.level(lvl+"-stair-lower-approach",lvl,[(-24.70,B_CORR),(-24.70,points[0][1]),points[0][:2]],.13)
            high=f"B{int(lvl[1:])+1}"
            r.level(lvl+"-stair-upper-approach",high,[points[-1][:2],(-24.66,points[-1][1]),(-24.66,B_CORR)],.13)
        if lvl[0]=="C":
            r.level(lvl+"-stair-lower-approach",lvl,[(-25.13,C_CORR),(-25.13,points[0][1]),points[0][:2]],.13)
            high=f"C{int(lvl[1:])+1}"
            r.level(lvl+"-stair-upper-approach",high,[points[-1][:2],(-25.11,points[-1][1]),(-25.11,C_CORR)],.13)
        if lvl[0]=="A":
            r.level(lvl+"-stair-lower-approach",lvl,[(21.58,-8.2),(21.30,points[0][1]),points[0][:2]],.13)
            high=f"A{int(lvl[1:])+1}"
            r.level(lvl+"-stair-upper-approach",high,[points[-1][:2],(21.30,points[-1][1]),(21.45,-8.2)],.13)

    r.level("A1-main-to-A106","A1",[(19.8,1.0),(20.02,4.82),(20.03,6.55),(20.03,7.59),(20.03,8.75)],.18)
    r.level("A1-main-to-A107","A1",[(21.82,-2.25),(22.22,-4.82),(22.12,-8.55),(22.05,-9.54)],.16)
    r.level("A1-hall-link-approach","A1",[(18.4,-.64),(15.12,-.64),(13.65,-.64),(13.65,-13.1),(16.6,-13.1),(16.6,-14.51)],.18)
    points=[(16.6,-14.28,Z["A1"]),(16.6,-15.5,Z["A1"])]
    for y in np.arange(-17.28,-29.5,-1.17):
        points.append((16.6,float(y),stage_depth(float(y))))
    points.append((16.60,-30.56,stage_depth(-30.56)))
    r.add("A101-main-aisle","A1",points,.21)
    height=stage_depth(-31.)
    r.add("A101-stage-left-clear-approach","A1",
          [(6.10,-29.68,stage_depth(-29.68)),(6.10,-30.035,height+.08),
          (6.10,-30.305,height+.16),(6.10,-30.575,height+.24),(6.10,-31.12,height+.32)],.14)
    r.level("A2-gallery-sidewalk","A2",[(22.26,-16.6),(22.35,-9.45),(21.37,-9.42),(21.36,-4.89),
                    (19.20,-4.89),(19.21,5.57),(19.23,7.61),(22.45,7.61),(22.45,13.95)],.20)
    r.level("A3-academic-corridor","A3",[(22.29,-16.91),(22.29,-9.11),(21.82,-4.73),(21.82,2.93),(22.54,8.47),(22.54,9.67)],.18)
    r.level("A4-approach-A402","A4",[(22.23,-16.33),(22.23,-8.8),(22.26,-4.8),(22.27,4.64),(22.27,5.76)],.18)
    r.level("A4-approach-A403","A4",[(22.52,-10.0),(22.52,-14.25),(21.28,-14.25),(20.52,-14.25)],.14)

    for lvl in Z:
        k=int(lvl[1:])
        if lvl[0]=="B":
            xhigh=3.6 if k<3 else 12.76
            r.level(lvl+"-north-gallery",lvl,[(x,B_CORR) for x in (-32.21,-24.75,-19.03,-14.32,-9.51,-3.30,xhigh)],.19)
            r.level(lvl+"-south-gallery",lvl,[(x,B_LOWER) for x in (-31.43,-24.2,-20.55,-13.80,-5.32,xhigh)],.18)
            if k>1:
                b=(-7.83 if k%2==0 else -15.92)
                r.level(lvl+"-true-atrium-bridge",lvl,[(b,B_CORR),(b,-21.12),(b,-23.58),(b,-26.16),(b,B_LOWER)],.23)
            if k==1:
                r.level("B1-southgate-to-gallery",lvl,[(-1.05,-34.65),(-1.05,-30.33),(-1.05,-27.11),(-1.05,-22.96),(-1.05,B_CORR)],.18)
                r.level("B1-gallery-to-B-A-steps",lvl,[(1.65,B_CORR),(3.64,B_CORR),(3.64,-17.2),(3.64,-13.10)],.17)
        if lvl[0]=="C":
            r.level(lvl+"-full-middle-corridor",lvl,[(x,C_CORR) for x in (-32.64,-26.7,-20.44,-13.48,-7.96,.08,8.65,13.55)],.17)
            r.level(lvl+"-double-lift-approach",lvl,[(11.20,C_CORR),(11.21,22.73),(11.23,23.54)],.21)
            if k>=5:
                r.level(lvl+"-high-lightwell-bridge",lvl,[(-3.57,C_CORR),(-3.56,22.36),(-3.56,25.70),(-3.56,26.58)],.23)
            if k==1:
                r.level("C1-west-entry-to-class-corridor",lvl,[(-39.57,24.50),(-35.8,24.48),(-32.60,24.48),(-32.62,C_CORR)],.18)
                r.level("C1-to-C-A-steps",lvl,[(13.56,C_CORR),(13.61,17.72),(13.62,13.50)],.18)
                r.level("C1-C106-room-from-main-hall",lvl,[(-23.41,C_CORR),(-23.41,17.71),(-23.41,16.93),(-23.41,16.08)],.19)
    for lvl,rooms in SPACES.items():
        for s in rooms:
            if s.number=="101":
                continue
            a,b,nx,ny,width=s.portal()
            r.level("door-check-"+s.id,lvl,[(a+nx*.54,b+ny*.54),(a+nx*.16,b+ny*.16),
                                   (a-nx*.16,b-ny*.16),(a-nx*.52,b-ny*.52)],min(.18,width*.14))

    return r.items


def store(reg,terrain,site_stats,paths,contacts):
    obj=list(reg.rows_world())
    order={x["id"]:x for x in obj}
    anchors=[]
    for k,idx in [("A1-slab",0),("B3-skin",1),("C9-skin",4),("B-round-floor",4),
                  ("C-round-floor",2),("site-locally-graded",121),("east-grand-stairs",9),("A101-tiered-floor",2)]:
        anchors.append({"component_id":k,"vertex_index":idx,"expected_xyz":order[k]["vertices"][idx]})
    assert all(item["state"] in {"documented","photo_estimated","inferred"} for item in reg.rooms)
    levels=[]
    for lvl,z in Z.items():
        levels.append({"id":lvl,"floor_z_m":z,"state":"inferred","evidence_z":"display_only",
                       "level_count_basis":CAL["display_candidates"]["levels"][lvl[0]]["limits"]})
    joins=unary_union([A_MAIN,B_MAIN,C_MAIN,B_ROUND,C_ROUND])
    changed=joins.symmetric_difference(FROZEN)
    v_manifest={}
    for wing in "ABC":
        plan={"A":A_MAIN,"B":unary_union([B_MAIN,B_ROUND]),"C":unary_union([C_MAIN,C_ROUND])}[wing]
        v_manifest[wing]={"local_xy":geometry.mapping(plan),"display_roof_z_m":ROOF[wing],
                         "main_levels":sum(l[0]==wing for l in Z),"floor_state":"inferred","a_b_c_boundaries":"working_alignment"}
    result={
        "scene":"丰盛堂 583 · 校园高精度白模",
        "collection":"Campus_Model",
        "part_id":INPUT["part_id"],"entity_id":INPUT["entity_id"],"geometry_revision":INPUT["geometry_revision"],
        "display_name":"丰盛堂","name_aliases":[{"text":"第四教学楼","evidence":["FS-12","FS-16"]},
              {"text":"豐盛堂","evidence":["FS-07","FS-08","FS-26"],"usage":"实体门额字形"},
              {"text":"四教","evidence":["FS-12"],"usage":"任务常用名"}],
        "campus_number":"583",
        "levels":levels,"rooms":reg.rooms,"control_points":anchors,"paths":paths,"site_contacts":contacts,
        "height_status":{"site_profile_approved":False,"active_display_profile":None,"true_base_H_m":None,"true_height_m":None,
                         "frozen_gba_candidate_height_m":43.885,"used_to_set_main_white_model_height":False},
        "design_representation":{"id":"583-SYSU-SC-WHITE-PRV-01","basis":{"origin":O.tolist(),"x_hat":U.tolist(),"y_hat":V.tolist()},
               "zone_working_divisions":v_manifest,"base_contact_vs_frozen_m2":changed.area,
               "frozen_shape_area_m2":FROZEN.area,"reconstructed_contact_area_m2":joins.area,
               "on_site_visual_grade":site_stats,"hall_A101_candidate_seats":288,
               "non_operating_interiors":"Furnished university teaching spaces. Equipment depicts closed or inert shells.",
               "rooms_local":[{"id":s.id,"face":s.door,"portal":s.portal(),"bounds":s.bounds} for rooms in SPACES.values() for s in rooms],
               "asset_licensing":"No original photography or proprietary imagery packed into the .blend preview. Only editable geometry."},
    }
    (ROOT/"model.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    body=json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode("utf-8")
    (ROOT/"geometry.json.gz").write_bytes(gzip.compress(body,compresslevel=5,mtime=0))
    print("Objects",len(obj),"faces",sum(len(o["faces"]) for o in obj),"routes",len(paths),"rooms",len(reg.rooms))
    print("Ground",site_stats)


def main():
    reg=make_registry()
    windows=build_floors(reg)
    thin_partitions(reg,windows)
    stairs=floor_stairs(reg)
    atrium_details(reg)
    lift_doors(reg)
    east_portico(reg)
    round_positions=dict(round_ends(reg))
    main_roofs(reg)
    build_furniture(reg)
    b_link,c_link=connectors(reg)
    terrain,entry,entries,site_stats=prepare_site(reg,round_positions)
    routes=probe_routes(terrain,entry,entries,stairs,b_link,c_link)
    contacts=origin_contacts(terrain,entries)
    store(reg,terrain,site_stats,routes,contacts)


if __name__=="__main__":
    main()


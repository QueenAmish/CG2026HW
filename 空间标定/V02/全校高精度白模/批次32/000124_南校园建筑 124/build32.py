"""Build the complete 277 white model with the R19.6 exterior evidence revision."""

import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))

import build124 as base
from elevation32 import (MATERIAL_FINISH, SOUTH_DOOR_SILL, SOUTH_DOOR_X, SOUTH_PANEL_D,
                         TERMINAL_N_X, exterior_shell, parts_to_remove)
from porches32 import fit_balconies, porch_canopy, terminal_glazed_eave, west_gallery_tiled_eave
from services32 import fit_services


def roof_revision():
    original_roof()
    parts_to_remove("porch-north-eave-")
    parts_to_remove("west-balcony-eave-")
    porch_canopy()
    terminal_glazed_eave()
    west_gallery_tiled_eave()


def floors_revision():
    # The western overhanging gallery ends at the risalit. Its 1.63 m former
    # exterior tail is the only slab area changed by the façade revision.
    floorplan=[(0,base.W,0,base.D),(base.R,base.W,base.D,base.N)]
    for j,z in enumerate(base.Z):
        group=base.level_group(j)
        rects=floorplan+([(base.PX0,base.PX1,base.D,base.PYN)] if j<2 else [])
        if j==1:
            rects += [(TERMINAL_N_X,base.PX0,base.D,11.14),(base.PX1,43.35,base.D,11.14)]
        if j==2:
            rects += [(11.98,base.PX0,base.D,10.82),(base.PX1,31.74,base.D,10.82)]
        holes=[] if j==0 else [(x0+1.30,x0+5.58,6.42,9.68) for x0,_ in base.CORES.values()]
        base.slab(f"{group}-slab",rects,holes,(z-.245,z),"interior_floor",group,walk="support",
                  control=0 if j==2 else None)


def write_revision_info():
    path=base.ROOT/"model.json"
    model=json.loads(path.read_text(encoding="utf-8"))
    model["display_name"]="277 号南校园校医院"
    model["revision_scope"]="R19.6 evidence-led exterior design on frozen V01 coordinates"
    model["exterior_revision"]={
        "new_sources":["277-NW26","277-NE26","HZ69-PLATE","P277-R196"],
        "northwest_front_offset_m":.318,
        "south_end_light_door":{"id":"L1-south-end-service","xyz":list(base.world((SOUTH_DOOR_X,-SOUTH_PANEL_D,SOUTH_DOOR_SILL))),
                                 "inside_floor_z_m":base.Z[0],"state":"photo_estimated","access":"closed on display"},
        "west_gallery_revised_exterior_slab_extent_m":[TERMINAL_N_X,base.PX0],
        "east_balcony":{"level":"L2","outboard_depth_m":1.19,"state":"photo_estimated"},
        "west_balcony":{"level":"L2","outboard_depth_m":.96,"state":"photo_estimated"},
        "colour_handoff":{f"124 {k}":descr for k,(_,descr) in MATERIAL_FINISH.items()},
    }
    path.write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


original_roof=base.roof_build

if __name__=="__main__":
    base.DESIGN="R19.6-277-02"
    for key,(rgb,_) in MATERIAL_FINISH.items():
        base.MAT_VALUES[key]=rgb
    base.exterior_shell=exterior_shell
    base.floors=floors_revision
    base.roof_build=roof_revision
    base.balcony_features=fit_balconies
    base.services=fit_services
    base.main()
    write_revision_info()

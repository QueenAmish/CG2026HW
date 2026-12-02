"""Generate 486 at its registered campus coordinates from trace, envelope and room data."""

import gzip
import json

from shapely.affinity import affine_transform
from shapely.geometry import box,shape
from shapely.ops import unary_union

from zhang_base import (HERE,ChangHall,ENTRY_X,FLOORS,WALL_Y,load,save,prism)
from zhang_structure import envelope,upper_roof,lower_eaves,portal,foundation_site
from zhang_interiors import furnish


def plaque(h):
    trace=load(HERE/"实拍匾字追迹.json")
    combined=unary_union([shape(region) for region in trace["polygons"]]).intersection(box(28,0,76,250))
    cleaned=combined.buffer(.72).buffer(-.72)
    title=affine_transform(cleaned,[.0096,0.,0.,-.01256,-.89,23.229])
    board=box(-.89,20.089,.07,23.229)
    add=h.group("facade.S.seal_script_plaque","sign",("ZB-SIGN","ZB-PHOTO-PLAQUE"),state="photo_estimated")
    face=-WALL_Y-.075
    add("limestone",prism(board.difference(title),-.039,.016,"xz",face))
    add("relief",prism(board,.016,.081,"xz",face))
    purpose=h.group("facade.S.seal_script_border","trim",("ZB-SIGN","ZB-PHOTO-PLAQUE"),state="photo_estimated")
    frame=board.buffer(.028,join_style=2).difference(board.buffer(-.032,join_style=2))
    purpose("stone",prism(frame,-.051,.024,"xz",face))
    h.inventory["plaque"]={"source":"ZB-PHOTO-PLAQUE","visible_cut_area_m2":title.area,"groove_depth_m":.055,
                           "photo_limits":"刻痕细线受500×368照片裁阅限制，入模为实物描形。"}


def cameras(h):
    for label,eye,scale in (("north",(0,74,22.3),40.9),("south",(0,-74,22.3),40.9),
                            ("east",(72,0,22.3),30.5),("west",(-72,0,22.3),30.5)):
        h.camera(label,eye,(0,0,22.3),scale,technical=True)
    h.camera("exterior",(37,-42,34.0),(0,0,20.0),49.5,technical=True)
    h.camera("orthographic",(0,0,83),(0,0,18),46,technical=True,res=(1320,1000))
    h.camera("roof",(-7.5,-32,58),(0,0,27.7),43.,technical=True)
    h.camera("roof_detail",(22.3,-14.4,32.7),(15.6,-5.5,27.15),12.9,technical=True)
    h.camera("wall_site",(21.0,-18.4,21.0),(13.1,-8.12,16.23),13.9,technical=True)
    h.camera("west_arch",(-19.86,-17.26,19.98),(-ENTRY_X,-8.93,16.15),9.5,technical=True)
    h.camera("east_arch",(20.7,-17.15,20.12),(ENTRY_X,-8.4,16.88),8.3,technical=True)
    h.camera("arch_opening",(ENTRY_X,-10.62,17.02),(ENTRY_X,-6.66,17.21),lens=25)
    h.camera("inscription",(-.15,-11.52,22.28),(-.39,-7.86,21.61),4.28,technical=True)
    h.camera("interior",(-2.75,-4.11,25.0),(9.13,-4.51,24.85),lens=22)
    h.camera("room_305_screen",(5.97,-4.22,25.17),(10.43,-4.51,25.14),lens=28)
    h.camera("room_302",(-10.23,3.01,25.54),(-4.31,5.99,24.93),lens=23)
    h.camera("room_101",(-10.19,2.31,17.72),(-6.21,5.91,16.67),lens=22)
    h.camera("low_level",(-9.98,2.31,14.89),(-6.11,5.91,14.26),lens=24)
    h.camera("stair_core",(-15.02,-.30,20.99),(-13.91,4.01,21.38),lens=23)
    h.camera("section",(28,-34,36.25),(0,0,19.3),43.5,technical=True,cut=23.15)
    for key,z in FLOORS.items():
        h.camera(f"floor_{key}",(0,0,z+48),(0,0,z),38.7,technical=True,level=key,res=(1380,950))


def build():
    h=ChangHall()
    envelope(h)
    for s in (-1,1):
        portal(h,s)
    upper_roof(h)
    lower_eaves(h)
    foundation_site(h)
    plaque(h)
    furnish(h)
    cameras(h)
    new=h.xy_polygon(h.plan)
    borders={"source_geometry_revision":h.foot,"true_height_m":None,"true_base_z_m":None,
             "frozen_relative_display_height_m":h.input["nominal_relative_display_height_m"],
             "working_relative_height_from_L1_m":h.roof_spec["main_ridge_display_z_m"]-FLOORS["L1"],
             "frozen_plan_xy":list(h.source.exterior.coords),"candidate_plan_xy":list(new.exterior.coords),
             "frozen_area_m2":h.source.area,"candidate_wall_area_m2":new.area,
             "wall_to_R001_iou":h.source.intersection(new).area/h.source.union(new).area,
             "wall_to_R001_hausdorff_m":h.source.hausdorff_distance(new),
             "eave_geometry":h.roof_spec,"site":h.site,"inventory":h.inventory}
    model={k:h.input[k] for k in ("part_id","entity_id","geometry_revision")}
    model.update({"scene":"张弼士堂 486 · 行政与教研白模","display_name":"张弼士堂","collection":"Campus_Model",
                  "levels":[{"id":key,"floor_z_m":value,"state":"inferred"} for key,value in FLOORS.items()],
                  "rooms":h.rooms,"paths":h.paths,"control_points":h.control,"site_contacts":h.site_contacts,
                  "design_id":"ZB486_POST_REPAIR_PHOTO_DISPLAY_R1","source_coordinates":h.input["coordinates"],
                  "campus_terrain_replace_world_xy":h.site["patch_xy_world"],"facts_status":"independent_white_model_display"})
    save(HERE/"model.json",model)
    save(HERE/"平面屋面与接地对照.json",borders)
    with gzip.open(HERE/"model_meshes.json.gz","wt",encoding="utf-8",compresslevel=4) as file:
        json.dump({"parts":list(h.rows.values()),"views":h.views},file,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    print(f"{len(h.rows)} mesh groups, {len(h.rooms)} rooms, {len(h.paths)} represented routes")


if __name__=="__main__":
    build()

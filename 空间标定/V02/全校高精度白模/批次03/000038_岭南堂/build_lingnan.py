"""Generate editable geometry, review-camera coordinates and the provenance manifests."""

import gzip
import json

from lingnan_core import FLOORS, HERE, Hall, save
from lingnan_envelope import envelope, site
from lingnan_objects import forecourt_details
from lingnan_rooms import interior


def review_cameras(h):
    for direction,eye in {
        "north":(0,60,18.17),"south":(0,-60,18.17),"east":(60,0,18.17),"west":(-60,0,18.17)
    }.items():
        h.camera(direction,eye,(0,0,18.17),40.5,technical=True)
    h.camera("exterior",(44,61,39),(0,0,16.9),52.0)
    h.camera("wall_site",(11.5,28.2,15.95),(0.4,16.39,13.57),17.7)
    h.camera("north_entry",(0,29.6,14.21),(0,15.1,14.0),16.2)
    h.camera("south_entry",(-8.7,-24.5,14.77),(0,-14.85,13.27),15.9)
    h.camera("roof",(18,34,65),(0,0,23.),39.6,technical=True)
    h.camera("section",(35,47,46),(0,0,16.1),44,technical=True,cut=22.35)
    h.camera("interior",(-2.76,-7.68,14.02),(1.25,.98,16.28),lens=20)
    h.camera("atrium_light",(-2.97,1.16,13.95),(1.20,.21,22.42),lens=25)
    h.camera("piano",(3.65,-.80,14.82),(1.82,1.61,13.03),lens=33)
    h.camera("meeting_104",(12.92,-10.3,FLOORS["L1"]+1.61),(9.72,-6.48,FLOORS["L1"]+1.49),lens=25)
    h.camera("cafe",(-5.05,10.28,FLOORS["L2"]+1.65),(-10.9,12.45,FLOORS["L2"]+1.43),lens=23)
    h.camera("lecture_302",(11.75,-9.46,FLOORS["L3"]+1.73),(-9.61,-9.93,FLOORS["L3"]+1.66),lens=30)
    h.camera("lecture_302_screen",(-3.47,-9.6,FLOORS["L3"]+1.84),(-9.55,-9.9,FLOORS["L3"]+1.85),8.8)
    h.camera("guardian_east",(6.5,23.4,13.54),(3.98,18.91,11.67),3.35)
    h.camera("guardian_west",(-1.55,22.4,13.41),(-3.98,18.91,11.67),3.35)
    for lev,z in FLOORS.items():
        h.camera("floor_"+lev,(0,.001,z+45),(0,0,z),36.2,technical=True,level=lev,res=(1200,1200))


def build():
    hall=Hall()
    envelope(hall)
    ground=site(hall)
    interior(hall)
    forecourt_details(hall,ground)
    review_cameras(hall)
    model={k:hall.input[k] for k in ("part_id","entity_id","geometry_revision")}
    current=hall.xy_polygon(hall.plan)
    info={
        "source_geometry_revision":hall.foot,
        "model_revision":"LN577_square_glass_round_atrium_2026w03",
        "authoritative_geometry_changed":False,
        "frozen_area_m2":hall.source.area,
        "photo_constrained_shell_area_m2":current.area,
        "iou":hall.source.intersection(current).area/hall.source.union(current).area,
        "hausdorff_m":current.hausdorff_distance(hall.source),
        "frozen_relative_height_m":hall.input["nominal_relative_display_height_m"],
        "proposed_highest_relative_m":hall.roof_spec["crown_peak_display_z_m"]-FLOORS["L1"],
        "true_base_z_m":None,
        "true_building_height_m":None,
        "frozen_plan_xy":list(hall.source.exterior.coords),
        "model_footprint_xy":list(current.exterior.coords),
        "roof":hall.roof_spec,
        "site":hall.site,
        "capacity_records":hall.inventory,
    }
    model.update({"scene":"岭南堂 577 · 玉琮空间与会务白模","display_name":"岭南堂","collection":"Campus_Model",
                  "levels":[{"id":key,"floor_z_m":value,"state":"inferred"} for key,value in FLOORS.items()],
                  "paths":hall.paths,"site_contacts":hall.site_contacts,"rooms":hall.rooms,"control_points":hall.control,
                  "campus_terrain_replace_world_xy":hall.site["patch_xy_world"],
                  "source_coordinates":hall.input["coordinates"],"design_id":info["model_revision"],
                  "facts_status":"independent_white_model_display"})
    save(HERE/"model.json",model)
    save(HERE/"平面高程与房间对照.json",info)
    with gzip.open(HERE/"model_meshes.json.gz","wt",encoding="utf-8",compresslevel=4) as f:
        json.dump({"parts":list(hall.rows.values()),"views":hall.views},f,ensure_ascii=False,allow_nan=False,
                  separators=(",",":"))
    print(f"{len(hall.rows)} mesh groups, {len(hall.rooms)} rooms, {len(hall.paths)} tested routes")


if __name__=="__main__":
    build()

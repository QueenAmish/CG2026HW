"""Rebuild the 274 white model, with photographed and inferred features traceable."""

import gzip
import json

from zhongwen_base import EAVE, FLOORS, HERE, ChineseHall, save
from zhongwen_exterior import build_exterior
from zhongwen_interiors import interiors
from zhongwen_site import site
from zhongwen_statue import install


def cameras(h):
    # All four orthographic elevations share the same building axes, meter-based framing and focus.
    for key,(x,y) in {"north":(0,113),"south":(0,-113),"west":(-113,0),"east":(113,0)}.items():
        h.camera(key,(x+3.8,y,33.),(3.8,0,33.),60.5,technical=True,res=(1420,1000))
    h.camera("exterior",(64,-80,58),(2,-1,31.8),84.,technical=True,res=(1500,1020))
    h.camera("roof_and_north",(57,66,78),(4,3,31.1),81.,technical=True)
    h.camera("main_entry",(16.5,-35.9,22.4),(0,-21.5,19.91),30.0,technical=True)
    h.camera("wall_site",(37.4,-30.7,25.45),(17.4,-18.54,18.24),33.6,technical=True,res=(1400,930))
    h.camera("north_ground",(-33.,28.5,20.3),(-11.7,15.6,18.91),29.5,technical=True)
    h.camera("south_arcades",(27,-43,47),(1.3,-20.4,42.01),41.,technical=True)
    h.camera("orthographic",(2.2,-1.4,104.),(2.2,-1.4,18.0),70.,technical=True)
    h.camera("interior",(-10.63,1.04,20.07),(1.56,16.47,19.54),lens=21,res=(1480,950))
    h.camera("hall105_stage",(8.96,15.39,20.18),(-2.69,1.55,19.08),lens=19)
    h.camera("seminar206",(-4.05,1.48,24.55),(-2.70,16.77,23.82),lens=19)
    h.camera("conference301",(-16.23,1.74,28.07),(-8.17,16.53,27.26),lens=19)
    h.camera("history_gallery",(24.81,-16.81,24.11),(10.6,-17.67,23.89),lens=19)
    h.camera("foyer_display",(0,-19.11,19.66),(.58,-15.44,19.34),lens=23)
    h.camera("study701",(-13.33,-15.70,40.04),(-14.78,-19.72,39.78),lens=22)
    h.camera("stair_core",(-14.68,-13.91,27.35),(-14.42,-8.86,29.12),lens=19)
    h.camera("section",(56,64,59),(2,0,22.5),67.,technical=True,cut=27.52,res=(1480,1040))
    for key,z in FLOORS.items():
        h.camera("floor_"+key,(4.3,-.25,z+70),(4.3,-.25,z),57.,technical=True,level=key,res=(1550,1290))


def build():
    h=ChineseHall()
    build_exterior(h)
    grade=site(h)
    interiors(h)
    install(h,grade)
    cameras(h)
    polygon=h.xy_polygon(h.plan)
    plan={"frozen_revision":h.foot,"scene_design_id":"ZW274_NINE_LEVEL_WHITE_MODEL_R1",
          "true_height_m":None,"true_base_z_m":None,
          "old_model_relative_value_m":h.input["nominal_relative_display_height_m"],
          "old_model_top_display_z_m":h.input["display_roof_z_m"],
          "world_origin_at_building_xy_m":h.origin.tolist(),"local_axis_x_y":h.matrix.T.tolist(),
          "frozen_outline_xy":list(h.source.exterior.coords),"candidate_outline_xy":list(polygon.exterior.coords),
          "frozen_plan_m2":h.source.area,"candidate_footprint_m2":polygon.area,
          "iou_with_frozen_raw":polygon.intersection(h.source).area/polygon.union(h.source).area,
          "hausdorff_distance_m":polygon.hausdorff_distance(h.source),
          "roof_display": h.roof_spec,"site":{"status":"scene_only",**h.site},
          "interior_inventory":h.inventory}
    model={k:h.input[k] for k in ("part_id","entity_id","geometry_revision")}
    model.update({"scene":"中文堂 274 · 教学、系史馆和九层交通","display_name":"中文堂","collection":"Campus_Model",
                  "levels":[{"id":key,"floor_z_m":value,"state":"inferred"} for key,value in FLOORS.items()],
                  "rooms":h.rooms,"paths":h.paths,"control_points":h.control,"site_contacts":h.site_contacts,
                  "design_id":plan["scene_design_id"],"source_coordinates":h.input["coordinates"],
                  "campus_terrain_replace_world_xy":h.site["patch_xy_world"],
                  "facts_status":"independent_white_model_display"})
    save(HERE/"model.json",model)
    save(HERE/"平面高程与功能.json",plan)
    with gzip.open(HERE/"model_meshes.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump({"parts":list(h.rows.values()),"views":h.views},stream,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    print(f"{len(h.rows)} material groups / {len(h.rooms)} spaces / {len(h.paths)} routes")


if __name__=="__main__":
    build()

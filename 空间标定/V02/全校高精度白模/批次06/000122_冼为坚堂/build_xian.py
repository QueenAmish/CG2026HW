"""Generate the venue in the fixed campus reference, with meters and editable furnishings."""

import gzip
import json

from xian_base import ENTRY, FLOORS, HERE, AcademicHall, save
from xian_exterior import DOOR_L, DOOR_R, entry_canopy_outline, exterior, ventilation_panel
from xian_gallery import standing_part
from xian_rooms import rooms
from xian_site import site
from xian_traffic import circulation


def cameras(h):
    for key,eye,scale in (("south",(0,-101,21.7),70.),("north",(0,105,21.7),70.),
                          ("east",(96,-3.85,21.),29.),("west",(-94,-3.85,21.),29.)):
        h.camera(key,eye,(0,-3.85,eye[2]),scale,technical=True,res=(1510,970))
    h.camera("exterior",(66,-82,49),(0,-3.22,19.9),77.,technical=True,res=(1575,1000))
    h.camera("roof_north",(-47,55,53),(0,-2.39,20.6),73.,technical=True)
    h.camera("orthographic",(0,-3.16,96.),(0,-3.16,16.),73.,technical=True,res=(1490,940))
    h.camera("main_entrance",(ENTRY+1.39,-24.13,18.02),(ENTRY,-7.22,18.92),lens=23,res=(1510,1000))
    h.camera("wall_site",(-28.21,-26.17,21.13),(-18.51,-10.86,18.01),23.7,technical=True)
    h.camera("east_contact",(33.7,-19.41,20.73),(24.15,-4.42,17.62),20.4,technical=True)
    h.camera("north_contact",(-18.2,20.8,19.85),(-20,4.4,17.8),20.18,technical=True)
    h.camera("screen_detail",(-8.01,-11.39,18.49),(-9.99,-6.33,18.20),7.9,technical=True)
    h.camera("section",(34,-74,32.61),(0,0,21.05),64.,technical=True,cut=.68,res=(1570,850))
    h.camera("interior",(-.46,3.96,18.68),(20.24,-.4,18.11),lens=21,res=(1530,1000))
    h.camera("hall_reverse",(23.50,-3.2,18.62),(-1.89,-.64,17.88),lens=24)
    h.camera("media_117",(-18.71,1.65,18.63),(-10.31,5.22,18.11),lens=20)
    h.camera("media_111",(-25.14,1.08,18.43),(-22.07,5.6,18.08),lens=22)
    h.camera("room203",(-27.42,1.56,21.85),(-25.56,4.85,21.32),lens=22)
    h.camera("meeting_L3",(3.46,4.39,24.75),(25.02,-.41,24.21),lens=23)
    h.camera("foyer",(ENTRY+.72,-4.88,18.38),(-17.24,-2.46,18.01),lens=22)
    h.camera("main_stair",(-6.59,-1.34,18.40),(-6.44,-5.38,19.27),lens=19)
    for k,z in FLOORS.items():
        h.camera("floor_"+k,(0,-3.39,z+74),(0,-3.39,z),69.,technical=True,level=k,res=(1590,1000))


def run():
    h=AcademicHall()
    exterior(h)
    site(h)
    circulation(h)
    rooms(h)
    standing_part(h)
    cameras(h)
    plan=h.xy_polygon(h.plan)
    shade=h.xy_polygon(entry_canopy_outline())
    stats={"design_id":"XW260_R01_WHITE_REFERENCE", "source_geometry_revision":h.foot,
           "authority":"display_only","true_base_m":None,"true_height_m":None,
           "world_axes_matrix":h.matrix.T.tolist(),"local_origin_v01_m":h.origin.tolist(),
           "outline_frozen_xy_world":list(h.source.exterior.coords),"outline_design_xy_world":list(plan.exterior.coords),
           "area_frozen_m2":h.source.area,"area_walls_display_m2":plan.area,
           "iou_walls_vs_frozen":plan.intersection(h.source).area/plan.union(h.source).area,
           "hausdorff_m":h.source.hausdorff_distance(plan),"entry_canopy_area_m2":shade.area,
           "entry_canopy_world":list(shade.exterior.coords),"main_entry_glass_total_clear_wall_opening_m":DOOR_R-DOOR_L,
           "breeze_slots_local_x_z":[list(opening.centroid.coords[0]) for opening in ventilation_panel()[1]],
           "entry_fixed_through_open_coping_slots":len(ventilation_panel()[1]),"roof":h.roof_spec,"site":h.site,
           "old_GBA_reference_relative_height_m":h.input["nominal_relative_display_height_m"],
           "old_roof_display_z_m":h.input["display_roof_z_m"],"inventory":h.inventory}
    model={k:h.input[k] for k in ("part_id","entity_id","geometry_revision")}
    model.update({"scene":"冼为坚堂260 · 高等学术研究中心白模","display_name":"冼为坚堂","collection":"Campus_Model",
                  "levels":[{"id":key,"floor_z_m":value,"state":"inferred"} for key,value in FLOORS.items()],
                  "rooms":h.rooms,"paths":h.paths,"control_points":h.control,"site_contacts":h.site_contacts,
                  "design_id":stats["design_id"],"source_coordinates":h.input["coordinates"],
                  "campus_terrain_replace_world_xy":h.site["patch_xy_world"],"facts_status":"independent_architectural_white_model"})
    save(HERE/"model.json",model)
    save(HERE/"平面高程与构件.json",stats)
    with gzip.open(HERE/"model_meshes.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump({"parts":list(h.rows.values()),"views":h.views},stream,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    print(f"{len(h.rows)} groups, {len(h.rooms)} spaces, {len(h.paths)} registered walks")


if __name__=="__main__":
    run()

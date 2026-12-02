"""Generate Martin Hall's deterministic, georeferenced mesh payload and model manifest."""

import gzip
import json
from pathlib import Path

from martin_common import (HERE, Hall, PALETTE, EAVE, ROOF_TOP, SOUTH_DOOR_WIDTH, SOUTH_SILL_ID,
                           SOUTH_SILL_Y, W, DEPTH, YS, YN, XW, XE, Z, read, write)
from martin_facades import roof, shell
from martin_interiors import build_levels, routing
from martin_site import DOMAIN, terrain_and_entries


def prepare():
    hall=Hall()
    shell(hall)
    roof(hall)
    porches=terrain_and_entries(hall)
    build_levels(hall)
    routing(hall,porches)
    identifiers={key:hall.campus[key] for key in ("part_id","entity_id","geometry_revision")}
    exhibition_groups={}
    for item in hall.rows.values():
        if "exhibit_shape" not in item:
            continue
        family=item["id"].rsplit('.',1)[0]
        entry=exhibition_groups.setdefault(family,{"id":family,"shape":item["exhibit_shape"],
                 "shape_state":item["state"],"presence_and_identity_sources":item["sources"],
                 "placement_state":item["placement_state"],"placement_note":item["placement_observation"],
                 "component_ids":[]})
        entry["component_ids"].append(item["id"])
    geometry={
        "state":"inferred", "wall_dimensions_m":[W,DEPTH],
        "wall_plan_world_xy":[hall.world([x,y,0])[:2] for x,y in ((XW,YS),(XE,YS),(XE,YN),(XW,YN),(XW,YS))],
        "roof_plan_world_xy":[hall.world([x,y,0])[:2] for x,y in ((-26.014,.018),(26.014,.018),
                                                                  (26.014,19.151),(-26.014,19.151),(-26.014,.018))],
        "roof_type":"truncated hipped roof with shallow surrounding tiled slopes", "eaves_z_m":EAVE,
        "upper_roof_slab_z_m":ROOF_TOP, "frozen_plan_world":hall.campus["frozen_plan"],
        "campus_terrain_replace_world_xy":[hall.world([x,y,0])[:2] for x,y in DOMAIN.exterior.coords],
        "terrain_addendum":"入口与台基修复为独立显示 patch，合入先以记录边界裁去原校场地重叠显示。",
        "architectural_bounds_notes":"50.68×16.14 m 历史墙体尺度候选，R001 略大可作檐界口径假设，现状贴合保留为推定。",
        "current_survey_available":False,
        "venue_landmarks":list(exhibition_groups.values()),
        "south_main_threshold":{
            "state":"inferred", "component_id":SOUTH_SILL_ID, "door_width_m":SOUTH_DOOR_WIDTH,
            "longitudinal_bounds_local_m":SOUTH_SILL_Y, "floor_z_m":Z["L1"],
            "landing_component_id":"site.south_main.treads.stone",
            "floor_component_id":"interior.L1.volume_slab",
        },
    }
    model={**identifiers,"scene":"Martin Hall · V02 Campus White Model","collection":"Campus_Model", "coordinates":hall.campus["coordinates"],
           "levels":[{"id":level,"floor_z_m":v,"state":"inferred","evidence":["MT-SCALE","MT-2024F","MT-L3"]}
                      for level,v in Z.items()],
           "rooms":hall.rooms,"control_points":hall.controls,"paths":hall.routes,"site_contacts":hall.contacts,
           "selected_geometry":geometry,
           "basis":{"origin_xy":hall.origin.tolist(),"local_east":hall.u.tolist(),"local_north":hall.v.tolist()},
           "controls":{"site_record":"入口接地与数量.json","evidence_file":"evidence.json",
                       "reference_state":"campus_id_frozen_real_survey_unknown"}}
    write(HERE / "model.json",model)
    raw={"part_id":identifiers["part_id"],"rows":list(hall.rows.values()),"palette":PALETTE,
         "basis":model["basis"],"scene":model["scene"]}
    with gzip.open(HERE / "model_meshes.json.gz","wt",encoding="utf-8",compresslevel=5) as out:
        json.dump(raw,out,ensure_ascii=False,separators=(",",":"))
    print(json.dumps({"components":len(hall.rows),"rooms":len(hall.rooms),"paths":len(hall.routes),
                      "terrain":read(HERE/"入口接地与数量.json")["volume_cut_m3"],
                      "faces":sum(len(r["faces"]) for r in hall.rows.values()),
                      "vertices":sum(len(r["vertices"]) for r in hall.rows.values())},ensure_ascii=False))


if __name__=="__main__":
    prepare()

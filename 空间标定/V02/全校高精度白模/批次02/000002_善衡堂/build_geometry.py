"""Build deterministic local mesh geometry and the georeferenced scene manifest."""

import gzip
import json
from pathlib import Path

from shapely.geometry import Polygon, mapping, shape

from shan_common import (FLOORS, FOOTPRINTS, F_ROOF, HERE, NORTH, N_ROOF, P_N, P_S,
                         PALETTE, PLAN, SERVICE, SOUTH, S_ROOF, SW_ROOF, VESTIBULE, Model,
                         load, save)
from shan_rooms import build_rooms
from shan_sculpture import sculptures
from shan_shell import build_shell
from shan_site import ground


def world_outline(model,geom):
    return {
      "type":"Polygon",
      "coordinates":[[model.world((x,y,0.))[:2] for x,y in ring.coords]
                     for ring in (geom.exterior,*geom.interiors)],
    }


def build():
    model=Model()
    site=ground(model)
    build_shell(model)
    build_rooms(model)
    sculptures(model)
    frozen=shape(model.data["frozen_plan"])
    final=shape(world_outline(model,PLAN))
    overlap=final.intersection(frozen).area
    basis={"origin_xy":model.origin.tolist(),"local_east":model.east.tolist(),"local_north":model.north.tolist()}
    attributes={name:model.data[name] for name in ("part_id","entity_id","geometry_revision")}
    representation={
        "display_status":"unapproved_reference_based_white_model",
        "design_name":"component display revision 01",
        "wall_plan_world":world_outline(model,PLAN),
        "frozen_plan_world":mapping(frozen),
        "comparison":{"frozen_area_m2":frozen.area,"model_wall_plan_area_m2":final.area,
                      "intersection_over_union":overlap/(frozen.area+final.area-overlap),
                      "symmetric_difference_area_m2":frozen.symmetric_difference(final).area,
                      "hausdorff_distance_m":frozen.hausdorff_distance(final)},
        "wing_outlines_local":{k:mapping(p) for k,p in FOOTPRINTS.items()},
        "levels_by_wing":{"N":6,"S":5,"SW":2,"F":2},
        "roof_vertical_edges_m":{"N":{"slab":N_ROOF,"parapet":P_N,"cap_top":P_N+.055},
                                 "S":{"slab":S_ROOF,"parapet":P_S,"cap_top":P_S+.055},
                                 "SW":{"slab":SW_ROOF},"F":{"slab":F_ROOF}},
        "frozen_reference_relative_height_m":model.data["nominal_relative_display_height_m"],
        "frozen_flat_roof_display_z_m":model.data["display_roof_z_m"],
        "site_replacement_world":world_outline(model,site),
        "site_record":"场地接地.json",
        "notes":"南座 5 层、北座 6 层、短翼和门厅的高度以及未见图的隔墙层站为显示推定。真实地坪和楼高留空。",
    }
    manifest={**attributes,"scene":"Shanheng Hall | Campus White Model","collection":"Campus_Model",
        "coordinates":model.data["coordinates"],"basis":basis,
        "levels":[{"id":level,"floor_z_m":height,"state":"inferred",
                   "wings":[wing for wing,n in representation["levels_by_wing"].items()
                            if n>=i+1],"evidence":["SH-ROOMLIST","SH-HIST","SH-DRONE"]}
                  for i,(level,height) in enumerate(FLOORS.items())],
        "rooms":list(model.rooms.values()),"control_points":model.anchors,"paths":model.paths,
        "site_contacts":model.contacts,"selected_geometry":representation,
        "threshold_audits":model.thresholds,"expected_room_assets":model.expected_assets,"guardian_contacts":model.guardians}
    save(HERE/"model.json",manifest)
    raw={"part_id":attributes["part_id"],"rows":list(model.meshes.values()),"palette":PALETTE}
    with gzip.open(HERE/"model_meshes.json.gz","wt",encoding="utf-8",compresslevel=5) as out:
        json.dump(raw,out,ensure_ascii=False,separators=(",",":"))
    print(json.dumps({"mesh_groups":len(model.meshes),"rooms":len(model.rooms),"paths":len(model.paths),
                      "mesh_vertices":sum(len(row["vertices"]) for row in model.meshes.values()),
                      "mesh_faces":sum(len(row["faces"]) for row in model.meshes.values()),
                      "plan_comparison":representation["comparison"]},ensure_ascii=False))


if __name__=="__main__":
    build()

"""Build a georeferenced, evidence-tagged mesh payload for the approved Guanghan Hall white model."""

import gzip
import hashlib
import json
import time
from collections import Counter

from gh_common import COLORS, HERE, LEVELS, SPEC, Hall, dump
from gh_interior import build_interior
from gh_roof import build_roof
from gh_shell import build_shell
from gh_site import build_site


def sha(name):
    with (HERE/name).open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()


def manifest(hall):
    registered=hall.campus
    basis={"origin_xy":hall.origin.tolist(),"local_east":hall.east.tolist(),"local_north":hall.north.tolist(),
           "datum":"EPSG:32649 translated to V01","unit_in_metres":1.,"H0_EGM2008_display_m":0.}
    counts=Counter()
    for record in hall.rooms.values():
        if "bed_count" in record:
            counts[record["bed_count"]]+=1
    contents={key:registered[key] for key in ("part_id","entity_id","geometry_revision","osm_id","name",
                                          "true_base_H_m","true_height_m")}
    contents.update({"scene":"Campus_Guanghan_Hall","collection":"Campus_Model","basis":basis,
        "design_revision":"GH_WHITEMODEL_01","profile_approved":False,
        "levels":[{"id":name,"floor_z_m":z,"state":"inferred",
                   "old_level":next(p["old_level"] for p in SPEC["levels"] if p["id"]==name)} for name,z in LEVELS.items()],
        "display_vertical_candidate_m":SPEC["vertical_candidate_m"],
        "footprint_as_design":SPEC["horizontal_candidate_m"],
        "rooms":list(hall.rooms.values()),"paths":hall.paths,"control_points":hall.controls,"site_contacts":hall.site,
        "stair_flights":hall.stair_flights,"thresholds":hall.thresholds,"architectural_openings":hall.level_openings,
        "signs":hall.signs,"ornament_slots":hall.ornament_slots,
        "historic_B1_known_use":"历史基座为膳堂和厨房；现状位置、埋深、房间与设备未知",
        "dwelling_and_roof":"北高台进入三层住宿，在独立A1检修阁架截止",
        "dorm_types":dict(counts),"dorm_type_counts_measured":False,
        "frozen_height_reference":{"relative_m":registered["nominal_relative_display_height_m"],
                "old_roof_display_m":registered["display_roof_z_m"],"evidence_ids":registered["height_evidence_ids"]},
        "sources_sha256":{name:sha(name) for name in ("campus_input.json","terrain_input.json.gz","evidence.json","空间方案.json")},
    })
    return contents


def main():
    t=time.monotonic()
    hall=Hall()
    build_site(hall)
    print("Display terrain, podium steps and support intent prepared",flush=True)
    build_shell(hall)
    print("Four masonry faces, sectionable apertures and portals prepared",flush=True)
    build_roof(hall)
    print("Compound roof and mount anchors prepared",flush=True)
    build_interior(hall)
    current=manifest(hall)
    dump("model.json",current)
    with (HERE/"model_meshes.json.gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw,mode="wb",compresslevel=4,mtime=0) as stream:
            stream.write(json.dumps({"part_id":current["part_id"],"palette":COLORS,"rows":list(hall.meshes.values())},
                                   ensure_ascii=False,separators=(",",":")).encode("utf-8"))
    print("Guanghan Hall",len(hall.meshes),"meshes",len(hall.rooms),"rooms",len(hall.paths),"paths",
          round(time.monotonic()-t,2),"sec",flush=True)


if __name__=="__main__":
    main()

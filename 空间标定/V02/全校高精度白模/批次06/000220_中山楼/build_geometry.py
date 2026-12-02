"""Rebuild 474 from frozen campus inputs and the independently reviewed local display design."""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
import time
from collections import Counter

sys.dont_write_bytecode=True
from zs_common import HERE, L1, LEVELS, PALETTE, Z, Hall, combined, write
from zs_interiors import build_interiors
from zs_shell import build_shell
from zs_site import build_site


def sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source,"sha256").hexdigest()


def manifest(hall):
    campus=hall.campus
    base={key:campus[key] for key in ("part_id","entity_id","geometry_revision","osm_id","true_base_H_m","true_height_m","name")}
    methods=dict(
        main_floor_count=7,
        tower_regular_floor_count=0,
        show_enclosed_garage=False,
        accepted_height_m=None,
        prior_gba_estimate_m=campus["nominal_relative_display_height_m"],
        prior_gba_ids=campus["height_evidence_ids"],
        prior_single_volume_roof_z_m=campus["display_roof_z_m"],
        proposed_L1_threshold_z_m=L1,
        proposed_tower_dome_z_m=Z["clocktower_cap_and_dome_candidate"],
        separate_wall_parapet_and_tower=True,
    )
    basis=dict(origin_xy=hall.center.tolist(),local_east=hall.east.tolist(),local_north=hall.north.tolist(),
               grid_crs="EPSG:32649 translated to V01", vertical_reference="EGM2008 display preview only",H0_display_m=0.)
    sources=("campus_input.json","terrain_input.json.gz","evidence.json","空间方案.json","取证计算.json","邻楼保存版回读.json")
    base.update(scene="Campus_Zhongshan_474",collection="Campus_Model",design_revision="ZS474_WHITEMODEL_01",
                building_number=474,profile_approved=False,active_display_profile=None,coordinate_condition=basis,
                basis=basis,frozen_height_reference=methods,
                levels=[dict(id=level,floor_z_m=z,state="inferred",program_state="documented_above_grade_floor")
                        for level,z in LEVELS.items()],
                original_outline=campus["frozen_plan"],display_wall_outline_local=list(hall.footprint.exterior.coords),
                rooms=list(hall.rooms.values()),paths=hall.paths,site_contacts=hall.site_contacts,control_points=hall.control_points,
                site=hall.site,stair_flights=hall.stairs,doors=hall.doors,room_doorway_samples=hall.transition_notes,signs=hall.signs,
                documented_unknowns=["office and service phase distribution","official absolute elevation and isolated clock-tower height",
                                    "detailed present-day west wall and roof survey","garage geometry and in-building connection"],
                sources_sha256={name:sha(HERE/name) for name in sources},
                room_count_by_floor=dict(Counter(row["level"] for row in hall.rooms.values())))
    return base


def main():
    started=time.monotonic()
    hall=Hall()
    build_site(hall)
    print("Frozen-grade display, three real approaches and open west courtyard built",flush=True)
    build_shell(hall)
    print("C-shaped shell, glazed fronts, linked roof deck and separately built tower complete",flush=True)
    build_interiors(hall)
    print("Seven structural floors, stair cores, clear doorways, administration and service fixtures complete",flush=True)
    data=manifest(hall)
    rows=[{k:v for k,v in item.items() if k!="parts"}|combined(item["parts"])
          for item in hall.meshes.values() if item["parts"]]
    write("model.json",data)
    raw={"part_id":data["part_id"],"palette":PALETTE|{"letter":(.580,.607,.582)},"objects":rows,
         "instanced_meshes":hall.prototypes,"instances":hall.instances}
    with (HERE/"model_meshes.json.gz").open("wb") as out:
        with gzip.GzipFile(fileobj=out,mode="wb",compresslevel=5,mtime=0) as stream:
            stream.write(json.dumps(raw,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8"))
    print(f"{len(rows)} assembled meshes, {len(hall.instances)} linked physical fixtures, {len(hall.paths)} walking routes, "
          f"{time.monotonic()-started:.1f}s",flush=True)


if __name__=="__main__":
    main()

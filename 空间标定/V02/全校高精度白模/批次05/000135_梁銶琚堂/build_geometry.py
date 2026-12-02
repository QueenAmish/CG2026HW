"""Generate the editable mesh input and recorded architectural checks for Liang Qiuju Hall."""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
import time
from collections import Counter

sys.dont_write_bytecode=True
from lq_common import HERE, L1, L2, PALETTE, TECH, Hall, combined, write
from lq_rooms import build_rooms, declare_rooms
from lq_shell import build_shell
from lq_site import build_site
from lq_theatre import build_theatre


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def manifest(hall):
    c=hall.campus
    geometry_status={"active_display_profile":None,"site_local_contact_preview":True,
                     "vertical_datum":"EGM2008 display","building_measured_absolute_height":None}
    design=c["display_roof_z_m"]
    base={k:c[k] for k in ("part_id","entity_id","geometry_revision","true_base_H_m","true_height_m","osm_id","name")}
    seats=Counter(row["level"] for row in hall.seat_checks)
    assert seats=={"L1":981,"L2":462}
    assert all(x["fixture_ids"] or x["use"]=="circulation" for x in hall.rooms.values())
    sources=("campus_input.json","terrain_input.json.gz","evidence.json","空间方案.json","取证计算.json","牌匾描边.json")
    base.update(scene="Campus_Liang_Qiuju_Hall",collection="Campus_Model",design_revision="LQ_WHITEMODEL_01",
              profile_approved=False,coordinate_condition=geometry_status,
              levels=[dict(id=k,floor_z_m=z,state="inferred",program_state="limited_service_candidate" if k=="TECH" else "official_public_level")
                      for k,z in (("L1",L1),("L2",L2),("TECH",TECH))],
              basis=dict(origin_xy=hall.center.tolist(),local_east=hall.east.tolist(),local_north=hall.north.tolist(),
                         grid_crs="EPSG:32649 translated to V01",vertical_reference="EGM2008 display only",H0_display_m=0.),
              frozen_height_reference=dict(old_display_relative_height_m=c["nominal_relative_display_height_m"],old_display_roof_z_m=design,
                                           official_measured=None,unapproved_gba_relative_m=20.27,gba_evidence_id="SYSU-SC-DRAFT-HEIGHT-000145"),
              original_outline=c["frozen_plan"],display_wall_outline_local=list(hall.footprint.exterior.coords),
              auditorium_capacity=dict(official_total_column=hall.plan["auditorium"]["official_overview_reported_count"],
                                       official_reported_by_level=dict(seats),computed_sum=sum(seats.values()),
                                       official_difference_count=hall.plan["auditorium"]["official_difference_count"],
                                       source_id="LQ-FACILITY26",model_basis="per_floor_reported_counts"),
              rooms=list(hall.rooms.values()),paths=hall.paths,site_contacts=hall.site_contacts,control_points=hall.control_points,
              site=hall.site,seats=hall.seat_checks,stair_flights=hall.stairs,screen_checks=hall.screen_checks,
              doors=hall.doors,independent_candidates=hall.transition_notes,signs=hall.signs,
              source_sha256={name:sha(HERE/name) for name in sources})
    return base


def main():
    time0=time.monotonic()
    hall=Hall()
    declare_rooms(hall)
    build_site(hall)
    print("Site surfaces and contacts complete",flush=True)
    build_shell(hall)
    print("Exterior shell, openings, eaves and roofs complete",flush=True)
    build_theatre(hall)
    print("Raked stalls, balcony, fixed stage and seating complete",flush=True)
    build_rooms(hall)
    print("Lobby, WC, wings, boardrooms and technical geometry complete",flush=True)
    data=manifest(hall)
    rows=[]
    for item in hall.meshes.values():
        row={k:v for k,v in item.items() if k!="parts"}
        if item["parts"]:
            rows.append(row | combined(item["parts"]))
    write("model.json",data)
    raw={"part_id":data["part_id"],"palette":PALETTE|{"letter":(.633,.646,.605)},"objects":rows,
         "instanced_meshes":hall.prototypes,"instances":hall.instances}
    with (HERE/"model_meshes.json.gz").open("wb") as h:
        with gzip.GzipFile(fileobj=h,mode="wb",compresslevel=5,mtime=0) as stream:
            stream.write(json.dumps(raw,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8"))
    print(f"{len(rows)} unique mesh groups, {len(hall.instances)} editable mesh instances, {len(hall.paths)} actual walking routes, {time.monotonic()-time0:.2f} sec")


if __name__=="__main__":
    main()

"""Turn the four saved triangle sets into separate indoor, terrain and outdoor interfaces."""

from collections import Counter
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import MultiPolygon, mapping


HERE=Path(__file__).resolve().parent
CRS={"type":"name","properties":{"name":"V01 local metres"}}
SNAP=1.e-6


def feature(shape,meta):
    return {"type":"Feature","properties":meta,"geometry":mapping(sh.orient_polygons(shape))}


def solid_regions(geometry):
    pieces=[p for p in sh.get_parts(geometry) if p.geom_type=="Polygon" and p.area>1.e-6]
    if not pieces:
        return MultiPolygon()
    return pieces[0] if len(pieces)==1 else MultiPolygon(pieces)


def projection(values):
    pts=np.asarray(values,dtype=np.float64)
    return solid_regions(sh.union_all(sh.polygons(pts[:,:,:2]),grid_size=SNAP))


def write(path,features):
    data={"type":"FeatureCollection","crs":CRS,"features":features}
    (HERE/path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")


def extract(part):
    peer={k:part[k] for k in ("part_id","source_path","model_sha256","geometry_revision")}
    contact={name:projection(v["triangles"]) for name,v in part["outdoor"].items()}
    exclusion=sh.union_all(list(contact.values()),grid_size=SNAP)
    within_body=MultiPolygon()
    indoor=[]
    outside=[]
    for name,shape in contact.items():
        outside.append(feature(shape,{**peer,"source_component":name,"scope":"outdoor receiving works",
                                      "outdoor_area_m2":shape.area,
                                      "source_face_indices":part["outdoor"][name]["source_face_indices"]}))
    notes=[]
    for base in sorted(part["floors"],key=lambda item:item["slab_m"]):
        footprint=projection(base["triangles"])
        after_entry=sh.difference(footprint,exclusion,grid_size=SNAP)
        protected=solid_regions(sh.difference(after_entry,within_body,grid_size=SNAP))
        notes.append({"source_component":base["component_id"],"level":base["level"],"slab_m":base["slab_m"],
                      "saved_walkable_face_projection_m2":footprint.area,
                      "overlap_with_outdoor_support_projection_m2":footprint.intersection(exclusion).area,
                      "indoor_lowest_zone_m2":protected.area})
        if protected.is_empty:
            continue
        meta={**peer,**notes[-1],"role":"indoor_minimum_slab_elevation",
              "source_face_indices":base["source_face_indices"],
              "room_ids":part["room_ids_by_floor"].get(base["level"],[]) if base["level"]!="A1_tier" else ["A1-101"]}
        indoor.append(feature(protected,meta))
        within_body=sh.union_all([within_body,protected],grid_size=SNAP)
    with np.load(HERE/part["terrain_npz"]) as source:
        surface=projection(source["vertices"][source["faces"]])
    terrain=feature(surface,{**peer,"source_component":part["terrain_component"],"npz":part["terrain_npz"],
                             "projection_area_m2":surface.area,"geometry":part["terrain_counts"],
                             "definition":"XY union of saved actual ground-support triangle projections"})
    report={**peer,"floor_components":notes,"indoor_protection_total_m2":within_body.area,
            "indoor_zone_count":len(indoor),"terrain_projection_m2":surface.area,
            "terrain_source_component":part["terrain_component"],"stored_outdoor_contact_components":list(contact),
            "preserved_footings_and_canopies":part["foundation_keep"],
            "outdoor_intersects_protection_m2":within_body.intersection(exclusion).area}
    if report["outdoor_intersects_protection_m2"]>1.e-5:
        raise RuntimeError(f"Protection incorrectly overlaps an outdoor floor surface: {part['part_id']}")
    return indoor,outside,terrain,report


def write_active_display_projection():
    review=json.loads((HERE/"R09既验场地显示替件回读.json").read_text(encoding="utf8"))
    source=review["parts"]["000011"]
    with np.load(HERE/source["npz"]) as data:
        footprint=projection(data["vertices"][data["faces"]])
    display=feature(footprint,{
        "part_id":"SYSU-SC-DRAFT-PART-000011",
        "part_number":"000011",
        "source_component":source["source_component"],
        "source_scene_sha256":source["source_scene_sha256"],
        "source_collection":source["saved_display_collection"],
        "npz":source["npz"],
        "npz_fields":["vertices","faces","original_polygon_index"],
        "library_path":"R09既验场地显示替件.blend",
        "library_sha256":review["library_sha256"],
        "library_object":source["new_library_object"],
        "projection_area_m2":footprint.area,
        "definition":"XY union of saved R09 R05 display terrain triangles; use instead of the full authored 011 ground projection",
    })
    omitted=review["parts"]["000010"]
    project={"type":"FeatureCollection","crs":CRS,"features":[display],"display_actions":[{
        "part_id":"SYSU-SC-DRAFT-PART-000010",
        "source_component":omitted["source_component"],
        "source_scene_sha256":omitted["source_scene_sha256"],
        "source_collection":omitted["saved_display_collection"],
        "action":"hide the original open thin paving and use the continuous TIN underlay",
        "terrain_cut":None,
        "archive_reason":omitted["R08_record"]["reason"],
    }]}
    (HERE/"R09活动场地替件投影.geojson").write_text(json.dumps(project,ensure_ascii=False,indent=2),encoding="utf8")
    print("000011 R09 R05 active ground",footprint.area,footprint.bounds,flush=True)


if __name__=="__main__":
    data=json.loads((HERE/"取证暂存/四栋保存接地网格源.json").read_text(encoding="utf8"))
    reports={k:extract(row) for k,row in data.items()}
    write("室内地表保护域.geojson",[f for x in reports.values() for f in x[0]])
    write("室外接地保留域.geojson",[f for x in reports.values() for f in x[1]])
    write("建筑自带地表投影.geojson",[x[2] for x in reports.values()])
    (HERE/"室内外接地接口读数.json").write_text(json.dumps({k:x[3] for k,x in reports.items()},ensure_ascii=False,indent=2),encoding="utf8")
    for k,x in reports.items():
        print(k,x[3]["indoor_protection_total_m2"],x[3]["terrain_projection_m2"],
              Counter(f["properties"]["slab_m"] for f in x[0]),flush=True)
    write_active_display_projection()

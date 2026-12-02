"""Build Lu You Hall's source-tagged geometric payload and world-frame controls."""

import gzip
import hashlib
import json

from design import C, E, EAST, NORTH, ORIGIN, PREVIEW, ROOT, Z, registry
from exterior import gallery_bands, lower, roof
from interior import floor_rooms, floorplates, paths, stairs
from ground import Terrain, entry_steps, north_south_context


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate():
    g=registry()
    field=Terrain()
    contacts,forming=north_south_context(g,field)
    entry,tread_specs=entry_steps(g,field)
    lower(g)
    gallery_bands(g)
    roof(g)
    plans=floorplates(g)
    room_layouts=floor_rooms(g)
    traces=stairs(g)
    tours=paths(g,entry,traces,room_layouts)
    emitted=list(g.rows_world())
    index={r["id"]:r for r in emitted}
    names=("floor-L1","floor-L5","roof-closed-surfaces","east-three-stone-treads",
           "openings-east","north-eaves-plaque","l2-demo-islands","l5-library-shelves-and-table")
    anchors=[{"component_id":name,"vertex_index":0,"expected_xyz":index[name]["vertices"][0]} for name in names]
    metadata={
        **{k:C[k] for k in ("part_id","entity_id","geometry_revision","osm_id")},
        "scene":"陆祐堂 565 | Luk Yau Hall","collection":"Campus_Model",
        "source_facts_unchanged":True,
        "official_name":E["current_official_name"],"display_name":E["current_official_name"],
        "campus_number":E["campus_number"],"name_aliases":E["names"],
        "white_model_display_status":"review_candidate",
        "approved_display_profile":None,"measured_base_H_m":None,"measured_building_height_m":None,
        "coordinates":C["coordinates"],
        "levels":[{"id":level,"floor_z_m":z,"state":"inferred"} for level,z in Z.items()],
        "rooms":g.rooms,"site_contacts":contacts,"control_points":anchors,"paths":tours,
        "design_representation":{
            "basis":{"origin":list(ORIGIN),"x_hat":list(EAST),"y_hat":list(NORTH)},
            "local_coordinates":"X east along the long facade, Y north along its perpendicular. Both centred in the building.",
            "working_outline_id":"565-WHITE-DISPLAY-01",
            "design_candidate":PREVIEW,
            "site_forming_display_only":dict(forming,**tread_specs),
            "floor_areas_m2":{level:shape.area for level,shape in plans.items()},
            "room_layout_local":room_layouts,
            "east_portal_axis_v_m":0.,
            "historical_name_and_approvals_preserved":True,
        },
        "input_sha256":{name:digest(ROOT/name) for name in ("campus_input.json","terrain_input.json.gz","evidence.json")},
    }
    for name,checksum in E["input_sha256"].items():
        if metadata["input_sha256"][name]!=checksum:
            raise ValueError(f"Frozen input changed: {name}")
    with gzip.open(ROOT/"geometry.json.gz","wt",encoding="utf-8",compresslevel=4) as handle:
        json.dump(emitted,handle,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    (ROOT/"model.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(f"{len(emitted)} components, {len(g.rooms)} spaces, {sum(len(v['faces']) for v in emitted):,} faces")


if __name__=="__main__":
    generate()

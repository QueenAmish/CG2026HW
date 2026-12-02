"""Reproduce the editable, metre-scale candidate for Chit Sang Hall."""
import gzip
import hashlib
import json

from design import A,B,BASE,CAL,EAST,INPUT,NORTH,ORIGIN,ROOT,Z,assign_rooms,read,registry
from facades import shell
from interior_plan import plates,room_walls,stairs,furnishings,paths
from roof_shell import roof
from site_display import Terrain,add_context


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    expected=CAL["inputs_sha256"]
    for name,h in expected.items():
        if sha(ROOT/name)!=h:
            raise ValueError(f"Frozen input changed {name}")
    model=registry()
    terrain=Terrain()
    contacts,grade,north_path,south_path=add_context(model,terrain)
    shell(model)
    roof_stats,ornaments=roof(model)
    polygons=plates(model)
    layout=assign_rooms()
    room_walls(model,layout)
    flight=stairs(model)
    depths=furnishings(model,layout)
    walkthrough=paths(model,layout,flight,north_path,south_path,depths)
    controls=[]
    for key,index in (
        ("brick-north-wall",0),("brick-east-wall",0),("brick-south-wall",0),
        ("north-entry-step",0),("floor-L2",0),("floor-L4",0),("roof-closed-shell",1722)):
        controls.append({"component_id":key,"vertex_index":index,
                         "expected_xyz":model.out(*model.rows[key]["vertices"][index])})
    rooms=[r.report() for group in layout.values() for r in group]
    data={
        **{k:INPUT[k] for k in ("part_id","entity_id","geometry_revision","osm_id")},
        "display_name":"哲生堂","campus_number":571,
        "name_aliases":[{"name":"Chit Sang Hall","source_id":"ZS-08"},
                        {"name":"岭南大学工学院","source_id":"ZS-02"},
                        {"name":"燕子楼","source_id":"ZS-04"}],
        "scene":"哲生堂 571 | Chit Sang Hall","collection":"Campus_Model",
        "white_model_status":"review_candidate","true_base_H_m":None,"true_height_m":None,
        "active_display_profile":None,"coordinates":INPUT["coordinates"],
        "levels":[{"id":k,"floor_z_m":v,"state":"inferred",
                   "use_reference_state":"documented" if k=="L4" else "mixed"} for k,v in Z.items()],
        "rooms":model.rooms,"paths":walkthrough,"site_contacts":contacts,"control_points":controls,
        "design_representation":{
            "geometry_preview_id":"571-WHITE-MODEL-PREVIEW-01",
            "basis":{"origin":ORIGIN.tolist(),"x_hat":EAST.tolist(),"y_hat":NORTH.tolist()},
            "frozen_R001":CAL["frozen"],"display_envelopes":CAL["candidate_polygons"],
            "estimated_dimensions":CAL["candidate_display_profile"],
            "physical_wall_reference_uv_m":[[-A,-B],[A,B]],
            "site_grading":grade,"roof_layout":roof_stats,
            "room_layout":rooms,"rooms_partition_status":"inferred even when room numbers and uses are documented",
            "floor_area_display_m2":{k:v.area for k,v in polygons.items()},
            "ornament_interfaces":ornaments,
            "roof_height_status":"photo-estimated prototype with gables. Differences relative to the old flat block are independently documented.",
        },
        "input_sha256":{**expected,"evidence.json":sha(ROOT/"evidence.json"),
                        "证据校准.json":sha(ROOT/"证据校准.json"),"匾额描摹.json":sha(ROOT/"匾额描摹.json"),
                        "脊兽侧影.json":sha(ROOT/"脊兽侧影.json")},
    }
    with gzip.open(ROOT/"geometry.json.gz","wt",encoding="utf-8",compresslevel=4) as target:
        target.write("[")
        for i,row in enumerate(model.rows_world()):
            if i:
                target.write(",\n")
            json.dump(row,target,ensure_ascii=False,separators=(",",":"),allow_nan=False)
        target.write("]\n")
    (ROOT/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    (ROOT/"屋脊独立替换接口.json").write_text(json.dumps(ornaments,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(len(model.rows),"mesh groups;",len(model.rooms),"rooms and managed passages;",
          f"{sum(len(r['faces']) for r in model.rows.values()):,} faces;","grade",grade)


if __name__ == "__main__":
    main()

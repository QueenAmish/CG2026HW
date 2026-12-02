"""Generate the measured-reference 586 white-model mesh input."""
import gzip
import hashlib
import json

from design import A,B,CAL,INPUT,O,ROOT,X,Y,Z, floor_schedule, register
from exterior import shell
from interior import BUST_ANCHOR,BUST_TOP,decor,floors,lights,room_wall_scene,stairs,trails
from roof import roof
from site_display import Terrain,grading_scene


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    checks=CAL["inputs_sha256"]
    for name,value in checks.items():
        if sha(ROOT/name)!=value:
            raise ValueError(f"Frozen input {name} changed")
    g=register()
    terrain=Terrain()
    contacts,earth,entE,entW=grading_scene(g,terrain)
    shell(g)
    vault=roof(g)
    plates=floors(g)
    program=floor_schedule()
    room_wall_scene(g,program)
    lights(g,program)
    stairs_in=stairs(g)
    decor(g,program)
    walks=trails(g,program,stairs_in,entE,entW)
    references=[]
    for name,i in (("base-east-bearing",0),("base-north-bearing",0),("base-west-bearing",0),
                   ("floor-L6",0),("flat-roof-deck",0),("entry-east-steps",0),("barrel-sky-panels",426)):
        references.append({"component_id":name,"vertex_index":i,"expected_xyz":g.out(*g.rows[name]["vertices"][i])})
    data={
        **{k:INPUT[k] for k in ("part_id","entity_id","geometry_revision","osm_id")},
        "display_name":"伍沾德堂","building_number":586,"campus_number":586,
        "name_aliases":[{"name":"岭南行政中心","source_id":"WZ-02"},{"name":"J. T. WU HALL","source_id":"WZ-04"}],
        "scene":"伍沾德堂 586 | J. T. Wu Hall","collection":"Campus_Model","white_model_status":"review_candidate",
        "true_base_H_m":None,"true_height_m":None,"active_display_profile":None,
        "coordinates":INPUT["coordinates"],"input_sha256":{**checks,"evidence.json":sha(ROOT/"evidence.json"),
                                    "证据校准.json":sha(ROOT/"证据校准.json")},
        "levels":[{"id":k,"floor_z_m":z,"state":"inferred","level_present":"documented"} for k,z in Z.items()],
        "rooms":g.rooms,"site_contacts":contacts,"control_points":references,"paths":walks,
        "design_representation":{
           "geometry_preview_id":"586-WHITE-MODEL-PREVIEW-01","basis":{"origin":O.tolist(),"x_hat":X.tolist(),"y_hat":Y.tolist()},
           "coordinates_state":"X displayed in building script equals reference v; Y equals -u.",
           "area_m2":plates,"proposed_enclosures":CAL["candidate_outlines"],
           "plan_uses":[row.as_dict() for part in program.values() for row in part],
           "display_candidate":CAL["display_candidate"],"shadow_roof":vault,"site_grade":earth,
           "known_and_inferred_room_placement":"Room identities from published lists; positions are spatial design candidates.",
           "bust_mount":{"position_in_local_frame_m":[*BUST_ANCHOR,BUST_TOP],"world_position_m":g.out(*BUST_ANCHOR,BUST_TOP),
                         "height_candidate_m":.635,"width_visual_m":.83,"depth_visual_m":.50,
                         "facing":"negative local Y / east","photographic_match":"WZ-21","measured":False},
        },
    }
    with gzip.open(ROOT/"geometry.json.gz","wt",encoding="utf-8",compresslevel=4) as target:
        target.write("[")
        for i,row in enumerate(g.rows_world()):
            if i:
                target.write(",\n")
            json.dump(row,target,ensure_ascii=False,separators=(",",":"),allow_nan=False)
        target.write("]\n")
    (ROOT/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(f"{len(g.rooms)} spaces / {len(walks)} routes / {len(g.rows)} mesh groups",
          sum(len(row["faces"]) for row in g.rows.values()),earth)


if __name__=="__main__":
    main()

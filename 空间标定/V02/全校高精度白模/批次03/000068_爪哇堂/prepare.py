"""Emit the reproducible actual meshes and navigation evidence before Blender save."""

import gzip
import hashlib
import json

from design import C,E,O,PREVIEW,ROOT,TOP_BODY,U,V,Y0,Z,registry
from exterior import PLAQUE_FACE_V,PLAQUE_X,PLAQUE_Z,fourth,north,other_faces
from ground import Terrain,context,entry_steps
from interior import floorplates,rooms,routes,staircases
from roof import HipRoof,main_roof


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    scene=registry()
    T=Terrain()
    contacts,grading=context(scene,T)
    steps,info=entry_steps(scene,T)
    north(scene)
    other_faces(scene)
    H=HipRoof()
    fourth(scene,H)
    main_roof(scene,H)
    plates=floorplates(scene)
    L=rooms(scene)
    paths=routes(scene,steps,staircases(scene),L)
    meshes=list(scene.rows_world())
    book={row["id"]:row for row in meshes}
    samples=("north-bearing-wall","lower-wall-east","lower-wall-south","floor-L1",
             "north-west-closed-steps","north-east-closed-steps","hipped-roof-surface","floor-L4")
    verification=[dict(component_id=key,vertex_index=0,expected_xyz=book[key]["vertices"][0]) for key in samples]
    data={
        **{k:C[k] for k in ("part_id","entity_id","geometry_revision","osm_id")},
        "display_name":E["display_name"],"campus_number":E["campus_number"],"name_aliases":E["name_aliases"],
        "scene":"爪哇堂 555 | Java Hall","collection":"Campus_Model","white_model_status":"review_candidate",
        "true_base_H_m":None,"true_height_m":None,"active_display_profile":None,"frozen_data_unchanged":True,
        "coordinates":C["coordinates"],"stable_identity_source_ids":["JH-01","JH-02","JH-03","JH-14"],
        "levels":[{"id":k,"floor_z_m":v,"state":"inferred"} for k,v in Z.items()],
        "rooms":scene.rooms,"paths":paths,"site_contacts":contacts,"control_points":verification,
        "design_representation":{
            "basis":{"origin":list(O),"x_hat":list(U),"y_hat":list(V),"shift_from_north_reference_m":Y0},
            "candidate":PREVIEW,"actual_room_bounds_local_preview":L,"geometry_preview_id":"555-WHITE-DISPLAY-01",
            "floor_geometry_area_m2":{k:V.area for k,V in plates.items()},
            "plaque_engraving_setup":{"source_ids":["JH-02","JH-05","JH-07","JH-21"],
                                     "face_v_m":PLAQUE_FACE_V,"x_m":PLAQUE_X,"z_m":PLAQUE_Z,
                                     "letter_depth_display_m":.019},
            "l4_structure_bounds_center_local_m":list(TOP_BODY.bounds),
            "grading_preview":grading,"portal_approach_display":info,
            "height_reference_roles":"Working scene values are display heights; survey baseline remains unassigned.",
        },
        "input_sha256":{name:sha(ROOT/name) for name in ("campus_input.json","terrain_input.json.gz","evidence.json")},
    }
    for name,hash_value in E["input_sha256"].items():
        if data["input_sha256"][name]!=hash_value:
            raise ValueError(f"Frozen file changed: {name}")
    with gzip.open(ROOT/"geometry.json.gz","wt",encoding="utf-8",compresslevel=4) as out:
        json.dump(meshes,out,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    (ROOT/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(f"{len(meshes)} mesh groups, {len(scene.rooms)} spaces, {sum(len(r['faces']) for r in meshes):,} faces")


if __name__=="__main__":
    main()

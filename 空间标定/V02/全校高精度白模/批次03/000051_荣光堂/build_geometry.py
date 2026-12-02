"""Build reproducible local geometry from the reviewed spatial and photograph evidence."""

import gzip
import hashlib
import json
import time

from shapely.geometry import mapping

from rong_common import COLORS, EAVE, FLOORS, FOOTPRINT, HERE, RIDGE, ROOF, SceneData, dump
from rong_roof import build_roof
from rong_rooms import interior
from rong_sculpture import sculpture
from rong_shell import shell
from rong_site import build_site


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def basis_manifest(model):
    # The nominated EPSG and V01 origin are carried by the parent campus inputs.
    return {"origin_xy":model.origin.tolist(),"local_east":model.east.tolist(),"local_north":model.north.tolist(),
            "horizontal_crs":"EPSG:32649 translated to V01","units_m":1.,
            "vertical_datum":"EGM2008 campus display","display_h0_m":0.}


def paperwork(model):
    prj=model.campus
    levels=[{"id":lv,"floor_z_m":z,"state":"inferred","evidence_ids":["RG-ALUMNI-B1","RG-CE"] if lv=="B1"
                else ["RG-FOUND","RG-ALUMNI-GUEST","RG-SITE"],
             "geometry_layer":"historic_lower_floor_candidate" if lv=="B1" else "lodging_white_model"}
            for lv,z in FLOORS.items()]
    payload={key:prj[key] for key in ("part_id","entity_id","geometry_revision","osm_id","true_base_H_m","true_height_m")}
    payload.update({
      "model_name":"荣光堂","source_item":"荣光堂（Wing Kwong Hall）",
      "scene":"Campus_Rongguang_Hall","collection":"Campus_Model","basis":basis_manifest(model),
      "display_profile_approved":False,"design_revision":"RG_WHITEMODEL_DISPLAY_01",
      "historical_2021_courtyard_default_visible":False,
      "levels":levels,"rooms":list(model.rooms.values()),"paths":model.paths,
      "control_points":model.anchors,"site_contacts":model.contacts,
      "thresholds":model.thresholds,"roof_ports":model.roof_ports,"landmarks":model.landmarks,
      "signs":model.signs,"guest_count":33,"guest_count_evidence":["RG-FOUND","RG-ALUMNI-GUEST","RG-MSE"],
      "guest_fitout_epoch":"2001 改接待后；房型参考 2024 年；单独复原 2019 访谈特征，西附体采用 2026 年咖啡业态",
      "modern_exterior_epoch":"2021 to 2026 evidence",
      "roof":{"eave_z_m":EAVE,"main_ridge_z_m":RIDGE,"height_state":"photo_estimated_display",
              "projected_eave_boundary_local":list(ROOF)},
      "frozen_height":{"nominal_v02_relative_preview_m":prj["nominal_relative_display_height_m"],
                       "nominal_v02_roof_z_m":prj["display_roof_z_m"],
                       "frozen_evidence_ids":prj["height_evidence_ids"],
                       "gba_model_estimate_m":8.386,"reviewed_true_height":None},
      "comparison":{"candidate_walls_with_cafe_local":mapping(FOOTPRINT),"candidate_area_m2":FOOTPRINT.area,
                     "comparison_report":"取证计算.json","visual":"取证平面与高程剖面.png",
                     "geometry_is_independent_display_revision":True},
      "components":len(model.meshes)+len(model.signs),
      "sources_sha256":{name:digest(HERE/name) for name in ("campus_input.json","terrain_input.json.gz","evidence.json")},
    })
    dump("model.json",payload)
    return payload


def build():
    model=SceneData()
    start=time.monotonic()
    _, surface=build_site(model)
    shell(model,surface)
    build_roof(model)
    interior(model)
    sculpture(model,surface)
    print("georeferenced geometry",len(model.meshes),"components,",len(model.rooms),"spaces",len(model.paths),"paths",
          round(time.monotonic()-start,2),"s",flush=True)
    meta=paperwork(model)
    target=HERE/"model_meshes.json.gz"
    with target.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw,mode="wb",mtime=0,compresslevel=4) as f:
            f.write(json.dumps({"part_id":meta["part_id"],"palette":COLORS,"rows":list(model.meshes.values())},
                               separators=(",",":"),ensure_ascii=False).encode("utf-8"))
    print(target.name,target.stat().st_size,"bytes",flush=True)


if __name__=="__main__":
    build()

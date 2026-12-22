"""Build local-metre interior protection domains from the reopened slab triangles."""

import json
from pathlib import Path

import shapely as sh
from shapely.geometry import MultiPolygon, Polygon, mapping


HERE=Path(__file__).resolve().parent
CRS={"type":"name","properties":{"name":"V01 local metres"}}
PRECISION=.000001


def union_triangles(t):
    parts=[]
    for triangle in t:
        p=Polygon([q[:2] for q in triangle])
        if p.area>1e-9:
            parts.append(p)
    return sh.union_all(parts,grid_size=PRECISION)


def polygons(shape):
    return [p for p in sh.get_parts(shape) if p.geom_type=="Polygon" and p.area>.0002]


def exterior_works(part, group):
    result={}
    for key,triangles in part[group].items():
        p=union_triangles(triangles)
        if not p.is_empty:
            result[key]=p
    return result


def polygon_projection(shape):
    p=polygons(shape)
    if not p:
        raise ValueError("No protected polygon from saved opaque slab surfaces")
    return sh.orient_polygons(p[0] if len(p)==1 else MultiPolygon(p))


def build(part):
    caps={k:union_triangles(row["triangles_xyz"]) for k,row in part["floors"].items()}
    outside=exterior_works(part,"outside_ground_works")
    above=exterior_works(part,"overhead_works")
    lowest=min(part["floors"],key=lambda k:part["floors"][k]["nominal_level_z"])
    opened_shaft_areas=[]
    if "B1" in caps:
        # The enclosed switchbacks are rectangular holes in the original L1
        # slab. The archived B1 top face confirms the actual closed boundary.
        missing=sh.difference(caps["B1"],caps["L1"],grid_size=PRECISION)
        opened_shaft_areas=[p.area for p in polygons(missing)]
        if len(opened_shaft_areas)!=2:
            raise RuntimeError("B1 projection contains a difference beyond the two indoor shaft openings")
    excluded=sh.union_all(list(outside.values()),grid_size=PRECISION)
    interiors={k:sh.difference(p,excluded,grid_size=PRECISION) for k,p in caps.items()}
    raw=interiors[lowest]
    protected=polygon_projection(raw)
    first_floor_only=sh.difference(interiors["L1"],raw,grid_size=PRECISION)
    room_ids=part["room_ids_by_level"]
    foot=part["floors"][lowest]["nominal_level_z"]
    source_caps={k:{"component_id":row["source_component"],"polygon_indices":row["face_indices"],
                    "measured_saved_height_range_m":row["saved_slab_z_bounds"]}
                 for k,row in part["floors"].items()}
    info={"part_id":part["part_id"],"slab_m":foot,"lowest_level":lowest,
          "source_scene":part["source_file"],"source_sha256":part["source_sha256"],
          "source_geometry_revision":part["geometry_revision"],"source_slab_faces":source_caps,
          "room_ids_by_level":room_ids,"floor_elevations_m":{k:row["nominal_level_z"] for k,row in part["floors"].items()},
          "inside_area_m2":protected.area,"old_slab_area_m2":caps["L1"].area,
          "archived_slab_projection_areas_m2":{k:area.area for k,area in caps.items()},
          "interior_slab_projection_areas_m2":{k:area.area for k,area in interiors.items()},
          "first_floor_only_outside_lowest_slab_m2":float(first_floor_only.area),
          "lowest_slab_geometry_source":source_caps[lowest]["component_id"],
          "floor_opening_area_from_enclosed_stair_m2":opened_shaft_areas,
          "ground_exclusion_components":list(outside),"overhead_documentary_components":list(above),
          "outside_grade_geometry_overlap_m2":protected.intersection(excluded).area,
          "courtyard_holes_preserved":sum(len(p.interiors) for p in polygons(protected)),
          "scope":"enclosed building space on original slabs; exterior paving, steps and planters retain grade"}
    if info["outside_grade_geometry_overlap_m2"]>1.e-5:
        raise RuntimeError("Interior protection overlaps a proved exterior footprint")
    controls=[]
    for key,poly in outside.items():
        inside=poly.representative_point()
        controls.append({"part_id":part["part_id"],"source_component":key,"purpose":"outside_keep",
                         "xy_m":list(inside.coords[0]),"inside_protection":protected.covers(inside)})
    for region in polygons(protected):
        p=region.representative_point()
        controls.append({"part_id":part["part_id"],"source_component":source_caps[lowest]["component_id"],
                         "purpose":"inside_protect","xy_m":list(p.coords[0]),"inside_protection":True})
        for ring in region.interiors:
            p=Polygon(ring).representative_point()
            controls.append({"part_id":part["part_id"],"purpose":"courtyard_or_exterior_void_keep",
                             "xy_m":list(p.coords[0]),"inside_protection":False})
    if any(c["inside_protection"] for c in controls if c["purpose"]=="outside_keep"):
        raise RuntimeError("An outdoor control falls within the enclosed room footprint")
    diagnostic=[{"type":"Feature","properties":{"part_id":part["part_id"],"kind":"outdoor_ground_works",
                                                   "source_component":key},"geometry":mapping(p)}
                for key,p in outside.items()]
    features=[{"type":"Feature","properties":info,"geometry":mapping(protected)}]
    if polygons(first_floor_only):
        upper=polygon_projection(first_floor_only)
        upper_meta={**info,"slab_m":part["floors"]["L1"]["nominal_level_z"],"lowest_level":"L1",
                    "lowest_slab_geometry_source":source_caps["L1"]["component_id"],"inside_area_m2":upper.area}
        features.append({"type":"Feature","properties":upper_meta,"geometry":mapping(upper)})
    return features,controls,diagnostic


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8")


if __name__=="__main__":
    files=json.loads((HERE/"取证暂存/保护域保存网格源.json").read_text(encoding="utf8"))
    stage={k:build(p) for k,p in files.items()}
    features=[feature for group in stage.values() for feature in group[0]]
    result={"type":"FeatureCollection","crs":CRS,"features":features}
    write(HERE/"室内地表保护域.geojson",result)
    write(HERE/"室外接地保留域.geojson",{"type":"FeatureCollection","crs":CRS,
                                      "features":[f for p in stage.values() for f in p[2]]})
    write(HERE/"室内地表保护控制点.json",[c for p in stage.values() for c in p[1]])
    for f in features:
        p=f["properties"]
        print(p["part_id"],p["slab_m"],p["inside_area_m2"],p["courtyard_holes_preserved"],
              p["floor_opening_area_from_enclosed_stair_m2"],flush=True)

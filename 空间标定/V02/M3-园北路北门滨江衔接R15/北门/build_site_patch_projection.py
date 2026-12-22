"""Project saved triangulated surfaces and test coincidences in overlapping plans."""

import gzip
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import mapping
from shapely.strtree import STRtree


HERE=Path(__file__).resolve().parent
WORK=HERE/"取证暂存"
CRS={"type":"name","properties":{"name":"V01 local metres"}}
SITE_289="SITE-graded-surface"
CONTEXT="R15/CONTEXT/GROUND"
COINCIDENCE_M=1.e-4


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf8")


def source_triangles(path):
    with np.load(path) as f:
        return f["vertices"][f["faces"]]


def projected(triangles):
    return sh.polygons(triangles[:,:,:2])


def assign(upper,a,b):
    empty={"areas_overlap_m2":0.,"coplanar_overlap_m2":0.,"overlap_pairs":0}
    if len(b)==0:
        return empty,None,None
    pa,pb=projected(a),projected(b)
    i,j=STRtree(pb).query(pa,predicate="intersects")
    offer=sh.intersection(pa[i],pb[j])
    keep=sh.area(offer)>1.e-8
    i,j,offer=i[keep],j[keep],offer[keep]
    if not len(offer):
        return empty,None,None
    world,slots=sh.get_coordinates(offer,return_index=True)
    n=len(offer)
    lhs_a=np.concatenate((a[i,:,:2],np.ones((n,3,1))),axis=2)
    lhs_b=np.concatenate((b[j,:,:2],np.ones((n,3,1))),axis=2)
    eq=np.linalg.solve(lhs_a,a[i,:,2:3]).squeeze(-1)-np.linalg.solve(lhs_b,b[j,:,2:3]).squeeze(-1)
    dz=np.einsum('ij,ij->i',eq[slots,:2],world)+eq[slots,2]
    far=np.zeros(n)
    np.maximum.at(far,slots,np.abs(dz))
    same=far<=COINCIDENCE_M
    overlap=sh.union_all(offer)
    exact=sh.union_all(offer[same])
    extreme=int(np.argmax(np.abs(dz)))
    return ({"level_layer":upper,"areas_overlap_m2":float(overlap.area),
             "coplanar_overlap_m2":float(exact.area),"overlap_pairs":n,"same_plane_pairs":int(same.sum()),
             "max_observed_z_difference_m":float(abs(dz[extreme])),"max_depth_xy_m":world[extreme].tolist(),
             "overlap_bounds_xy_m":list(overlap.bounds),
             "coplanar_bounds_xy_m":list(exact.bounds) if not exact.is_empty else []},overlap,exact)


def feature(geometry,**metadata):
    return {"type":"Feature","properties":metadata,"geometry":mapping(sh.orient_polygons(geometry))}


def main():
    rows=json.loads((WORK/"自带地表来源索引.json").read_text(encoding="utf8"))
    hotel=rows["049"]
    triangles=source_triangles(HERE/hotel["npz"])
    surface=sh.orient_polygons(sh.union_all(projected(triangles)))
    assert surface.is_valid and surface.geom_type in {"Polygon","MultiPolygon"}
    hotel_feature=feature(surface,**hotel,projection_area_m2=surface.area,
                          source="XY union of the archived physical triangles, without simplification")
    out=HERE/"学人馆自带地表投影.geojson"
    write(out,{"type":"FeatureCollection","crs":CRS,"features":[hotel_feature]})
    print("049 SITE PROJECTION",surface.geom_type,surface.area,surface.bounds,flush=True)
    if "--context" not in sys.argv:
        return
    patch=source_triangles(HERE/rows["289"]["npz"])
    standalone=sh.union_all(projected(patch))
    write(HERE/"地环大楼需去重区域.geojson",{"type":"FeatureCollection","crs":CRS,
                                           "features":[feature(standalone,**rows["289"],projection_area_m2=standalone.area)]})
    with gzip.open(WORK/"二教周围保存地表三角.json.gz","rt",encoding="utf8") as f:
        raw=json.load(f)
    checked={}
    for version,values in raw.items():
        by=values["site_layers"]
        placed=np.asarray(by.get(SITE_289,[]),np.float64)
        source=placed if len(placed) else patch
        layer_keys=[key for key in by if key!=SITE_289 and key!=hotel["component_id"]]
        observations={}
        measured=[]
        for key in layer_keys:
            result,overlap,equal=assign(key,source,np.asarray(by[key],dtype=np.float64))
            observations[key]=result
            if overlap is not None:
                axes={"peer_component":key,"site_component":SITE_289,"peer_scene_sha256":values["scene_sha256"]}
                measured.append(feature(overlap,kind="visible_surface_projection_overlap",
                                        z_tolerance_m=COINCIDENCE_M,coplanar_overlap_m2=result["coplanar_overlap_m2"],**axes))
                if version!="R14" and not equal.is_empty:
                    measured.append(feature(equal,kind="both_plans_coincident_within_tolerance",
                                            z_tolerance_m=COINCIDENCE_M,**axes))
        checked[version]={"scene_sha256":values["scene_sha256"],"source_site_mesh_in_visible_layers":bool(len(placed)),
                          "archive_matches_visible_site_xyz":bool(np.array_equal(placed,patch)) if len(placed) else None,
                          "layers":observations}
        write(HERE/f"地环与{version}实叠域.geojson",{"type":"FeatureCollection","crs":CRS,"features":measured})
    result={"archive":rows["289"],"axis_units":"V01 local metres","coplanar_threshold_m":COINCIDENCE_M,
            "source_projection_area_m2":float(standalone.area),"reopened_context":checked}
    write(HERE/"二教自带地表重叠初查.json",result)
    print("289 SITE READBACK",result,flush=True)


if __name__=="__main__":
    main()

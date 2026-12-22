"""Measure the signed sports-only mesh against original frozen open-space boundaries."""

from collections import Counter
import sys
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, shape
from sports_common import DUMP, FROZEN, HERE, INDEX, MODS, ORIGINAL_SLOT, PLAN, TAGS, WORK, put, read


def frozen_fields():
    archived=read(TAGS)["open_spaces"]
    tags={item["id"]:item["osm_tags"] for item in archived}
    out={}
    for record in read(FROZEN)["open_areas"]:
        identity=record["osm_id"]
        use=tags[identity]
        sport=use.get("sport","")
        if sport or use.get("leisure") in {"stadium","track","swimming_pool","sports_centre"}:
            out[identity]=(use,sh.make_valid(shape(record["geometry_local"])))
    return out


def signed_sports():
    index=read(INDEX)
    with np.load(DUMP) as archive:
        for row in index["records"]:
            token=row["token"]
            yield row,tuple(archive[token+suffix] for suffix in ("","_face","_mat","_code"))


def polygons(geometry):
    if geometry.geom_type=="Polygon":
        if geometry.area>1e-8:
            yield geometry
    elif hasattr(geometry,"geoms"):
        for item in geometry.geoms:
            yield from polygons(item)


def frame(geometry):
    points=np.asarray(geometry.minimum_rotated_rectangle.exterior.coords)[:4]
    edges=np.roll(points,-1,axis=0)-points
    lengths=np.linalg.norm(edges,axis=1)
    first=int(np.argmax(lengths))
    axis=edges[first]/lengths[first]
    if (axis[0] if abs(axis[0])>abs(axis[1]) else axis[1])<0:
        axis=-axis
    side=np.array([-axis[1],axis[0]])
    return points.mean(axis=0),np.array([axis,side]),lengths[[first,(first+1)%4]]


def feature_poly(points):
    raw=sh.polygons(points[:,:,:2])
    return sh.union_all(raw[sh.area(raw)>1e-9],grid_size=.0001)


def survey():
    fields=frozen_fields(); coverage=[]; overlay=[]
    for row,(xyz,_,mats,codes) in signed_sports():
        if ORIGINAL_SLOT in row["slots"]:
            coverage.append(feature_poly(xyz))
        elif row["id"].split("/")[-1] in {"1100873669","1100873670","613244308","9086264"}:
            description={
                "id":row["id"],"materials":row["slots"],
                "total_area_m2":[round(float(sh.area(sh.polygons(xyz[mats==i,:,:2])).sum()),4)
                                 for i in range(len(row["slots"]))],
                "sampled_source_codes":dict(Counter(str(int(t)) for t in codes))
            }
            overlay.append(description)
    scope=sh.union_all(coverage,grid_size=.001)
    union=sh.union_all([v[1] for v in fields.values()],grid_size=.001)
    report={"source_area_m2":scope.area,"overlays":overlay,"fields":[],
            "outside_frozen_m2":scope.difference(union).area}
    for identity,(tags,geometry) in fields.items():
        center,axis,lengths=frame(geometry)
        entry={
            "id":identity,"tags":tags,"center":[round(x,3) for x in center],
            "axis":axis[0].tolist(),"length_width_m":lengths.tolist(),
            "bounds":geometry.bounds,"frozen_plan_m2":geometry.area,"ground_plan_m2":geometry.intersection(scope).area,
            "holes":[round(Polygon(ring).area,2) for poly in polygons(geometry) for ring in poly.interiors]
        }
        report["fields"].append(entry)
        print(identity,tags.get("sport") or tags.get("leisure"),geometry.geom_type,
              [round(x,1) for x in lengths],entry["center"],round(entry["ground_plan_m2"],1),entry["holes"])
    print("Outside archived fields:",round(report["outside_frozen_m2"],3))
    print("Legacy overlays:",overlay)
    print("Unmapped components:",sorted([(round(p.area,1),tuple(round(x,1) for x in p.bounds))
                                        for p in polygons(scope.difference(union)) if p.area>1],reverse=True)[:32])
    put(WORK/"实网与冻结面投影覆盖.json",report)


def verify_projected_marks():
    design=read(PLAN)
    result=[]
    for row in read(MODS)["markings"]:
        projected=np.asarray(row["vertices"])[np.asarray(row["faces"]),:2]
        triangles=sh.polygons(projected)
        summed=float(sh.area(triangles).sum())
        merged=float(sh.union_all(triangles,grid_size=1e-6).area)
        result.append({"id":row["id"],"triangles":len(triangles),
                       "draped_plan_m2":round(merged,8),"overlap_m2":round(max(0,summed-merged),8)})
    passed=max(row["overlap_m2"] for row in result)<.001
    report={"passed":passed,"triangular_meshes":result,
            "removed_overlap_by_field_m2":design["marking_plan_overlap_removed_m2"]}
    put(HERE/"标线平面消重独立核验.json",report)
    if not passed:
        raise ValueError("标线几何回读仍有共面重叠")
    return report


if __name__=="__main__":
    if "--projected" in sys.argv[1:]:
        verify_projected_marks()
    else:
        survey()

"""Measure donor ground overlap and historic site intrusion from actual scene triangles."""

import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import shape
from shapely.strtree import STRtree


HERE=Path(__file__).resolve().parent
WORK=HERE/"取证暂存"
V02=HERE.parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(V02/"M3-园北路北门滨江衔接R15/北门"))
from build_site_patch_projection import assign


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


def coefficients(cells):
    lhs=np.concatenate((cells[:,:,:2],np.ones((len(cells),3,1))),axis=2)
    return np.linalg.solve(lhs,cells[:,:,2:3]).squeeze(-1)


def lookup_heights(cells,xy):
    result=np.full(len(xy),-np.inf)
    idx,face=STRtree(sh.polygons(cells[:,:,:2])).query(sh.points(xy),predicate="intersects")
    if len(idx):
        eq=coefficients(cells)
        z=np.einsum('ij,ij->i',eq[face,:2],xy[idx])+eq[face,2]
        np.maximum.at(result,idx,z)
    return result


def report_guard(geometry,slab,previous,step=.425):
    p=shape(geometry)
    a,b,c,d=p.bounds
    xx,yy=np.meshgrid(np.arange(a+step*.5,c,step),np.arange(b+step*.5,d,step))
    xy=np.column_stack((xx.ravel(),yy.ravel()))
    xy=xy[sh.contains_xy(p,xy[:,0],xy[:,1])]
    top=lookup_heights(previous,xy)
    hit=np.isfinite(top)
    mask=(top>slab+.03)&hit
    maxima=np.argmax(np.where(mask,top,-np.inf)) if mask.any() else None
    return {"measured_points":len(xy),"terrain_hits":int(hit.sum()),"above_occupied_floor_30mm":int(mask.sum()),
            "peak_above_floor_m":float(top[maxima]-slab) if maxima is not None else None,
            "peak_world_xy_m":xy[maxima].tolist() if maxima is not None else None}


def main():
    registry=load(WORK/"R09与R15接地区域索引.json")
    guard=load(HERE/"室内地表保护域.geojson")["features"]
    donors=load(HERE/"建筑自带地表投影.geojson")["features"]
    result={}
    for edition,meta in registry.items():
        with np.load(WORK/meta["terrain_triangle_archive"]) as q:
            old={f["id"]:q["triangles"][q["source_index"]==i] for i,f in enumerate(meta["layer_components"])
                 if f["role"]=="terrain"}
        prior=np.concatenate(list(old.values()))
        usage={}
        for site in donors:
            m=site["properties"]
            part=m["part_id"]
            with np.load(HERE/m["npz"]) as q:
                original=q["vertices"][q["faces"]]
            overlaps={k:assign(k,original,cells)[0] for k,cells in old.items()}
            inside=[]
            for x in guard:
                p=x["properties"]
                if p["part_id"]==part:
                    inside.append({"slab_m":p["slab_m"],"level":p["level"],"component":p["source_component"],
                                   **report_guard(x["geometry"],p["slab_m"],prior)})
            usage[part]={"site_source_component":m["source_component"],
                         "self_site_area_m2":m["projection_area_m2"],
                         "by_other_grade_layer":{k:v for k,v in overlaps.items() if v["areas_overlap_m2"]>1.e-10},
                         "indoor_floor_checks":inside}
            print(edition,part,{k:round(v["coplanar_overlap_m2"],4) for k,v in overlaps.items() if v["areas_overlap_m2"]},
                  "over-floor",sum(x["above_occupied_floor_30mm"] for x in inside),flush=True)
        result[edition]={"scene_sha256":meta["scene_sha256"],
                         "preexisting_building_components":meta["visible_preexisting_building_components"],"parts":usage}
    (HERE/"R09与R15旧场地叠面实测.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    main()

"""Pair the 351 pavement ends with the pre-existing V01 road mesh captures."""

import gzip
import json
import numpy as np
from shapely.geometry import Point, shape
from shapely.ops import unary_union

import basis351 as b


V02=b.HERE.parents[2]
ROAD_SURVEY=V02/"M3-R18.7岭南路与北湖东岸"/"工作/沿街"
ROAD_MAP=V02/"M3-全校园环境集成"/"全校园空间要素.json"


def z_at(triangles, x, y):
    a,c,d=triangles.swapaxes(0,1)
    u,v=c-a,d-a
    xx,yy=x-a[:,0],y-a[:,1]
    div=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    ok=np.abs(div)>1e-10
    cs=(xx[ok]*v[:,1][ok]-yy[ok]*v[:,0][ok])/div[ok]
    ds=(u[:,0][ok]*yy[ok]-u[:,1][ok]*xx[ok])/div[ok]
    inside=(cs>-1e-7)&(ds>-1e-7)&(cs+ds<1+1e-7)
    if np.any(inside):
        return float((a[:,2][ok][inside]+cs[inside]*u[:,2][ok][inside]+ds[inside]*v[:,2][ok][inside]).max())
    return None


def run():
    local=json.loads((b.HERE/"site_handoff.geojson").read_text(encoding="utf-8"))
    reference=json.loads(ROAD_MAP.read_text(encoding="utf-8"))
    with gzip.open(ROAD_SURVEY/"base.json.gz","rt",encoding="utf-8") as f:
        rows=json.load(f)["ground"]
    road_names=("松园路","园东路")
    road_shapes={r["name"]:unary_union([shape(x["shape"]) for x in r["changed_segments"]])
                 for r in reference["roads"] if r["name"] in road_names}
    local_by_id={f["properties"]["id"]:f["geometry"] for f in local["features"]}
    reports=[]
    for entrance,road,direct,offset in (("post_to_Songyuan","松园路",(-1,0),.015),
                                        ("dorm_to_Songyuan","松园路",(0,-1),.015),
                                        ("shop_to_Yuandong","园东路",(1,0),.015)):
        x,y,z=local_by_id[entrance]["coordinates"]
        a,c=b.local(x,y)
        ray=b.world(a+direct[0]*offset,c+direct[1]*offset)
        samples=[]
        for row in rows:
            lo,hi=row["lo"],row["hi"]
            if lo[0]-.01<=ray[0]<=hi[0]+.01 and lo[1]-.01<=ray[1]<=hi[1]+.01:
                with np.load(ROAD_SURVEY/row["file"]) as data:
                    h=z_at(data["t"].astype("f8"),*ray)
                if h is not None:
                    samples.append((h,row["k"]))
        top,key=max(samples)
        edge=road_shapes[road].boundary.distance(Point(x,y))
        reports.append(dict(entrance=entrance,road=road,edge_v01=[x,y,z],existing_ground_hit=top,
                            hit_component=key,ray_xy=ray,road_polygon_edge_difference_m=edge,
                            grade_pair_difference_m=abs(top-z),support_offset_into_existing_road_m=offset))

    results={"source":"R18.7/工作/沿街/保存版扫描面。沿路实体仅针对给定点记录首击。",
             "road_polygon_source":str(ROAD_MAP.relative_to(V02)),"seams":reports,"pad_overlap_m2":{}}
    for piece,name in (("shop","园东路"),("dorm","松园路"),("post_approach","松园路")):
        results["pad_overlap_m2"][piece]=shape(local_by_id[piece]).intersection(road_shapes[name]).area
    results["passed"]=all(r["road_polygon_edge_difference_m"]<.014 and r["grade_pair_difference_m"]<.030 for r in reports)
    (b.HERE/"校道接点旧网配对.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(results,ensure_ascii=False))


if __name__=="__main__":
    run()

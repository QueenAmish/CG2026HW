"""Compile the documented R11 pavement outlines into cuts of the live R10 TIN."""

from collections import defaultdict
from hashlib import sha256
import gzip
import json

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape

from audit_ground import HERE, INDEX, WORK, load


GRID=.00001
R10_SHA="974ec07cb1ea08c6929f386b9a2b139435dee206d21b3864cfefe44de50339c7"
SAMPLE_AREA=box(163.,274.,485.,434.)
SOFT={0,5,10,13,19,31,42,46,52,71,99,120}
SLOTS={211:123,212:204,213:201,214:14}


def signature(xy,faces):
    data=sha256(np.asarray(xy,dtype="<f4").tobytes())
    data.update(np.asarray(faces,dtype="<i4").tobytes())
    return data.hexdigest()


def polys(geometry):
    if geometry.geom_type=="Polygon" and geometry.area>1.e-8:
        yield geometry
    else:
        for p in getattr(geometry,"geoms",()):
            yield from polys(p)


def corridor(lines,key,width):
    return lines[key].buffer(width/2,cap_style="flat",join_style="round",quad_segs=8)


def profile_domains(lines):
    main=corridor(lines,"way/301016548",3.50)
    apron=Polygon([(350.50,326.20),(351.15,319.10),(354.60,313.25),(359.55,307.93),
        (365.45,302.66),(373.70,298.65),(383.50,295.78),(396.20,293.94),
        (407.00,293.65),(418.70,294.68),(429.15,297.63),(437.35,302.07),
        (443.82,308.05),(450.60,315.12),(454.20,321.55),(451.40,325.10),
        (444.40,318.70),(435.20,312.50),(424.00,307.66),(413.00,303.70),
        (403.00,303.00),(390.80,304.20),(378.60,307.45),(369.70,312.40),
        (361.20,318.70),(356.40,325.60)])
    west_parking=Polygon([(168.05,324.85),(172.20,324.29),(178.55,323.22),
        (179.55,321.72),(178.55,318.10),(176.90,317.34),(168.62,318.58),
        (167.96,320.12),(167.55,322.66)])
    west_gym=Polygon([(365.45,397.20),(369.41,397.90),(371.70,434.25),(367.80,434.15),
                       (367.22,425.85),(366.57,416.10),(365.55,405.20)])
    east_gym=Polygon([(480.15,391.75),(483.46,391.40),(485.38,419.20),(482.17,419.57),
                       (481.30,408.40),(480.78,401.65)])
    return [
        ("R11-01","松园路西段",211,main.intersection(box(162.,274.,205.5,434.)),["OSM-548","SYSU-ROAD-2022","WEST-ORTHO"]),
        ("R11-02","松园路东段",211,main.intersection(box(327.0,273.,485.,434.)),["OSM-548","SYSU-ROAD-2022","EAST-ORTHO"]),
        ("R11-03","样板西南混凝土人行道",212,corridor(lines,"way/301016442",1.80),["OSM-442"]),
        ("R11-04","松园路南岔步道",212,corridor(lines,"way/1075559584",1.80),["OSM-584","EAST-ORTHO"]),
        ("R11-05","松涛园东侧支路",213,corridor(lines,"way/1555357798",3.50),["OSM-798","EAST-ORTHO"]),
        ("R11-06","松涛园南弧宽铺地",214,apron,["EAST-ORTHO","SONGTAO-SOUTH","SONGTAO-ORIGINAL-STAIRS"]),
        ("R11-07","善衡堂南侧短停车带",213,west_parking,["WEST-ORTHO","OSM-548"]),
        ("R11-08","体育馆西外缘车道停车带",213,west_gym,["EAST-ORTHO","DRONE-134","OSM-876"]),
        ("R11-09","球场侧车道停车带",213,east_gym,["EAST-ORTHO","OSM-875"]),
    ]


def limits_for_repairs(domains,frozen):
    protected=[shape(p["shape"]).buffer(.13) for p in frozen["mass_outlines"]
               if shape(p["shape"]).intersects(SAMPLE_AREA)]
    protected += [shape(x["geometry_local"]).buffer(.28) for x in frozen["water"]
                  if shape(x["geometry_local"]).intersects(SAMPLE_AREA)]
    stock=load(WORK/"R10地面与构件索引.json")
    markers={"south-steps","south-entrance-platform"}
    with np.load(WORK/"R10可见铺面与草脚.npz") as source:
        for row in stock["hard_objects"]:
            if row["id"] not in markers or not row["part"].endswith("000278"):
                continue
            hard=sh.polygons(source[row["key"]][:,:,:2])
            protected.append(sh.union_all(hard,grid_size=GRID).buffer(.13))
    keep_trees=[]
    near=[]
    for record in stock["tree_roots"]:
        root=Point(record["xyz"][:2])
        impacted=[key for key,_,_,poly,_ in domains if poly.distance(root)<.48]
        if impacted:
            keep_trees.append(root.buffer(.47,quad_segs=12))
            near.append({"id":record["id"],"xy_m":record["xyz"][:2],"near_regions":impacted})
    return sh.union_all(protected+keep_trees,grid_size=GRID),near


def registered_domains():
    frozen=load(INDEX)
    lines={r["osm_id"]:shape(r["geometry_local"]) for r in frozen["roads"]}
    entries=profile_domains(lines)
    exclusion,near=limits_for_repairs(entries,frozen)
    prior=Polygon()
    rows=[]
    for key,name,code,mask,sources in entries:
        shape0=sh.set_precision(mask,GRID)
        bound=shape0.intersection(SAMPLE_AREA).difference(exclusion).difference(prior)
        if bound.area<.10:
            raise ValueError(f"道路拟合后缺少完整区域 {key}")
        prior=sh.union(prior,bound,grid_size=GRID)
        rows.append({"id":key,"name":name,"code":code,"sources":sources,"domain":bound})
    return rows,near


def clipped_rows(ground,regions):
    xyz,faces,codes=ground["vertices"],ground["faces"],ground["codes"]
    xy=xyz[faces,:2]
    cover=sh.union_all([r["domain"] for r in regions],grid_size=GRID)
    a,b,c,d=cover.bounds
    candidate=(np.max(xy[:,:,0],axis=1)>=a)&(np.min(xy[:,:,0],axis=1)<=c)&(np.max(xy[:,:,1],axis=1)>=b)&(np.min(xy[:,:,1],axis=1)<=d)
    candidate&=np.isin(codes,list(SOFT))
    selected=np.flatnonzero(candidate)
    shapes=sh.polygons(xy[selected])
    tree=sh.STRtree(shapes)
    inverse=defaultdict(list)
    for region_no,region in enumerate(regions):
        q=tree.query(region["domain"],predicate="intersects")
        area=0.
        overlap=sh.intersection(shapes[q],region["domain"],grid_size=GRID)
        for i,g in zip(q,overlap,strict=True):
            if g.area<=1.e-7:
                continue
            g=sh.union_all(list(polys(g)),grid_size=GRID)
            inverse[i].append((region_no,g))
            area+=g.area
        region["changed_to_hard_area_m2"]=float(area)
    output=[]
    mean_cut_error=0.
    for i,changes in sorted(inverse.items()):
        idx=int(selected[i])
        original=shapes[i]
        residual=sh.difference(original,sh.union_all([g for _,g in changes],grid_size=GRID),grid_size=GRID)
        triangle=xy[idx]
        transform=np.linalg.inv((triangle[1:]-triangle[0]).T)
        polygons=[(-1,residual),*changes]
        new=[]
        area=0.
        for j,g in polygons:
            for poly in polys(g):
                for tri in sh.constrained_delaunay_triangles(poly).geoms:
                    if tri.area<1.e-9:
                        continue
                    coords=np.array(tri.exterior.coords)[:3,:2]
                    uv=(coords-triangle[0])@transform.T
                    u,v=uv[1]-uv[0],uv[2]-uv[0]
                    if u[0]*v[1]-u[1]*v[0]<0:
                        uv[[1,2]]=uv[[2,1]]
                    new.append([j,uv.round(12).tolist(),float(tri.area)])
                    area+=tri.area
        mean_cut_error+=abs(original.area-area)
        if not new:
            raise ValueError(f"道路裁切失去原面 {idx}")
        new.sort(key=lambda r:-r[2])
        output.append([idx,[[row,v] for row,v,_ in new]])
    return output,mean_cut_error


def main():
    rows,trees=registered_domains()
    with np.load(WORK/"R10保存地表.npz") as data:
        change,area_error=clipped_rows(data,rows)
        original=signature(data["vertices"][:,:2],data["faces"])
    report={"revision":"R11-ROAD-ENDS-R01","source_scene_sha256":R10_SHA,"ground_triangle_signature":original,
            "source_base_material_code":SLOTS,"protected_trees":trees,"clipped_source_faces":len(change),
            "sum_clipping_numerical_area_error_m2":area_error,"patches":[],"faces":change}
    for row in rows:
        print(row["id"],row["name"],row["changed_to_hard_area_m2"],row["domain"].bounds,flush=True)
        report["patches"].append({**row,"domain":mapping(row["domain"]),"plan_area_m2":row["domain"].area})
    blob=json.dumps(report,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    (HERE/"道路裁切数据.json.gz").write_bytes(gzip.compress(blob,compresslevel=6,mtime=0))
    print("R11 PLAN",len(change),area_error,"near trees",trees,flush=True)


if __name__=="__main__":
    main()

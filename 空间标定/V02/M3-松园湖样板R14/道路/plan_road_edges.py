"""Cut the proved small R14 edge fixes and real R09 approach meshes."""

import gzip
from hashlib import file_digest, sha256
import json

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Polygon, box, mapping

from plan_r14 import ASPHALT, PALE, overlap_bounds, projected, strip, triangles
from scan_r14 import HERE, WORK, R09, SOIL, read


DATA=HERE/"道路收边与接头.json.gz"
R09_TIN=R09/"接地网格/精修后连续地表.npz"
TIN_PIN="b75ac5f2eddf4fdac272c6c26a1246b0a078b1888505ad7710f02336755aa0d3"
FOREGROUND=Polygon([(372.62,403.25),(373.59,403.25),(374.05,403.62),(374.30,404.60),
                    (374.24,406.62),(374.06,407.29),(372.96,407.55),(372.78,406.35)])
WEST_INNER=strip([(465.2,367.30,375.74),(477.5,368.45,376.67),(494.5,369.18,377.75),(504.41,369.75,378.61)])
EAST_INNER=Polygon([(483.6,499.66),(485.50,499.34),(489.81,498.68),(489.81,504.52),(484.80,504.65),
                    (483.43,503.95)])
WEST_OUT=Polygon([(369.54,504.397),(379.24,504.397),(380.1,511.35),(384.11,511.39),
                  (384.11,518.47),(369.54,519.15)])
EAST_OUT=Polygon([(478.60,504.90),(478.60,501.32),(489.799,498.15),(500.65,496.88),
                  (500.65,504.36),(490.,506.21),(483.40,506.45)])


def inventory():
    d=read(WORK/"R14收边活动承托.json")
    temp=WORK/"R14收边活动承托.npz"
    with np.load(temp) as f:
        return [(r,{k:f[r["array"]+"_"+k] for k in ("tri","code","zone","slots")}) for r in d["surfaces"]],d["source_sha256"]


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def patch_inside(sources):
    specs=(
        ("W尖","浅色步带补原草尖",FOREGROUND,{0,10,13},PALE,14,101),
        ("W内","西夹道原裁边内沥青接续",WEST_INNER,{9,2},ASPHALT,2,102),
        ("E内","东夹道原裁边内接园北路",EAST_INNER,{9,2},ASPHALT,2,103),
    )
    totals={}
    changed=[]
    covers=[]
    for idx,(name,note,domain,allowed,material,code,tag) in enumerate(specs,1):
        totals[name]=0.
        covers.append([])
    for r,a in sources:
        raw=a["tri"]
        mat=np.asarray(r["materials"])[a["slots"]]
        job={}
        for idx,(name,note,domain,allowed,material,code,tag) in enumerate(specs,1):
            hit=np.flatnonzero(np.isin(a["code"],list(allowed))&(mat!=material)&overlap_bounds(raw,domain))
            for f in hit:
                old=Polygon(raw[f,:,:2])
                age=old.intersection(domain)
                if age.area<.000001:
                    continue
                if str(f) in job:
                    raise ValueError("周边整理包络重复。")
                take=list(triangles(age))
                keep=list(triangles(old.difference(domain)))
                job[str(f)]=[[idx,p] for p in take]+[[0,p] for p in keep]
                covers[idx-1].extend(take)
                totals[name]+=age.area
        if job:
            changed.append({"id":r["id"],"source_triangle_count":len(raw),
                            "source_world_triangles_sha256":sha256(raw.astype("<f4").tobytes()).hexdigest(),"faces":job})
    rows=[]
    for i,((key,note,domain,codes,material,code,tag),q) in enumerate(zip(specs,covers,strict=True),1):
        if totals[key]<.01:
            raise ValueError(f"收边域无可靠原地表差异 {key}")
        footprint=sh.union_all(sh.polygons(q),grid_size=.000002)
        rows.append({"id":key,"caption":note,"index":i,"zone":tag,"destination_code":code,
                     "destination_material":material,"area_m2":totals[key],"geometry":mapping(footprint)})
    return changed,rows


def native_faces(source,domain,lot,tag):
    verts,idx=source
    raw=verts[idx[:,:3]]
    inside=np.flatnonzero(overlap_bounds(raw,domain)&np.isin(idx[:,3],list(SOIL|{2,7,9,14,204})))
    done=[]
    hard_cover=[]
    surfaces=[]
    asphalt=0.
    soil=0.
    for k in inside:
        old=raw[k]
        tri=Polygon(old[:,:2])
        if tri.area<3.e-8 or not tri.intersects(domain):
            continue
        take=tri.intersection(domain)
        if take.area<3.e-8:
            continue
        f=idx[k,3]
        road=f in {2,9}
        soft=f in SOIL
        mode=int(f) if soft else 2 if road else 14
        if road:
            asphalt+=take.area
        if soft:
            soil+=take.area
        frame=(old[1:,:2]-old[:1,:2]).T
        for p in triangles(take):
            xy=np.array(p)
            uv=np.linalg.solve(frame,(xy-old[0,:2]).T).T
            z=old[0,2]+uv@(old[1:,2]-old[0,2])
            done.append([int(k),mode,np.column_stack([xy,z]).round(8).tolist()])
            surfaces.append(p)
            if not soft:
                hard_cover.append(p)
    if asphalt<28. or not done:
        raise ValueError(f"R09 保存地表不支持有限接头 {lot}")
    return {"id":lot,"zone":tag,"total_asphalt_projected_m2":asphalt,"original_soft_margin_m2":soil,"faces":done,
            "geometry":mapping(sh.union_all(sh.polygons(hard_cover),grid_size=.000002)),
            "ground_geometry":mapping(sh.union_all(sh.polygons(surfaces),grid_size=.000002))}


def extend(sources):
    if digest(R09_TIN)!=TIN_PIN:
        raise ValueError("R09 真地表校验值变动。")
    with np.load(R09_TIN) as data:
        v=data["vertices"]
        f=data["faces"]
    old=np.concatenate([r["tri"] for _,r in sources])
    result=[]
    for name,scope,tag in (("W北接",WEST_OUT,104),("E北接",EAST_OUT,105)):
        near=old[overlap_bounds(old,scope)]
        physical=sh.union_all(projected(near),grid_size=.000001)
        addition=scope.difference(physical)
        result.append(native_faces((v,f),addition,name,tag))
    return result


def main():
    sources,stamp=inventory()
    inside,rows=patch_inside(sources)
    out=extend(sources)
    points=[
        {"id":"W","approach_way":"way/1001934876","transfer_way":"way/301016543","old_clip":{"axis":"Y","value_m":504.4},
         "junction_xy_m":[376.907582704,515.583163959],"new_through_outer_ends_xy_m":[[369.56,516.414],[384.085,514.707]],
         "approx_new_advance_m":11.20,"status":"old R09 road TIN aligned to orthophoto road approach; corner under tree"},
        {"id":"E","approach_way":"way/1001934875","transfer_way":"way/301016543","old_clip":{"axis":"X","value_m":489.8},
         "junction_xy_m":[484.539676280,502.442279857],"new_through_outer_ends_xy_m":[[500.62,500.478]],
         "approx_new_advance_m":10.90,"status":"archival photo road track and R09 surfaced run support the east short continuation"},
    ]
    receipts={"revision":"R14-ROAD-EDGES-02","trial_R14_sha256":stamp,"r09_source_sha256":TIN_PIN,
              "existing_carriers":inside,"local_areas":rows,"native_r09_extensions":out,"network_interfaces":points}
    DATA.write_bytes(gzip.compress(json.dumps(receipts,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode(),mtime=0,compresslevel=6))
    for filename,features in (
        ("道路收边硬地.geojson",[{"type":"Feature","properties":{"id":r["id"],"r14_road_zone":r["zone"]},"geometry":r["geometry"]}
                               for r in [*rows,*out]]),
        ("园北路接头原地形.geojson",[{"type":"Feature","properties":{"id":r["id"],"r09_soft_margin_m2":r["original_soft_margin_m2"]},
                                    "geometry":r["ground_geometry"]} for r in out]),
    ):
        (HERE/filename).write_text(json.dumps({"type":"FeatureCollection","features":features},ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
    print("R14 EDGE PLAN",[(a["id"],round(a["area_m2"],3)) for a in rows],
          [(a["id"],round(a["total_asphalt_projected_m2"],3),len(a["faces"])) for a in out],flush=True)


if __name__=="__main__":
    main()

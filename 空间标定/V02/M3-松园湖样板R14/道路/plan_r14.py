"""Make road and sidewalk extents from the calibrated images and cut the saved TIN."""

from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, box, mapping, shape
from shapely.ops import unary_union

from scan_r14 import HERE, WORK, R09, Ortho, SOIL, Surface, lineage, read


GRID=.000001
ASPHALT="R12 · 沥青 · 细粒密配"
PALE="松园 · 松涛园广场大板"
SURFACE={ "asphalt":(2,ASPHALT), "pedestrian":(14,PALE) }
SUITABLE=SOIL|{1,2,7,8,9,14,15,47,100,123,130,201,203,204,213}


def strip(stations):
    return Polygon([(lhs,y) for y,lhs,rhs in stations]+[(rhs,y) for y,lhs,rhs in reversed(stations)])


def row(id_,name,kind,polygon,source):
    if not polygon.is_valid:
        raise ValueError(f"道路取证轮廓无效 {id_}")
    return {"id":id_,"name":name,"kind":kind,"geometry":polygon,"sources":source}


def observed():
    # V01 photo picks. The south asphalt/stone change is visible in WZ before
    # the broader, pale common court. Origin, pixels and widths are exported.
    west_stations=[
        (396.25,363.92,372.27),(399.25,364.03,372.51),(403.2,364.17,372.79),
        (408.1,364.45,373.15),(412.9,364.98,373.38),
        (416.9,365.32,373.55),(419.8,365.50,373.24),
    ]
    west_walk=strip([(396.95,362.72,363.86),(400.9,362.87,364.01),
                     (407.6,363.17,364.38),(413.2,363.49,364.84),(418.,363.86,365.08)])
    east_stations=[
        (433.6,476.03,484.89),(436.15,476.28,484.84),(440.4,476.66,484.31),
        (445.0,477.06,484.21),(450.0,477.49,484.01),(455.0,478.04,484.17),
        (460.0,478.40,484.58),(466.0,478.87,485.11),(471.7,479.28,485.56),
        (476.0,479.55,485.89),(482.5,478.88,486.22),(489.0,477.86,486.67),
        (495.0,477.83,487.02),(498.1,478.29,487.10),(504.40,479.00,487.40),
    ]
    east_walk=strip([(444.90,471.28,476.54),(445.65,471.37,476.66),(448.67,471.58,476.95),
                     (449.87,471.67,477.06),(451.1,471.73,477.11)])
    court=Polygon([(482.36,392.24),(483.25,392.07),(484.98,392.52),(484.98,397.91),
                   (483.33,398.45),(482.54,398.32)])
    notch=Polygon([(471.96,388.85),(473.14,388.91),(473.16,390.20),(472.98,390.93),
                   (472.11,391.28),(471.91,390.87)])
    a=[
        row("W1","369 西夹道南段连续沥青与停车侧带基面","asphalt",strip(west_stations),["GO19","AIR24","BUS22"]),
        row("W2","西夹道南段草侧浅硬步带","pedestrian",west_walk,["GO19","AIR21","AIR24"]),
        row("E1","369 东夹道北段连续沥青","asphalt",strip(east_stations),["GO19","AIR21","GYM21"]),
        row("E2","东夹道馆侧人行带断点","pedestrian",east_walk,["GO19","AIR21","GYM21"]),
        row("E3","东球场横道外端浅色转入平台","pedestrian",court,["GO19","AIR21","GYM21"]),
        row("E4","东球场横道南缘窄步道草缺口","pedestrian",notch,["GO19","AIR21"]),
    ]
    return a,{"W1":west_stations,"E1":east_stations}


def shapes(g):
    if g.geom_type=="Polygon":
        if g.area>2.e-8:
            yield g
    else:
        for p in getattr(g,"geoms",()):
            yield from shapes(p)


def projected(tri):
    a=sh.polygons(tri[:,:,:2])
    return a[sh.area(a)>3.e-8]


def overlap_bounds(tri,extent):
    a,b,c,d=extent.bounds
    low=tri[:,:,:2].min(1)
    high=tri[:,:,:2].max(1)
    return (low[:,0]<=c)&(low[:,1]<=d)&(high[:,0]>=a)&(high[:,1]>=b)


def protect(inventory,data,surface,major):
    out=[]
    origin=[]
    for r in inventory["road_protection"]:
        lo,hi=r["coordinates"]
        if not major.intersects(box(*lo[:2],*hi[:2]).buffer(.10)):
            continue
        part=data[r["array"]+"_triangles"]
        part=part[overlap_bounds(part,major.buffer(.11))]
        center=part.mean(axis=1)
        ground,_=surface.sample(center[:,:2])
        part=part[np.isfinite(ground)&(center[:,2]-ground<1.35)&(center[:,2]-ground>-.27)]
        footprint=sh.union_all(projected(part),grid_size=GRID).buffer(.033,quad_segs=3).intersection(major)
        if footprint.area>.00001:
            origin.append({"id":r["id"],"protected_area_m2":footprint.area})
            out.append(footprint)
    frozen=read(R09/"冻结空间索引.json")
    for r in frozen["mass_outlines"]:
        s=shape(r["shape"])
        if s.intersects(major):
            out.append(s.buffer(.045,quad_segs=2).intersection(major))
    return sh.union_all(out,grid_size=GRID),origin


def triangles(poly):
    for p in shapes(poly):
        converted=sh.constrained_delaunay_triangles(p)
        for t in converted.geoms:
            if t.area<=3.e-8:
                continue
            yield np.asarray(sh.orient_polygons(t).exterior.coords[:3],dtype=float).round(7).tolist()


def overlap_visible(mesh,raw_triangle,clipped):
    # Carriers meet on several R11 clip lines. This check removes hidden original
    # triangles at a second carrier in the rare overlap of the two context shells.
    p=np.asarray(clipped.representative_point().coords[0])
    uv=np.linalg.solve((raw_triangle[1:,:2]-raw_triangle[0,:2]).T,p-raw_triangle[0,:2])
    local=raw_triangle[0,2]+uv@(raw_triangle[1:,2]-raw_triangle[0,2])
    reading,_=mesh.sample(p[None,:])
    return float(reading[0])-local<=.002


def records(inventory,data,surface,planned):
    pending=Counter()
    carriers=[]
    ignored=[]
    for g,src in enumerate(inventory["ground"]):
        key=src["array"]
        tri=data[key+"_triangles"]
        code=data[key+"_codes"]
        mat=np.array(src["materials"])[data[key+"_materials"]]
        possible=np.flatnonzero(np.isin(code,list(SUITABLE))&overlap_bounds(tri,sh.union_all([r["geometry"] for r in planned])))
        job={}
        for j in possible:
            t=Polygon(tri[j,:,:2])
            if t.area<5.e-8:
                continue
            rest=t
            resolved=[]
            owners=[]
            for i,row_ in enumerate(planned,1):
                expected=SURFACE[row_["kind"]][1]
                if mat[j]==expected or not t.intersects(row_["geometry"]):
                    continue
                if row_["id"] in {"W2","E4"} and code[j] not in SOIL:
                    continue
                if row_["id"]=="E2" and code[j] not in SOIL|{9,213}:
                    continue
                if row_["id"]=="E3" and (code[j] not in SOIL|{213,9} or mat[j]==ASPHALT):
                    continue
                domain=row_.get("direct_soil_region",row_["geometry"]) if code[j] in SOIL else row_["geometry"]
                raw=sh.intersection(rest,domain)
                if raw.area<1.e-6 or not overlap_visible(surface.mesh,tri[j],raw):
                    continue
                cut=list(triangles(raw))
                if not cut:
                    continue
                resolved.extend([[i,part] for part in cut])
                rest=sh.difference(rest,domain)
                pending[(row_["id"],"soil" if code[j] in SOIL else "hard")]+=raw.area
                owners.append(row_["id"])
            if not resolved:
                continue
            resolved.extend([[0,part] for part in triangles(rest)])
            surfaces=np.asarray([r[1] for r in resolved])
            ab=surfaces[:,1]-surfaces[:,0]
            ac=surfaces[:,2]-surfaces[:,0]
            measured=.5*np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]).sum()
            if abs(measured-t.area)>max(.000012,t.area*1.e-5):
                raise ValueError(f"现有地表切面面积不守恒 {src['id']} {j} {t.area:.6f}/{measured:.6f}")
            job[str(int(j))]=resolved
        if job:
            carries={"id":src["id"],"source_triangle_count":len(tri),
                     "source_world_triangles_sha256":sha256(tri.astype("<f4").tobytes()).hexdigest(),
                     "faces":job}
            carriers.append(carries)
    return carriers,{k:{t:total.get((k,t),0.) for t in ("soil","hard")}
                     for k in (r["id"] for r in planned) for total in (pending,)}


def main():
    items,stations=observed()
    ortho=Ortho()
    widths={}
    for k,sections in stations.items():
        width=[]
        for y,xa,xb in sections:
            pts=[[xa,y],[xb,y]]
            width.append({"y_m":y,"edge_world_xy_m":pts,"source_pixels":ortho.pixels(np.asarray(pts)).round(2).tolist(),
                          "apparent_full_hard_motor_and_side_bays_width_m":round(xb-xa,3)})
        widths[k]=width
    with np.load(WORK/"道路保存网格.npz") as data:
        inv=lineage()
        surface=Surface(data,inv)
        combined=sh.union_all([row_["geometry"] for row_ in items])
        keep,guard=protect(inv,data,surface,combined)
        for r in items:
            raw=r["geometry"]
            r["raw_photo_domain"]=mapping(raw)
            r["geometry"]=raw.difference(keep)
            if r["id"]=="E1":
                r["direct_soil_region"]=r["geometry"].intersection(box(465.,433.6,491.,470.25))
        result,area=records(inv,data,surface,items)
        print("R14 DOMAINS",[(r["id"],round(r["geometry"].area,3),area[r["id"]]) for r in items],guard,flush=True)
    features=[]
    finalized=[]
    ownership={i:[] for i in range(1,len(items)+1)}
    for carrier in result:
        for entries in carrier["faces"].values():
            for i,points in entries:
                if i:
                    ownership[i].append(points)
    for i,r in enumerate(items,1):
        r.pop("direct_soil_region",None)
        if sum(area[r["id"]].values())<.08:
            raise ValueError(f"图读遗留在基线无可确认差异 {r['id']} {area[r['id']]}")
        d={**r,"index":i,"changed_area_m2":area[r["id"]],"geometry":mapping(r["geometry"])}
        category,material=SURFACE[r["kind"]]
        d["destination_code"]=category
        d["destination_material"]=material
        finalized.append(d)
        actual=sh.union_all(sh.polygons(np.asarray(ownership[i])),grid_size=GRID)
        features.append({"type":"Feature","properties":{"id":r["id"],"class":r["kind"]},"geometry":mapping(actual)})
    exclusion={"type":"FeatureCollection","features":features}
    report={"input_R13_sha256":inv["source_sha256"],"revision":"R14-SONGYUAN-ROADS-01","ground":result,
            "repair_zones":finalized,"planting_exclusion":exclusion,"protected_existing_features":guard,
            "photo_width_station_readback":widths}
    file=HERE/"道路裁面与接入.json.gz"
    raw=json.dumps(report,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    file.write_bytes(gzip.compress(raw,mtime=0,compresslevel=6))
    (HERE/"道路禁植边界.geojson").write_text(json.dumps(exclusion,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("R14 PLAN",[(r["id"],len(r["faces"])) for r in result],area,len(guard),flush=True)


if __name__=="__main__":
    main()

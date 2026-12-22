"""Quantify actual R11 finish types and generate separately jointed slab footprints."""

from collections import Counter
from dataclasses import dataclass
import gzip
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import substring


HERE=Path(__file__).resolve().parent
R11=HERE.parents[1]/"M3-松园湖白模复核R11"
WORK=HERE/"取证暂存"
sys.path.insert(0,str(R11/"铺石"))
from plan_finish import clipped_cells, pieces, polygonal
sys.path.insert(0,str(R11/"道路"))
from audit_ground import Mesh


GRID=.00001
BASE_STONE=HERE/"分块路面落位.json.gz"
Y_SOUTH=Polygon([(346.9,335.9),(350.0,326.0),(351.1,318.9),(354.6,313.1),
                 (359.55,307.9),(365.45,302.66),(373.7,298.65),(383.5,295.78),
                 (396.2,293.94),(407.0,293.65),(418.7,294.68),(429.15,297.63),
                 (437.35,302.07),(443.82,308.05),(450.6,315.12),(454.2,321.55),
                 (457.2,326.0),(451.0,334.5),(423.0,311.5),(394.8,311.3),(369.6,319.9)])
SOUTH_AXIS=LineString([(350.5,328.8),(355.0,317.0),(365.0,309.5),(377.0,303.6),
                       (390.0,299.2),(403.0,298.5),(415.0,299.2),(427.5,303.2),
                       (439.4,310.3),(449.3,321.1),(454.1,328.5)])


@dataclass(frozen=True)
class Zone:
    id: str
    name: str
    domain: object
    codes: tuple
    tile: str
    pitch: tuple
    angle: float
    joint: float
    alternate: bool
    axis: LineString | None = None


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def scope_rows():
    f=read(R11/"北广场/取证暂存/航图像素对应.json")
    apron=Polygon(f["features"]["north_apron"]["xy_m"]).buffer(.10,join_style="round")
    north=apron.intersection(box(369.55,356.0,472.0,400.25))
    return [
        Zone("N01","松涛园—新体育馆共享广场",north,(7,8,14,15,201,204),"plaza",(.65,.405),-4.30,.007,True),
        Zone("S01","松涛园南弧宽铺地",Y_SOUTH,(14,204,214),"south",(.60,.40),0.,.007,True,SOUTH_AXIS),
        Zone("E01","善思堂南门阶外铺地",box(196.5,336.5,240.5,361.0),(1,14,47,123,203),"entry",(.525,.525),-9.827,.006,False),
        Zone("E02","善衡堂西门铺地",box(143.,351.,169.5,366.8),(1,14,47,100,202,203,204),"entry",(.525,.525),-9.827,.006,False),
    ]


def in_bounds(mesh,area):
    x0,y0,x1,y1=area.bounds
    lo,hi=mesh[:,:,:2].min(axis=1),mesh[:,:,:2].max(axis=1)
    return (hi[:,0]>=x0)&(hi[:,1]>=y0)&(lo[:,0]<=x1)&(lo[:,1]<=y1)


def roofless(mesh,sampler):
    center=mesh.mean(axis=1)
    z,_=sampler.sample(center[:,:2])
    return mesh[np.isfinite(z)&(center[:,2]-z<2.65)&(center[:,2]-z>-.28)]


def projection(mesh):
    if len(mesh)==0:
        return Polygon()
    units=sh.polygons(mesh[:,:,:2])
    units=units[sh.area(units)>4.e-8]
    return polygonal(sh.union_all(units,grid_size=GRID))


def border_masks(stock,data,region,sampler):
    masks=[]
    origins=[]
    for row in stock["features"]:
        lo,hi=row["bounds"][:3],row["bounds"][3:]
        if not box(*lo[:2],*hi[:2]).intersects(region.buffer(.80)):
            continue
        role=row["role"]
        faces=data[row["record"]]
        if role in ("entrance","pole"):
            faces=roofless(faces,sampler)
        projected=projection(faces)
        if projected.is_empty:
            continue
        padding={"mark":.042,"edging":.006,"old_units":.005,"entrance":.068,"pole":.050,"drain":.055}[role]
        clipped=polygonal(projected.buffer(padding,quad_segs=4).intersection(region))
        if clipped.area>1.e-6:
            masks.append(clipped)
            origins.append({"id":row["id"],"role":role,"plan_area_m2":clipped.area})
    for tree in stock["trees"]:
        anchor=Point(tree["xyz"][:2])
        if anchor.distance(region)<.42:
            masks.append(anchor.buffer(.38,quad_segs=10))
    frozen=read(R11.parent/"M3-核心区步行接合R09/冻结空间索引.json")
    for row in frozen["mass_outlines"]:
        b=shape(row["shape"])
        if b.intersects(region):
            masks.append(b.buffer(.052))
    return polygonal(sh.union_all(masks,grid_size=GRID)),origins


def subframes(zone,domain):
    if zone.axis is None:
        return [(domain,zone.angle)]
    coords=np.asarray(zone.axis.coords)
    at=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(coords,axis=0),axis=1))]
    sections=[]
    claimed=Polygon()
    for k,xy in enumerate(zip(coords,coords[1:])):
        direction=xy[1]-xy[0]
        degrees=float(np.degrees(np.arctan2(direction[1],direction[0])))
        raw=substring(zone.axis,max(0.,at[k]-.88),min(at[-1],at[k+1]+.88))
        clip=polygonal(domain.intersection(raw.buffer(7.65,cap_style="flat",join_style="round")).difference(claimed))
        if clip.area>.03:
            sections.append((clip,degrees))
            claimed=polygonal(sh.union(claimed,clip,grid_size=GRID))
    reminder=polygonal(domain.difference(claimed))
    for extra in pieces(reminder):
        point=extra.representative_point()
        position=zone.axis.project(point)
        k=max(0,min(len(at)-2,int(np.searchsorted(at,position,side="right")-1)))
        v=coords[k+1]-coords[k]
        if extra.area>.013:
            sections.append((extra,float(np.degrees(np.arctan2(v[1],v[0])))))
    return sections


def grid(zone,geom,angle,edge=False):
    d=np.radians(angle)
    center=np.array(geom.representative_point().coords[0])
    u=center@np.array([np.cos(d),np.sin(d)])
    n=center@np.array([-np.sin(d),np.cos(d)])
    step=zone.pitch if not edge else (.82,1.6)
    phase=(float(u),float(u+.5*step[0]) if zone.alternate and not edge else float(u))
    return clipped_cells(geom,angle,step,float(n-step[1]*.48),phase,.0045 if edge else zone.joint,
                         ("kerb" if edge else zone.tile,),edge)


def main():
    stock=read(WORK/"R11路面实体库存.json")
    report={"input_scene_sha256":stock["scene_sha256"],"measured_legacy_blocks":stock["old_R11_closed_units"],
            "routes":[],"documented_asphalt_slot":"R11 · 新体育馆夹道细粒沥青",
            "preserved_drains":[f["id"] for f in stock["features"] if f["id"].startswith("R10.GARDEN.songtao.north.drain.")],
            "preserved_marks":[f["id"] for f in stock["features"] if f["role"]=="mark"]}
    items=[]
    import time
    with np.load(WORK/"R11路面与旧构件保存网格.npz") as data:
        ground,code,finish=data["ground_triangles"],data["ground_codes"],data["ground_finish"]
        asphalt=stock["ground_material_index"][report["documented_asphalt_slot"]]
        sampler=Mesh(ground)
        for row in scope_rows():
            mask=in_bounds(ground,row.domain)&np.isin(code,row.codes)&(finish!=asphalt)
            hard=polygonal(projection(ground[mask]).intersection(row.domain))
            guard,origins=border_masks(stock,data,hard,sampler)
            candidate=polygonal(hard.difference(guard))
            if candidate.area<1.:
                print("R12 ZONE INSUFFICIENT",row.id,hard.area,candidate.area,flush=True)
                continue
            # An inlaid edge only follows actually exposed original soil. A stair or other apron stays open.
            soil=in_bounds(ground,row.domain.buffer(.28))&np.isin(code,[0,5,10,13,19,31,42,46,52,71,99,120])
            side=polygonal(projection(ground[soil]).buffer(.118,quad_segs=6).intersection(candidate))
            cells=[]
            for sub,angle in subframes(row,candidate):
                lip=polygonal(sub.intersection(side))
                field=polygonal(sub.difference(lip))
                if field.area>.010:
                    cells.extend(grid(row,field,angle))
                if lip.area>.008:
                    cells.extend(grid(row,lip,angle,True))
            presented={"id":row.id,"name":row.name,"codes":list(row.codes),"style":row.tile,
                       "stone_dimensions_m":list(row.pitch),"joint_m":row.joint,"candidate_area_m2":candidate.area,
                       "source_hard_area_before_details_m2":hard.area,"protected_old_feature_projection_m2":hard.intersection(guard).area,
                       "previous_finish_state":"continuous triangle-field / shader finish with reserved existing solid fixtures",
                       "existing_overlays":origins,"cell_count":len(cells),"edged_count":sum(c["edge"] for c in cells)}
            report["routes"].append(presented)
            items.append({**presented,"domain":mapping(candidate),"cells":cells})
            print("R12 ROAD PLAN",row.id,round(candidate.area,2),len(cells),round(time.perf_counter(),1),flush=True)

    report["retained_solid_road_sections"]=[{k:f[k] for k in ("id","units","bounds")} for f in stock["features"] if f["role"]=="old_units"]
    (HERE/"道路面层盘点.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    data=json.dumps({"revision":"R12-ROAD-DETAIL-01","input_scene_sha256":stock["scene_sha256"],"areas":items},
                    ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    BASE_STONE.write_bytes(gzip.compress(data,compresslevel=6,mtime=0))


if __name__=="__main__":
    main()

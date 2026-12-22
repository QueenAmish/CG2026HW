"""Extract only the R09-backed Yuanbei Road corridor between the two R14 stubs."""

from collections import Counter
import gzip
from hashlib import file_digest, sha256
import json

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, box, mapping, shape

from plan_r14 import ASPHALT, overlap_bounds, projected, shapes, triangles
from scan_r14 import HERE, R09, SOIL, WORK, Mesh, read


ARCHIVE=WORK/"园北路中段活动承托.npz"
INDEX=WORK/"园北路中段活动承托.json"
TIN=R09/"接地网格/精修后连续地表.npz"
TIN_HASH="b75ac5f2eddf4fdac272c6c26a1246b0a078b1888505ad7710f02336755aa0d3"
PLAN=HERE/"园北路中段裁接.json.gz"
REVISION="R14-YUANBEI-TRAVERSE-01"
MOTOR={2,9}
FOOT={7,8,14,15,204}
SELECT=MOTOR|FOOT|SOIL
LOCAL_ZONE=111
FOOT_ZONE=112
PALE="松园 · 松涛园广场大板"


def checksum(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def reference():
    frozen=read(R09/"冻结空间索引.json")
    way=next(r for r in frozen["roads"] if r["osm_id"]=="way/301016543")
    coordinates=np.asarray(way["geometry_local"]["coordinates"])
    a=coordinates[2]
    b=coordinates[1]
    length=float(np.linalg.norm(b-a))
    u=(b-a)/length
    n=np.array([-u[1],u[0]])
    # Limit excavation to the inter-stub segment and the near original foot
    # and soil shoulders. The actual surface boundaries are R09 classifications.
    begin=a+6.85*u
    margin_a,margin_b=-3.30,3.45
    envelope=Polygon([begin+n*margin_a,b+n*margin_a,b+n*margin_b,begin+n*margin_b])
    return frozen,a,b,u,n,length,envelope


def union(parts):
    return sh.union_all(parts,grid_size=.000001) if len(parts) else Polygon()


def building_keep(frozen,catalog,parts,lookup,envelope):
    reserved=[]
    footprint=next(r for r in frozen["mass_outlines"] if r.get("part_id")=="SYSU-SC-DRAFT-PART-000277")
    outline=shape(footprint["shape"]).buffer(.055)
    if outline.intersects(envelope):
        reserved.append(outline)
    notes=[]
    for row in catalog["other_nearby_geometry"]:
        tri=parts[row["array"]]
        tri=tri[overlap_bounds(tri,envelope)]
        if not len(tri):
            continue
        centers=tri.mean(axis=1)
        grade=lookup.sample(centers[:,:2])[0]
        low=(centers[:,2]>=grade-.16)&(centers[:,2]<=grade+1.03)
        poly=union(projected(tri[low])).buffer(.045).intersection(envelope)
        if poly.area>.00005:
            reserved.append(poly)
            notes.append({"id":row["id"],"projected_exclusion_m2":poly.area})
    protected=union(reserved)
    return protected,notes


def open_r09(envelope):
    if checksum(TIN)!=TIN_HASH:
        raise ValueError("冻结 R09 原三角网校验值不符。")
    with np.load(TIN) as source:
        vertex=source["vertices"]
        faces=source["faces"]
    xy=vertex[faces[:,:3],:2]
    a,b,c,d=envelope.buffer(8.5).bounds
    lo=xy.min(axis=1)
    hi=xy.max(axis=1)
    hit=(lo[:,0]<=c)&(hi[:,0]>=a)&(lo[:,1]<=d)&(hi[:,1]>=b)
    ids=np.flatnonzero(hit)
    return vertex[faces[ids,:3]],faces[ids,3],ids


def parts_in_native(r09,codes,ids,envelope,territory):
    native=[]
    footprints={"asphalt":[],"pale":[],"soil":[]}
    source_clipped={"asphalt":[],"pale":[]}
    for face,code,key in zip(r09,codes,ids,strict=True):
        if code not in SELECT:
            continue
        g=Polygon(face[:,:2])
        if g.area<.0000001 or not g.intersects(envelope):
            continue
        role="asphalt" if code in MOTOR else "pale" if code in FOOT else "soil"
        if role in source_clipped:
            q=g.intersection(envelope)
            source_clipped[role].extend(triangles(q))
        cut=g.intersection(territory)
        if cut.area<.0000001:
            continue
        matrix=(face[1:,:2]-face[0,:2]).T
        for coords in triangles(cut):
            q=np.asarray(coords)
            beta=np.linalg.solve(matrix,(q-face[0,:2]).T).T
            z=face[0,2]+beta@(face[1:,2]-face[0,2])
            native.append([int(key),int(code),role,np.column_stack([q,z]).round(8).tolist()])
            footprints[role].append(coords)
    sealed={k:union(sh.polygons(np.asarray(p))) if p else Polygon() for k,p in footprints.items()}
    known={k:union(sh.polygons(np.asarray(p))) if p else Polygon() for k,p in source_clipped.items()}
    return native,sealed,known


def active_changes(surfaces,source_motor,guard):
    jobs=[]
    covered=[]
    for r,tri,codes,material in surfaces:
        if r["id"].startswith("R14/ROAD/YUANBEI/"):
            continue
        eligible=overlap_bounds(tri,source_motor)&np.isin(codes,list(SELECT))&(material!=ASPHALT)
        choices={}
        for i in np.flatnonzero(eligible):
            poly=Polygon(tri[i,:,:2])
            hit=poly.intersection(source_motor)
            if hit.area<.000004:
                continue
            change=list(triangles(hit))
            remain=list(triangles(poly.difference(source_motor)))
            choices[str(int(i))]=[[1,p] for p in change]+[[0,p] for p in remain]
            covered.extend(change)
        if choices:
            jobs.append({"id":r["id"],"source_triangle_count":len(tri),
                         "source_world_triangles_sha256":sha256(tri.astype("<f4").tobytes()).hexdigest(),"faces":choices})
    projection=union(sh.polygons(np.asarray(covered))) if covered else Polygon()
    if projection.intersection(guard).area>.00005:
        raise ValueError("现存北角改面越过建筑保护域。")
    return jobs,projection


def profiles(a,u,n,length,lookup,codes):
    station=np.linspace(0,length,1+int(np.ceil(length/.20)))
    points=a+station[:,None]*u
    offset=np.linspace(-3.2,3.2,65)
    xy=points[:,None,:]+offset[None,:,None]*n
    z,index=lookup.sample(xy.reshape(-1,2))
    z=z.reshape(len(points),len(offset))
    index=index.reshape(z.shape)
    if not (index>=0).all():
        raise ValueError("R09 北路原包络缺地表支承。")
    c=codes[index]
    j=int(np.argmin(abs(offset-2.0)))
    mid=int(np.argmin(abs(offset)))
    if not np.isin(c[:,j],list(MOTOR)).all():
        raise ValueError("R09 北侧原沥青断面不连续。")
    heights=z[:,mid]
    return {"station_pitch_m":float(station[1]-station[0]),"stations":len(station),
            "baseline_center_labels":dict(Counter(str(x) for x in c[:,mid])),"asphalt_control_offset_m":float(offset[j]),
            "asphalt_source_hits":int(np.isin(c[:,j],list(MOTOR)).sum()),
            "source_center_z_range_m":[float(heights.min()),float(heights.max())],
            "maximum_source_longitudinal_grade_pct":float(100.*abs(np.diff(heights)/np.diff(station)).max()),
            "controls_xy_z_m":np.column_stack([points+n*offset[j],z[:,j]]).tolist()}


def feature(id_,label,region,zone=0):
    return {"type":"Feature","properties":{"id":id_,"role":label,"r14_road_zone":zone,"area_m2":region.area},"geometry":mapping(region)}


def main():
    frozen,a,b,u,n,length,corridor=reference()
    catalog=read(INDEX)
    with np.load(ARCHIVE) as data:
        xyz,codes,ids=open_r09(corridor)
        source=Mesh(xyz)
        kept,objects=building_keep(frozen,catalog,data,source,corridor)
        footprint=corridor.difference(kept)
        active=[]
        domain=[]
        for r in catalog["carriers"]:
            k=r["array"]
            g=data[k+"_tri"]
            ids_mat=data[k+"_slots"]
            active.append((r,g,data[k+"_code"],np.asarray(r["materials"])[ids_mat]))
            domain.extend(projected(g[overlap_bounds(g,footprint)]))
        submitted=union(domain)
        complement=footprint.difference(submitted)
        records,roles,known=parts_in_native(xyz,codes,ids,footprint,complement)
        changes,recovered=active_changes(active,known["asphalt"],kept)
    if not records or roles["asphalt"].area<120.:
        raise ValueError("R09 的北路中段并未形成可信的原车行区域。")
    planned_hard=union([roles["asphalt"],roles["pale"],recovered])
    features=[
        feature("YBN","asphalt_native",roles["asphalt"],LOCAL_ZONE),
        feature("YBP","pale_native",roles["pale"],FOOT_ZONE),
        feature("YBR","asphalt_on_existing_R14",recovered,LOCAL_ZONE),
    ]
    native_overlaps=union(list(roles.values())).intersection(submitted).area
    if native_overlaps>.001 or planned_hard.intersection(kept).area>.001:
        raise ValueError("原 R09 追加域和总装承托或建筑保护域相交。")
    geo={"type":"FeatureCollection","features":features}
    soft={"type":"FeatureCollection","features":[feature("YBS","original_R09_soil_shoulder",roles["soil"])]}
    plan={"revision":REVISION,"R14_source_sha256":catalog["source_sha256"],"R09_tin_sha256":TIN_HASH,
          "source_way":"way/301016543","west_node_xy_m":a.tolist(),"east_node_xy_m":b.tolist(),"length_m":length,
          "envelope":mapping(corridor),"protected_building_footprint":mapping(kept),"specific_protected_objects":objects,
          "inherited_ground_coverage_in_corridor_m2":footprint.intersection(submitted).area,
          "native_triangles":records,"existing_ground_reclass":changes,
          "native_projected_overlap_m2":native_overlaps,"areas":{**{k:v.area for k,v in roles.items()},"recolored_real_road_m2":recovered.area},
          "source_surface_and_road_profiles":profiles(a,u,n,length,source,codes),
          "planting_exclusion":geo,"original_soft_edge":soft}
    PLAN.write_bytes(gzip.compress(json.dumps(plan,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode(),mtime=0,compresslevel=6))
    for file,result in (("园北路中段硬地.geojson",geo),("园北路中段原软缘.geojson",soft)):
        (HERE/file).write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=1)+"\n",encoding="utf-8")
    print("YUANBEI PLAN",len(records),plan["areas"],"runtime changes",
          [(g["id"],len(g["faces"])) for g in changes],"guards",objects,"old overlap area",plan["inherited_ground_coverage_in_corridor_m2"],
          "new accidental overlap",native_overlaps,flush=True)


if __name__=="__main__":
    main()

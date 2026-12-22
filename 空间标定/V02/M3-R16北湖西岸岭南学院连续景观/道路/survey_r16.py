"""Read classified surfaces and frozen routes, then register R16 road and seam measurements."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Point, Polygon, box, mapping, shape
from shapely.ops import substring

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R09 = V02 / "M3-核心区步行接合R09"
WORK = HERE / "取证暂存"
FROZEN = R09 / "冻结空间索引.json"
TIN = R09 / "接地网格/精修后连续地表.npz"
CONV = V02 / "M3-全校园环境集成/全校园空间要素.json"
REGION = Polygon([(-45,381),(-47,481),(60,502),(103,514),(133,501),(158,464),
                  (158,373),(145,332),(139,319.5),(88,319.5),(81,337),(33,337),(-12,354)])
BOUNDS = box(-54., 313., 173., 540.)
ORIGIN = (734809.8384190148, 2556389.1946327644)
SEAM = (120.67562914511655, 487.4344794661738)
HOTEL_SITE = "local-frozen-land-display-contact-and-entry-transition"
HOTEL_SUPPORT = -15049
HARD = {1,2,7,8,9,14,15,17,47,68,72,100,119,123,144,201,202,203,204,211,212,213,214}
DRIVE = {2,9}
AXIS = {123,144}
NAMES = {
    "way/300949482": "中轴景观道",
    "way/1554389150": "北湖西侧石铺",
    "way/301319409": "北湖南缘支路",
    "way/1554041546": "岭南堂北侧支路",
    "way/301016426": "伍舜德图书馆西侧",
    "way/301016431": "伍沾德堂南至中轴",
    "way/301016452": "丰盛堂东南至中轴",
    "way/301016470": "岭南堂南侧横接",
    "way/301016500": "丰盛堂东与伍沾德堂西",
    "way/301016508": "丰盛堂南及西侧",
    "way/301016514": "南段横支",
    "way/742063711": "西南草地小径",
    "way/1554492324": "北侧独立阶带",
    "way/1554492325": "北侧西服务段",
    "way/1554492326": "学人馆南服务段",
}
sys.path.insert(0, str(V02 / "M3-松园湖白模复核R11/道路"))
from audit_ground import Mesh, lineparts


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def in_rect(tri, rect):
    l, s, e, n = rect.bounds
    a, b = tri[:, :, :2].min(1), tri[:, :, :2].max(1)
    return (a[:, 0]<e)&(a[:, 1]<n)&(b[:, 0]>l)&(b[:, 1]>s)


def local_native(path=TIN):
    with np.load(path) as src:
        faces = src["faces"]
        tri = src["vertices"][faces[:, :3]]
    mask = in_rect(tri, BOUNDS)
    return tri[mask], faces[mask, 3], np.flatnonzero(mask)


def objects(stage):
    source = read(WORK / (stage+"道路地表索引.json"))
    with np.load(WORK / (stage+"道路保存网格.npz")) as data:
        rows = [(s, *(data[s["array_prefix"]+"_"+n] for n in ("v","f","a"))) for s in source["objects"]]
    return source["source_sha256"], rows


def previous_surfaces():
    sha, recent=objects("R15")
    north_sha,north=objects("R15北向")
    if north_sha!=sha:
        raise ValueError("R15 北向场地与接入首轮冻结件不同。")
    site=[(row,v,f,np.full(len(f),HOTEL_SUPPORT,np.int32)) for row,v,f,c in north
          if row["key"].endswith(HOTEL_SITE)]
    if len(site)!=1:
        raise ValueError("锁定保存件缺北湖西侧的学人馆实际场地。")
    return sha,[*recent,*site]


def code_samples(mesh, codes, points):
    z, idx = mesh.sample(np.asarray(points, dtype=float))
    return z, np.where(idx>=0,codes[idx],-1)


def feature(id_, g):
    return {"type":"Feature","properties":{"component_id":id_,"xy_area_m2":float(g.area)},"geometry":mapping(g)}


def saved_ownership(rows):
    results = []
    for s, v, f, _ in rows:
        if s["role"]!="ground":
            continue
        polys = sh.polygons(v[f, :2])
        area = sh.intersection(sh.union_all(polys[sh.area(polys)>2.e-9], grid_size=.000002), REGION)
        if area.area>.01:
            results.append((s["key"],area))
    return results


def runs(mask, stations, ctr, codes):
    hits, = np.where(mask)
    if not len(hits):
        return []
    groups = np.split(hits,np.flatnonzero(np.diff(hits)>1)+1)
    return [{"s_start_end_m":stations[[g[0],g[-1]]].tolist(),
             "xy_start_end_m":ctr[[g[0],g[-1]]].tolist(),
             "codes":dict(Counter(str(x) for x in codes[g]))} for g in groups]


def axis_roles(id_):
    if id_ in {"way/300949482","way/1554389150"}:
        return AXIS
    if id_ in {"way/301319409","way/1554041546","way/1554492325","way/1554492326"}:
        return DRIVE
    return HARD


def metrics(terrain, previous, line, id_):
    distance = np.linspace(.001,line.length-.001,1+int(np.ceil(line.length/.50)))
    ctr = sh.get_coordinates(sh.line_interpolate_point(line,distance))
    tangents = sh.get_coordinates(sh.line_interpolate_point(line,np.minimum(line.length,distance+.19)))-sh.get_coordinates(
               sh.line_interpolate_point(line,np.maximum(0.,distance-.19)))
    norm = tangents[:, ::-1] * [-1.,1.] / np.linalg.norm(tangents,axis=1)[:,None]
    offsets = np.linspace(-5.,5.,51)
    pts = ctr[:,None] + norm[:,None] * offsets[None,:,None]
    old_z, old_code = code_samples(*terrain,pts.reshape(-1,2))
    r15_z, r15_code = code_samples(*previous,pts.reshape(-1,2))
    old_z, old_code, r15_z, r15_code = [a.reshape(len(ctr),len(offsets)) for a in (old_z,old_code,r15_z,r15_code)]
    k = len(offsets)//2
    byclass = np.isin(old_code,list(axis_roles(id_)))
    widths = np.zeros(len(ctr))
    for i,row in enumerate(byclass):
        if not row[k]:
            continue
        left=np.flatnonzero(~row[:k])
        right=np.flatnonzero(~row[k+1:])
        a=(left[-1]+1) if len(left) else 0
        b=(k+right[0]) if len(right) else len(row)-1
        widths[i]=offsets[b]-offsets[a]+.20
    with np.errstate(invalid="ignore"):
        longitudinal = np.diff(old_z[:,k])/np.diff(distance)
        lateral = (old_z[:,k+5]-old_z[:,k-5])/2.
    have = np.isfinite(r15_z[:,k])&np.isfinite(old_z[:,k])
    finite = lambda x: np.isfinite(x)
    summary = lambda x: [round(float(q),5) for q in np.percentile(x[finite(x)],[0,10,50,90,100])] if finite(x).any() else None
    return {"length_m":line.length,"classification_for_width":sorted(axis_roles(id_)),
            "surface_center_code_hits":dict(Counter(str(x) for x in old_code[:,k])),
            "clear_width_min_p10_median_p90_max_m":summary(widths[widths>0.]),
            "width_sample_count":int((widths>0.).sum()),"station_count":len(distance),
            "r15_visible_ground_centres":int(have.sum()),
            "maximum_shared_ground_z_difference_m":float(np.max(np.abs(old_z[have,k]-r15_z[have,k]))) if have.any() else None,
            "native_z_min_p10_median_p90_max_m":summary(old_z[:,k]),
            "absolute_long_grade_fraction_min_p10_median_p90_max":summary(np.abs(longitudinal)),
            "absolute_cross_grade_fraction_min_p10_median_p90_max":summary(np.abs(lateral)),
            "no_same_class_center":runs(~byclass[:,k],distance,ctr,old_code[:,k]),
            "station_fields":["s_m","x_m","y_m","z_m","code","section_width_m","r15_z_m","r15_code"],
            "stations":[[float(distance[i]),*ctr[i].tolist(),float(old_z[i,k]) if finite(old_z[i,k]) else None,
                         int(old_code[i,k]),float(widths[i]),float(r15_z[i,k]) if have[i] else None,int(r15_code[i,k])]
                        for i in range(len(ctr))]}


def northern_continuation(frozen):
    sha,all_objects=objects("R15北向")
    rows=[(row,v,f,c) for row,v,f,c in all_objects if row["role"]=="ground"]
    vertices=np.concatenate([v[f] for row,v,f,c in rows])
    keys=np.repeat([row["key"] for row,v,f,c in rows],[len(f) for row,v,f,c in rows])
    annotations=np.concatenate([c for row,v,f,c in rows])
    route=next(shape(row["geometry_local"]) for row in frozen["roads"] if row["osm_id"]=="way/1554389150")
    start=route.project(Point(SEAM))
    end=route.project(Point(149.08504583861213,629.5265582208522))
    line=substring(route,start,end)
    station=np.linspace(.02,line.length-.02,1+int(np.ceil(line.length/.35)))
    xy=sh.get_coordinates(sh.line_interpolate_point(line,station))
    dz=sh.get_coordinates(sh.line_interpolate_point(line,np.minimum(station+.12,line.length)))-sh.get_coordinates(
        sh.line_interpolate_point(line,np.maximum(station-.12,0.)))
    normal=dz[:,::-1]*[-1.,1.] / np.linalg.norm(dz,axis=1)[:,None]
    p=xy[:,None]+normal[:,None]*np.array([0.,-.65,.65])[None,:,None]
    z,i=Mesh(vertices).sample(p.reshape(-1,2))
    z,i=z.reshape(-1,3),i.reshape(-1,3)
    rec=lambda row,col: ([float(z[row,col]),str(keys[i[row,col]]),int(annotations[i[row,col]])]
                          if i[row,col]>=0 else [None,"",-1])
    records=[[float(s),*xy[j].tolist(),*[rec(j,k) for k in range(3)]] for j,s in enumerate(station)]
    changes=[]
    for j in range(1,len(xy)):
        a,b=records[j-1][3],records[j][3]
        if a[1]!=b[1]:
            changes.append({"xy_before_after_m":xy[[j-1,j]].tolist(),"carriers":[a[1],b[1]],
                            "height_difference_m":float(z[j,0]-z[j-1,0]) if i[j-1,0]>=0 and i[j,0]>=0 else None})
    out={"R15_scene_sha256":sha,"source_route":"way/1554389150","length_m":line.length,"station_step_m":.35,
         "side_offsets_m":[-.65,.65],"center_support_hits":int((i[:,0]>=0).sum()),
         "center_stations":len(xy),"side_support_hits":int((i[:,1:]>=0).sum()),"side_probes":2*len(xy),
         "center_carriers":dict(Counter(keys[i[i[:,0]>=0,0]].tolist())),"carrier_transitions":changes,
         "station_fields":["from_node_m","x_m","y_m","center_[z,carrier,source_annotation]",
                           "right_[z,carrier,source_annotation]","left_[z,carrier,source_annotation]"],"stations":records}
    write(HERE/"R15学人馆承托与北湖西岸连续性.json",out)
    print("R16 northern prior route",round(line.length,2),out["center_support_hits"],out["center_stations"],
          out["center_carriers"],flush=True)


def main():
    freeze = read(FROZEN)
    tags = {r["osm_id"]:r["source_tags"] for r in read(CONV)["roads"]}
    recent_sha, rows = previous_surfaces()
    exc = saved_ownership(rows)
    own = sh.union_all([g for _,g in exc], grid_size=.000002)
    write(HERE/"R15保存地表排除域.geojson",{"type":"FeatureCollection",
          "name":"已经保存的R15和R11来源地面，不在R16重复铺承托",
          "vertical_reference":"EPSG:32649 local V01 XY m",
          "features":[feature(s,g) for s,g in exc]+[feature("previous_saved_ground_union",own)]})
    print("R16 PREVIOUS OWNERSHIP",[(s,round(g.area,4)) for s,g in exc],round(own.area,4),flush=True)
    previous_tri = np.concatenate([v[f] for row,v,f,c in rows if row["role"]=="ground"],axis=0)
    previous_codes = np.concatenate([c for row,v,f,c in rows if row["role"]=="ground"],axis=0)
    previous = Mesh(previous_tri),previous_codes
    tri,codes,_ = local_native()
    terrain = Mesh(tri),codes
    result=[]
    for r in freeze["roads"]:
        i=r["osm_id"]
        for seg,line in enumerate(lineparts(shape(r["geometry_local"]).intersection(REGION)),1):
            if line.length<.6:
                continue
            evidence = metrics(terrain,previous,line,i)
            ident=f"{i}/{seg}"
            result.append({"id":ident,"osm_id":i,"name":NAMES.get(i,r.get("name")),
                           "tags":tags.get(i,{}),"geometry_local":mapping(line),**evidence})
            width=evidence["clear_width_min_p10_median_p90_max_m"]
            print("R16 ROUTE",ident,NAMES.get(i),round(line.length,2),evidence["surface_center_code_hits"],
                  width,evidence["r15_visible_ground_centres"],flush=True)
    write(HERE/"道路原地表与冻结路网断面.json",{"R15_scene_sha256":recent_sha,
          "R09_native_TIN_sha256":digest(TIN),"V01_origin_E_N_m":ORIGIN,"region":mapping(REGION),
          "linear_station_step_m":.50,"transverse_probe_spacing_m":.20,"cross_grade_offset_m":1.,
          "proposed_north_route_node_xy":SEAM,"inventory":result})
    northern_continuation(freeze)


if __name__ == "__main__":
    main()

"""Build only the R16 road bedding changes and the saved closed stone units."""

import argparse
import gzip
from hashlib import sha256
import json

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import shapely as sh
from shapely.geometry import LineString, Point, shape

from survey_r16 import FROZEN, HERE, REGION, SEAM, TIN
from survey_r16 import Mesh, digest, feature, local_native, objects, previous_surfaces, read, write

REVISION = "R16-CAMPUS-ROAD-WHITE-01"
ARCHIVE = HERE / "道路首轮实体R16.npz"
PLAN = HERE / "道路实体装配与控制.json"
EXCLUSION = HERE / "R16道路独占补片.geojson"
BUILDING = HERE.parent / "建筑"
PAVING = {
    "CAMPUS/R05/PAVING/west_north": "WEST-SPINE",
    "CAMPUS/R05/PAVING/east_teaching": "EAST-SOUTH",
    "CAMPUS/PAVE/way/300949482/逸仙路东西景观道/025": "EAST-025",
    "CAMPUS/PAVE/way/300949482/逸仙路东西景观道/026": "EAST-026",
}
PATCH_CODE = 1601
SOFT_FOR_SMALL_REPAIRS = {0,41,43,151}
CELL_GRID = .000002
R05_AUTHORED = TIN.parent.parent / "中轴精修装配数据.json.gz"
OLD_WU_PART = "SYSU-SC-DRAFT-PART-000011"


def polygon(v):
    p = sh.polygons(v[:, :, :2])
    good = sh.area(p) > 2.e-9
    return p[good]


def polygons_only(g):
    if g.geom_type == "Polygon" and not g.is_empty:
        yield g
    for p in getattr(g,"geoms",()):
        yield from polygons_only(p)


def tidy(g):
    return sh.union_all(list(polygons_only(sh.make_valid(g))),grid_size=CELL_GRID)


def triang(g):
    for p in polygons_only(g):
        for q in sh.constrained_delaunay_triangles(p).geoms:
            if q.area > 2.e-8:
                yield np.asarray(sh.orient_polygons(q).exterior.coords[:3],dtype=float)


def protected_footprints():
    receive = read(BUILDING / "室外接地保留域.geojson")
    d=read(FROZEN)
    body = [shape(x["shape"]) for x in d["mass_outlines"] if shape(x["shape"]).intersects(REGION)]
    stair = [shape(x["geometry"]) for x in receive["features"]]
    water = [shape(x["geometry_local"]) for x in d["water"] if shape(x["geometry_local"]).intersects(REGION)]
    return tidy(sh.union_all(body+stair+water,grid_size=CELL_GRID))


def west_axis():
    full = next(shape(r["geometry_local"]) for r in read(FROZEN)["roads"] if r["osm_id"]=="way/300949482")
    index = next(i for i,q in enumerate(full.coords) if q[1]<313.)
    return LineString(list(full.coords[:index+1]))


def small_masks():
    axis=west_axis()
    # Build from the existing east approach's center and orientation. The last
    # 1.5 m of the strip merge into the extant stone edge, then the planner
    # keeps only part of the dip that still has a soft backing classification.
    library=np.asarray([91.17389649513126,367.7291318051313])
    end=np.asarray(axis.interpolate(axis.project(Point(99.04,366.14))).coords[0])
    out = [
        {"id":"LIBRARY-EAST-SHORT-JOIN","points":[library.tolist(),end.tolist()],"width_m":2.30,
         "reason":"主东入口原石阶与中轴间漏出的一小段软地，沿原坡承接"},
        {"id":"FENGSHENG-MAIN-PATH-NOTCH","points":[[99.55,416.444],[100.72,416.201]],"width_m":1.80,
         "reason":"原北横慢行路中间的草三角，按相邻两端现有约1.80m硬边收合"},
        {"id":"WUZHANDE-EAST-SPINE-NOTCH","points":[[114.24,460.70],[112.87,461.006]],"width_m":1.80,
         "reason":"伍沾德堂东口原步线跨中轴与前场间的窄草隔带，保留两个硬面和同源坡高"},
    ]
    for row in out:
        line=LineString(row["points"])
        row["mask"]=line.buffer(row["width_m"]/2.,cap_style="flat")
    return out


def support_patches(native,codes,source,protected):
    legacy = shape(read(HERE / "R15保存地表排除域.geojson")["features"][-1]["geometry"])
    building_ground=read(BUILDING/"建筑自带地表投影.geojson")
    kept=[shape(x["geometry"]) for x in building_ground["features"] if x["properties"]["part_id"]!=OLD_WU_PART]
    revised_v,revised_f=displayed_000011()
    kept.extend(polygon(revised_v[revised_f]))
    retained=tidy(sh.union_all(kept,grid_size=CELL_GRID))
    mesh = Mesh(native)
    tree = sh.STRtree(mesh.polygons)
    out=[]
    for row in small_masks():
        area = tidy(row["mask"].intersection(REGION).difference(legacy).difference(protected).difference(retained))
        pieces=[]
        out_tri=[]
        owners=[]
        elig={151} if row["id"]=="WUZHANDE-EAST-SPINE-NOTCH" else SOFT_FOR_SMALL_REPAIRS
        for k in tree.query(area,predicate="intersects"):
            ni=int(mesh.indices[k]); code=int(codes[ni])
            if code not in elig:
                continue
            poly=sh.intersection(mesh.polygons[k],area,grid_size=CELL_GRID)
            if poly.area < 3.e-8:
                continue
            t=native[ni]
            inverse = np.linalg.inv((t[1:,:2]-t[0,:2]).T)
            pieces.append(poly)
            for xy in triang(poly):
                h = t[0,2]+((xy-t[0,:2]) @ inverse.T) @ (t[1:,2]-t[0,2])
                out_tri.append(np.column_stack([xy,h]))
                owners.append(int(source[ni]))
        if not out_tri:
            raise ValueError(f"没有查得可展示的 R16 原软面修补域 {row['id']}")
        geometry=tidy(sh.union_all(pieces,grid_size=CELL_GRID))
        out.append(({k:v for k,v in row.items() if k!="mask"},geometry,np.asarray(out_tri),np.asarray(owners,np.int32)))
    return out


def components(f,n):
    edges=np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
    incidence=coo_matrix((np.ones(len(edges),np.uint8),(edges[:,0],edges[:,1])),shape=(n,n)).tocsr()
    count,labels=connected_components(incidence,directed=False)
    face_unit=labels[f[:,0]]
    if not np.all(labels[f]==face_unit[:,None]):
        raise ValueError("原铺石某个三角面跨闭合单元。")
    order=np.argsort(face_unit,kind="stable")
    bounds=np.r_[0,np.cumsum(np.bincount(face_unit,minlength=count))]
    return [order[a:b] for a,b in zip(bounds[:-1],bounds[1:],strict=True) if a<b]


def closed(f):
    edge=np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1)
    return np.all(np.unique(edge,axis=0,return_counts=True)[1]==2)


def triangulated_piece(v,fs):
    tri=v[fs]
    xy=(tri[:,1,:2]-tri[:,0,:2])
    uv=(tri[:,2,:2]-tri[:,0,:2])
    cross=xy[:,0]*uv[:,1]-xy[:,1]*uv[:,0]
    up=tri[cross>1.e-9]
    return tri, up


def planar_projection_by_role(ground,material):
    tags={i for i,name in enumerate(ground["material_names"]) if name and ("齐平" in name or "缘石" in name)}
    return np.isin(material,list(tags)).astype(np.int32)


def pack_pavers(row,v,f,mat,native,recent,buildings,protected):
    marks=components(f,len(v))
    candidates=[]
    probes=[]
    role_field=planar_projection_by_role(row,mat)
    for n,ff in enumerate(marks,1):
        tri,up=triangulated_piece(v,f[ff])
        if not len(up):
            continue
        if not np.all(sh.covers(REGION,sh.points(tri[:,:,:2].reshape(-1,2)))):
            continue
        if not closed(f[ff]):
            continue
        top=up.mean(axis=1)
        if not np.all(~sh.contains_xy(protected,top[:,0],top[:,1])):
            continue
        candidates.append((n,ff,top))
        probes.append(top)
    if not candidates:
        return None
    samples=np.concatenate(probes)
    r,_=native.sample(samples[:,:2])
    o,old_id=recent.sample(samples[:,:2])
    b,building_id=buildings.sample(samples[:,:2])
    z=np.where(old_id>=0,o,np.where(building_id>=0,b,r))
    start,count,accepted=0,0,[]
    declined=0
    gaps=[]
    controls=[]
    findings=[]
    for n,ff,top in candidates:
        en=start+len(top)
        dz=top[:,2]-z[start:en]
        start=en
        if not np.isfinite(dz).all() or np.min(dz)<.0015 or np.max(dz)>.058:
            declined+=1
            k=int(np.argmin(dz) if np.min(dz)<.0015 else np.argmax(dz))
            j=en-len(top)+k
            findings.append({"unit":int(n),"sample_xyz_m":top[k].tolist(),"support_z_m":float(z[j]) if np.isfinite(z[j]) else None,
                             "support_owner":"R15" if old_id[j]>=0 else "building" if building_id[j]>=0 else "R09"})
            continue
        accepted.extend(ff.tolist())
        count+=1
        gaps.extend(dz.tolist())
        # Two deterministic real face centroids per block when available.
        ranked=np.argsort(dz)
        for k in np.unique(ranked[[0,-1]]):
            controls.append([int(n),*top[k].tolist(),float(z[en-len(top)+k]),float(dz[k])])
    if not accepted:
        return None
    selected=np.asarray(accepted,dtype=np.int32)
    src_units=np.zeros(len(f),np.int32)
    for n,ff,_ in candidates:
        src_units[ff]=n
    idx, renumber=np.unique(f[selected].ravel(),return_inverse=True)
    vv,final=v[idx],renumber.reshape(-1,3).astype(np.int32)
    proof={"source_feature_id":row["key"],"closed_units":count,"suspect_unit_omitted":declined,
           "saved_input_vertices_in_m":len(v),"mesh_source_triangles":len(f),
           "accepted_vertices":len(vv),"accepted_triangles":len(final),
           "clearance_m_min_median_max":np.percentile(gaps,[0,50,100]).tolist(),"sample_count":len(controls),
           "excluded_unconfirmed_support":findings}
    return proof,(vv,final,role_field[selected],src_units[selected],np.asarray(controls))


def independent_controls():
    axial=west_axis()
    south=REGION.boundary.intersection(axial)
    distance=axial.project(south)
    inward=list(axial.interpolate(distance-.15).coords[0])
    onward=list(axial.interpolate(distance+.15).coords[0])
    return {
        "north_nodes":[[120.67562914511655,487.4344794661738],[121.5,492.0],[123.65831478242762,503.712149602361]],
        "south_exit":[[97.899,362.94],[94.51,344.39],inward],
        "south_boundary":{"exact_world_xy_m":list(south.coords[0]),"local_probe_15cm_inside":inward,
                          "regional_R09_route_15cm_beyond":onward,"status":"sample_crop_on_continuing_walk"},
        "wuzhande_east":{"axis_start_xyz_m":[115.72536383830943,460.36379032466846,7.942351429662002],
                        "stair_toe_xyz_m":[100.86351886272914,463.70936144726244,7.077145531881896],
                        "spacing_m":.25,"side_offset_m":.38},
        "building_connection":[
            {"part":"000010","path":"图书馆东阶至逸仙路","xy":[[91.17389649513126,367.7291318051313],[94.58,367.043],[96.2,366.719],[98.47,366.263]]},
            {"part":"000011","path":"伍沾德堂东面与西中轴","xy":[[102.60,463.318],[109.84,461.689],[115.72536383830943,460.36379032466846]]},
            {"part":"000037","path":"丰盛堂东引道","xy":[[51.85607805883727,425.8064294419134],[54.765,425.24],[64.,423.845],[87.,419.055],[100.103,416.320],[107.386,414.802]]},
            {"part":"000038","path":"岭南堂北门至北侧服务路","xy":[[133.84527512057443,422.957089812793],[133.974,423.655]]},
        ],
    }


def patch_domain(patches):
    write(EXCLUSION,{"type":"FeatureCollection","name":"R16新增道路补面专属投影，母场地应减去实测投影域",
                     "features":[feature("R16/ROAD/BED/"+s["id"],g) for s,g,t,p in patches]})
    print("R16 exact road bed repairs",[(s["id"],round(g.area,4)) for s,g,t,p in patches],flush=True)


def displayed_000011():
    # Reuse the R05 cut already adopted by R09 at this known intersection.
    with gzip.open(R05_AUTHORED,"rt",encoding="utf-8") as f:
        row=json.load(f)["site_display_copies"]["000011"]["site-ground"]
    v=np.asarray(row["vertices"],dtype=float)
    f=np.asarray(row["faces"],dtype=np.int32)[:,:3]
    return v,f


def buildings_mesh():
    tris=[]
    for row in read(BUILDING/"建筑自带地表投影.geojson")["features"]:
        if row["properties"]["part_id"]==OLD_WU_PART:
            v,f=displayed_000011()
            tris.append(v[f])
            continue
        with np.load(BUILDING/row["properties"]["npz"]) as a:
            tris.append(a["vertices"][a["faces"]])
    return Mesh(np.concatenate(tris))


def wu_ground_release(native,codes):
    v,f=displayed_000011()
    retained=tidy(sh.union_all(polygon(v[f]),grid_size=CELL_GRID))
    data=read(BUILDING/"建筑自带地表投影.geojson")
    obj=next(row for row in data["features"] if row["properties"]["part_id"]==OLD_WU_PART)
    old_geometry=shape(obj["geometry"])
    replaced=tidy(sh.difference(old_geometry,retained,grid_size=CELL_GRID))
    old_hard=tidy(sh.union_all(polygon(native[codes==144]),grid_size=CELL_GRID))
    hard=tidy(sh.intersection(replaced,old_hard,grid_size=CELL_GRID))
    key="000011/site-ground"
    h=sha256(v.astype("<f8").tobytes()+f.astype("<i4").tobytes()).hexdigest()
    def release(g,role):
        item=feature(key,g)
        item["properties"].update(part_id=OLD_WU_PART,source_component="site-ground",operation="remove_projection",
            replacement="R16/SITE/NATIVE / b75ac5f2",domain_role=role,source_display_sha256=h,
            source_R05_delivery_sha256=digest(R05_AUTHORED))
        return {"type":"FeatureCollection","features":[item]}
    write(HERE/"地表走廊冲突裁让.geojson",release(hard,"historic_paved_core"))
    write(HERE/"伍沾德堂原R09连续场地裁让.geojson",release(replaced,"full_prior_saved_display_extent"))
    with np.load(BUILDING/obj["properties"]["npz"]) as archive:
        raw=Mesh(archive["vertices"][archive["faces"]])
    bed=Mesh(native)
    axis=west_axis()
    sections=[]
    for y in (434.,442.,451.,460.,468.,477.,485.):
        pt=axis.intersection(LineString([(80.,y),(140.,y)]))
        mid=np.array(pt.coords[0])
        offset=np.asarray([-2.30,-2.05,-1.89,0.,1.89,2.05,2.30])
        points=mid+offset[:,None]*[.983678,-.179938]
        target,_=bed.sample(points)
        from_old,_=raw.sample(points)
        sections.append({"center_y_m":y,"offsets_m":offset.tolist(),"xy_m":points.tolist(),
                         "original_carrier_z_m":from_old.tolist(),"R09_b75_z_m":target.tolist(),
                         "original_minus_b75_m":(from_old-target).tolist()})
    write(HERE/"地表走廊冲突断面.json",{"part_id":OLD_WU_PART,"source_component":"site-ground","R05_mesh_geometry_sha256":h,
          "R05_authored_data_sha256":digest(R05_AUTHORED),"R05_display_triangles":len(f),"R05_display_vertices":len(v),
          "building_full_projection_m2":old_geometry.area,"historic_paved_core_m2":hard.area,
          "original_R09_display_retained_m2":retained.area,"original_R09_display_difference_m2":replaced.area,
          "R05_display_geometry_local":release(retained,"original_R09_saved_display_carrier")["features"][0]["geometry"],
          "retain_footing_components":["entry-east-steps","entry-west-steps"],"sections":sections})
    print("R16 WU conflict zones",round(hard.area,4),round(replaced.area,4),flush=True)


def plan(domains_only=False):
    p,c,parents=local_native()
    protect=protected_footprints()
    patches=support_patches(p,c,parents,protect)
    patch_domain(patches)
    wu_ground_release(p,c)
    if domains_only:
        return
    r09_sha, saved = objects("R09")
    r15_sha, earlier = previous_surfaces()
    if not any(row["key"]=="CAMPUS/R05/PAVING/west_north" for row,v,f,c in saved):
        raise ValueError("没有从 R09 保存件提取到中轴西道的旧实体板。")
    native=Mesh(p)
    earlier_tris=np.concatenate([v[f] for row,v,f,a in earlier if row["role"]=="ground"])
    earlier_mesh=Mesh(earlier_tris)
    buildings=buildings_mesh()
    patch_out=[]; bits={}; solids=[]
    for spec,g,tri,pid in patches:
        slug="bed"+str(len(patch_out))
        coord,faces=np.unique(np.round(tri.reshape(-1,3),8),axis=0,return_inverse=True)
        bits[slug+"_v"]=coord; bits[slug+"_f"]=faces.reshape(-1,3).astype(np.int32); bits[slug+"_parent"]=pid
        patch_out.append({**spec,"key":"R16/ROAD/BED/"+spec["id"],"prefix":slug,"phase":"replace","source_surface_code":PATCH_CODE,
                          "area_m2":g.area,"source_triangles":len(tri),"display_cut_fill_m3":0.})
    for row,v,f,mat in saved:
        if row["key"] not in PAVING:
            continue
        q=pack_pavers(row,v,f,mat,native,earlier_mesh,buildings,protect)
        if not q:
            continue
        proof, arrays=q
        slug="stone"+str(len(solids))
        for label,data in zip(("v","f","role","unit","check"),arrays,strict=True):
            bits[slug+"_"+label]=data
        solids.append({"key":"R16/ROAD/PAVING/"+PAVING[row["key"]],"prefix":slug,**proof})
    if "R16/ROAD/PAVING/WEST-SPINE" not in [s["key"] for s in solids]:
        raise ValueError("装配数据没有可保持原 Z 与支承的西中轴实体板。")
    np.savez_compressed(ARCHIVE,**bits)
    report={"revision":REVISION,"R09_scene_sha256":r09_sha,"R15_scene_sha256":r15_sha,"R09_TIN_sha256":digest(TIN),
            "mesh_archive_sha256":digest(ARCHIVE),"base_carrier":"R16/SITE/NATIVE",
            "000011_expected_display_site":"R09/R05 site_display_copies/000011/site-ground",
            "R05_000011_site_display_input_sha256":digest(R05_AUTHORED),
            "north_frozen_junction_xy_m":SEAM,"base_display_z_adjustment_m":0.,
            "objects":{"bed_patches":patch_out,"original_closed_paving":solids},"review_controls":independent_controls()}
    write(PLAN,report)
    print("R16 saved closed paving",[(r["key"],r["closed_units"],r["suspect_unit_omitted"],r["clearance_m_min_median_max"]) for r in solids],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domains-only",action="store_true")
    plan(parser.parse_args().domains_only)

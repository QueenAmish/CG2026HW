"""Fit existing stones to the actual R17 support and cut only confirmed receiver faces."""

from collections import Counter
import re

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import shapely as sh
from shapely.geometry import GeometryCollection, Point, mapping

from audit_song import Tin, base_tin, local_boundary, ref_polygons, summaries
from song_common import HERE, R162, R17, WATER_Z, WORK, read, sha, write


PLAN=HERE/"松园湖接合方案.json"
GEOMETRY=WORK/"松园湖就地拼合数据.npz"
GRID=.00001
MOTOR=re.compile(r"车行|车道|沥青|carriageway|asphalt",re.I)
FIT=("R11/PAVING/P", "R12/ROAD/N01", "R12/ROAD/D0", "R10.GARDEN.songtao.north.drain.", "R10.GARDEN.alumni.west.flush.")
SUPPORTS={"R10.GARDEN.pavilion.terrace.body","R10.GARDEN.pavilion.terrace.wet_toe",
          "R10.GARDEN.shore.north.retaining_tread","R10.GARDEN.shore.north.west_access_treads",
          "R11.SHORE.north.stone-coping","R11.SHORE.south.stone-coping","R11.SHORE.soft.closed-banks"}


def polys(tri):
    return sh.polygons(tri[:,:,:2])


def choose_area(geom):
    if geom is None or geom.is_empty:
        return
    if geom.geom_type=="Polygon":
        if geom.area>2.e-8:
            yield geom
    else:
        for p in getattr(geom,"geoms",()):
            yield from choose_area(p)


def region(tris):
    geom=polys(tris)
    return sh.union_all(geom[sh.area(geom)>2.e-8],grid_size=GRID).buffer(0)


def stable_tri(tri):
    return np.asarray(sorted(tuple(p) for p in np.rint(tri*1.e5).astype("i8")),dtype="i8")


def plaza_tops(pieces,tri,actual,reserved):
    edges=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    graph=coo_matrix((np.ones(len(edges),"i1"),(edges[:,0],edges[:,1])),shape=(len(pieces),len(pieces)))
    number,units=connected_components(graph,directed=False,return_labels=True)
    points=pieces[tri]
    cross=np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]); norm=np.linalg.norm(cross,axis=1)
    top=np.flatnonzero((norm>.00085)&(cross[:,2]>.70*norm))
    upper=points[top]
    footprints=polys(upper)
    occupied=sh.intersects(footprints,reserved)
    cross_area=np.zeros(len(upper),float)
    cross_area[occupied]=sh.area(sh.intersection(footprints[occupied],reserved,grid_size=GRID))
    overlap=np.zeros(number,float)
    assets=units[tri[top,0]]
    np.add.at(overlap,assets,cross_area)
    remove=overlap>.00020
    anchors=upper.mean(axis=1)
    grade,_=actual.at(anchors[:,:2])
    correction=np.where(np.isfinite(grade),np.maximum(0.,grade+.0029-anchors[:,2]),0.)
    need=np.zeros(number,float)
    np.maximum.at(need,assets,correction)
    need[remove]=0.
    if need.max()>.075:
        raise ValueError(f"北广场铺板高程偏离超过接触校正尺度 {need.max():.4f} m")
    top_vertices=np.unique(tri[top])
    pieces[top_vertices,2]+=need[units[top_vertices]]
    return np.flatnonzero(remove[units]),{"road_conflicts_unit_count":int(remove.sum()),"small_top_reseat_count":int((need>0).sum()),
                                         "max_tread_lift_m":float(need.max()),"preserved_xy":True}


def dry_fit(rows,old_npz,legacy,actual,reserved):
    arrays={}; receipts=[]
    for row in rows:
        if not row["id"].startswith(FIT):
            continue
        token=row["token"]
        old=old_npz[token+"_world"]
        uy,inv=np.unique(old[:,:2],axis=0,return_inverse=True)
        donor,_=legacy.at(uy)
        source,_=actual.at(uy)
        verified=np.isfinite(source)&np.isfinite(donor)&(abs(source-donor)<.75)
        delta=np.where(verified,source-donor,0.)
        new=old.copy();new[:,2]+=delta[inv]
        specific={}
        if row["id"]=="R12/ROAD/N01":
            dropped,specific=plaza_tops(new,old_npz[token+"_tri"],actual,reserved.buffer(.008))
            arrays[token+"_excluded_vertices"]=dropped.astype("i4")
        arrays[token+"_xyz_fit"]=new
        receipts.append({"id":row["id"],"token":token,"valid_fraction":float(verified.mean()),
                         "source_platform_shift_m":summaries(np.where(verified,delta,np.nan)),"horizontal_shift_m":0.,**specific})
    return arrays,receipts


def from_polygon(p):
    for geometry in choose_area(p):
        for face in sh.constrained_delaunay_triangles(geometry).geoms:
            coords=np.asarray(sh.orient_polygons(face).exterior.coords[:-1])
            if face.area>2.e-8:
                yield coords


def overlay_split(poly,records):
    for role,mask in records:
        if not poly.intersects(mask):
            continue
        covered=poly.intersection(mask)
        if covered.area>2.e-8:
            yield role,covered
        poly=poly.difference(mask)
        if poly.is_empty:
            return
    yield 0,poly


def z_on_triangle(xy,triangle):
    dx=triangle[1]-triangle[0];dy=triangle[2]-triangle[0]
    d=dx[0]*dy[1]-dx[1]*dy[0]
    offset=xy-triangle[0,:2]
    a=(offset[:,0]*dy[1]-offset[:,1]*dy[0])/d
    b=(dx[0]*offset[:,1]-dx[1]*offset[:,0])/d
    weights=np.column_stack((1.-a-b,a,b))
    return weights@triangle[:,2],weights


def clips_for(row,mesh,roles,support):
    token=row["token"]
    native=mesh[token]
    old_mat=mesh[token+"_material"]
    old_names=row["materials"]
    exclude=[i for i,name in enumerate(old_names) if MOTOR.search(name) or "松园湖" in name or "参考岸线" in name]
    projected=polys(native)
    domain=sh.union_all([zone for _,zone in roles],grid_size=GRID).buffer(0)
    valid=(sh.intersects(projected,domain) & (sh.area(projected)>2.e-8) & ~np.isin(old_mat,exclude))
    points=[]; weights=[]; class_ids=[]; parents=[]; replaced=[]
    for index in np.flatnonzero(valid):
        tri=native[index]
        if projected[index].intersection(domain).area<=2.e-8:
            continue
        keys=len(replaced)
        replaced.append(stable_tri(tri))
        for mode,geometry in overlay_split(projected[index],roles):
            if geometry.is_empty:
                continue
            for xy in from_polygon(geometry):
                z,bary=z_on_triangle(xy,tri)
                if mode==3:
                    above,_=support.at(xy+.000016*(xy.mean(axis=0)-xy))
                    # The original grade remains beneath the actual solid rather than crossing its displayed top.
                    z=np.where(np.isfinite(above),np.minimum(z,above-.038),z)
                points.append(np.column_stack([xy,z]));weights.append(bary)
                class_ids.append(mode);parents.append(keys)
    key="cut_"+row["id"].split("CAMPUS/TERRAIN/",1)[-1].replace("/","_")
    arrays={key+"_faces":np.asarray(points),key+"_barycentric":np.asarray(weights),key+"_roles":np.asarray(class_ids,dtype="i4"),
            key+"_parent":np.asarray(parents,dtype="i4"),key+"_keys":np.asarray(replaced,dtype="i8")}
    row={"surface_id":row["id"],"archive_token":token,"clip_token":key,"original_affected_triangles":len(replaced),
         "resulting_triangles":len(points),"roles":dict(Counter(class_ids))}
    return arrays,row


def vegetation_receipt(hard,ground_cut):
    path=R17/"园林"/"接地复筛"/"tree_candidates.json"
    raw=read(path)
    if isinstance(raw,dict):
        candidates=next((v for v in raw.values() if isinstance(v,list) and len(v)>50),[])
    else:
        candidates=raw
    hits=[]
    for tree in candidates:
        if not isinstance(tree,dict):
            continue
        p=tree.get("xy_z_m") or tree.get("xyz") or tree.get("xy") or tree.get("position") or tree.get("root") or tree.get("xyz_m")
        if not isinstance(p,list) or len(p)<2:
            continue
        dot=Point(p[:2])
        if hard.covers(dot) or ground_cut.covers(dot):
            hits.append({"id":tree.get("id") or tree.get("feature_id") or tree.get("source_id"),"xy":p[:2],
                         "new_hard_surface":hard.covers(dot),"localized_grade_mask":ground_cut.covers(dot)})
    return {"r17_garden_candidate_file":str(path.relative_to(R17)),"candidates_total":len(candidates),"intersections":hits}


def run():
    older=read(WORK/"旧版松园湖原件.json")
    receiver=read(WORK/"R17松园湖接合三角.json")
    boundary,_=local_boundary()
    hard,soft=ref_polygons()
    with np.load(WORK/"R17松园湖接合三角.npz") as base, np.load(WORK/"旧版松园湖保存三角.npz") as source, np.load(R162/"工作"/"场地.npz") as old:
        current,_=base_tin(receiver,base,"r2")
        documented=Tin(np.concatenate([old[key] for key in ("m000","m002")]))
        receiver_rows=next(row for row in receiver if row["stage"]=="r2")["records"]
        shields=[]
        for row in receiver_rows:
            key=row["token"]
            slots=[i for i,m in enumerate(row["materials"]) if MOTOR.search(m)]
            use=np.isin(base[key+"_material"],slots)
            if use.any():
                shields.append(region(base[key][use]))
        reserved=sh.union_all(shields,grid_size=GRID).buffer(0) if shields else GeometryCollection()
        pieces,receipt=dry_fit(older,source,documented,current,reserved)
        hard=hard.difference(reserved.buffer(.012)).difference(soft)
        soft=soft.difference(reserved.buffer(.012))
        hard=hard.buffer(0);soft=soft.buffer(0)
        old_structures=[]; old_walk=[]
        for row in older:
            token=row["token"]
            if row["id"] in SUPPORTS:
                old_structures.append(source[token+"_world"][source[token+"_tri"]])
            if row["id"].startswith("R11/PAVING/P"):
                d=source[token+"_world"][source[token+"_tri"]]
                old_walk.append(region(d[np.cross(d[:,1]-d[:,0],d[:,2]-d[:,0])[:,2]>1.e-8]))
        solid=Tin(np.concatenate(old_structures))
        # True water fragments are reserved independently through the target material and measured Z.
        ground_cut=region(solid.tri).difference(boundary.buffer(-.018)).difference(reserved.buffer(.015)).buffer(0)
        walk=sh.union_all(old_walk,grid_size=GRID).buffer(.018).buffer(-.012).difference(reserved.buffer(.012)).buffer(0)
        roles=[(3,ground_cut),(2,soft),(1,hard),(4,walk)]
        clips=[]
        for row in receiver_rows:
            if row["id"] not in {"CAMPUS/TERRAIN/0/1/0","CAMPUS/TERRAIN/1/1/0"}:
                continue
            material,row_clip=clips_for(row,base,roles,solid)
            if row_clip["original_affected_triangles"]:
                pieces.update(material)
                clips.append(row_clip)
    XY=sh.union_all([hard,soft,ground_cut,walk]).bounds
    np.savez_compressed(GEOMETRY,**pieces)
    plant=vegetation_receipt(hard.union(walk),ground_cut)
    write(HERE/"松园湖硬面与树草排让.geojson",{"type":"FeatureCollection","features":[
        {"type":"Feature","properties":{"id":"R17/SONG/NORTH-PLAZA","kind":"paving"},"geometry":mapping(hard)},
        {"type":"Feature","properties":{"id":"R11/PAVING/P01-P03","kind":"paving"},"geometry":mapping(walk)},
        {"type":"Feature","properties":{"id":"R17/SONG/ROUTE-PROTECT","kind":"paving"},"geometry":mapping(ground_cut)},
        {"type":"Feature","properties":{"id":"R10/LAKE/BED","kind":"water"},"geometry":mapping(boundary)}]})
    write(PLAN,{"library_geometry_sha256":sha(GEOMETRY),"receiver_candidate_clips":clips,"refitted_meshes":receipt,
                "work_bounds_xy_m":list(XY),"ground_cut_plan_area_m2":ground_cut.area,"retained_water_m2":boundary.area,
                "preserved_water_m":WATER_Z,"plaza_hard_area_m2":hard.area,"plaza_grass_area_m2":soft.area,"retained_walk_area_m2":walk.area,
                "original_carriageway_protected_m2":reserved.area,"vegetation_conflicts":plant})
    print("receiver fragments",clips,"paving fits",[(r["id"],r["valid_fraction"]) for r in receipt],flush=True)


if __name__=="__main__":
    run()

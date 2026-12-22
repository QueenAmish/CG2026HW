"""Isolate the single enclosed projected ground hole and cut its R09 support."""

import gzip
from hashlib import file_digest, sha256
import json

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape

from plan_r14 import overlap_bounds, projected, shapes, triangles
from scan_r14 import HERE, R09, SOIL, WORK, Mesh, read


ARCHIVE=WORK/"馆北交界保存承托.npz"
INDEX=WORK/"馆北交界原孔射线.json"
SOURCE=R09/"接地网格/精修后连续地表.npz"
R09_PIN="b75ac5f2eddf4fdac272c6c26a1246b0a078b1888505ad7710f02336755aa0d3"
PLAN=HERE/"馆北交界裁接.json.gz"
SCOPE=box(375.,499.,476.,520.)
HARD={2,7,8,9,14,15,204}
SEED=Point(396.212,507.882)


def digest(path):
    with path.open("rb") as handle:
        return file_digest(handle,"sha256").hexdigest()


def enclosed_hole(coverage):
    evidence=[]
    for poly in shapes(coverage):
        for ring in poly.interiors:
            hole=Polygon(ring)
            if hole.covers(SEED):
                evidence.append(hole)
    return evidence


def locate(index):
    with np.load(ARCHIVE) as data:
        mesh=np.concatenate([data[r["array"]] for r in index["ground_objects"]])
        hashes={r["id"]:sha256(data[r["array"]].astype("<f4").tobytes()).hexdigest() for r in index["ground_objects"]}
    fit=mesh[overlap_bounds(mesh,SCOPE)]
    coverage=sh.union_all(projected(fit))
    holes=enclosed_hole(coverage)
    if not holes:
        # Use a submillimetric join only to recover the topological ring. The
        # final cut is still subtracted against the unaltered active triangles.
        joined=coverage.buffer(.0007,join_style="mitre").buffer(-.0007,join_style="mitre")
        holes=enclosed_hole(joined)
    if len(holes)!=1:
        raise ValueError("无法从已保存地表唯一识别馆北封闭空白。")
    patch=holes[0].difference(coverage)
    if not 228.<patch.area<232. or not SCOPE.covers(patch):
        raise ValueError(f"馆北实际封闭孔异常 {patch.area:.3f} m²")
    return patch,coverage,hashes


def inherited(patch):
    if digest(SOURCE)!=R09_PIN:
        raise ValueError("R09 原保存承托指纹有变化。")
    with np.load(SOURCE) as f:
        faces=f["faces"]
        v=f["vertices"]
    xy=v[faces[:,:3],:2]
    a,b,c,d=SCOPE.buffer(2.).bounds
    lo=xy.min(axis=1)
    hi=xy.max(axis=1)
    ids=np.flatnonzero((lo[:,0]<=c)&(hi[:,0]>=a)&(lo[:,1]<=d)&(hi[:,1]>=b))
    native=v[faces[ids,:3]]
    records=[]
    projected_pieces=[]
    hard=[]
    original_soil=[]
    area={}
    for label,face in zip(ids,native,strict=True):
        origin=Polygon(face[:,:2])
        if origin.area<2.e-8:
            continue
        cut=origin.intersection(patch)
        if cut.area<.00000001:
            continue
        code=int(faces[label,3])
        if code not in HARD|SOIL:
            raise ValueError(f"R09 对孔内斑块的原面状态未核明 {code}")
        matrix=(face[1:,:2]-face[:1,:2]).T
        for t in triangles(cut):
            v=np.array(t)
            span=np.linalg.solve(matrix,(v-face[0,:2]).T).T
            pz=face[0,2]+span@(face[1:,2]-face[0,2])
            records.append([int(label),code,np.column_stack([v,pz]).round(8).tolist()])
            projected_pieces.append(t)
            (hard if code in HARD else original_soil).append(t)
        area[str(code)]=area.get(str(code),0.)+cut.area
    floor=sh.union_all(sh.polygons(np.array(projected_pieces)))
    hard_area=sh.union_all(sh.polygons(np.array(hard))) if hard else Polygon()
    soft=sh.union_all(sh.polygons(np.array(original_soil))) if original_soil else Polygon()
    return records,floor,hard_area,soft,area,Mesh(native)


def stations(patch,lookup):
    frozen=read(R09/"冻结空间索引.json")
    building=shape(next(r["shape"] for r in frozen["mass_outlines"] if r.get("part_id")=="SYSU-SC-DRAFT-PART-000277"))
    if building.intersection(patch).area>.000001:
        raise ValueError("补孔范围碰及体育馆原实体占地。")
    road=(next(r["geometry_local"]["coordinates"] for r in frozen["roads"] if r["osm_id"]=="way/301016543"))
    e,w=np.asarray(road[1]),np.asarray(road[2])
    sections=[]
    controls=[]
    seams=[]
    for x in (381.,384.,388.,396.,404.,411.,421.,428.,432.,436.,439.,442.,450.,460.):
        line=LineString([(x,490.),(x,520.)])
        wall=building.intersection(line).bounds[3]
        center=w[1]+(x-w[0])*(e[1]-w[1])/(e[0]-w[0])
        edge_to_road=LineString([(x,wall+.21),(x,center+2.)])
        values=sh.get_coordinates(sh.line_interpolate_point(edge_to_road,np.linspace(0.,edge_to_road.length,
                                   1+int(np.ceil(edge_to_road.length/.13)))))
        source_z=lookup.sample(values)[0]
        if not np.isfinite(source_z).all():
            raise ValueError("R09 没有完整覆盖馆北外墙到原沥青的断面。")
        sections.append({"x_m":x,"wall_start_xy_m":[x,wall+.21],"asphalt_endpoint_xy_m":[x,center+2.],
                         "xyz_original_m":np.column_stack((values,source_z)).tolist()})
        into=line.intersection(patch)
        if into.length>.12:
            low,high=into.bounds[1:4:2]
            seams.append({"x_m":x,"south_seam_y_m":low,"north_seam_y_m":high})
            if x>=421.:
                middle=into.interpolate(.5,normalized=True)
                px=list(middle.coords)[0]
                result=lookup.sample(np.array(px)[None,:])[0]
                controls.append([*px,float(result[0])])
    return sections,controls,seams


def main():
    inventory=read(INDEX)
    hole,coverage,active_fingerprints=locate(inventory)
    forms,footprint,hard,soft,by_code,lookup=inherited(hole)
    missing=hole.difference(footprint).area
    overlap=footprint.intersection(coverage).area
    if missing>.003 or overlap>.000002:
        raise ValueError(f"R09 对原孔覆盖不足或和原面叠层 {missing:.8f}/{overlap:.8f}")
    branches,pixels,seams=stations(hole,lookup)
    features=[]
    if not hard.is_empty:
        features.append({"type":"Feature","properties":{"id":"369_NORTH_APRON","r14_road_zone":113},"geometry":mapping(hard)})
    desc={"revision":"R14-GYM-NORTH-APRON-01","source_R14_sha256":inventory["source_sha256"],"source_R09_sha256":R09_PIN,
          "hole_xy_bounds_m":list(hole.bounds),"expected_void_m2":hole.area,"r09_areas_by_code_m2":by_code,
          "missing_plan_area_m2":missing,"active_overlap_plan_area_m2":overlap,"projected_added_ground":mapping(footprint),
          "planting_exclusion":{"type":"FeatureCollection","features":features},"source_soft_fringes":mapping(soft),
          "source_triangles":forms,"building_to_road_sections":branches,"unprojected_hole_controls":pixels,
          "projected_seams":seams,"active_start_triangles_sha256":active_fingerprints}
    PLAN.write_bytes(gzip.compress(json.dumps(desc,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode(),
                                  mtime=0,compresslevel=6))
    print("GYM NORTH PLAN",len(forms),hole.area,hole.bounds,by_code,"missing",missing,"overlap",overlap,flush=True)


if __name__=="__main__":
    main()

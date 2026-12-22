"""Cut original R09 planes for the space beside the reviewed campus routes."""

import numpy as np
import shapely as shp
from shapely.geometry import Polygon, box, shape

from project_r15 import BASE_SHA, CITY, GATE, REVIEW, ROADS, TIN, TIN_SHA, WORK, digest, read, write
from plan_common import features, footprint, read_geometry, surface_cut


# Keep the whole knoll, small lake and north side of the joined campus street.
CONTEXT = Polygon([(80.,502.),(119.,478.),(145.,429.),(358.,430.),
                   (370.,468.),(371.,509.),(371.,548.),(346.,561.),(304.,565.),
                   (319.,608.),(315.,632.),(273.,647.),(245.,645.),(81.,654.)])


def protect_rooms(source,indices,codes,domain):
    """Preserve site grades outside the verified interior envelopes."""
    request=GATE/"室内地表保护域.geojson"
    if not request.exists():
        xyz,parent=surface_cut(source,indices,domain)
        return xyz,parent,codes[parent],[]
    records=read(request)["features"]
    assert records
    by_elevation=sorted(records,key=lambda f:float(f["properties"]["slab_m"]))
    active=domain
    vertices,parents,classes,summary=[],[],[],[]
    for f in by_elevation:
        prop=f["properties"]
        slab=float(prop["slab_m"])
        target=slab-.23
        protected=active.intersection(shape(f["geometry"]))
        if protected.area<=1.e-8:
            continue
        xyz,parent=surface_cut(source,indices,protected)
        z=xyz[:,:,2].copy()
        xyz[:,:,2]=np.minimum(z,target)
        delta=z-xyz[:,:,2]
        region=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2]
        volume=float(np.sum(np.abs(region)*.5*delta.mean(axis=1)))
        summary.append({"part_id":prop["part_id"],"protected_projection_m2":protected.area,
                        "reference_slab_z_m":slab,"subgrade_limit_m":target,"display_cut_m3":volume,
                        "max_change_m":float(delta.max())})
        vertices.append(xyz)
        parents.append(parent)
        classes.append(np.full(len(xyz),9120,np.int32))
        active=active.difference(protected)
    xyz,parent=surface_cut(source,indices,active)
    return (np.concatenate([xyz,*vertices]),np.concatenate([parent,*parents]),
            np.concatenate([codes[parent],*classes]),summary)


def trim_geosciences_site():
    raw=GATE/"地环大楼自带地表三角.npz"
    prior=GATE/"地环与R14实叠域.geojson"
    if not raw.exists() or not prior.exists():
        return None
    overlapping=read_geometry(prior)
    with np.load(raw) as data:
        xyz=data["vertices"][data["faces"]]
        polygon=data["original_polygon_index"]
    floor=footprint(xyz)
    # The millimetre search margin lets clipping include source boundary triangles.
    # The half-millimetre separation is below scene sampling tolerance and avoids z-fighting.
    selection=floor.buffer(.001).difference(overlapping.buffer(.0005))
    trimmed,parents=surface_cut(xyz,np.arange(len(xyz),dtype=np.int32),selection)
    saved=footprint(trimmed)
    np.savez_compressed(REVIEW/"地环场地显示裁切.npz",xyz=trimmed.astype(np.float32),parent_face=polygon[parents])
    value={"input_triangles":len(xyz),"kept_triangles":len(trimmed),"overlap_cut_m2":floor.intersection(overlapping).area,
           "remaining_overlap_m2":saved.intersection(overlapping).area,"source_mesh":raw.name}
    assert value["remaining_overlap_m2"]<.001
    return value


def main():
    assert digest(TIN)==TIN_SHA
    ex=read(WORK/"R14保存地表索引.json")
    assert ex["input"]==BASE_SHA
    with np.load(WORK/"R14保存地表.npz") as a:
        carry=np.concatenate([a[i["array"]] for i in ex["layers"]])
    boundary=CONTEXT.buffer(.5)
    existing=footprint(carry, boundary)
    new_roads=read_geometry(ROADS/"道路精确承托域.geojson")
    cuts=read_geometry(CITY/"市政切槽.geojson")
    occupied=[GATE/"学人馆自带地表投影.geojson"]
    if (GATE/"地环大楼需去重区域.geojson").exists():
        occupied.append(GATE/"地环大楼需去重区域.geojson")
    occupied=[read_geometry(f) for f in occupied if f.exists()]
    combined=shp.union_all([existing,new_roads,cuts,*occupied], grid_size=1.e-6)
    domain=CONTEXT.difference(combined)
    with np.load(TIN) as a:
        verts=a["vertices"]
        f=a["faces"]
        x0,y0,x1,y1=CONTEXT.bounds
        extent=(verts[:,0]>=x0-6)&(verts[:,0]<=x1+6)&(verts[:,1]>=y0-6)&(verts[:,1]<=y1+6)
        ii=np.flatnonzero(extent[f[:,:3]].any(axis=1))
        sample,pieces,codes,rooms=protect_rooms(verts[f[ii,:3]],ii,f[:,3],domain)
    real=footprint(sample)
    np.savez_compressed(REVIEW/"R15邻接原地表.npz", xyz=sample.astype(np.float32),
                        parent=pieces, source_code=codes.astype(np.int32))
    write(REVIEW/"校园接续原地面.geojson",features([(real,{"role":"R09 原 TIN 余域"})]))
    write(REVIEW/"邻接原地表读数.json",{
        "source_R09_sha256":TIN_SHA,"source_R14_sha256":BASE_SHA,
        "input_road_domain_sha256":digest(ROADS/"道路精确承托域.geojson"),
        "new_ground_m2":real.area,"overlap_with_R14_m2":real.intersection(existing).area,
        "overlap_with_new_roads_m2":real.intersection(new_roads).area,
        "original_native_faces_used":len(set(pieces)),"result_triangles":len(pieces),
        "accepted_buildings_own_site_projection_m2":sum(s.intersection(CONTEXT).area for s in occupied),
        "indoor_subgrade_correction":rooms,
        "geosciences_owned_site_clip":trim_geosciences_site(),
    })
    assert real.intersection(combined).area<.001
    print("R15 context",len(pieces),real.area)


if __name__=="__main__":
    main()

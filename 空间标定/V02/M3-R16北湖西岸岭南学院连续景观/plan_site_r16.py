"""Make an exact R09 terrain patch between the saved R15 and building sites."""

from pathlib import Path
import sys

import numpy as np
import shapely as shp
from shapely.geometry import Polygon, Point, shape

from project_r16 import BASE_SHA,BUILD,R15,REVIEW,ROADS,SCOPE,TIN,TIN_SHA,WORK,digest,read,write

sys.path.insert(0,str(R15))
from plan_common import features,footprint,read_geometry,surface_cut


def indexed_features(filename):
    path=Path(filename)
    if not path.exists():
        return {}
    field=read(path)
    return {(r["properties"]["part_id"],r["properties"]["source_component"]):r
            for r in field["features"]}


def room_masks():
    f=read(BUILD/"室内地表保护域.geojson")["features"]
    return [(shape(row["geometry"]),float(row["properties"]["slab_m"]),row["properties"]["part_id"])
            for row in sorted(f,key=lambda q:q["properties"]["slab_m"])]


def clip_nearby(source,indices,domain):
    if domain.is_empty:
        return np.empty((0,3,3),dtype=np.float64),np.empty(0,dtype=indices.dtype)
    x0,y0,x1,y1=domain.bounds
    lower=source[:,:,:2].min(axis=1)
    upper=source[:,:,:2].max(axis=1)
    keep=(upper[:,0]>x0)&(lower[:,0]<x1)&(upper[:,1]>y0)&(lower[:,1]<y1)
    shp.prepare(domain)
    return surface_cut(source[keep],indices[keep],domain)


def carve(src,indices,domain,rooms):
    """Remove ground intrusions only below the measured white-model floor cutouts."""
    planes=[]
    parents=[]
    underground=[]
    metrics=[]
    outer=domain
    for mask,z,part in rooms:
        active=outer.intersection(mask)
        if active.area<=1.e-8:
            continue
        xyz,ids=clip_nearby(src,indices,active)
        if not len(xyz):
            continue
        old=xyz[:,:,2].copy()
        xyz[:,:,2]=np.minimum(old,z-.125)
        delta=old-xyz[:,:,2]
        area=abs(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2])*.5
        metrics.append({"part_id":part,"display_slab_z_m":z,"plan_m2":active.area,
                        "display_cut_m3":float(np.sum(area*delta.mean(1))),
                        "largest_change_m":float(delta.max())})
        outer=outer.difference(active)
        planes.append(xyz)
        parents.append(ids)
        underground.append(np.ones(len(ids),bool))
    xyz,ids=clip_nearby(src,indices,outer)
    return np.concatenate([xyz,*planes]),np.concatenate([ids,*parents]),np.concatenate(
        [np.zeros(len(ids),bool),*underground]),metrics


def building_sites(boundary,legacy,rooms):
    permanent=indexed_features(BUILD/"建筑自带地表投影.geojson")
    revisions=indexed_features(BUILD/"R09活动场地替件投影.geojson")
    slots=[]
    shapes=[]
    assigned=legacy
    # Structural entries and their site carriers keep the original module's world position.
    for (part,component),row in permanent.items():
        use=revisions.get((part,component),row)
        prop=use["properties"]
        with np.load(BUILD/prop["npz"]) as d:
            xyz=d["vertices"][d["faces"]].astype(np.float64)
            original=d["original_polygon_index"]
        source_shape=shape(use["geometry"])
        target=source_shape.intersection(boundary.buffer(1.4)).difference(assigned)
        idx=np.arange(len(xyz),dtype=np.int32)
        # Restrict to the approved building and the already surveyed corridor.
        data,parents,under,work=carve(xyz,idx,target,rooms)
        real=footprint(data)
        assert real.intersection(assigned).area<.018,(part,real.intersection(assigned).area)
        filename=f"{part[-6:]}_R16保存场地计划.npz"
        np.savez_compressed(REVIEW/filename,triangles=data.astype(np.float32),parent_face=original[parents],
                            below_room=under)
        slots.append({"part_id":part,"component_id":component,"file":filename,
                      "uses_archived_display_revision":use is not row,
                      "source_triangles":prop["npz"],"approved_site_area_m2":source_shape.area,
                      "retained_area_m2":real.area,"site_cut_under_rooms":work,
                      "overlap_with_previous_removed_m2":source_shape.intersection(assigned).area})
        shapes.append(real)
        assigned=shp.union_all([assigned,real],grid_size=1.e-6)
    return slots,shapes


def point_cloud_checks(legacy,active,scene_range):
    boundary=legacy.boundary.intersection(scene_range.buffer(-.01))
    line_nodes=[boundary] if boundary.geom_type=="LineString" else list(getattr(boundary,"geoms",[]))
    samples=[]
    for line in line_nodes:
        if line.geom_type!="LineString" or line.length<.65:
            continue
        for d in np.arange(.22,line.length-.19,.72):
            pos=line.interpolate(float(d))
            x,y=pos.coords[0]
            tx,ty=line.interpolate(float(d+.045)).coords[0]
            tangent=np.asarray([tx-x,ty-y])
            length=np.linalg.norm(tangent)
            if length<1.e-6:
                continue
            dxy=.055*np.array([-tangent[1],tangent[0]])/length
            arr=np.asarray([x,y])
            a,b=arr-dxy,arr+dxy
            if legacy.contains(Point(*a))==legacy.contains(Point(*b)):
                continue
            if not legacy.contains(Point(*a)):
                a,b=b,a
            if not active.covers(Point(*b)):
                continue
            samples.append({"old_xy_m":a.tolist(),"new_xy_m":b.tolist()})
    return samples


def main():
    assert digest(TIN)==TIN_SHA
    boundary=Polygon(SCOPE)
    earlier_index=read(WORK/"R15已保存场地三角.json")
    assert earlier_index["source_sha256"]==BASE_SHA
    with np.load(WORK/"R15已保存场地三角.npz") as p:
        old=footprint(np.concatenate([p[k] for k in earlier_index["datasets"]]),boundary.buffer(1.9))
    # The R15.2 stone cap occupies the strip between its dry and wet rings.
    # Include the apron to prevent the native high bank from reappearing through the water.
    from project_r16 import R152
    saved_shore=shape(read(R152/"场地数据/北湖岸线版本.geojson")["features"][3]["geometry"])
    old=old.union(saved_shore.intersection(boundary.buffer(1.8)))
    rooms=room_masks()
    owners,sites=building_sites(boundary,old,rooms)
    roadfile=ROADS/"R16道路独占补片.geojson"
    road=read_geometry(roadfile) if roadfile.exists() else Polygon()
    entrance=BUILD/"011入口承托投影.geojson"
    step_base=read_geometry(entrance) if entrance.exists() else Polygon()
    obstacle=shp.union_all([old,*sites,road,step_base],grid_size=1.e-6)
    domain=boundary.difference(obstacle)
    with np.load(TIN) as d:
        verts=d["vertices"]
        f=d["faces"]
        x0,y0,x1,y1=boundary.bounds
        local=(verts[:,0]>x0-4)&(verts[:,0]<x1+4)&(verts[:,1]>y0-4)&(verts[:,1]<y1+4)
        choices=np.flatnonzero(local[f[:,:3]].any(axis=1))
        xyz,parents,under,control=carve(verts[f[choices,:3]],choices,domain,rooms)
    good=footprint(xyz)
    code=f[parents,3].astype(np.int32)
    code[under]=9120
    overlap=good.intersection(obstacle).area
    assert overlap<.015,overlap
    np.savez_compressed(REVIEW/"R16原TIN场地计划.npz",triangles=xyz.astype(np.float32),
                        original_face=parents,source_surface_code=code)
    write(REVIEW/"R16场地界线.geojson",features([
        (boundary,{"role":"R16 target"}),
        (old.intersection(boundary),{"role":"retained R15 support"}),
        (good,{"role":"R16 native ground"}),
        *[(g,{"role":"accepted building owned site","part_id":info["part_id"]})
          for g,info in zip(sites,owners,strict=True)]
    ]))
    write(REVIEW/"R16场地装配记录.json",{
        "prior_scene_sha256":BASE_SHA,"source_tin_sha256":TIN_SHA,"vertices_projected_boundary":SCOPE,
        "exact_old_overlay_area_m2":old.intersection(boundary).area,"retained_native_m2":good.area,
        "native_triangles":len(xyz),"road_independent_patch_area_m2":road.area,
        "protected_archived_entrance_support_m2":step_base.area,
        "no_coincident_native_overlap_m2":overlap,"original_surface_codes":sorted(set(map(int,code))),
        "assembled_building_sites":owners,"model_subgrade_adjustment_only_inside":control,
        "handoff_probe_groups":point_cloud_checks(old,shp.union_all([good,*sites,road,step_base]),boundary)
    })
    print("R16 exact terrain",len(xyz),round(good.area,3),round(overlap,8),flush=True)


if __name__=="__main__":
    main()

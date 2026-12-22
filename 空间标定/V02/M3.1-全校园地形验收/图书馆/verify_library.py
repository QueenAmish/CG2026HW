"""Read the exported library patch and check its seam, deck seats and inherited road controls."""

import numpy as np
import shapely as sh
from shapely.geometry import box, shape

from fit_library import (FEATURE_ID, HERE, PATH_CUT, PATH_END, R05, R06, R07, W, CampusTIN,
                         Terrain, digest, expect_z, height_at, load, one_record, top_surface,
                         uv, world, write)


def slope_area(field, domain):
    indices=field.index.query(domain,predicate="intersects")
    area=sh.area(sh.intersection(domain,field.xy[indices]))
    slope=np.linalg.norm(field.gradient[indices],axis=1)
    steep=area[slope>.5].sum()
    return dict(area_m2=float(area.sum()),area_above_50pct_m2=float(steep),
                share_above_50pct=float(steep/area.sum()))


def readback():
    path=HERE/"图书馆补片.json.gz"
    patch=load(path)
    grade=Terrain(patch["vertices"],patch["faces"],patch["palette"])
    baseline=R06/"精修后连续地表.npz"
    archive=np.load(baseline)
    materials=load(R06/"入口装配数据.json.gz")["palette"]
    old=CampusTIN(dict(vertices=archive["vertices"],faces=archive["faces"],materials=materials))
    boundary=shape(patch["domain"])
    parent=old.surface(boundary)
    pub=load(R05/"中轴精修装配数据.json.gz")
    road0=next(r for r in pub["new_objects"] if r["id"]==FEATURE_ID)
    before=top_surface(road0)
    component=next(r for r in patch["environment_actions"] if r["feature_id"]==FEATURE_ID)
    after=top_surface(component)
    saved=load(R07/"R06场地保存网格.json.gz")["selected_supports"]
    approach=top_surface(one_record(saved,"W-APPROACH"))
    stair=top_surface(one_record(saved,"W-STAIR"))

    nodes=grade.vertices[sh.dwithin(sh.points(grade.vertices[:,:2]),boundary.boundary,.000014)]
    seam=np.array([p[2]-expect_z(parent,p[:2]) for p in nodes])
    indices=(after.faces[:,3]>=len(road0["materials"]))&(after.faces[:,3]<len(component["materials"])-1)
    centers=after.tri[indices].mean(1)
    deck=np.array([p[2]-expect_z(grade,p[:2]) for p in centers])
    coordinates=uv(centers[:,:2])
    assert ((coordinates[:,0]>PATH_CUT)&(coordinates[:,0]<PATH_END)).all()

    replaced={tuple(c["xyz"]) for c in patch["superseded_r05_reference_checks"]}
    preserved=[]
    for c in pub["reference_checks"]:
        x,y,z=c["xyz"]
        if c["district"]!="east_lawn" or (x,y,z) in replaced:
            continue
        v0=height_at(before,(x,y))
        v1=height_at(after,(x,y))
        if v0 is not None:
            preserved.append(dict(xyz=c["xyz"],former_surface_z_m=v0,rebuilt_surface_z_m=v1,
                                  difference_m=abs(v0-v1) if v1 is not None else None))

    layers={"terrain":grade,FEATURE_ID:after,"W-APPROACH":approach,"W-STAIR":stair}
    controls=[]
    for c in patch["controls"]:
        layer=c.get("surface",c["kind"])
        if layer not in layers:
            continue
        x,y,z=c["xyz"]
        read=expect_z(layers[layer],(x,y))
        controls.append(dict(c,mesh_z_m=read,error_m=abs(z-read)))
    signed_area=np.cross(grade.tri[:,1]-grade.tri[:,0],grade.tri[:,2]-grade.tri[:,0])[:,2]/2
    assert np.min(signed_area)>0
    assert abs(signed_area.sum()-boundary.area)<.001
    assert digest(baseline)==patch["baseline_sha256"]
    assert np.max(np.abs(seam))<.01
    assert np.min(deck)>0 and np.max(deck)<.03
    assert all(c["difference_m"] is not None and c["difference_m"]<.001 for c in preserved)
    assert all(c["error_m"]<c["tolerance_m"] for c in controls)
    shoulder_mask=world(box(-19,-5.25,-.19,44).difference(box(-19,W-6.59,-.19,W+6.59)))
    shoulder_mask=shoulder_mask.intersection(boundary)
    comparison=dict(baseline=slope_area(parent,shoulder_mask),proposed=slope_area(grade,shoulder_mask))
    summary=dict(patch_sha256=digest(path),area_difference_m2=abs(signed_area.sum()-boundary.area),
        seam_node_count=len(seam),seam_max_z_difference_m=float(np.max(np.abs(seam))),
        new_paver_top_face_count=len(deck),paver_seat_min_m=float(np.min(deck)),paver_seat_max_m=float(np.max(deck)),
        preserved_r05_controls=preserved,superseded_r05_count=len(replaced),control_readback=controls,
        same_area_shoulder_slope_comparison=comparison)
    write(HERE/"图书馆补片复核.json",summary)
    print("Readback",len(controls),"point controls",len(preserved),"inherited paving controls",
          len(deck),"paver seat facets",f"seam {summary['seam_max_z_difference_m']:.6f} m")


if __name__=="__main__":
    readback()

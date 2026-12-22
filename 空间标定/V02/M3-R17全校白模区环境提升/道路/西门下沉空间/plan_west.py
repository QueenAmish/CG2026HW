"""Cut the public display at the proven entrance aperture and feather the east step toe."""

from collections import Counter

import numpy as np
import shapely as sh
from shapely.geometry import box, mapping

from assess_west import Tin, frame_a
from west_common import CLIPS, INDEX, NPZ, PLAN, TARGET, read, sha, write


PORTAL=(10.78,-1.23,16.88,4.49)
EAST=(66.95,10.05,69.25,15.99)
EAST_X=(66.95,67.13,67.27,67.51,67.705,67.722,68.49,68.53,68.72,69.00,69.25)
EAST_MAX=(14.24,13.69,13.635,13.635,13.635,13.500,13.500,13.505,13.506,13.513,14.24)
EAST_Y=(10.05,10.22,10.38,10.50,11.,11.5,12.,12.5,13.,13.5,14.,14.5,15.,15.53,15.68,15.82,15.99)


def look_local(world,origin,frame):
    return (world-origin)@frame.T


def read_local(raw,key,origin,frame):
    data=raw[key].copy()
    data[:,:,:2]=look_local(data[:,:,:2],origin,frame)
    return data


def canonical(triangles):
    q=np.rint(triangles*1.e5).astype("i8")
    return np.take_along_axis(q,np.lexsort((q[:,:,2],q[:,:,1],q[:,:,0]),axis=1)[:,:,None],axis=1)


def triangles_in(poly):
    if poly.is_empty:
        return
    if poly.geom_type=="Polygon":
        if poly.area>1.e-8:
            for t in sh.constrained_delaunay_triangles(poly).geoms:
                if t.area>1.e-8:
                    yield np.asarray(sh.orient_polygons(t).exterior.coords[:-1])
    else:
        for child in getattr(poly,"geoms",()):
            yield from triangles_in(child)


def lift(xy,triangle):
    a,b=triangle[1]-triangle[0],triangle[2]-triangle[0]
    length=a[0]*b[1]-a[1]*b[0]
    d=xy-triangle[0,:2]
    u=(d[:,0]*b[1]-d[:,1]*b[0])/length
    v=(a[0]*d[:,1]-a[1]*d[:,0])/length
    weights=np.column_stack((1-u-v,u,v))
    return weights@triangle[:,2],weights


def grade(xy,z):
    dx=np.clip(np.minimum(xy[:,0]-EAST[0],EAST[2]-xy[:,0])/.18,0.,1.)
    dy=np.clip(np.minimum(xy[:,1]-EAST[1],EAST[3]-xy[:,1])/.45,0.,1.)
    blend=dx*dx*(3.-2.*dx)*dy*dy*(3.-2.*dy)
    cap=np.interp(xy[:,0],EAST_X,EAST_MAX)
    target=np.minimum(z,cap)
    return z+(target-z)*blend


def portal_seats(source,stairs,origin,frame):
    # Geometry-backed shallow perimeter liners preserve the public cut's exposed sides.
    z_from=np.r_[np.linspace(-1.23,4.49,57),np.arange(-1.17,4.18,.356),4.15]
    v=np.unique(np.round(np.clip(z_from,PORTAL[1],PORTAL[3]),6))
    result={}
    for n,side,u,inside,stair_u in ((1,"西",PORTAL[0],PORTAL[0]+.053,11.03),(2,"东",PORTAL[2],PORTAL[2]-.053,16.61)):
        outdoor_v=np.column_stack((np.full(len(v),u),v))
        flight_v=np.column_stack((np.full(len(v),stair_u),np.clip(v,-1.166,4.48)))
        upper=source.elevations(outdoor_v)
        lower=stairs.elevations(flight_v)-.095
        safe=np.isfinite(upper)&np.isfinite(lower)&(upper>lower+.035)
        rows=[]
        for vv,hi,lo,chosen in zip(v,upper,lower,safe,strict=True):
            if chosen:
                rows.append([u,inside,vv,lo,hi-.0013])
        result[str(n)]={"side":side,"id":f"R17/WEST/000102/PORTAL/LINER/{n}","samples_local":rows}
    return result


def main():
    before=read(INDEX)
    rows=before["records"]
    lookup={r["id"]:r for r in rows}
    origin,frame=frame_a()
    portal=box(*PORTAL)
    east=box(*EAST)
    activity=portal.union(east)
    grids=[box(x,y,X,Y) for x,X in zip(EAST_X,EAST_X[1:]) for y,Y in zip(EAST_Y,EAST_Y[1:])]
    with np.load(NPZ) as raw:
        target_row=lookup[TARGET]
        xyz=raw[target_row["token"]]
        local=read_local(raw,target_row["token"],origin,frame)
        protected=next(r for r in rows if r["part"]=="environment" and r["id"].endswith("/1"))
        asphalt=read_local(raw,protected["token"],origin,frame)
        road_tri=sh.polygons(asphalt[:,:,:2])
        area=sh.area(sh.intersection(road_tri,activity))
        if area.sum()>.0002:
            raise ValueError("西门拟修范围覆盖原车道路面")
        faces=sh.polygons(local[:,:,:2])
        scope=(sh.area(faces)>2.e-8)&sh.intersects(faces,activity)
        old=[]; parent=[]; patches=[]; kind=[]; bary=[]
        cut_area=0.;graded_area=0.;largest=0.;total_area_error=0.
        for index in np.flatnonzero(scope):
            obj=faces[index]
            cut=obj.intersection(portal)
            around=obj.intersection(east)
            if cut.area+around.area<=2.e-8:
                continue
            old.append(xyz[index]);token=len(old)-1
            untouched=obj.difference(activity)
            cut_area+=cut.area
            graded_area+=around.area
            total_area_error+=abs(untouched.area+cut.area+around.area-obj.area)
            when=[(0,untouched)]
            if around.area>2.e-8:
                when.extend((1,around.intersection(g)) for g in grids if around.intersects(g))
            native=local[index]
            upright=np.cross(native[1]-native[0],native[2]-native[0])[2]>0.
            for mode,where in when:
                for uv in triangles_in(where):
                    if not upright:
                        uv=uv[[0,2,1]]
                    z,weights=lift(uv,native)
                    new=grade(uv,z) if mode else z
                    largest=max(largest,float(max(z-new)))
                    patches.append(np.column_stack((uv@frame+origin,new)))
                    bary.append(weights)
                    parent.append(token);kind.append(mode)
        cut_tin=Tin(local)
        stepped=Tin(read_local(raw,lookup["L1-metro-independent-down-flight"]["token"],origin,frame))
        support=portal_seats(cut_tin,stepped,origin,frame)
    np.savez_compressed(CLIPS,keys=canonical(np.asarray(old)),fragment_xyz=np.asarray(patches),fragment_source=np.asarray(parent,"i4"),
                        fragment_role=np.asarray(kind,"i4"),fragment_barycentric=np.asarray(bary),source_xyz=np.asarray(old))
    manifest={"signed_public_input_sha256":before["source_public_sha256"],"target_id":TARGET,"local_origin":origin.tolist(),"local_axes":frame.tolist(),
              "public_road_id_checked":protected["id"],"public_road_plan_intersection_m2":float(area.sum()),"archive_patch_sha256":sha(CLIPS),
              "portal_local_uv":PORTAL,"east_feather_local_uv":EAST,"support_side_liners":support,
              "portal_cut_m2":cut_area,"east_grade_m2":graded_area,"maximum_regrade_m":largest,
              "affected_source_faces":len(old),"output_local_faces":len(patches),"output_face_classes":dict(Counter(kind)),
              "plan_partition_error_m2":total_area_error,
              "bbox_roof_documentation":{"portal_id":"L1-metro-independent-down-flight","threshold_id":"site-east-entry-steps-and-landing",
              "unchanged_building_slab_id":"L1-continuous-concrete-slab","untouched_inferred_vehicle_geometry":"SITE-INFERRED-GARAGE-RAMPS"}}
    write(PLAN,manifest)
    print({k:v for k,v in manifest.items() if k!="support_side_liners"},flush=True)


if __name__=="__main__":
    main()

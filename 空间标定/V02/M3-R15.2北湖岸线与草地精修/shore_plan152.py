"""Conform soft terrain to the photo-supported lake outline, keeping hard surfaces fixed."""
from collections import Counter
import math

import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
import shapely
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.geometry.polygon import orient

from site152 import CHECK, CTX, DATA, DISPLAY_Z, EXTENT, R09, R151, ROAD, WORK, read, write


def rounded_control(raw):
    raw=np.asarray(orient(raw,sign=1.).exterior.coords[:-1])
    segments=[]
    for i,p in enumerate(raw):
        a,b=raw[i-1],raw[(i+1)%len(raw)]
        before,after=a-p,b-p
        la,lb=np.linalg.norm(before),np.linalg.norm(after)
        length=min(la*.46,lb*.46,.85 if p[1]<501 else 6.8)
        start=p+before/la*length
        end=p+after/lb*length
        t=np.linspace(0,1,max(5,math.ceil(length*4)))[:,None]
        segments.extend(((1-t)**2*start+2*t*(1-t)*p+t*t*end).tolist())
    line=LineString(segments+[segments[0]])
    count=math.ceil(line.length/.67)
    points=shapely.line_interpolate_point(line,np.arange(count)*line.length/count)
    xy=shapely.get_coordinates(points)
    edges=np.roll(xy,-1,axis=0)-xy
    edges/=np.linalg.norm(edges,axis=1)[:,None]
    normals=np.column_stack((edges[:,1],-edges[:,0]))
    prev=np.roll(normals,1,axis=0)
    mitre=(normals+prev)/(1.+(normals*prev).sum(1))[:,None]
    return xy,mitre


def polygon_parts(geoms,parents):
    geoms,source=shapely.get_parts(geoms,return_index=True)
    parents=parents[source]
    use=(shapely.get_type_id(geoms)==3)&(shapely.area(geoms)>2.e-10)
    return geoms[use],parents[use]


WEST_BASE=np.array([127.11190681,490.68209093])
WEST_AXIS=np.array([23.31973505,125.54862991]);WEST_AXIS/=np.linalg.norm(WEST_AXIS)
WEST_OUT=np.array([-WEST_AXIS[1],WEST_AXIS[0]])


def fade(t):
    k=np.clip(t,0.,1.)
    return k*k*(3.-2.*k)


def west_window(xy):
    local=xy-WEST_BASE
    station=local@WEST_AXIS
    lateral=local@WEST_OUT
    gate=fade((station-3.)/12.)*(1.-fade((station-122.)/8.))
    return gate*(lateral>-.34)*(1.-fade((lateral-12.5)/2.3))


def conformed_z(xy,z,shore,clearance,south_width,terrain_id):
    d=shapely.distance(shapely.points(xy),shore.boundary)
    grid=((EXTENT[3]-xy[:,1])*4-.5,(xy[:,0]-EXTENT[0])*4-.5)
    south=np.clip((516.-xy[:,1])/14.,0.,1.)
    south=south*south*(3.-2.*south)
    width=12.+(south_width-12.)*south
    weights=[]
    for distances in clearance[:2]:
        clear=np.maximum(0.,map_coordinates(distances,grid,order=1,mode="nearest")-.34)
        t=np.clip(d/np.maximum(.005,np.minimum(width,d+clear)),0.,1.)
        weights.append(t*t*(3.-2.*t))
    smooth=weights[0]*(1.-south)+weights[1]*south
    bank=DISPLAY_Z+.224+.048*np.minimum(d,6.)+.016*np.sin(xy[:,1]*.39)*np.minimum(d,1.)
    default=z if terrain_id=="hall" else z+(bank-z)*(1.-smooth)
    west=west_window(xy)
    free=np.maximum(0.,map_coordinates(clearance[2],grid,order=1,mode="nearest")-.48)
    t=fade(d/np.maximum(.005,np.minimum(12.5,d+free)))
    west_z=bank+(z-bank)*t
    return default+(west_z-default)*west


def triangles_for_skin(polys,idx,land,grid,tree):
    cut=shapely.difference(polys,land)
    parts,source=polygon_parts(cut,idx)
    left,right=tree.query(parts,predicate="intersects")
    clipped=shapely.intersection(parts[left],grid[right])
    pieces,parents=polygon_parts(clipped,source[left])
    triangles,p=polygon_parts(shapely.constrained_delaunay_triangles(pieces),parents)
    array=shapely.get_coordinates(triangles).reshape(-1,4,2)[:,:3]
    return array,p


def terrain(data,terrain_id,shore,clearance,south_width):
    v=data[terrain_id+"_v"]
    f=data[terrain_id+"_f"]
    slots=data[terrain_id+"_mat"]
    full=v[f]
    p=shapely.polygons(full[:,:,:2])
    soft=slots==(1 if terrain_id=="context" else 7)
    if terrain_id=="context":
        # The earlier native mesh also carried a narrow rim of old water-coded faces.
        codes=data[terrain_id+"_source_surface_code"]
        soft|=codes==129
        # The old context path at the south end was elevated together with a false
        # bank. Regrade its original surfaces continuously across the lake-end apron.
        # The named R15 road network and the hotel entrance remain pinned.
        soft|=np.isin(codes,[1,2,9,123,144,151])&(full[:,:,1].min(1)<516.)
        near_west=np.any(west_window(full[:,:,:2].reshape(-1,2)).reshape(-1,3)>.0,axis=1)
        soft|=np.isin(codes,[1,2,9,123,144,151])&near_west
    if terrain_id=="hall":
        soft=np.any(west_window(full[:,:,:2].reshape(-1,2)).reshape(-1,3)>.0,axis=1)
    land=shore.buffer(36.3)
    selected=np.flatnonzero(soft&shapely.intersects(p,land)&(shapely.area(p)>1.e-9))
    fixed=np.flatnonzero(~np.isin(np.arange(len(f)),selected))
    x0,y0,x1,y1=shapely.total_bounds(p[selected])
    size=1.25
    yy,xx=np.mgrid[math.floor(y0/size):math.ceil(y1/size),math.floor(x0/size):math.ceil(x1/size)]
    xx,yy=xx.ravel()*size,yy.ravel()*size
    grid=shapely.box(xx,yy,xx+size,yy+size)
    xy,idx=triangles_for_skin(p[selected],selected,shore,grid,shapely.STRtree(grid))
    source=full[idx]
    slopes=np.cross(source[:,1]-source[:,0],source[:,2]-source[:,0])
    d=xy-source[:,:1,:2]
    oldz=source[:,:1,2]-(d*slopes[:,None,:2]).sum(axis=2)/slopes[:,2,None]
    z=conformed_z(xy.reshape(-1,2),oldz.ravel(),shore,clearance,south_width,terrain_id).reshape(-1,3)
    refined=np.dstack([xy,z])
    area=(xy[:,1,0]-xy[:,0,0])*(xy[:,2,1]-xy[:,0,1])-(xy[:,1,1]-xy[:,0,1])*(xy[:,2,0]-xy[:,0,0])
    neg=area<0
    refined[neg]=refined[neg][:,[0,2,1]]
    points=np.r_[v,refined.reshape(-1,3)]
    _,first,inv=np.unique(np.round(points,6),axis=0,return_index=True,return_inverse=True)
    inv=inv.ravel()
    verts=points[first]
    faces=np.concatenate([inv[f[fixed]],inv[len(v):].reshape(-1,3)])
    parent=np.r_[fixed,idx]
    good=(faces[:,0]!=faces[:,1])&(faces[:,0]!=faces[:,2])&(faces[:,1]!=faces[:,2])
    faces,parent=faces[good],parent[good]
    used=np.unique(faces)
    faces=np.searchsorted(used,faces)
    delta=(z-oldz)
    av=delta.mean(1); ar=np.abs(area)/2.
    slope_n=np.cross(refined[:,1]-refined[:,0],refined[:,2]-refined[:,0])
    slope=np.linalg.norm(slope_n[:,:2],axis=1)/np.maximum(np.abs(slope_n[:,2]),1.e-14)
    south_patch=(xy[:,:,1].mean(1)<510.)&(np.max(np.abs(delta),axis=1)>.03)&(ar>.008)
    order=np.argsort(slope[south_patch]);weights=np.cumsum(ar[south_patch][order])
    q95=float(slope[south_patch][order][np.searchsorted(weights,weights[-1]*.95)]) if len(weights) else 0.
    metrics={"old_triangles":len(f),"output_triangles":len(faces),"retained_unclipped":len(fixed),
             "fixed_by_material_and_ownership":int((~soft).sum()),"southern_grade_p95":round(q95,4),
             "cut_ground_outside_water_m3":round(float(np.dot(ar,np.maximum(-av,0.))),2),
             "fill_ground_outside_water_m3":round(float(np.dot(ar,np.maximum(av,0.))),2),
             "absolute_cut_p95_m":round(float(np.percentile(-delta[delta<-.01],95)),3) if (delta<-.01).any() else 0,
             "min_and_max_display_grade_delta_m":[float(delta.min()),float(delta.max())]}
    return {terrain_id+"_v":verts[used],terrain_id+"_f":faces.astype(np.int32),terrain_id+"_source":parent.astype(np.int32)},metrics


def run():
    source=next(w for w in read(R09/"冻结空间索引.json")["water"] if w["osm_id"]=="way/291549766")
    raw=shape(source["geometry_local"])
    center,n=rounded_control(raw)
    inner=Polygon(center-.195*n)
    outer=Polygon(center+.315*n)
    assert inner.is_valid and outer.is_valid and inner.within(outer)
    raw_lawn=np.load(R151/"工作/显示地表索引.npz")
    locked=np.isin(raw_lawn["role"],[1,3,4,5,7,0])
    # Protect the surveyed footprint projections and the archived building contact surfaces.
    k=read(R151/"工作/R15真实表面索引.json")["surfaces"]
    ctx_id=next(i for i,s in enumerate(k.values()) if s["id"]==CTX)
    hard_eff=locked.copy()
    hard_eff[(raw_lawn["owner"]==ctx_id)&(raw_lawn["role"]==1)]=False
    xx=EXTENT[0]+(np.arange(locked.shape[1])+.5)*.25
    yy=EXTENT[3]-(np.arange(locked.shape[0])+.5)*.25
    near_zone=outer.buffer(37).envelope
    for b in read(R09/"冻结空间索引.json")["mass_outlines"]:
        footprint=shape(b["shape"])
        if footprint.intersects(near_zone):
            hard_eff|=shapely.intersects_xy(footprint.buffer(.40),xx[None,:],yy[:,None])
    # The hotel apron and adjoining ground share the western bank. Physical
    # entry paving, walls, thresholds and checked contact points stay pinned.
    west_hold=np.zeros_like(locked)
    north_assets=R151.parent/"M3-园北路北门滨江衔接R15/北门"
    works=read(north_assets/"室外接地保留域.geojson")["features"]
    buildings=read(north_assets/"室内地表保护域.geojson")["features"]
    anchors=[shape(f["geometry"]).buffer(.50) for f in works+buildings]
    hotel=read(R09.parent/"全校高精度白模/批次18/000049_中大学人馆/model.json")
    anchors.extend(Point(*r["xyz"][:2]).buffer(.68) for r in hotel["site_contacts"])
    route=next(r for r in hotel["paths"] if r["id"]=="lakeside paving and entrance to main lobby")
    anchors.append(LineString([p[:2] for p in route["points"]]).buffer(.63))
    for g in anchors:
        west_hold|=shapely.intersects_xy(g,xx[None,:],yy[:,None])
    clearance=(distance_transform_edt(~locked)*.25,distance_transform_edt(~hard_eff)*.25,distance_transform_edt(~west_hold)*.25)
    data=np.load(WORK/"基线湖区三角及源属性.npz")
    result={"rim_center":center,"rim_normal":n}
    alternatives=[]
    choices=[]
    for width in (22.,28.,36.):
        metrics={};arr={}
        for t in ("context","road","hall"):
            arrays,stats=terrain(data,t,outer,clearance,width)
            arr.update(arrays)
            metrics[t]=stats
        alternatives.append({"southern_transition_m":width,"terrain":metrics})
        choices.append(arr)
    # Choose the smallest edit with a similar 95th-percentile south-bank slope
    # to the broadest transition. This is a display sensitivity comparison.
    limit=alternatives[-1]["terrain"]["context"]["southern_grade_p95"]+.035
    chosen=next(i for i,a in enumerate(alternatives) if a["terrain"]["context"]["southern_grade_p95"]<=limit)
    result.update(choices[chosen]);metrics=alternatives[chosen]["terrain"]
    np.savez_compressed(DATA/"湖岸显示装配.npz",**result)
    tri=data["water_v"][data["water_f"]][:,:,:2]
    old=shapely.union_all(shapely.polygons(tri))
    measures=[]
    ring=raw.exterior
    for y in [510.,540.,570.,600.]:
        line=LineString([(80,y),(227,y)])
        measures.append({"y_m":y,"source_width_m":line.intersection(raw).length,
                         "old_water_width_m":line.intersection(old).length,"new_water_width_m":line.intersection(inner).length})
    write(DATA/"北湖岸线版本.geojson",{"type":"FeatureCollection","coordinate_frame":"V01 local metres, EPSG:32649",
           "features":[{"type":"Feature","properties":{"id":tag,"basis":state},"geometry":mapping(g)}
                       for tag,state,g in [("OSM_291549766","frozen reference",raw),
                           ("R15.1_water","previous display",old),("R15.2_wet_edge","aerial and source outline, revised display",inner),
                           ("R15.2_dry_edge","photo-constrained cap profile, inferred width",outer)]]})
    write(CHECK/"湖岸显示几何计算.json",{"original_water_area_m2":old.area,"frozen_water_outline_area_m2":raw.area,
          "revised_water_area_m2":inner.area,"display_z_m":DISPLAY_Z,"water_level_status":"unmeasured_display",
          "shore_hausdorff_m":ring.hausdorff_distance(inner.exterior),"width_checks":measures,
          "riparian_skin":metrics,"shore_cap_station_count":len(center),"alternatives":alternatives,
          "chosen_south_transition_m":alternatives[chosen]["southern_transition_m"]})
    print("Lake areas",old.area,raw.area,inner.area,"grading",metrics,flush=True)


if __name__=="__main__":
    run()

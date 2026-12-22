"""Distinguish retained covers from usable-volume conflicts in the reopened 705 export."""

from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
from audit113 import CODE,HERE,SPACE,Coordinates,Surface,collect_building,coords,envelope,polygons,read,sha,union_faces
from verify_merged113 import surfaces
import numpy as np
import shapely as sh
from shapely.geometry import LineString,Point,Polygon,box

ACTIVE=SPACE/"合并后回读"
KEY="CAMPUS/TERRAIN/-3/-2/0"


def surface_set(tris, owners, name, down=False):
    sub=tris[owners==name]
    normal=np.cross(sub[:,1]-sub[:,0],sub[:,2]-sub[:,0])[:,2]
    if down:
        sub=sub[normal<-.00001,::-1]
    else:
        sub=sub[normal>.00001]
    return Surface(sub,[name]*len(sub))


def mouth(tri,keys,frame):
    slope=surface_set(tri,keys,"SITE-INFERRED-GARAGE-RAMPS")
    b1=surface_set(tri,keys,"B1-STRUCTURAL-SLAB")
    b2=surface_set(tri,keys,"B2-STRUCTURAL-SLAB")
    garages=[]
    targets=(
        ("南坡入B1",slope,b1,[(u,.118,u,.212) for u in (4.6,6.18,8.53)]),
        ("层间坡北端入B1",slope,b1,[(39.063,v,39.155,v) for v in (17.50,19.26,20.98)]),
        ("层间坡南端入B2",slope,b2,[(18.540,v,18.435,v) for v in (17.50,19.26,20.98)]),
    )
    for label,departure,end,rows in targets:
        for u,v,a,b in rows:
            s=departure.read([frame.xy((u,v))])[0]; t=end.read([frame.xy((a,b))])[0]
            garages.append({"join":label,"ramp_uv_m":[u,v],"adjacent_floor_uv_m":[a,b],
                            "ramp_surface_z":round(s[0][0],6) if s else None,"adjacent_floor_z":round(t[0][0],6) if t else None,
                            "sample_height_difference_m":round(s[0][0]-t[0][0],6) if s and t else None})
    domain=box(-18.,-45.,28.,-3.)
    corners=frame.xy(((-18.,-45.),(28.,-3.),(-18.,-3.),(28.,-45.)))
    lower,upper=corners.min(0),corners.max(0)
    per_scene={}
    for folder in (SPACE,ACTIVE):
        all_pieces=[]
        for obj in read(folder/"场地索引.json")["objects"]:
            a,b=np.asarray(obj["minimum"][:2]),np.asarray(obj["maximum"][:2])
            if np.any(a>upper) or np.any(b<lower):
                continue
            with np.load(folder/(obj["file"]+".npz")) as f:
                tv=f["tri"].astype(float)
            inside=frame.uv(tv); n=np.cross(tv[:,1]-tv[:,0],tv[:,2]-tv[:,0])[:,2]
            lo,hi=inside.min(1),inside.max(1)
            keep=(lo[:,0]<28.)&(hi[:,0]>-18.)&(lo[:,1]<-3.)&(hi[:,1]>-45.)&(n>1e-7)
            if keep.any():
                all_pieces.append(union_faces(inside[keep]).intersection(domain))
        field=sh.union_all(all_pieces)
        axes=[]
        for u in (4.60,6.18,8.50):
            inside=field.intersection(LineString(((u,-37.),(u,-3.))))
            if inside.is_empty:
                outer=None
            else:
                outer=float(inside.bounds[1])
            axes.append({"local_u":u,"outermost_public_surface_v":round(outer,6) if outer is not None else None,
                         "signed_model_ramp_start_v":-16.30,
                         "ramp_start_beyond_public_boundary_m":round(outer+16.30,6) if outer is not None else None,
                         "cross_sections_v_between_minus_37_and_minus_3":inside.wkt})
        per_scene[folder.name]=axes
    return {"internal_plate_joins":garages,"public_south_boundary_at_vehicle_axes":per_scene,
            "world_xy_at_nominal_car_ramp_high_end_m":coords(frame.xy((6.18,-16.30))),
            "outside_boundary_adjoining_actual_surface_found":False}


def classify(samples,levels,tri,keys,frame):
    xy=samples[:,:2]; z=samples[:,3]
    points=sh.points(xy)
    l1=levels["L01"]; b1=levels["B1"]
    l1_env=envelope(l1); lower_env=envelope(b1)
    supported_l1=sh.covers(l1.buffer(.002),points)
    supported_b1=sh.covers(b1.buffer(.002),points)
    b2=samples[:,2]<9.0
    in_groundfloor_footprint=sh.covers(l1_env.buffer(.007),points)
    ra=surface_set(tri,keys,"SITE-INFERRED-GARAGE-RAMPS")
    rb=surface_set(tri,keys,"SITE-INFERRED-GARAGE-RAMPS",True)
    ramp_top=ra.read(xy); ramp_bottom=rb.read(xy)
    occupied_ramp=np.array([bool(top and bottom and bottom[0][0]-.012<=h<=top[0][0]+.012)
                            for top,bottom,h in zip(ramp_top,ramp_bottom,z,strict=True)])
    inside_b1_plate=supported_b1&(z>=10.347)&(z<=10.723)
    inside_l1_plate=supported_l1&(z>=13.827)&(z<=14.103)
    inside_edge=sh.distance(l1.boundary,points)<.082
    notices=[]
    domains=[Polygon(h) for p in polygons(b1) for h in p.interiors]
    open_b1_shaft=sh.covers(sh.union_all(domains).buffer(.006),points) if domains else np.zeros(len(points),bool)
    for i,row in enumerate(samples):
        if inside_b1_plate[i]:
            category="B1_structural_plate_thickness"
        elif occupied_ramp[i]:
            category="signed_garage_ramp_board_thickness"
        elif inside_l1_plate[i]:
            category="L01_structural_plate_thickness"
        elif b2[i] and supported_b1[i] and z[i]>10.72:
            category="higher_than_an_existing_B1_separator"
        elif not in_groundfloor_footprint[i]:
            category="retained_cover_beyond_L01_occupied_outline"
        elif inside_edge[i]:
            category="L01_slab_or_void_edge_near_structural_taper"
        elif open_b1_shaft[i]:
            category="unresolved_inside_open_B1_shaft"
        else:
            category="unresolved_inside_same_plan_envelope"
        notices.append({"floor":"B2" if b2[i] else "B1","class":category,
                        "world_xy":coords(xy[i]),"local_uv":coords(frame.uv(xy[i])),"floor_z_m":round(row[2],6),
                        "public_z_m":round(row[3],6),"next_original_overhead_m":round(row[4],6) if np.isfinite(row[4]) else None,
                        "source_ground_face":int(row[-1])})
    return notices


def device_bases(meta,levels,terrain,frame):
    with np.load(SPACE/(CODE+".npz")) as file:
        a=file["anchors"].astype(float)
    indices=np.flatnonzero((a[:,5]>7.235)&(a[:,5]<8.48)&sh.covers(levels["B2"],sh.points(a[:,:2])))
    hits=terrain.read(a[indices,:2]); out=[]
    for i,h in zip(indices,hits,strict=True):
        if not h or h[0][0]<=a[i,5]+.041:
            continue
        z,tag=h[0]
        bounded=bool(sh.covers(levels["B1"],Point(*a[i,:2])) and 10.347<=z<=10.723)
        out.append({"fixture":meta["fixtures"][i][0],"room":meta["fixtures"][i][1],"base_z":round(a[i,5],6),
                    "top_z":round(a[i,8],6),"public_z":round(z,6),"world_xyz_anchor":coords(a[i,:3]),
                    "local_uv_anchor":coords(frame.uv(a[i,:2])),"current_face":tag,
                    "inside_same_B1_plate":bounded,"clear_distance_under_B1_plate_m":round(10.35-a[i,8],6) if bounded else None})
    return out


def main():
    frame=Coordinates()
    meta,tri,keys,levels=collect_building()
    product=next(o for o in read(ACTIVE/"场地索引.json")["objects"] if o["key"]==KEY)
    merged_path=ACTIVE/(product["file"]+".npz")
    _,_,actual,digest=surfaces(merged_path,"tri",np.array(levels["B2"].bounds)+[-21.,-21.,21.,21.])
    with np.load(ACTIVE/(CODE+"原穿入筛点.npz")) as z:
        samples=z["samples"]
    labelled=classify(samples,levels,tri,keys,frame)
    summary={floor:dict(Counter(r["class"] for r in labelled if r["floor"]==floor)) for floor in ("B2","B1")}
    anchors=device_bases(meta,levels,actual,frame)
    result={"part":CODE,"scene_sha256":digest,"active_tile_sha256":sha(merged_path),
            "current_building_sha256":meta["input"],"screened_sample_count":len(labelled),"classification_by_level":summary,
            "equipment_anchors":anchors,"actual_slope_mouths":mouth(tri,keys,frame),"classified_samples":labelled}
    (HERE/"合并版筛点分辨与车坡两头.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("classes",summary,flush=True)
    print("anchors",len(anchors),sum(a["inside_same_B1_plate"] for a in anchors),flush=True)
    for k in result["actual_slope_mouths"]["internal_plate_joins"]:print(k,flush=True)
    print("unresolved",[(r["floor"],r["class"],r["local_uv"],r["public_z_m"]) for r in labelled if r["class"].startswith("unresolved")][:27],flush=True)


if __name__=="__main__":
    main()

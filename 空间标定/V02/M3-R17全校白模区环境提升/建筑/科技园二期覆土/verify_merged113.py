"""Read an exported active terrain tile by world-space intersections, independent of polygon order."""

import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
from audit113 import (CODE,HERE,MODEL,SPACE,Coordinates,Surface,affected_report,areas,collect_building,coords,
                      read,route_results,sha,take_paths)
import numpy as np
import shapely as sh
from shapely.geometry import shape


def sample_zone(frame,polygon,pitch):
    local=frame.geom_uv(polygon)
    a,b,c,d=local.bounds
    u,v=np.meshgrid(np.arange(a+pitch*.43,c,pitch),np.arange(b+pitch*.57,d,pitch))
    inside=sh.contains_xy(local,u.ravel(),v.ravel())
    return frame.xy(np.c_[u.ravel()[inside],v.ravel()[inside]])


def active_tile(path,key):
    with np.load(path) as f:
        if key not in f.files:
            raise ValueError(f"Active triangle key {key!r} not in {f.files}")
        triangles=f[key].astype(float)
    if triangles.ndim!=3 or triangles.shape[1:]!=(3,3) or not len(triangles):
        raise ValueError("Expected packed world-coordinate triangles with shape (n,3,3)")
    return triangles


def surfaces(path,key,bounds):
    ax,ay,bx,by=bounds
    tags=[];sources=[];baseline=None
    edited=active_tile(path,key)
    tested=Surface(edited,["merged ground carrier"]*len(edited))
    original_index=read(SPACE/"场地索引.json")
    stage=path.parent if (path.parent/"场地索引.json").is_file() else SPACE
    active_index=read(stage/"场地索引.json")
    for row in active_index["objects"]:
        a,b=row["minimum"],row["maximum"]
        if a[0]>bx or b[0]<ax or a[1]>by or b[1]<ay:
            continue
        with np.load(stage/(row["file"]+".npz")) as f:
            t=f["tri"].astype(float)
        selected=(t[...,0].max(1)>=ax)&(t[...,0].min(1)<=bx)&(t[...,1].max(1)>=ay)&(t[...,1].min(1)<=by)
        if row["key"]=="CAMPUS/TERRAIN/-3/-2/0":
            archival=next(obj for obj in original_index["objects"] if obj["key"]==row["key"])
            with np.load(SPACE/(archival["file"]+".npz")) as f:
                raw=f["tri"].astype(float)
            baseline=Surface(raw,[row["key"]]*len(raw))
            sources.append(edited)
            tags.extend([row["key"]]*len(edited))
        else:
            sources.append(t[selected]);tags.extend([row["key"]]*int(selected.sum()))
    assert baseline is not None
    return baseline,tested,Surface(np.concatenate(sources),tags),active_index["parent"]


def heights(surface,points):
    return np.array([q[0][0] if q else np.nan for q in surface.read(points)])


def main():
    options=argparse.ArgumentParser(description=__doc__)
    options.add_argument("active_npz",type=Path)
    options.add_argument("--triangles",default="tri")
    args=options.parse_args()
    frame=Coordinates()
    metadata,building,keys,levels=collect_building()
    region=np.array(levels["B2"].bounds)+[-21.,-21.,21.,21.]
    orig,patch,stack,source_scene=surfaces(args.active_npz,args.triangles,region)
    _,old_plan=affected_report()
    with np.load(old_plan) as orig_plan:
        target=orig_plan["owners"]==int(CODE)
        cuts={"new":orig_plan["new"][target],"raw":orig_plan["raw"][orig_plan["source_triangle"][target]]}
    _,(_,_,exposed)=areas(levels,cuts,frame)
    probes=sample_zone(frame,exposed,.11)
    initial=heights(orig,probes); final=heights(patch,probes)
    valid=np.isfinite(initial)&np.isfinite(final)
    protection={"count":len(probes),"present":int(valid.sum()),"max_absolute_change_m":round(float(np.max(abs(initial[valid]-final[valid]))),6),
                "lowered_over_3_cm":int(np.sum(initial[valid]-final[valid]>.03))}
    controls=read(HERE/"000113-专用承托区.json")
    domains={s["scope"]:shape(s["inner_world_xy"]) for s in controls["scopes"]}
    garage=Surface(building[keys=="SITE-INFERRED-GARAGE-RAMPS"],keys[keys=="SITE-INFERRED-GARAGE-RAMPS"])
    floor_checks={}
    for record in controls["scopes"]:
        label=record["scope"]
        points=sample_zone(frame,domains[label].buffer(-.045),.18 if "RAMP" in label else .39)
        actual=heights(patch,points)
        target=points@np.array(record["target_z_equals_AX_plus_BY_plus_C"][:2])+record["target_z_equals_AX_plus_BY_plus_C"][2]
        lifted=actual-target
        missing=~np.isfinite(actual)
        supported_without_public=0
        if "RAMP" in label and missing.any():
            signed_deck=garage.read(points[missing])
            supported_without_public=sum(any(abs(z-limit-.072)<.006 for z,_ in hits)
                                         for hits,limit in zip(signed_deck,target[missing],strict=True))
        floor_checks[label]={"points":len(points),"public_surface_absent_over_signed_ramp_deck":supported_without_public,
                             "missing_support":int(missing.sum())-supported_without_public,
                             "over_limit_3cm":int(np.sum(lifted>.03)),"worst_above_limit_m":round(float(np.nanmax(lifted)),6)}
    routes=route_results(take_paths(read(MODEL),frame,building,keys),orig,stack,frame,building,keys)
    clear=(protection["present"]==protection["count"] and not protection["lowered_over_3_cm"] and
           not any(row["missing_support"] or row["over_limit_3cm"] for row in floor_checks.values()) and
           not any(row["retained_intruding"] for row in routes.values()))
    out={"passed":bool(clear),"runtime_tile_filename":args.active_npz.name,"runtime_tile_sha256":sha(args.active_npz),"runtime_scene_sha256":source_scene,
         "historical_113_input_sha256":metadata["input"],"unchanged_outside_cover":protection,"bottom_limit_spot_checks":floor_checks,
         "published_walks_and_model_ramp_surfaces":routes,"checks_independent_of_polygon_order":True}
    (HERE/"分区合批后实际空间回读.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("preserved cover",protection,flush=True)
    print("world spots",floor_checks,flush=True)
    print("routes",{k:v["retained_intruding"] for k,v in routes.items()},"passed",bool(clear),flush=True)


if __name__=="__main__":
    main()

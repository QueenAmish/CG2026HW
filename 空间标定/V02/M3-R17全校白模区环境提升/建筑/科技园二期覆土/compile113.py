"""Compose a one-tile 705 terrain substitution from the actual signed slab and ramp faces."""

import json
import sys

sys.dont_write_bytecode = True
from audit113 import (CODE, HERE, MODEL, SPACE, Coordinates, Surface, affected_report, areas, collect_building,
                      coords, envelope, polygons, read, route_results, sha, take_paths, union_faces)
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, mapping

OUT = HERE / "000113-专用承托区.json"
FACES = HERE / "000113-单瓦片裁接.npz"


def plane(face):
    normal = np.cross(face[1]-face[0], face[2]-face[0])
    grad = -normal[:2] / normal[2]
    return np.r_[grad, face[0, 2]-float(grad @ face[0, :2])]


def capped_region(name, outer, core, levels, cut, note):
    outer = sh.make_valid(outer)
    core = sh.make_valid(core)
    if outer.is_empty or core.is_empty or not outer.buffer(.00004).covers(core):
        raise ValueError(f"Invalid target and taper for {name}")
    return {"name": name, "polygon": outer, "inner": core, "planes": levels, "stop_xyz": cut, "note": note}


def domains(tri, owners, levels, frame):
    s1, g1 = levels["B1"], envelope(levels["L01"])
    slab = s1.intersection(levels["L01"])
    volumes = [capped_region("B1_COVERED_PLATE", slab.buffer(-.005), slab.buffer(-.036),
                             [0., 0., 10.659], None,
                             "Actual B1 plate with L01 structure above. Target stays within B1 slab thickness.")]
    for side in ("E", "W"):
        name = f"STAIR-{side}-B2-B1"
        treads = union_faces(tri[owners == name][np.cross(tri[owners == name][:,1]-tri[owners == name][:,0],
                          tri[owners == name][:,2]-tri[owners == name][:,0])[:,2] > 1e-8])
        candidates = [Polygon(h) for p in polygons(s1) for h in p.interiors]
        opening = max(candidates, key=lambda p: p.intersection(treads).area)
        if opening.intersection(treads).area < 10.:
            raise ValueError(f"No signed open stair shaft for {name}")
        mouth = opening.intersection(g1)
        outer = mouth.buffer(.039, join_style="mitre").intersection(g1.buffer(-.004))
        volumes.append(capped_region(name, outer, mouth.buffer(.009,join_style="mitre"), [0.,0.,7.259], None,
                                     "Actual open B1 apertures occupied by the signed B2 stair; rim laps the surrounding structural floor."))
    ramp = tri[owners == "SITE-INFERRED-GARAGE-RAMPS"]
    vz = np.cross(ramp[:, 1]-ramp[:, 0], ramp[:, 2]-ramp[:, 0])[:, 2]
    surfaces = ramp[(vz > .02) & (np.ptp(ramp[:, :, 2], axis=1) > 1.)]
    if len(surfaces) != 4:
        raise ValueError(f"Signed garage must have the two original graded decks, found {len(surfaces)} upward slope faces")
    v = frame.uv(surfaces.mean(1))[:, 1]
    for name, group in (("SOUTH_B1_RAMP",surfaces[v < 1.]),("B1_B2_INTERNAL_RAMP",surfaces[v > 1.])):
        if len(group)!=2 or not np.allclose(plane(group[0]),plane(group[1]),atol=.00012):
            raise ValueError(f"Race between the two source triangles of {name}")
        deck=union_faces(group)
        if name=="B1_B2_INTERNAL_RAMP":
            garage_hole=max([Polygon(h) for p in polygons(s1) for h in p.interiors],key=lambda p:p.intersection(deck).area)
            out=deck.buffer(.042,join_style="mitre").intersection(garage_hole.buffer(.045,join_style="mitre")).intersection(g1)
        else:
            # The small overrun lands inside the signed 0.32 m wide retaining walls; public plaza stays outside.
            out=deck.buffer(.049,join_style="mitre")
        limit=plane(group[0]); limit[2]-=.072
        volumes.append(capped_region(name,out,deck.buffer(-.018,join_style="mitre"),limit.tolist(),coords(group),
            "Target is 72 mm within the saved ramp body. The existing guarded outer portal is an inferred display configuration."))
    return volumes


def level_at(xy, stop):
    return xy @ np.asarray(stop[:2]) + stop[2]


def cut_plan(tri_all, face_ids, mats, zones):
    raw=[]
    parents=[]
    edited=[]
    edited_parent=[]
    kinds=[]
    slots=[]
    area_error=[]
    merged=sh.union_all([a["polygon"] for a in zones],grid_size=.000001)
    lx,ly,hx,hy=merged.bounds
    a,b=tri_all.min(1),tri_all.max(1)
    n=np.cross(tri_all[:,1]-tri_all[:,0],tri_all[:,2]-tri_all[:,0])[:,2]
    candidates=np.flatnonzero((a[:,0]<=hx)&(b[:,0]>=lx)&(a[:,1]<=hy)&(b[:,1]>=ly)&(n>2e-8))
    for index in candidates:
        tri=tri_all[index]
        polygon=Polygon(tri[:,:2])
        if not polygon.is_valid or polygon.area<1e-8:
            continue
        hits=[r for r in zones if r["polygon"].intersects(polygon) and r["polygon"].intersection(polygon).area>1e-8]
        if not hits:
            continue
        fragments=[polygon]
        for zone in hits:
            for border in (zone["polygon"],zone["inner"]):
                pieces=[]
                for before in fragments:
                    if border.covers(before) or not border.intersects(before):
                        pieces.append(before)
                    else:
                        pieces.extend(p for op in (before.intersection(border),before.difference(border)) for p in polygons(op) if p.area>1e-9)
                fragments=pieces
        src_plane=plane(tri)
        children=[]; labels=[]; applied=False
        for part in fragments:
            if len(part.exterior.coords)==4 and not part.interiors:
                triangles=[part]
            else:
                triangles=sh.constrained_delaunay_triangles(part).geoms
            for leaf in triangles:
                if leaf.area<=1e-9:
                    continue
                xy=np.asarray(leaf.exterior.coords[:3],dtype=float)
                h=level_at(xy,src_plane)
                descendants=h.copy()
                changed="preserved"
                for zone in hits:
                    width=np.zeros(len(xy))
                    pts=sh.points(xy)
                    in_patch=sh.covers(zone["polygon"].buffer(1e-7),pts)
                    core=sh.covers(zone["inner"].buffer(1e-7),pts)
                    width[core]=1.
                    rim=in_patch & ~core
                    if rim.any():
                        # Signed distance ratio reaches each exact preserved rim and each exact inset boundary.
                        dist0=sh.distance(zone["polygon"].boundary,pts[rim]);dist1=sh.distance(zone["inner"],pts[rim])
                        width[rim]=dist0/np.maximum(dist0+dist1,1e-10)
                    planned=h+np.minimum(0.,level_at(xy,zone["planes"])-h)*width
                    if np.max(descendants-planned)>.00003:
                        changed=zone["name"]
                        applied=True
                    descendants=np.minimum(descendants,planned)
                xyz=np.c_[xy,descendants]
                if np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])[2]<0.:
                    xyz=xyz[::-1]
                children.append(xyz); labels.append(changed)
        if not applied:
            continue
        child_area=sum(np.cross(v[1]-v[0],v[2]-v[0])[2]*.5 for v in children)
        delta=abs(child_area-polygon.area)
        if delta>.000004:
            raise ValueError(f"Area of original polygon {face_ids[index]} changed by {delta:g} m²")
        area_error.append(delta)
        i=len(raw)
        raw.append(tri); parents.append(int(face_ids[index]))
        edited.extend(children); edited_parent.extend([i]*len(children)); kinds.extend(labels); slots.extend([int(mats[index])]*len(children))
    raw=np.asarray(raw,dtype=float); new=np.asarray(edited,dtype=float)
    ids=np.asarray(parents,dtype=np.int32); reference=np.asarray(edited_parent,dtype=np.int32)
    if len(ids)!=len(np.unique(ids)):
        raise ValueError("A split polygon is already a multivariate primitive in the supplied tile")
    return {"raw":raw,"ids":ids,"new":new,"indices":ids[reference],"source_triangle":reference,"zone":np.asarray(kinds),
            "mat_slots":np.asarray(slots,dtype=np.int32)},max(area_error,default=0.)


def collect_local(bounds, tile_record, proposed):
    from audit113 import SPACE
    x0,y0,x1,y1=bounds
    public=read(SPACE/"场地索引.json")["objects"]
    sets=[]; tags=[]; raw_sets=[]; raw_tags=[]
    for p in public:
        a,b=p["minimum"],p["maximum"]
        if a[0]>x1 or b[0]<x0 or a[1]>y1 or b[1]<y0:
            continue
        with np.load(SPACE/(p["file"]+".npz")) as f:
            all_=f["tri"].astype(float);ids=f["face"];slots=f["mat"]
        location=(all_[...,0].min(1)<=x1)&(all_[...,0].max(1)>=x0)&(all_[...,1].min(1)<=y1)&(all_[...,1].max(1)>=y0)
        t,rows,slots=all_[location],ids[location],slots[location]
        l=[f"{p['key']}#{i} [{p['slots'][s]}]" for i,s in zip(rows,slots,strict=True)]
        raw_sets.append(t);raw_tags.extend(l)
        if p["key"]==tile_record["key"]:
            keep=~np.isin(rows,proposed["ids"])
            sets.extend([t[keep],proposed["new"]])
            tags.extend(k for k,use in zip(l,keep,strict=True) if use)
            tags.extend(f"{p['key']}#{i} [{p['slots'][s]}]" for i,s in zip(proposed["indices"],proposed["mat_slots"],strict=True))
        else:
            sets.append(t);tags.extend(l)
    return Surface(np.concatenate(raw_sets),raw_tags),Surface(np.concatenate(sets),tags)


def main():
    frame=Coordinates()
    meta,building,keys,layers=collect_building()
    tile,shared_plan=affected_report()
    zones=domains(building,keys,layers,frame)
    index=read(SPACE/"场地索引.json")["objects"][tile["tile"]]
    with np.load(SPACE/tile["file"]) as source:
        original=source["tri"].astype(float)
        subset,err=cut_plan(original,source["face"],source["mat"],zones)
    with np.load(shared_plan) as existing:
        using_102=set(existing["indices"][existing["owners"]==102].tolist())
    collision=set(subset["ids"].tolist()) & using_102
    if collision:
        raise ValueError(f"000113 overlaps {len(collision)} original source faces also claimed by 000102")

    selected={k:subset[k] for k in ("raw","new")}
    diag=areas(layers,selected,frame)[0]
    diag["before_113_hidden_drop_area_m2"]=tile["owners"][CODE][1]
    diag["before_now_kept_outside_L01_deep_region_m2"]=read(HERE/"两层覆土与通行初查.json")["area_breakdown"]["deep_outside_L01_exterior_envelope_m2"]
    scope=np.array(layers["B2"].bounds)+np.array([-21.,-21.,21.,21.])
    start,finish=collect_local(scope,tile,subset)
    report=route_results(take_paths(read(MODEL),frame,building,keys),start,finish,frame,building,keys)
    areas_by_type={}
    for name in sorted(set(subset["zone"])):
        x=subset["new"][subset["zone"]==name]
        n=np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])[:,2]/2
        areas_by_type[name]={"fragments":len(x),"xy_area_m2":round(float(n.sum()),6)}
    np.savez_compressed(FACES,**subset)
    out={"code":CODE,"tile_key":tile["key"],"mesh_name":tile["name"],"underlying_mesh_sha":index["sha"],
         "from_source_mesh_sha256":meta["input"],"patch_sha256":sha(FACES),"max_original_xy_error_m2":err,
         "no_original_source_faces_shared_with_000102":True,"unchanged_face_index_policy":"First descendant keeps each original host polygon index. Additional descendants append at the tail.",
         "terrain_polygon_material_list":index["slots"],"affected_input_faces":len(subset["ids"]),"new_triangles":len(subset["new"]),
         "scopes":[{"scope":r["name"],"outer_world_xy":mapping(r["polygon"]),"inner_world_xy":mapping(r["inner"]),
                    "footprint_world_m2":r["polygon"].area,"target_z_equals_AX_plus_BY_plus_C":r["planes"],
                    "signed_ramp_top_faces_world_xy_z_m":r["stop_xyz"],"world_xy_bounds":coords(r["polygon"].bounds),
                    "local_uv_bounds":coords(frame.geom_uv(r["polygon"]).bounds),"note":r["note"]} for r in zones],
         "L01_actual_structural_boundary":mapping(layers["L01"]),"B1_actual_structural_boundary":mapping(layers["B1"]),
         "proposed_patch_surface":diag,"projected_surface_by_scope":areas_by_type,"route_readback_of_triangle_carrier":report}
    OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("113 zones",[(r["scope"],r["local_uv_bounds"]) for r in out["scopes"]],flush=True)
    print("exact added faces",len(subset["new"]),"moved",len(subset["ids"]),"shared with 102",len(collision),flush=True)
    print("proposed",diag,flush=True)
    for key,value in report.items():print(key,value["retained_intruding"],value["new_worst"][:1],flush=True)


if __name__=="__main__":
    main()

"""Attach the evidence-backed R14 woody vegetation adjustments to the R13 site."""

import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
sys.path[:0]=[str(HERE),str(V02/"M3-松园湖实景深化R12"/"植被")]
from site_support import Site, SOFT, component, world_vertices, contains
from hedge_369 import apply_hedges

REVISION="R14-VEGETATION-01"
R13_SHA="2abf0ebdbe6fce027e45db9270f8a99ea5692c21681264b1fb7ea78a80dca538"
ROAD_PLAN=HERE.parent/"道路"/"道路禁植边界.geojson"
RULES=(
    ("R10-U-SW-08.root",1.24,"善思堂近阶阔叶复层","BUS-COURT AIR24"),
    ("R10-T-SE-01",.76,"教学区南阶前已建阔叶乔木","BUS-FRONT AIR24"),
    ("R10-U-SW-15.root",.98,"松园路林外侧原估配木本","AIR24 ROAD-MESH"),
    ("R10-T-SW-03",.65,"善思堂近阶扇叶个体","BUS-LAKE AIR24"),
    ("R10-U-SW-09.root",.78,"教学区草床边缘原估配小乔","BUS-FRONT AIR24"),
)
INFERRED_UNDERSTORY_DUPLICATE = "R10-U-SW-08.root"


def name_id(obj):
    return str(obj.get("id") or obj.get("component_id") or "")


def revised_road_exclusions(scene):
    receipt=scene.get("r14_road_receipt")
    data=(json.loads(receipt).get("planting_exclusion") if receipt else None)
    if data is None and ROAD_PLAN.is_file():
        data=json.loads(ROAD_PLAN.read_text(encoding="utf-8-sig"))
    if data is None:
        return []
    rows=[]
    for feature in (data["features"] if isinstance(data,dict) else data):
        geometry=feature["geometry"]
        coordinates=geometry["coordinates"]
        rings=coordinates if geometry["type"]=="MultiPolygon" else [coordinates]
        for polygon in rings:
            p=polygon[0]
            xy=np.asarray(p)
            rows.append((float(xy[:,0].min()),float(xy[:,1].min()),float(xy[:,0].max()),
                         float(xy[:,1].max()),p,polygon[1:]))
    return rows


def exclusion_at(exclusions,x,y):
    return any(a<=x<=c and b<=y<=d and contains(x,y,p) and not any(contains(x,y,r) for r in holes)
               for a,b,c,d,p,holes in exclusions)


def wood_footprint(root):
    origin=np.asarray(root.location)
    groups=[]
    for o in root.children_recursive:
        if o.type!="MESH" or o.hide_render or not len(o.data.polygons) or o.modifiers:
            continue
        p=world_vertices(o)
        close=(p[:,2]>=origin[2]+.02)&(p[:,2]<=origin[2]+.88)
        close&=np.linalg.norm(p[:,:2]-origin[:2],axis=1)<1.8
        if close.any():
            groups.append(p[close]-origin)
    if not groups:
        raise ValueError(f"{name_id(root)} 缺可读根颈或近地枝干。")
    return np.vstack(groups)


def footprint_overlap(site,exclusion,shape,origin,stop=False):
    points=shape+origin
    conflicts=[]
    for x,y,z in points:
        ground=site.ground_at(x,y)
        if ground is None or z<ground[0]-.010:
            continue
        if ground[2] not in SOFT or site.hard_at(x,y,ground[0]) or exclusion_at(exclusion,x,y):
            conflicts.append([float(t) for t in (x,y,z,ground[0],ground[2])])
            if stop:
                break
    return conflicts


def sample_for_move(site,exclusion,x,y,r):
    hit=site.footing(x,y,r,footing_slope=.68)
    if not hit:
        return None
    if exclusion_at(exclusion,x,y) or any(exclusion_at(exclusion,x+r*math.cos(a*math.tau/12),
                       y+r*math.sin(a*math.tau/12)) for a in range(12)):
        return None
    return hit


def nearest_clear(site,exclusion,root,original_shape,limit,positions):
    old=np.asarray(root.location)
    radius=max(.16,.53*float(root.get("dbh_m",.25))+.11)
    shortlist=sorted((
        (float(r),phi)
        for r in np.linspace(.06,limit,round(limit/.057))
        for phi in np.linspace(0.,math.tau,36,endpoint=False)
    ), key=lambda v:v[0])
    _, sample_ids=np.unique(np.round(original_shape/.025).astype(np.int32),axis=0,return_index=True)
    q=original_shape[sample_ids]
    if len(q)>750:
        q=q[np.linspace(0,len(q)-1,750,dtype=int)]
    for r,phi in shortlist:
        x,y=old[:2]+r*np.array([math.cos(phi),math.sin(phi)])
        if any(math.hypot(x-v[0],y-v[1])<max(.55,v[2]+radius+.08) for v in positions):
            continue
        support=sample_for_move(site,exclusion,x,y,radius)
        if support is None or abs(support[0]-old[2])>.48:
            continue
        new=np.asarray([x,y,support[0]])
        if footprint_overlap(site,exclusion,q,new,stop=True):
            continue
        if footprint_overlap(site,exclusion,original_shape,new,stop=True):
            continue
        return new,r
    return None


def adjust_wood(scene,site,exclusion):
    all_roots={name_id(obj):obj for obj in scene.objects if obj.type=="EMPTY" and not obj.parent and not obj.hide_render}
    stems={k:o for k,o in all_roots.items() if k.startswith(("R10-T-","R10-U-","R10-BUFFER-","R11-PL-","R12/PLANT/"))}
    changes=[]
    for identity,limit,label,evidence in RULES:
        obj=stems.get(identity)
        if obj is None:
            raise ValueError(f"R13 旧树 {identity} 不在已知显示方案中。")
        origin=np.asarray(obj.location)
        shape=wood_footprint(obj)
        before=footprint_overlap(site,exclusion,shape,origin)
        proof={"id":identity,"area":label,"proof_source":evidence,"samples":len(shape),
               "before_xy_z_m":origin.tolist(),"prior_intersection_count":len(before),
               "prior_intersection_examples":before[:10]}
        if not before:
            changes.append({**proof,"status":"existing_footprint_clear"})
            continue
        others=[(*o.location[:2],max(.15,.59*float(o.get("dbh_m",.24)))) for key,o in stems.items()
                if key!=identity and math.hypot(o.location.x-origin[0],o.location.y-origin[1])<4.]
        candidate=nearest_clear(site,exclusion,obj,shape,limit,others)
        if candidate is None:
            if identity == INFERRED_UNDERSTORY_DUPLICATE:
                for scene_obj in [obj,*obj.children_recursive]:
                    scene_obj.hide_render=True
                    scene_obj.hide_viewport=True
                changes.append({**proof,"status":"inferred_undergrowth_hidden","maximum_search_m":limit,
                                "reason":"档案估配小木本的近地枝幅压到教学区阶前，原植区无可净置的相邻位置。"})
            else:
                changes.append({**proof,"status":"retained_for_field_clearance","maximum_search_m":limit})
            continue
        placed,shift=candidate
        obj.location=placed
        if "root_z_display" in obj:
            obj["root_z_display"]=float(placed[2])
        obj["r14_position_status"]="inferred_to_clear_saved_walkway"
        obj["r14_saved_route_review_source"]=evidence
        changes.append({**proof,"status":"reseated","after_xy_z_m":placed.tolist(),"shift_xy_m":shift,
                        "verified_new_intersection_count":0,
                        "grass_advisory":{"xy_m":placed[:2].tolist(),
                           "small_root_margin_radius_m":min(.54,max(.20,.60*float(obj.get("dbh_m",.30))+.11)),
                           "method":"if short turf reaches exposed wood, soften only the inside of this radius"}})
    return changes


def apply(scene):
    if scene.get("r14_vegetation_receipt"):
        return json.loads(scene["r14_vegetation_receipt"])
    site=Site(scene)
    exclusions=revised_road_exclusions(scene)
    changes=adjust_wood(scene,site,exclusions)
    collection=bpy.data.collections.new("R14 · 校园植被现状校核")
    scene.collection.children.link(collection)
    ranges,old_id=apply_hedges(scene,collection)
    bpy.context.view_layer.update()
    report={
        "revision":REVISION,"base_file_target_sha256":R13_SHA,
        "roads_imported_before":bool(scene.get("r14_road_receipt")),
        "road_planting_exclusion_parts":len(exclusions),
        "older_tree_adjustments":changes, "clipped_hedge_segments":ranges,
        "archived_conceptual_shoot_overlay":old_id,
        "confirmed_reference":"2026-05-10 SYSU Guangzhou South Gym south stairs",
        "species_status":"hedge leaves not identified; sampled tree anchors not surveyed",
    }
    scene["r14_vegetation_receipt"]=json.dumps(report,ensure_ascii=False,allow_nan=False)
    return report

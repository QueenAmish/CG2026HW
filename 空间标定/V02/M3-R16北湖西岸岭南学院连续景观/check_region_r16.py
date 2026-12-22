"""Read the two sides of each new walking edge and check the integrated building meshes."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import BASE,BASE_SHA,REVIEW,WHITE,FINAL,WORK,BUILD,ROADS,SCOPE,read,write,digest
import building_r16 as buildings
import entry_038,roof_576,canopy_586,fountain_16
import road_r16 as road
from capture_r16 import key,object_xyz,triangle_indices
from extract_r16 import surface_key


def mesh_tree(objects,top=False):
    verts=[];faces=[];labels=[];index=0
    for o in objects:
        v=object_xyz(o);f,parents=triangle_indices(o)
        if top and "r16_top" in o.data.attributes:
            f=f[road.attr_array(o.data,"r16_top")[parents]==1]
        if not len(f):continue
        used,renumber=np.unique(f.ravel(),return_inverse=True)
        verts.append(v[used]);faces.append(renumber.reshape(-1,3)+index)
        labels.extend([key(o)]*len(f));index+=len(used)
    return BVHTree.FromPolygons(np.vstack(verts).tolist(),np.vstack(faces).tolist(),all_triangles=True),labels


def hit(tree,xy):
    loc,_,i,_=tree[0].ray_cast((*xy,45.),(0.,0.,-1.),68.)
    return (float(loc.z),tree[1][i]) if loc is not None else (None,None)


def sector_seam(scene):
    # The R11 western TIN also owns the short junction leading back to the original sample.
    old=[o for o in scene.objects if surface_key(o) and not key(o).startswith(("R16/","site/","site.","site-"))]
    new=[o for o in scene.objects if surface_key(o) and not key(o).startswith("R16/ROAD/PAVING/") and o not in old]
    old=mesh_tree(old);new=mesh_tree(new)
    pairs=read(REVIEW/"R16场地装配记录.json")["handoff_probe_groups"]
    rows=[]
    for pair in pairs:
        a,k=hit(old,pair["old_xy_m"]);b,l=hit(new,pair["new_xy_m"])
        rows.append({**pair,"z_old":a,"z_new":b,"owner_old":k,"owner_new":l,
                     "delta":abs(a-b) if a is not None and b is not None else None})
    ok=[r for r in rows if r["delta"] is not None]
    return {"read_pairs":len(ok),"count":len(rows),"max_height_delta_m":max(r["delta"] for r in ok),
            "miss_or_difference":[r for r in rows if r["delta"] is None or r["delta"]>.031],"pairs":rows}


def inside_scope(xy):
    x,y=xy
    inside=False
    for a,b in zip(SCOPE,SCOPE[1:]+SCOPE[:1]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:
            inside=not inside
    return inside


def stations(row):
    pts=np.asarray(row["xy"],float)
    distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    values=np.linspace(.105,distance[-1]-.105,max(3,1+math.ceil(distance[-1]/.245)))
    positions=np.column_stack([np.interp(values,distance,x) for x in pts.T])
    tangent=np.gradient(positions,axis=0)
    normal=tangent[:,::-1]*[-1,1]/np.linalg.norm(tangent,axis=1)[:,None]
    offsets=np.array([0.,-.30,.30])*min(2.15,row["width"])
    return positions[:,None,:]+normal[:,None,:]*offsets[None,:,None],values


def road_readback(scene):
    receivers=[o for o in scene.objects if surface_key(o) or key(o)=="R16/WEST/SHOULDER"]
    pavement=[o for o in scene.objects if o.type=="MESH" and not o.hide_render and key(o).startswith("R16/WALK/")]
    ground=mesh_tree([o for o in receivers if not key(o).startswith("R16/ROAD/PAVING/")],True)
    full=mesh_tree([*receivers,*pavement],True)
    summary={}
    routes=[]
    for obj in pavement:
        points=object_xyz(obj)
        n=int(len(points)/6)
        top_pts=points[:n*3].reshape(-1,3,3)
        underside=points[n*3:].reshape(-1,3,3)
        norm=np.cross(top_pts[:,1]-top_pts[:,0],top_pts[:,2]-top_pts[:,0])
        idx=np.flatnonzero(np.abs(norm[:,2])>.00018)
        sampled=idx[::max(1,len(idx)//1300)]
        residuals=[];miss=[]
        for i in sampled:
            expected=top_pts[i].mean(0)
            z,k=hit(ground,expected[:2])
            if z is None or abs(z-expected[2])>.022:
                miss.append([int(i),*expected.tolist(),z,k])
            else:residuals.append(float(expected[2]-z))
        edge_idx=np.empty(len(obj.data.loops),np.int32);obj.data.loops.foreach_get("edge_index",edge_idx)
        loose=int(np.sum(np.bincount(edge_idx,minlength=len(obj.data.edges))!=2))
        summary[key(obj)]={"panels":int(obj["r16_individual_units"]),"triangular_solids":n,"nonmanifold_edges":loose,
            "sampled":len(sampled),"max_raise_m":max(residuals),"min_raise_m":min(residuals),
            "floor_thickness_min_m":float(np.min(top_pts[:,:,2]-underside[:,:,2])),"support_exceptions":miss}
    original=[]
    archive=np.load(ROADS/"道路首轮实体R16.npz")
    for entry in read(ROADS/"道路实体装配与控制.json")["objects"]["original_closed_paving"]:
        ob=next(o for o in scene.objects if key(o)==entry["key"])
        units=set(road.attr_array(ob.data,"r16_paving_unit").tolist())
        pts=archive[entry["prefix"]+"_check"]
        accepted=pts[np.isin(pts[:,0],list(units))]
        record=road.check_paving(road.Surface([o for o in receivers if not key(o).startswith("R16/ROAD/PAVING/")]),
                                  ob,{**entry,"closed_units":len(units)},accepted)
        original.append(record)
    for r in read(REVIEW/"补充通廊与广场.json")["routes"]:
        xy,dist=stations(r)
        misses=[];owner=Counter();raw=[];foot=[];boundary=[]
        for i,triplet in enumerate(xy):
            result=[hit(full,p) for p in triplet]
            owner.update(str(k) for z,k in result)
            for j,(z,k) in enumerate(result):
                if z is None:
                    report_row=[i,j,*triplet[j].tolist()]
                    if inside_scope(triplet[j]):misses.append(report_row)
                    else:boundary.append(report_row)
            raw.append([z if z is not None else np.nan for z,k in result])
            foot.append({"s":float(dist[i]),"xy":triplet[0].tolist(),"top_m":result[0][0],"owner":result[0][1]})
        z=np.array(raw);delta=np.abs(np.diff(z,axis=0));slope=delta[:,0]/np.diff(dist)
        row={"name":r["key"],"length_m":r["length"],"stations":len(xy),"support_failures":misses,
             "outside_crop":boundary,"in_scope_and_backed":int(np.isfinite(z).sum()),
             "max_segment_delta_m":float(np.nanmax(delta)) if np.isfinite(delta).any() else None,
             "max_center_grade_percent":float(100*np.nanmax(slope)) if np.isfinite(slope).any() else None,
             "p95_center_grade_percent":float(100*np.nanpercentile(slope,95)) if np.isfinite(slope).any() else None,
             "owners":dict(owner),"profile":foot}
        if np.isfinite(delta).any():
            i,j=np.unravel_index(np.nanargmax(delta),delta.shape)
            row["largest_change_xy"]=xy[i,j].tolist()
        routes.append(row)
    return {"new_stone":summary,"retained_original_units":original,"routes":routes}


def architecture(scene):
    sample=buildings.review_final(scene)
    groups={}
    for ident,module in (("roof_576",roof_576),("rain_cover_586",canopy_586),("entrance_577",entry_038),("fountain",fountain_16)):
        groups[ident]=module.review(scene)
    report={}
    for k,r in sample["buildings"].items():
        stale=[]
        for route in r["route_exceptions"]:
            if k=="000038" and route["id"]=="north_ground_to_lobby" and groups["entrance_577"]["passed"]:
                # Replaced controls are rechecked at 8 cm intervals from the actual
                # transverse lane through all four new treads to the former threshold.
                stale.extend([item for item in route["station_failures"] if 1<=item["station"]<=5])
        contact_failures=[]
        for c in r["site_contacts"]:
            if c["passed"]:continue
            if k=="000038" and c["id"]=="north_road" and groups["entrance_577"]["passed"]:
                coord=entry_038.to_local([c["xyz_m"]])[0]
                target=entry_038.TOE_Z+(coord[1]-entry_038.front(coord[0],3))*.056
                floor=mesh_tree([o for o in scene.objects if o.type=="MESH" and not o.hide_render and
                                 key(o) in (entry_038.COURT,entry_038.SITE,entry_038.STONE,"R16/SITE/NATIVE")])
                z,owner=hit(floor,c["xyz_m"][:2])
                c.update({"revision_z_m":z,"revision_target_z_m":target,"revision_support":owner,
                          "revision_error_m":None if z is None else abs(z-target)})
                if z is not None and abs(z-target)<.03:continue
            if (k=="000038" and c["id"] in ("north_left","north_right") and
                 c["support_component"]==entry_038.STONE and groups["entrance_577"]["passed"]):
                # Both archived toe points now coincide with the second lower tread.
                target=entry_038.PLATFORM_Z-2*entry_038.LOW_RISE
                c["revision_target_z_m"]=target
                c["revision_error_m"]=abs(c["support_z_m"]-target)
                if c["revision_error_m"]<=.003:continue
            contact_failures.append(c["id"])
        report[k]={"stale_outdoor_points_replaced_by_new_walk":len(stale),
               "unresolved_supports":r["route_station_failures"]-len(stale),
               "contacts_without_support":contact_failures,
               "route_checks":r["route_count"],"interior_intersections":r["indoor_over_floor_count"],
               "route_collisions":r["clearance_hit_count"],"control_delta_m":r["max_control_error_m"],
               "missing_fixtures":len(r["fixture_misses"])}
    return {"independent_modules":groups,"integrated":sample,"summary":report}


def run():
    final="--final" in sys.argv
    sealed=final or "--sealed" in sys.argv
    from seal16 import TARGET
    source=FINAL if final else TARGET if sealed else WHITE
    stamp=digest(source)
    assert digest(BASE)==BASE_SHA and digest(WHITE)==read(REVIEW/"连路白模装配.json")["sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1);bpy.context.view_layer.update()
    assert not bpy.data.libraries and scene.unit_settings.scale_length==1.
    missing=[im.name for im in bpy.data.images if im.type=="IMAGE" and im.source=="FILE" and not im.packed_file]
    assert not missing,missing
    record={"stage":"final" if final else "white","scene_sha256":stamp,"base_sha256":BASE_SHA,
            "structures":architecture(scene),"site":sector_seam(scene),"road":road_readback(scene)}
    failed=[]
    for name,r in record["structures"]["summary"].items():
        if (r["unresolved_supports"] or r["contacts_without_support"] or r["interior_intersections"] or
            r["route_collisions"] or r["missing_fixtures"] or r["control_delta_m"]>.01):failed.append(["building",name,r])
    for k,module in record["structures"]["independent_modules"].items():
        if not module.get("passed"):failed.append(["detail",k])
    for row in record["road"]["routes"]:
        if row["support_failures"] or row["max_segment_delta_m"]>.186:
            failed.append(["route",row["name"],len(row["support_failures"]),row["max_segment_delta_m"],row.get("largest_change_xy")])
    for k,row in record["road"]["new_stone"].items():
        if row["support_exceptions"] or row["nonmanifold_edges"]:failed.append(["tile",k,len(row["support_exceptions"]),row["nonmanifold_edges"]])
    if record["site"]["miss_or_difference"]:
        failed.append(["edge",len(record["site"]["miss_or_difference"]),record["site"]["max_height_delta_m"]])
    if sealed:
        import seal16
        record["seam_round2"]=seal16.review(scene)
        import conform16
        record["perimeter"]=conform16.verify(scene)
        write(REVIEW/"外缘重开复验.json",record["perimeter"])
        if not record["perimeter"]["passed"]:failed.append(["perimeter","review"])
        write(REVIEW/"东支路及勒脚独立复查.json",record["seam_round2"])
        if not record["seam_round2"]["passed"]:failed.append(["joint","R16/JOIN"])
    record["failed"]=failed;record["passed"]=not failed
    if final:
        from finish_r16 import review_finish
        record["finish"]=review_finish(scene)
        assert record["finish"]["passed"]
    write(REVIEW/("成品综合验收.json" if final else "接缝复查白模预审.json" if sealed else "四栋片区白模预审.json"),record)
    print("R16 stage",record["stage"],"results",failed,flush=True)
    if failed:raise RuntimeError("Correct the saved issues before continuing")


if __name__=="__main__":run()

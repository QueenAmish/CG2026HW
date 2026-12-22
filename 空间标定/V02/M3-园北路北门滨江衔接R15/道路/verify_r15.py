"""Independently reopen the R15 white model and measure physical road connections."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_r15 import HERE, R09_DIR, R14_COPY, R14_PIN, WORK, digest, key, load, open_r14, take, triangles, visible, write, xyz
from road_r15 import Bed, CODE, GROUND, HARD, apply, partitions, recipe, surface


SAVED=WORK/"R15道路白模独立复件.blend"
REPORT=HERE/"道路白模保存复验.json"
R09_TIN=R09_DIR/"接地网格/精修后连续地表.npz"


def meshes(scene):
    return {key(o):o for o in scene.objects if visible(o)}


def token(o):
    f,parents=triangles(o)
    h=sha256(xyz(o).astype("<f4").tobytes())
    h.update(f.astype("<i4").tobytes())
    h.update(take(o.data.polygons,"material_index",len(o.data.polygons),np.int32).tobytes())
    return h.hexdigest()


def original_geometry(scene):
    return {key(o):token(o) for o in surface(scene) if not key(o).startswith("R15/")}


def polyline(line):
    xy=np.asarray(line["coordinates"])
    return xy,np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]


def interpolate(line,stations,position):
    return np.array([np.interp(position,stations,line[:,j]) for j in (0,1)])


def route_probes(plan,bed,solids):
    out=[]
    for record in plan["route_profiles"]:
        items=[]
        for x,y,z,code in record["stations"]:
            b=bed.at((x,y))
            if b[0] is None or b[1] not in HARD:
                raise ValueError(f"道路或北门步线轴脚下不连续 {record['label']} {[x,y]} {b}")
            hit,_,_,_=solids.ray_cast((x,y,34.),(0.,0.,-1.),65.)
            walk=b[0] if hit is None else max(b[0],float(hit.z))
            rows={"saved_xyz_m":[x,y,b[0]],"raw_R09_z_m":z,"visible_top_z_m":walk,
                  "source_surface_code":b[1],"r15_road_zone":b[2],"owner":b[3]}
            items.append(rows)
        zz=np.array([r["saved_xyz_m"] for r in items])
        last=np.linalg.norm(np.diff(zz[:,:2],axis=0),axis=1)
        source_checks=[abs(r["saved_xyz_m"][2]-r["raw_R09_z_m"]) for r in items if r["raw_R09_z_m"] is not None]
        out.append({"name":record["label"],"length_m":record["length_m"],"support_foot_probes":len(items),
                    "maximum_original_grade_drift_m":max(source_checks,default=0.),
                    "maximum_foot_surface_difference_m":max(x["visible_top_z_m"]-x["saved_xyz_m"][2] for x in items),
                    "greatest_local_display_longitudinal_slope_pct":float(np.max(abs(np.diff(zz[:,2]))/last)*100.),
                    "probes":items})
    return out


def cross_profiles(plan,bed):
    out=[]
    for row in plan["route_profiles"][:2]:
        v,clock=polyline(row["center"])
        pairing=("南缘","北缘") if "园北路" in row["label"] else ("西缘","东缘")
        for s in np.linspace(4.,clock[-1]-4.,11):
            center=interpolate(v,clock,s)
            forward=interpolate(v,clock,s+.42)-interpolate(v,clock,s-.42)
            n=np.array([forward[1],-forward[0]])
            n/=np.linalg.norm(n)
            o=np.arange(-2.,2.01,.20)
            readings=[]
            for dx in o:
                xy=center+dx*n
                a=bed.at(xy)
                if a[0] is None:
                    raise ValueError(f"校道内缺少实际横断面 {row['label']} {xy.tolist()}")
                readings.append({"xyz_m":[*xy.tolist(),a[0]],"code":a[1],"zone":a[2]})
            center_z=readings[10]["xyz_m"][2]
            slopes=[(readings[j]["xyz_m"][2]-center_z)/abs(o[j])*100. for j in (3,17)]
            out.append({"road":row["label"],"station_m":float(s),"offset_directions":pairing,
                        "display_side_slope_pct":[float(x) for x in slopes],"actual_hits":len(readings),"rows":readings})
    return out


def intersections(plan,bed):
    result=[]
    for start,next_ in ((0,1),(1,2),(2,3)):
        left,t=polyline(plan["route_profiles"][start]["center"])
        right,s=polyline(plan["route_profiles"][next_]["center"])
        p=interpolate(left,t,t[-1]-1.9)
        q=left[-1]
        r=interpolate(right,s,1.9)
        samples=[]
        for u in np.linspace(0.,1.,26):
            at=(1.-u)**2*p+2*u*(1.-u)*q+u*u*r
            z,kind,zone,owner=bed.at(at)
            if z is None or kind not in HARD:
                raise ValueError(f"实际校道转弯遇到缺面 {start} {at.tolist()} {kind}")
            samples.append({"xyz_m":[*at.tolist(),z],"surface_code":kind,"road_zone":zone,"carrier":owner})
        result.append({"from":plan["route_profiles"][start]["label"],"to":plan["route_profiles"][next_]["label"],
                       "connected_turn_samples":len(samples),"samples":samples})
    return result


def seam(road,plan):
    controls=[]
    x,y=plan["east_handoff_xy_m"]
    for xy in [(x,y+dy) for dy in np.linspace(-1.78,1.78,29)]:
        b=[road.at((xy[0]+dx,xy[1])) for dx in (-.024,-.012,.012,.024)]
        if any(v[0] is None or v[1] not in HARD for v in b):
            raise ValueError(f"R14 西接头实际两侧出现缺承托或断掉车行 {xy} {b}")
        a,c,d,e=[x[0] for x in b]
        jump=abs((2*c-a)-(2*d-e))
        if jump>.004:
            raise ValueError(f"R14 旧路裁缝实际出现悬级 {xy} {jump:.5f}")
        controls.append({"xy_m":list(xy),"r15_carrier":b[1][3],"r14_carrier":b[2][3],
                         "display_cross_seam_jump_m":jump})
    return controls


def gate(road,plan):
    frame=plan["northgate_grade_controls"]
    a=np.asarray(frame["low_node_xyz_m"])[:2]
    b=np.asarray(frame["high_node_xyz_m"])[:2]
    forward=(b-a)/np.linalg.norm(b-a)
    out=[]
    for p in [*frame["toe_edges_xyz_m"],frame["high_node_xyz_m"]]:
        edge=np.asarray(p)[:2]
        toward_inside=(edge*.999+b*.001)-forward*.014
        before=road.at(toward_inside)
        if before[0] is None or abs(before[0]-p[2])>.004:
            raise ValueError(f"北门步行舌实际交接标高偏差 {p} {before}")
        outside=road.at(edge+forward*.014)
        out.append({"corner_xyz_m":p,"inside_top_z_m":before[0],"inside_plate_difference_m":abs(before[0]-p[2]),
                    "already_visible_plaza_z_m":outside[0],"already_visible_plaza_carrier":outside[3]})
    return out


def solid_controls(scene,bed,receipt):
    object_map=meshes(scene)
    listed=[*receipt["retained_R09_real_solids"],receipt["gate_closed_units"]]
    total=[]
    coords=[]
    pooled=[]
    for row in listed:
        obj=object_map[row["component_id"]]
        data=obj.data
        actual=xyz(obj)
        f,_=triangles(obj)
        family=partitions(data)
        dim=np.unique(family).size
        count=int(row.get("retained_units",row.get("closed_units",0)))
        incidences=take(data.loops,"edge_index",len(data.loops),np.int32)
        if dim!=count or not np.all(np.bincount(incidences,minlength=len(data.edges))==2):
            raise ValueError(f"铺面原完整板或新舌板的闭合体读数改变 {key(obj)} {dim}/{count}")
        own=BVHTree.FromPolygons(actual.tolist(),f.tolist(),all_triangles=True)
        rel=np.unique(family)
        counts=np.bincount(family)
        weighted=np.column_stack([np.bincount(family,actual[:,i]) for i in (0,1)])
        sites=weighted[rel]/counts[rel,None]
        depth=[]
        hidden=[]
        for x,y in sites:
            base=bed.at((x,y))[0]
            peak,_,_,_=own.ray_cast((float(x),float(y),34.),(0.,0.,-1.),68.)
            bottom,_,_,_=own.ray_cast((float(x),float(y),base-.23),(0.,0.,1.),.50) if base is not None else (None,None,None,None)
            if base is None or peak is None or bottom is None or bottom.z>base+.007:
                raise ValueError(f"实体铺石本体无真实承托 {key(obj)} {[x,y]}")
            depth.append(float(base-bottom.z))
            hidden.append(float(peak.z-base))
        prior=row.get("reference_controls",row.get("spot_controls",[]))
        proof=[]
        for a in prior:
            loc=a["xy_m"]
            hit,_,_,_=own.ray_cast((float(loc[0]),float(loc[1]),34.),(0.,0.,-1.),68.)
            expected=a.get("top_z_m",a.get("xyz_surface_m",[0,0,0])[-1])
            if hit is None or abs(hit.z-expected)>.004:
                raise ValueError(f"原保存板面控制偏差 {key(obj)} {loc} {abs(hit.z-expected) if hit else None}")
            proof.append(abs(hit.z-expected))
        total.append({"component_id":key(obj),"closed_units":int(dim),"all_bottom_anchor_m":[min(depth),max(depth)],
                      "all_tile_reveal_m":[min(hidden),max(hidden)],"spot_controls":len(proof),"max_spot_z_error_m":max(proof)})
        pooled.extend((f+len(coords)).tolist())
        coords.extend(actual.tolist())
    combined=BVHTree.FromPolygons(coords,pooled,all_triangles=True)
    return total,combined


def source_plane(scene,plan):
    ob=meshes(scene)[GROUND]
    f,parents=triangles(ob)
    source=take(ob.data.attributes["r15_r09_parent_face"].data,"value",len(ob.data.polygons),np.int32)[parents]
    native=source>=0
    code=take(ob.data.attributes[CODE].data,"value",len(ob.data.polygons),np.int32)[parents]
    marker=ob.data.attributes.get("r15_crossfall_adjusted")
    adjusted=take(marker.data,"value",len(ob.data.polygons),np.int32)[parents]>0 if marker else np.zeros(len(f),dtype=bool)
    if digest(R09_TIN)!=plan["R09_TIN_sha256"]:
        raise ValueError("旧场地高度复验的 R09 源件改变。")
    with np.load(R09_TIN) as data:
        old=data["faces"][source[native]]
        known=data["vertices"][old[:,:3]]
    world=xyz(ob)[f[native]]
    directions=np.cross(known[:,1]-known[:,0],known[:,2]-known[:,0])
    distances=world[:,:,:2]-known[:,:1,:2]
    expected=known[:,:1,2]-np.einsum("nij,nj->ni",distances,directions[:,:2])/directions[:,2,None]
    largest=float(abs(world[~adjusted[native],:,2]-expected[~adjusted[native]]).max())
    if not np.array_equal(old[:,3],code[native]) or largest>.001:
        raise ValueError(f"R15 已保存原源面标高或面层类别不符 {largest}")
    return {"matched_native_triangle_corners":int(3*(native&~adjusted).sum()),"maximum_original_plane_error_m":largest,
            "built_tongue_triangles":int((~native).sum()),"local_crossfall_triangles_verified_separately":int(adjusted.sum())}


def read_saved(scene):
    plan=recipe()
    r=json.loads(scene["r15_road_receipt"])
    bed=Bed(surface(scene))
    proof,visible=solid_controls(scene,bed,r)
    return {"review":"white_model_from_saved_scene","retained_R09_and_gate_physical_paving":proof,
            "source_ground_controls":source_plane(scene,plan),"same_xy_east_R14_seam":seam(bed,plan),
            "walk_and_motor_route_profiles":route_probes(plan,bed,visible),
            "crossfall_both_sides":cross_profiles(plan,bed),"connected_junctions":intersections(plan,bed),
            "gate_pedestrian_join":gate(bed,plan)}


def main():
    scene=open_r14()
    prior=original_geometry(scene)
    if "--build" in sys.argv:
        q=apply(scene)
        if q!=apply(scene):
            raise ValueError("R15 道路重复组装回执改变。")
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(SAVED),relative_remap=False,compress=True)
    scene=load(SAVED)
    if original_geometry(scene)!=prior or digest(R14_COPY)!=R14_PIN:
        raise ValueError("R15 改变了签发 R14 的原地表或原道路。")
    report=read_saved(scene)
    report.update({"R14_source_sha256":R14_PIN,"saved_road_white_model_sha256":digest(SAVED),
                   "inherited_terrain_exact_objects":len(prior)})
    write(REPORT,report)
    print("R15 SAVED",[(r["name"],r["support_foot_probes"],r["maximum_original_grade_drift_m"]) for r in report["walk_and_motor_route_profiles"]],
          "SAFELY JOINED",len(report["same_xy_east_R14_seam"]),len(report["crossfall_both_sides"]),
          "stones",[(r["component_id"],r["closed_units"],r["all_tile_reveal_m"],r["all_bottom_anchor_m"]) for r in report["retained_R09_and_gate_physical_paving"]],flush=True)


if __name__=="__main__":
    main()
